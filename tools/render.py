"""Shaded renders of the CAD (no extra dependencies: a small numba z-buffer rasteriser).

    uv run python tools/render.py
        -> docs/images/reva_render.png    rev. A (as built), cut at x = 0
        -> docs/images/revb_render.png    rev. B (design, not built), cut at x = 0

Flat shading, two lights, dark lines where the surface turns sharply or a part ends; faces on the cut plane are
drawn darker, like the hatched faces of a section. render_parts() is reused by tools/make_video.py.
"""
import os
import sys

import numpy as np
from numba import njit
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

COL = dict(steel=(0.78, 0.79, 0.80), alu=(0.70, 0.74, 0.79), pla=(0.42, 0.55, 0.70), pla2=(0.55, 0.66, 0.78),
           dark=(0.25, 0.26, 0.28), bronze=(0.72, 0.55, 0.32), chip=(0.95, 0.94, 0.90), black=(0.15, 0.15, 0.16),
           copper=(0.80, 0.45, 0.25), steel2=(0.64, 0.66, 0.69), machine=(0.48, 0.50, 0.54))


def tess(shape, tol=0.04):
    v, t = shape.tessellate(tol, 0.15)
    return np.array([tuple(p) for p in v], float), np.array(t, np.int64)


def cut(shape, x0=0.0, keep="pos"):
    from build123d import Box, Pos
    big = 1000.0
    return shape & (Pos(x0 + (big / 2 if keep == "pos" else -big / 2), 0, 0) * Box(big, big, big))


@njit(cache=True)
def _raster(sx, sy, sz, tris, tcol, W, H, img, zb, nid):
    for k in range(tris.shape[0]):
        a, b, c = tris[k, 0], tris[k, 1], tris[k, 2]
        x0, y0, z0 = sx[a], sy[a], sz[a]
        x1, y1, z1 = sx[b], sy[b], sz[b]
        x2, y2, z2 = sx[c], sy[c], sz[c]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-12:
            continue
        xmin = max(int(min(x0, x1, x2)), 0); xmax = min(int(max(x0, x1, x2)) + 1, W - 1)
        ymin = max(int(min(y0, y1, y2)), 0); ymax = min(int(max(y0, y1, y2)) + 1, H - 1)
        for py in range(ymin, ymax + 1):
            for px in range(xmin, xmax + 1):
                fx = px + 0.5; fy = py + 0.5
                w0 = ((y1 - y2) * (fx - x2) + (x2 - x1) * (fy - y2)) / den
                w1 = ((y2 - y0) * (fx - x2) + (x0 - x2) * (fy - y2)) / den
                w2 = 1.0 - w0 - w1
                if w0 < -1e-9 or w1 < -1e-9 or w2 < -1e-9:
                    continue
                z = w0 * z0 + w1 * z1 + w2 * z2
                if z < zb[py, px]:
                    zb[py, px] = z
                    img[py, px, 0] = tcol[k, 0]; img[py, px, 1] = tcol[k, 1]; img[py, px, 2] = tcol[k, 2]
                    nid[py, px] = k


def camera(az, el):
    a, e = np.radians(az), np.radians(el)
    d = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])      # looking along d
    r = np.cross(d, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, d)
    return d, r, u


def render_parts(parts, az=-130, el=25, size=(1280, 720), ss=2, cut_x=None, fit=None, bg=(1, 1, 1), margin=0.06,
                 edges=True):
    """parts: list of (vertices (n,3), triangles (m,3), rgb). Returns a PIL image. fit: (lo, hi) world box or an (n, 3)
    array of points to frame."""
    d, r, u = camera(az, el)
    W, H = size[0] * ss, size[1] * ss
    V = np.vstack([p[0] for p in parts]); T = []; C = []; N = []; PID = []; off = 0
    L1 = np.array([-0.4, -0.6, 0.7]); L1 /= np.linalg.norm(L1)
    for i, (v, t, col) in enumerate(parts):
        tt = t + off; off += len(v)
        p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        n = np.cross(p1 - p0, p2 - p0); ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1; n /= ln[:, None]
        shade = 0.38 + 0.42 * np.abs(n @ L1) + 0.25 * np.abs(n @ d)
        c = np.clip(np.array(col)[None, :] * shade[:, None], 0, 1)
        if cut_x is not None:                                     # faces on the cut plane: section colour
            on = (np.abs(p0[:, 0] - cut_x) < 1e-4) & (np.abs(p1[:, 0] - cut_x) < 1e-4) & (np.abs(p2[:, 0] - cut_x) < 1e-4)
            c[on] = 0.62 * np.array(col) + 0.38 * np.array([0.80, 0.50, 0.40])
        T.append(tt); C.append(c); N.append(n); PID.append(np.full(len(t), i))
    T = np.vstack(T); C = np.vstack(C); N = np.vstack(N); PID = np.concatenate(PID)
    if fit is None:                                               # frame the silhouette
        cx, cy = V @ r, V @ u
    elif isinstance(fit, np.ndarray):                             # frame these points (e.g. all vertices of a motion)
        cx, cy = fit @ r, fit @ u
    else:                                                         # frame a fixed world box (for animations)
        lo, hi = np.array(fit[0], float), np.array(fit[1], float)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        cx, cy = corners @ r, corners @ u
    s = min(W * (1 - 2 * margin) / (cx.max() - cx.min()), H * (1 - 2 * margin) / (cy.max() - cy.min()))
    ox = W / 2 - s * (cx.max() + cx.min()) / 2; oy = H / 2 + s * (cy.max() + cy.min()) / 2
    sx = ox + s * (V @ r); sy = oy - s * (V @ u); sz = V @ d
    img = np.empty((H, W, 3)); img[:] = bg
    zb = np.full((H, W), np.inf); nid = np.full((H, W), -1, np.int64)
    _raster(sx, sy, sz, T, C, W, H, img, zb, nid)
    if edges:
        hit = nid >= 0
        nn = np.where(hit[..., None], N[np.maximum(nid, 0)], 0)
        pp = np.where(hit, PID[np.maximum(nid, 0)], -1)
        e = np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (1, 0)):
            a = (slice(0, H - dy), slice(0, W - dx)); b = (slice(dy, H), slice(dx, W))
            dot = np.abs((nn[a] * nn[b]).sum(-1))
            zd = np.where(hit[a] & hit[b], np.abs(zb[a] - np.where(hit[b], zb[b], 0)), 0)
            jump = (hit[a] != hit[b]) | (pp[a] != pp[b]) | (hit[a] & hit[b] & (dot < 0.9)) | \
                   (zd > 6.0 / s)
            e[a] |= jump
        img[e] = img[e] * 0.25
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return im.resize(size, Image.LANCZOS)


def machine_parts(plate_bottom):
    """simplified build platform + the 2 M5 screws under a lower plate whose underside is at z = plate_bottom."""
    from build123d import Pos
    from cad import params as P, revb as RB
    out = {"platform": Pos(0, 0, plate_bottom) * RB.platform()}
    for i, (x, y) in enumerate(P.LOWER["mount"]):
        out[f"m5_{i + 1}"] = Pos(x, y, plate_bottom + P.LOWER["floor_t"] - P.LOWER["mount_cb_depth"]) * RB.m5()
    return out


def reva_parts(engage=None, cutx=0.0):
    from cad import plates, params as P
    e = engage if engage is not None else P.ENGAGE_MIN
    a = plates.assembly(e)
    a.update(machine_parts(plates.lower_z(e)))
    cols = dict(upper="steel", lower="pla", tray="pla2", tray_pin_1="dark", tray_pin_2="dark", platform="machine",
                m5_1="dark", m5_2="dark")
    out = []
    for k, sh in a.items():
        if cutx is not None:
            sh = cut(sh, cutx)
            if sh.volume < 1e-6:
                continue
        out.append((*tess(sh), COL[cols.get(k, "pla")]))
    return out


def revb_parts(e=None, cutx=0.0):
    from cad import revb as RB
    from cad.params_revb import REVB
    a = RB.assembly(e if e is not None else REVB["engage_start"])
    def col(k):
        if k == "lower": return COL["steel2"]
        if k == "platform": return COL["machine"]
        if k == "chip": return COL["chip"]
        if k.startswith(("tray",)): return COL["pla2"]
        if k.startswith(("adjuster", "m5_")): return COL["dark"]
        return COL["steel"]
    out = []
    whole = ()
    for k, sh in a.items():
        if cutx is not None and k not in whole:
            sh = cut(sh, cutx)
            if sh.volume < 1e-6:
                continue
        out.append((*tess(sh), col(k)))
    return out


def main():
    os.makedirs(os.path.join(ROOT, "docs", "images"), exist_ok=True)
    im = render_parts(reva_parts(), az=-150, el=28, size=(1400, 800), cut_x=0.0)
    im.save(os.path.join(ROOT, "docs", "images", "reva_render.png")); print("rev A")
    im = render_parts(revb_parts(), az=-150, el=22, size=(1400, 1000), cut_x=0.0)
    im.save(os.path.join(ROOT, "docs", "images", "revb_render.png")); print("rev B")


if __name__ == "__main__":
    main()
