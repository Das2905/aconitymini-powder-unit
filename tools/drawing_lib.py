"""Drawing toolkit: sheets, hidden-line views (OpenCASCADE HLR through build123d), section views with hatching,
dimensions, notes, tables and an ISO 7200-style title block. Used by tools/drawings.py."""
import copy, datetime, json, math, os, sys, warnings

import numpy as np
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["hatch.linewidth"] = 0.3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, PathPatch, Rectangle
from matplotlib.path import Path as MPath
from build123d import Box, Pos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
warnings.filterwarnings("ignore", category=DeprecationWarning)
OUT = os.path.join(ROOT, "docs", "drawings")
SHEETS = {"A4": (297.0, 210.0), "A3": (420.0, 297.0)}
PT = 72 / 25.4                                               # points per mm
LW_VIS, LW_HID, LW_THIN = 0.35 * PT, 0.18 * PT, 0.13 * PT
FS = 7.0
DATE = datetime.date(2026, 12, 14).isoformat()
PROJECT = "AconityMINI powder unit"


def v3(t):
    return np.asarray(t, dtype=float)


class View:
    """An orthographic view: forward direction f (from the eye to the part), paper up u, placed at paper point o."""
    def __init__(self, f, u, o, scale, centre):
        self.f, self.u = v3(f), v3(u)
        self.r = np.cross(self.f, self.u)
        self.o, self.s, self.c = v3(o), scale, v3(centre)

    def p(self, pt):
        d = v3(pt) - self.c
        return self.o + self.s * np.array([d @ self.r, d @ self.u])


def first_angle(f, u, o_front, scale, centre, gap, size3):
    """Front view plus the view from above (placed below) and the view from the left (placed to the right)."""
    f, u = v3(f), v3(u); r = np.cross(f, u)
    ext = lambda axis: abs(v3(size3) @ axis)  # noqa: E731
    front = View(f, u, o_front, scale, centre)
    below = View(-u, f, (o_front[0], o_front[1] - scale * (ext(u) + ext(f)) / 2 - gap), scale, centre)
    right = View(r, u, (o_front[0] + scale * (ext(r) + ext(f)) / 2 + gap, o_front[1]), scale, centre)
    return {"F": front, "T": below, "L": right}


def edges_2d(shape, view):
    c = view.c
    vis, hid = shape.project_to_viewport(tuple(c - 1000 * view.f), tuple(view.u), tuple(c))
    out = []
    for kind, edges in (("v", vis), ("h", hid)):
        for e in edges:
            n = 2 if e.geom_type.name == "LINE" else max(36, int(e.length * view.s / 1.0))
            pts = np.array([[q.X, q.Y] for q in e.positions(np.linspace(0, 1, n))])
            out.append((kind, view.o + view.s * pts))
    return out


class Sheet:
    def __init__(self, size="A3"):
        self.W, self.H = SHEETS[size]
        self.size = size
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W); self.ax.set_ylim(0, self.H); self.ax.set_aspect("equal"); self.ax.axis("off")
        self.ax.add_patch(Rectangle((20, 10), self.W - 30, self.H - 20, fill=False, lw=0.5 * PT))

    # ---------------------------------------------------------------- geometry
    def shape(self, shape, view, hidden=True):
        for kind, pts in edges_2d(shape, view):
            if kind == "v":
                self.ax.plot(pts[:, 0], pts[:, 1], "k-", lw=LW_VIS, solid_capstyle="round")
            elif hidden:
                self.ax.plot(pts[:, 0], pts[:, 1], "k", lw=LW_HID, dashes=(3, 1.5))

    def line(self, view, a, b, style="thin"):
        p, q = view.p(a), view.p(b)
        kw = dict(lw=LW_THIN, color="k")
        if style == "centre":
            kw["dashes"] = (8, 1.5, 1.5, 1.5)
        self.ax.plot([p[0], q[0]], [p[1], q[1]], **kw)

    def centre_cross(self, view, c, r):
        p = view.p(c); e = view.s * r + 1.5
        for d in ((e, 0), (0, e)):
            self.ax.plot([p[0] - d[0], p[0] + d[0]], [p[1] - d[1], p[1] + d[1]], color="k", lw=LW_THIN,
                         dashes=(6, 1, 1, 1))

    def pcd(self, view, c, r):
        p = view.p(c)
        self.ax.add_patch(Circle(p, view.s * r, fill=False, lw=LW_THIN, ls=(0, (8, 1.5, 1.5, 1.5))))

    # ---------------------------------------------------------------- annotation
    def text(self, x, y, s, size=FS, **kw):
        self.ax.text(x, y, s, fontsize=size, family="DejaVu Sans", **kw)

    def dim(self, kind, view, a, b, off, text=None, decimals=1):
        """Linear dimension between model points a and b, horizontal ('h') or vertical ('v') on the paper.
        off: distance in paper mm from the outermost point (positive: above / right, negative: below / left)."""
        pa, pb = view.p(a), view.p(b)
        i = 0 if kind == "h" else 1                          # measured paper axis
        j = 1 - i
        val = abs(pa[i] - pb[i]) / view.s
        if text is None:
            text = f"{val:.{decimals}f}".rstrip("0").rstrip(".")
        base = (max(pa[j], pb[j]) + off) if off > 0 else (min(pa[j], pb[j]) + off)
        sgn = 1 if off > 0 else -1
        for pt in (pa, pb):                                  # extension lines, 1 mm gap, 2 mm overshoot
            s0, s1 = pt[j] + sgn * 1.0, base + sgn * 2.0
            xs, ys = ((pt[i], pt[i]), (s0, s1)) if kind == "h" else ((s0, s1), (pt[i], pt[i]))
            self.ax.plot(xs, ys, color="k", lw=LW_THIN)
        p1 = [0, 0]; p2 = [0, 0]
        p1[i], p1[j] = pa[i], base; p2[i], p2[j] = pb[i], base
        self.ax.annotate("", xy=p2, xytext=p1, arrowprops=dict(arrowstyle="<|-|>,head_length=0.5,head_width=0.18",
                                                                lw=LW_THIN, color="k", shrinkA=0, shrinkB=0))
        mid = (pa[i] + pb[i]) / 2
        if kind == "h":
            self.text(mid, base + 0.8, text, ha="center", va="bottom")
        else:
            self.text(base - 0.8, mid, text, ha="center", va="bottom", rotation=90)

    def note(self, view, pt, text, dx=0.0, dy=0.0, to=None):
        """Leader from a model point to a text, offset by (dx, dy) or placed at the paper point `to`."""
        p = view.p(pt)
        q = to if to is not None else (p[0] + dx, p[1] + dy)
        dx = 1.0 if to is not None else dx                  # placed texts start at `to`
        self.ax.annotate(text, xy=p, xytext=q, fontsize=FS, family="DejaVu Sans",
                         ha="left" if dx >= 0 else "right", va="center",
                         arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.15", lw=LW_THIN, color="k",
                                         shrinkA=1, shrinkB=0))

    def label(self, view, text, dy):
        self.text(view.o[0], view.o[1] + dy, text, size=FS + 1, ha="center", weight="bold")

    def table(self, x, y, head, rows, widths, size=FS - 0.5, row_h=4.2):
        def row(yy, cells, bold=False):
            xx = x
            for c, w in zip(cells, widths):
                self.ax.add_patch(Rectangle((xx, yy - row_h), w, row_h, fill=False, lw=LW_THIN))
                self.text(xx + 1, yy - row_h / 2, str(c), size=size, va="center", weight="bold" if bold else None)
                xx += w
        row(y, head, True)
        for k, r in enumerate(rows):
            row(y - (k + 1) * row_h, r)
        return y - (len(rows) + 1) * row_h

    def notes(self, x, y, lines):
        self.text(x, y, "Notes", size=FS + 1, weight="bold")
        for k, s in enumerate(lines):
            self.text(x, y - 4.5 * (k + 1), f"{k + 1}. {s}")

    def title_block(self, title, number, material, mass_g, scale, sheet="1/1", extra="", tol="ISO 2768-m",
                    surface="as built"):
        w, h = 180.0, 36.0
        x0, y0 = self.W - 10 - w, 10.0
        a = self.ax
        a.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=0.5 * PT))
        cells = [  # (x, y, w, h, label, value, value size)
            (0, 24, 110, 12, "Title", title, 10), (110, 24, 70, 12, "Part number", number, 10),
            (0, 12, 70, 12, "Material", material, 7.5), (70, 12, 40, 12, "Mass", (f"{mass_g:.1f} g" if mass_g >= 1 else f"{mass_g:.3f} g") if mass_g is not None else "-", 8),
            (110, 12, 35, 12, "Scale", scale, 8), (145, 12, 35, 12, "Sheet", f"{self.size}  {sheet}", 8),
            (0, 0, 70, 12, "General tolerances", tol, 8),
            (70, 0, 40, 12, "Surface / edges", surface, 6),
            (110, 0, 35, 12, "Drawn / date", f"S. Das  {DATE}", 6), (145, 0, 35, 12, "Project", PROJECT, 6.5),
        ]
        for cx, cy, cw, ch, lab, val, vs in cells:
            a.add_patch(Rectangle((x0 + cx, y0 + cy), cw, ch, fill=False, lw=LW_THIN))
            self.text(x0 + cx + 1, y0 + cy + ch - 2.5, lab, size=5)
            self.text(x0 + cx + 1.5, y0 + cy + 3.5, val, size=vs)
        self.projection_symbol(x0 - 22, y0 + 4)
        if extra:
            self.text(x0, y0 + h + 3, extra, size=FS - 1)

    def projection_symbol(self, x, y):
        """First-angle symbol (ISO 5456-2): truncated cone side view on the left, end view on the right."""
        a = self.ax
        a.plot([x, x + 10, x + 10, x, x], [y + 2.5, y, y + 10, y + 7.5, y + 2.5], "k-", lw=LW_THIN * 2)
        a.add_patch(Circle((x + 17, y + 5), 5, fill=False, lw=LW_THIN * 2))
        a.add_patch(Circle((x + 17, y + 5), 2.5, fill=False, lw=LW_THIN * 2))
        self.text(x, y - 3, "first angle", size=5)

    def section(self, shape, view, axis="x", at=0.0, keep="neg", hatch="////"):
        """Section at x (or y) = at: the part on the kept side is drawn, its cut faces hatched. The view should look
        at the cut face (for keep="neg" on axis x: f = (-1, 0, 0))."""
        big = 2000.0
        k = 0 if axis == "x" else 1
        off = [0.0, 0.0, 0.0]; off[k] = at - big / 2 if keep == "neg" else at + big / 2
        half = Pos(*off) * Box(big, big, big)
        cut = shape & half
        if cut is None or cut.volume < 1e-6:
            return None
        for kind, pts in edges_2d(cut, view):
            if kind == "v":
                self.ax.plot(pts[:, 0], pts[:, 1], "k-", lw=LW_VIS, solid_capstyle="round")
        for f in cut.faces():
            c, nrm = f.center(), f.normal_at()
            if abs((c.X, c.Y)[k] - at) < 1e-3 and abs(abs((nrm.X, nrm.Y)[k]) - 1) < 1e-6:
                verts, codes = [], []
                for w in [f.outer_wire()] + list(f.inner_wires()):
                    pts = []
                    for e in w.order_edges():
                        n = 2 if e.geom_type.name == "LINE" else 40
                        seg = [view.p((q.X, q.Y, q.Z)) for q in e.positions(np.linspace(0, 1, n))]
                        if pts and np.hypot(*(seg[-1] - pts[-1])) < np.hypot(*(seg[0] - pts[-1])):
                            seg = seg[::-1]                      # keep the outline continuous
                        pts += seg
                    verts += pts + [pts[0]]; codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1) + [MPath.CLOSEPOLY]
                self.ax.add_patch(PathPatch(MPath(verts, codes), facecolor="none", edgecolor="k", lw=0,
                                            hatch=hatch))
        return cut

    def save(self, pdf, name):
        os.makedirs(OUT, exist_ok=True)
        self.fig.savefig(os.path.join(OUT, f"{name}.pdf"))
        pdf.savefig(self.fig)
        plt.close(self.fig)


def bbox(shape):
    b = shape.bounding_box()
    lo, hi = v3((b.min.X, b.min.Y, b.min.Z)), v3((b.max.X, b.max.Y, b.max.Z))
    return lo, hi, (lo + hi) / 2, hi - lo

