"""Demo video of the project: photos, CAD animations, the DEM run and the results.

    uv run python tools/make_video.py [--tag mur0.1]
        -> out/powder_unit_demo.mp4   (1280 x 720, 30 fps; published as a release asset, not in git)
        -> docs/images/demo.gif       (short loop for the README: DEM spreading + rev. B stroke)

Needs out/dem_<tag>_frames.npz from sim/dem_spread.py and the results/ figures.
"""
import argparse
import os
import sys

import imageio.v2 as imageio
import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from cad import params as P  # noqa: E402

W, H, FPS = 1280, 720, 30
FONT = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")
FONTB = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")
INK, MUTED, BG = (30, 32, 36), (95, 100, 108), (255, 255, 255)
TAG_COL = {"Test": (40, 110, 60), "Calc": (40, 80, 150), "Sim": (150, 80, 30), "design": (110, 110, 110)}


def font(sz, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, sz)


def canvas():
    return Image.new("RGB", (W, H), BG)


def caption(im, text, sub=None, tag=None):
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 92, W, H], fill=(245, 246, 248)); d.line([0, H - 92, W, H - 92], fill=(220, 222, 226))
    x = 32
    if tag:
        f = font(18, True); tw = d.textlength(tag, font=f)
        d.rounded_rectangle([x, H - 74, x + tw + 20, H - 46], 6, fill=TAG_COL.get(tag, MUTED))
        d.text((x + 10, H - 72), tag, font=f, fill=(255, 255, 255)); x += tw + 36
    d.text((x, H - 76), text, font=font(24, True), fill=INK)
    if sub:
        d.text((x, H - 42), sub, font=font(17), fill=MUTED)
    return im


def fit_image(path_or_im, box):
    im = Image.open(path_or_im).convert("RGB") if isinstance(path_or_im, str) else path_or_im
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = min(bw / im.width, bh / im.height)
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return im, (box[0] + (bw - im.width) // 2, box[1] + (bh - im.height) // 2)


def slide(images, text, sub=None, tag=None, labels=None):
    im = canvas()
    n = len(images); gap = 24; top, bot = 24, H - 92 - 20
    cw = (W - 48 - gap * (n - 1)) // n
    for i, p in enumerate(images):
        box = (24 + i * (cw + gap), top + (28 if labels else 0), 24 + i * (cw + gap) + cw, bot)
        sub_im, xy = fit_image(p, box); im.paste(sub_im, xy)
        if labels:
            ImageDraw.Draw(im).text((xy[0], xy[1] - 28), labels[i], font=font(18, True), fill=INK)
    return caption(im, text, sub, tag)


def title(lines, small=None):
    im = canvas(); d = ImageDraw.Draw(im)
    y = 230
    for i, l in enumerate(lines):
        f = font(44 if i == 0 else 26, i == 0)
        d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=INK if i == 0 else MUTED); y += 70 if i == 0 else 42
    if small:
        y += 30
        for s_ in small:
            f = font(20); d.text(((W - d.textlength(s_, font=f)) / 2, y), s_, font=f, fill=MUTED); y += 32
    return im


def hold(im, sec):
    return [np.asarray(im)] * int(sec * FPS)


def crossfade(a, b, n=10):
    a = a.astype(float); b = b.astype(float)
    return [((1 - t) * a + t * b).astype(np.uint8) for t in np.linspace(0, 1, n + 2)[1:-1]]


# ---------------------------------------------------------------- CAD stroke animations
def cad_stroke(which, sec, text, sub, tag):
    from render import COL, cut, render_parts, tess
    if which == "A":
        from cad import plates
        lo_e, hi_e = P.ENGAGE_MIN, P.ENGAGE_MIN + 13.75
        a = plates.assembly(lo_e)
        moving = {"lower"}
        cols = dict(upper=COL["steel"], lower=COL["pla"], tray=COL["pla2"])
        parts = {k: (cut(v, 0.0), cols.get(k, COL["dark"])) for k, v in a.items()}
        az0, el = -150, 28
    else:
        from cad import revb as RB
        from cad.params_revb import REVB
        lo_e, hi_e = REVB["engage_start"], REVB["engage_start"] + REVB["stroke"]
        a = RB.assembly(lo_e)
        moving = set(RB.MOVING)
        def col(k):
            if k in ("base", "lower"): return COL["alu"]
            if k in ("motor", "encoder"): return COL["black"]
            if k.startswith(("bushing", "nut")): return COL["bronze"]
            if k == "chip": return COL["chip"]
            if k.startswith("tray"): return COL["pla2"]
            if k.startswith(("adjuster", "lead_screw")): return COL["dark"]
            return COL["steel"]
        parts = {k: (v if k in ("motor", "encoder", "lead_screw") else cut(v, 0.0), col(k)) for k, v in a.items()}
        az0, el = -150, 22
    mesh = {}
    for k, (sh, c) in parts.items():
        if sh.volume < 1e-6:
            continue
        v, t = tess(sh); mesh[k] = (v, t, c)
    fitpts = np.vstack([m[0] for m in mesh.values()] + [m[0] + [0, 0, hi_e - lo_e] for k, m in mesh.items() if k in moving])
    n = int(sec * FPS); out = []
    for i in range(n):
        s = 0.5 - 0.5 * np.cos(2 * np.pi * i / n)            # up and back down
        dz = s * (hi_e - lo_e)
        pl = [((v + [0, 0, dz]) if k in moving else v, t, c) for k, (v, t, c) in mesh.items()]
        img = render_parts(pl, az=az0 + 25 * np.sin(2 * np.pi * i / n), el=el, size=(W, H - 92), cut_x=0.0,
                           fit=fitpts, margin=0.08)
        im = canvas(); im.paste(img, (0, 0))
        d = ImageDraw.Draw(im)
        d.text((32, 24), f"stroke {dz:5.2f} mm", font=font(20, True), fill=INK)
        out.append(np.asarray(caption(im, text, sub, tag)))
    return out


# ---------------------------------------------------------------- DEM top view
def dem_frames(tag, every=1):
    z = np.load(os.path.join(ROOT, "out", f"dem_{tag}_frames.npz"))
    U = P.UPPER
    import json
    photo = json.load(open(os.path.join(ROOT, "results", "fan_photo.json")))
    par = json.load(open(os.path.join(ROOT, "results", "dem", f"{tag}.json")))["par"]
    case = f"μr {par['mur']}" + (f", cohesion Bo {par['bond']:g}" if par.get("bond") else ", no cohesion")
    S = 3.6; cx, cy = W / 2 - 150, (H - 92) / 2               # px per mm; plate centre on screen
    def px(x, y):
        return cx + S * x, cy - S * y
    out = []
    for i in range(0, len(z["t"]), every):
        X = z[f"X{i}"] * 1e3; R = z[f"R{i}"] * 1e3
        im = canvas(); d = ImageDraw.Draw(im)
        rr = U["rim_d"] / 2
        d.ellipse([*px(-rr, rr), *px(rr, -rr)], fill=(236, 237, 239), outline=(120, 122, 126), width=2)
        s = U["recess"] / 2
        d.rectangle([*px(-s, s), *px(s, -s)], fill=(250, 249, 244), outline=(170, 170, 170))
        for (hx, yc, hy) in ((U["feed_in"][0] / 2, U["feed_y"], U["feed_in"][1] / 2),
                             (U["ovf_in"][0] / 2, U["ovf_y"], U["ovf_in"][1] / 2)):
            d.rectangle([*px(-hx, yc + hy), *px(hx, yc - hy)], fill=(70, 72, 78))
        on = X[:, 2] > -3.0
        Xo, Ro = X[on], R[on]
        o = np.argsort(Xo[:, 2])
        for (x, y, zz), r in zip(Xo[o], Ro[o]):
            k = np.clip((zz + 1.0) / 5.0, 0, 1)
            c = (int(150 + 85 * k), int(75 + 55 * k), int(40 + 30 * k))
            a0, a1 = px(x - r, y + r), px(x + r, y - r)
            d.ellipse([a0[0], a0[1], a1[0], a1[1]], fill=c)
        # test fan outline
        f = photo["fit"]; ye = U["feed_y"] - U["feed_in"][1] / 2
        for sgn in (-1, 1):
            pts = [px(sgn * (f["width_at_0_mm"] + f["growth_mm_per_mm"] * dd) / 2, ye - dd)
                   for dd in np.linspace(0, photo["fan_length_mm"], 30)]
            for a_, b_ in zip(pts[::2], pts[1::2]):
                d.line([a_, b_], fill=(20, 90, 50), width=3)
        by = float(z["blade"][i]) * 1e3
        if -rr < by < rr + 10:
            d.line([*px(-rr - 8, by), *px(rr + 8, by)], fill=(40, 60, 140), width=4)
        lx = cx + S * rr + 40
        d.text((lx, 40), "DEM, top view", font=font(24, True), fill=INK)
        d.text((lx, 76), str(z["label"][i]).replace("after ", "after "), font=font(20), fill=MUTED)
        d.text((lx, 104), f"t = {float(z['t'][i]):.2f} s simulated", font=font(18), fill=MUTED)
        yy = 160
        for c, txt in (((40, 60, 140), "recoater blade"), ((20, 90, 50), "Test fan from the photo"),
                       ((200, 110, 60), "grains (lighter = higher)"), ((70, 72, 78), "feeder / overflow opening")):
            d.rectangle([lx, yy + 4, lx + 22, yy + 18], fill=c); d.text((lx + 32, yy), txt, font=font(17), fill=INK); yy += 32
        fx_, fy_ = px(U["feed_in"][0] / 2 + 14, U["feed_y"] + 3)
        d.text((fx_, fy_), "feeder", font=font(16), fill=INK)
        d.text((px(0, U["ovf_y"] - 10)[0] - 34, px(0, U["ovf_y"] - 10)[1]), "overflow", font=font(16), fill=INK)
        out.append(np.asarray(caption(im, f"Powder spreading, coarse-grained DEM ({case})",
                                      f"{len(z['X0'])} grains at the start, 0.8-1.2 mm, stand in for 15-45 µm copper; 1 mm dose per stroke",
                                      "Sim")))
    return out


def pdf_page(path, dpi=110):
    import pymupdf
    d = pymupdf.open(path); pm = d[0].get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pm.width, pm.height), pm.samples)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="mur0.1"); ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    I = lambda *p: os.path.join(ROOT, *p)                        # noqa: E731
    segs = []
    segs.append(hold(title(["A powder application unit for the AconityMINI",
                            "designed, 3D printed and tested in my project thesis",
                            "followed by calculations, a DEM simulation and a rev. B design"],
                           ["Test = measured    Calc = calculated    Sim = simulated"]), 4.5))
    segs.append(hold(slide([I("docs/images/standard_spread.jpg"), I("docs/images/build_platform.jpg")],
                           "The problem: the standard feed covers the whole Ø140 mm platform",
                           "for a small ceramic chip that wastes expensive powder (copper, brazing alloys)", "Test",
                           ["standard feed after spreading", "build platform"]), 4.5))
    segs.append(hold(slide([I("docs/images/printed_unit.jpg"), I("docs/images/upper_plate_in_machine.jpg")],
                           "Rev. A: two plates in the build cylinder, printed in PLA",
                           "upper plate holds the chip flush with the deck; the platform drives the lower plate", "Test",
                           ["printed unit", "upper plate in the AconityMINI"]), 4.5))
    segs.append(cad_stroke("A", 2.5 if a.quick else 5.0, "Dosing: the platform pushes the lower plate up",
                           "each 1 mm step pushes 3.79 g up the feeder; 13.77 mm stroke = about 52 g per fill", "Calc"))
    segs.append(hold(slide([I("docs/images/standard_spread.jpg"), I("docs/images/retrofit_spread.jpg")],
                           "Lost powder: 18.72 g with the standard feed, 1.03 g with this unit",
                           "one trial each, different powder amounts and steps: not like-for-like; 0.8 % of the powder lost",
                           "Test", ["standard feed", "this unit"]), 5))
    segs.append(hold(slide([I("results/fea_upper.png")], "Upper plate under the recoater: PLA sags 14.1 µm, 316L 0.37 µm",
                           "PLA: 47 % of a 30 µm layer; at 200 °C preheat the 316L skirt needs ≥ 0.42 mm cold clearance",
                           "Sim"), 4.5))
    dem = dem_frames(a.tag, every=2 if a.quick else 1)
    segs.append(dem + hold(Image.fromarray(dem[-1]), 1.5))
    segs.append(hold(slide([I("results/dem_topview.png")], "DEM vs photo: the far end of the fan matches, its start does not",
                           "width at the overflow 66-72 mm vs 67.5, length 87-93 mm vs 92.6; near the feeder 61-63 mm vs 30",
                           "Sim"), 5))
    segs.append(hold(slide([I("results/dem_vs_test.png")], "Loss off the rim is small in both: 0.00-0.03 % (Sim), 0.8 % (Test)",
                           "with cohesion (Bo 3) the coarse grains clump and 88 % goes into the overflow",
                           "Sim"), 5))
    segs.append(cad_stroke("B", 2.5 if a.quick else 5.0, "Rev. B (design, not built): the whole lower plate on a motorised axis",
                           "3 guide rods, NEMA 17 + self-locking Tr8x2 lead screw + encoder; 0.25 mm doses = 0.95 g; tilt-set chip carrier",
                           "design"))
    segs.append(hold(slide([I("results/dosing_control.png")], "Closed loop catches stalls that open loop misses",
                           "25 % current: open loop lost 2.75 mm of travel in 11 stalls; closed loop boosted and lost none",
                           "Sim"), 5))
    segs.append(hold(slide([pdf_page(I("docs/drawings/revb/PB-100_assembly.pdf"))], "Drawings, BOM and sizing for rev. B",
                           "Calc: 99.3 N worst-case load, motor margin 1.69, 0.49 µm per encoder count",
                           "design"), 4))
    segs.append(hold(title(["Every number is labelled Test, Calc or Sim"],
                           ["rev. A was built and tested; rev. B is a design, not built",
                            "github.com/Das2905/aconitymini-powder-unit"]), 4))
    frames = []
    for s in segs:
        if frames:
            frames[-1:] = [frames[-1]] + crossfade(frames[-1], s[0])
        frames += s
    os.makedirs(I("out"), exist_ok=True)
    w = imageio.get_writer(I("out", "powder_unit_demo.mp4"), fps=FPS, codec="libx264", quality=8,
                           pixelformat="yuv420p", macro_block_size=8)
    for f in frames:
        w.append_data(f)
    w.close()
    print(f"video: {len(frames) / FPS:.1f} s")
    # README gif: DEM + rev B stroke, small
    g = [Image.fromarray(f).resize((640, 360), Image.LANCZOS) for f in dem[::2]]
    g = [im.quantize(64, method=Image.Quantize.MEDIANCUT) for im in g]
    g[0].save(I("docs", "images", "demo.gif"), save_all=True, append_images=g[1:], duration=66, loop=0, optimize=True)
    print("gif:", os.path.getsize(I("docs", "images", "demo.gif")) // 1024, "kB")


if __name__ == "__main__":
    main()
