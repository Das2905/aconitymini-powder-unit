"""Width of the powder fan on the upper plate, measured on the retrofit-test photo (docs/images/retrofit_spread.jpg).

This is the Test reference for the spreading simulation (phase 3). The scale comes from the feeder slot in the
photo (41.1 mm wide = 284 px). The photo is close to top-down, so perspective adds an ASSUMED +-5 %. The fan's
right edge runs into a bright reflection low in the photo, so the width is taken as twice the distance from the
slot centre line to the fan's left edge. Where both edges are clean the two methods agree within 4 %.

    uv run python tools/photo_fan.py   -> results/fan_photo.{json,png}
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys  # noqa: E402
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402

IMG = os.path.join(ROOT, "docs", "images", "retrofit_spread.jpg")
SLOT_W_MM, SLOT_D_MM, FEED_Y = P.UPPER["feed_in"][0], P.UPPER["feed_in"][1], P.UPPER["feed_y"]


def main():
    im = np.asarray(Image.open(IMG).convert("RGB")).astype(float)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    orange = (r > 170) & (r - b > 60) & (g > 100)
    lab, n = ndimage.label(ndimage.binary_opening(orange, iterations=2))
    fan = lab == 1 + int(np.argmax(ndimage.sum(orange, lab, range(1, n + 1))))
    dark = im.mean(axis=2) < 70
    cols = np.where(dark[200:280, 300:900].mean(axis=0) > 0.6)[0] + 300
    x0, x1 = int(cols.min()), int(cols.max())
    s = (x1 - x0) / SLOT_W_MM                                   # px per mm
    xc = (x0 + x1) / 2
    top = int(np.where(dark[150:320, 450:700].mean(axis=1) > 0.5)[0].min()) + 150
    row_edge = top + SLOT_D_MM * s                              # slot edge towards the overflow
    y_edge = FEED_Y - SLOT_D_MM / 2

    rows = np.where(fan.any(axis=1))[0]
    prof = []
    for row in range(int(row_edge) + 5, int(rows.max()) - 5, 5):
        xr = np.where(fan[row])[0]
        if len(xr) < 10:
            continue
        prof.append(dict(y_mm=round(y_edge - (row - row_edge) / s, 1), dist_mm=round((row - row_edge) / s, 1),
                         width_mm=round(2 * (xc - xr.min()) / s, 1), width_two_edges_mm=round((xr.max() - xr.min()) / s, 1)))
    for i in range(1, len(prof)):                               # the last rows of the mask are ragged: stop at a jump
        if abs(prof[i]["width_mm"] - prof[i - 1]["width_mm"]) > 15:
            prof = prof[:i]; break
    d = np.array([p["dist_mm"] for p in prof]); w = np.array([p["width_mm"] for p in prof])
    sel = (d > 5) & (d < 60)
    k, c = np.polyfit(d[sel], w[sel], 1)
    ovf_near = y_edge - (P.UPPER["ovf_y"] + P.UPPER["ovf_in"][1] / 2)   # feeder edge -> overflow near edge (mm)
    res = dict(label="Test (measured on the thesis photo)", px_per_mm=round(s, 3), scale_from="feeder slot 41.1 mm",
               perspective_uncertainty_pct=5, profile=prof,
               fit=dict(range_mm=[5, 60], width_at_0_mm=round(c, 1), growth_mm_per_mm=round(k, 3),
                        half_angle_deg=round(float(np.degrees(np.arctan(k / 2))), 1)),
               width_at_overflow_near_edge_mm=round(float(np.interp(ovf_near, d, w)), 1),
               overflow_near_edge_dist_mm=round(ovf_near, 1), fan_length_mm=round(float(d.max()), 1))
    json.dump(res, open(os.path.join(ROOT, "results", "fan_photo.json"), "w"), indent=1)

    fig, axs = plt.subplots(1, 2, figsize=(9.5, 4.2), gridspec_kw=dict(width_ratios=[1, 1.3]))
    axs[0].imshow(im.astype(np.uint8)); axs[0].contour(fan, levels=[0.5], colors="k", linewidths=0.8)
    axs[0].axvline(xc, color="w", lw=0.6, ls="--"); axs[0].set_axis_off()
    axs[0].set_title("fan outline (black), slot centre line (dashed)", fontsize=8)
    axs[1].plot(d, w, "k-", lw=1.4, label="photo, 2 x left half-width")
    axs[1].plot(d, [p["width_two_edges_mm"] for p in prof], color="0.6", lw=1, label="photo, both edges (reflection low right)")
    axs[1].plot(d[sel], c + k * d[sel], "k--", lw=0.8, label=f"fit: {c:.0f} mm + {k:.2f} x distance")
    axs[1].axvline(ovf_near, color="0.4", lw=0.8, ls=":"); axs[1].text(ovf_near + 1, 45, "overflow\nnear edge", fontsize=7)
    axs[1].set_ylim(0, 100)
    axs[1].set_xlabel("distance from the feeder slot edge along the blade travel (mm)"); axs[1].set_ylabel("fan width (mm)")
    axs[1].grid(alpha=0.3, lw=0.4); axs[1].legend(fontsize=7, frameon=False)
    fig.suptitle("Powder fan after the retrofit test (Test, measured on the photo; scale ±5 %)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "fan_photo.png"), dpi=150); plt.close(fig)
    print(json.dumps({k: v for k, v in res.items() if k != "profile"}, indent=1))


if __name__ == "__main__":
    main()
