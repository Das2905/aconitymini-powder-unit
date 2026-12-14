"""Check the rev. A lower plate (PA-120) against the AconityMINI build platform, measured on the thesis photo.

    uv run python tools/platform_check.py   -> results/platform_check.{txt,png}

The photo (docs/images/build_platform.jpg) is taken at an angle. The 8 outer screw heads lie on one circle, so an ellipse
fitted through them gives the affine map back to a top view (residual < 0.5 %; perspective is ignored, ASSUMED small).
The scale comes from the platform edge (Ø140 mm, THESIS) at the left, top and bottom; the right edge is foreshortened by
the viewing angle and only used as a bound. Point positions were read off a zoomed grid by hand (±2 px).
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402

PHOTO = os.path.join(ROOT, "docs", "images", "build_platform.jpg")
# pixel positions in build_platform.jpg (1200 x 900), read off a zoomed grid
OUTER = np.array([(647.5, 136), (792.5, 140), (882.5, 273.5), (884, 449), (797.5, 586.5), (660, 615), (545, 497.5),
                  (536.5, 287.5)])                       # 8 screws on the platform ring
INNER = np.array([(730, 242.5), (630, 386), (824, 367.5), (733.5, 505)])   # 4 screws on the cross-shaped plate
NOTCH = np.array([(730, 100), (733.5, 635)])                               # notches at the ends of the cross plate
EDGE = np.array([(479, 380), (700, 61), (700, 678)])                       # platform edge: left, top, bottom
EDGE_R = (912, 350), (925, 350)                                            # right edge (foreshortened), two readings


def fit():
    x, y = OUTER[:, 0], OUTER[:, 1]
    A = np.c_[x * x, x * y, y * y, x, y]
    a, b, c, d, e = np.linalg.lstsq(A, np.ones(len(x)), rcond=None)[0]
    M = np.array([[a, b / 2], [b / 2, c]]); ctr = np.linalg.solve(2 * M, [-d, -e])
    k = 1 - (a * ctr[0] ** 2 + b * ctr[0] * ctr[1] + c * ctr[1] ** 2 + d * ctr[0] + e * ctr[1])
    w, V = np.linalg.eigh(M / k)
    T = V @ np.diag(np.sqrt(w)) @ V.T                    # image -> unit circle through the screws
    return ctr, T


def main():
    ctr, T = fit()
    rect = lambda p: (np.atleast_2d(p) - ctr) @ T.T     # noqa: E731
    res = np.hypot(*rect(OUTER).T)
    re = np.hypot(*rect(EDGE).T)
    scale = P.MACHINE["platform_d"] / 2 / re.mean()     # mm per unit radius
    r_scr = scale
    r_scr_bounds = sorted(P.MACHINE["platform_d"] / 2 / np.hypot(*rect(np.array(EDGE_R)).T))
    ang = lambda Q: np.degrees(np.arctan2(-Q[:, 1], Q[:, 0])) % 360   # noqa: E731
    ao = np.sort(ang(rect(OUTER)))
    ri = np.hypot(*rect(INNER).T) * scale
    rn = np.hypot(*rect(NOTCH).T) * scale
    L = P.LOWER
    r_hole = float(np.hypot(*L["mount"][0]))
    out = dict(label="Calc (measured on the thesis photo of the platform)",
               ellipse_residual_pct=round(float(100 * np.abs(res - 1).max()), 2),
               outer_screw_circle_r_mm=round(float(r_scr), 1),
               outer_screw_circle_r_mm_if_right_edge_used=[round(float(v), 1) for v in r_scr_bounds],
               outer_screw_angles_deg=[round(float(v), 1) for v in ao],
               inner_screws_r_mm=[round(float(v), 1) for v in ri], notches_r_mm=[round(float(v), 1) for v in rn],
               lower_plate_d_mm=L["d"], platform_d_mm=P.MACHINE["platform_d"],
               lower_plate_mount_holes_r_mm=round(r_hole, 2), mount_hole_d_mm=L["mount_d"])
    off = r_hole - r_scr
    lines = [
        "Lower plate PA-120 on the AconityMINI build platform (Calc, from the thesis photo)", "",
        f"ellipse through the 8 outer screws: residual {out['ellipse_residual_pct']} %",
        f"platform outer screws: 8 on a circle of r {r_scr:.1f} mm (r {r_scr_bounds[0]:.1f}-{r_scr_bounds[1]:.1f} mm if the"
        f" foreshortened right edge is used), about 45 deg apart: {', '.join(f'{v:.0f}' for v in ao)} deg",
        f"cross-shaped plate: 4 screws at r {ri.min():.0f}-{ri.max():.0f} mm (perspective spread), notches at r "
        f"{rn.min():.0f}-{rn.max():.0f} mm", "",
        f"1. Size: the lower plate is Ø{L['d']} on the Ø{P.MACHINE['platform_d']:.0f} platform: {(P.MACHINE['platform_d'] - L['d']) / 2:.1f} mm"
        " of platform left all round. It covers all 12 screw heads and the cross plate.",
        "   The photo cannot show whether any screw head stands proud of the platform; if one does, the flat underside"
        " rests on the heads.",
        f"2. Holes: the two counterbored Ø{L['mount_d']} holes of PA-120 sit at r {r_hole:.2f} mm, 180 deg apart."
        f" The platform's 8 screws (45 deg apart) form 4 opposite pairs; whether one lines up with the holes depends on",
        "   how the platform is turned relative to the recoater (the plate's pocket must sit under the feeder), which the"
        " photo does not show.",
        "   The radius cannot be settled from this photo either: scaled from the left, top and bottom edges the"
        f" screw circle is r {r_scr:.1f} mm ({r_hole - r_scr:.1f} mm inside the holes, more than the"
        f" {(L['mount_d'] - 5) / 2:.2f} mm play of an M5 screw),",
        f"   scaled from the right edge it is r {r_scr_bounds[0]:.1f}-{r_scr_bounds[1]:.1f} mm, which includes the holes."
        " As built, the plate was screwed to the platform with 2 x M5 through these holes, so the platform has two",
        "   tapped holes 180 deg apart on r ~60.9 mm; the photo cannot show which of its holes they are.",
        "3. Mounting (as built): the upper plate rests on its rim without tools (thesis); the lower plate is screwed to the"
        " build platform with 2 x M5 through its counterbored holes, and the platform lifts it.",
    ]
    txt = "\n".join(lines); print(txt)
    open(os.path.join(ROOT, "results", "platform_check.txt"), "w").write(txt + "\n")
    json.dump(out, open(os.path.join(ROOT, "results", "platform_check.json"), "w"), indent=1)

    # overlay: circles of the lower plate mapped back into the photo
    Ti = np.linalg.inv(T)
    def ring(r_mm, n=200):
        t = np.linspace(0, 2 * np.pi, n)
        u = np.c_[np.cos(t), np.sin(t)] * r_mm / scale
        return u @ Ti.T + ctr
    im = Image.open(PHOTO).convert("RGB").crop((380, 0, 1020, 740))
    o = np.array([380, 0])
    fig, ax = plt.subplots(figsize=(7.2, 8.0))
    ax.imshow(im)
    for r_mm, ls, col, lab in ((P.MACHINE["platform_d"] / 2, "-", "#f2c200", "platform Ø140 (sets the scale)"),
                               (L["d"] / 2, "--", "#3d8bff", f"lower plate PA-120 Ø{L['d']}"),
                               (r_scr, ":", "#f2c200", f"platform screw circle, r {r_scr:.1f} (measured)"),
                               (r_hole, "-.", "#3d8bff", f"PA-120 counterbored holes, r {r_hole:.2f}")):
        q = ring(r_mm) - o
        ax.plot(q[:, 0], q[:, 1], ls, color=col, lw=1.6, label=lab)
    for P_, m in ((OUTER, "o"), (INNER, "s")):
        ax.plot(P_[:, 0] - o[0], P_[:, 1] - o[1], m, mfc="none", mec="#e0302a", ms=9, mew=1.4)
    ax.plot([], [], "o", mfc="none", mec="#e0302a", label="screw heads (picked)")
    ax.set_axis_off()
    ax.legend(fontsize=7.5, loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    ax.set_title("Lower plate PA-120 over the AconityMINI build platform (Calc, from the photo)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "platform_check.png"), dpi=140); plt.close(fig)


if __name__ == "__main__":
    main()
