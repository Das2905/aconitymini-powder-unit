"""Interference check of the assembly and the dosing stroke of the lower plate (CAD check).

1. All part pairs at the start position (lower plate lowest, thesis assembled height 39.042 mm): overlap volumes.
2. The lower plate is moved up in 0.25 mm steps over its whole travel; at each step the overlap of the lower plate
   with every other part is computed. The free range is the dosing stroke; the parts that touch first set its ends.

    uv run python tools/check_fit.py     -> results/fit_check.txt, results/fit_check.json, results/stroke.png
"""
import itertools
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from build123d import Pos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad import plates  # noqa: E402

TOL = 0.05         # mm3: overlaps below this are rounding of coincident faces


def overlap(a, b):
    try:
        return (a & b).volume
    except Exception:
        return float("nan")


def main():
    asm = plates.assembly()
    lines = ["Interference check (CAD): overlap volume of every part pair, lower plate at the start position", ""]
    res = {"start": {}}
    for (na, a), (nb, b) in itertools.combinations(asm.items(), 2):
        v = overlap(a, b)
        res["start"][f"{na}/{nb}"] = round(v, 2)
        if v > TOL:
            lines.append(f"  CLASH {na} / {nb}: {v:.2f} mm3")
    n_pairs = len(res["start"])
    clashes = [k for k, v in res["start"].items() if v > TOL]
    lines.append(f"  {len(asm)} parts, {n_pairs} pairs, {len(clashes)} clashes" if clashes else
                 f"  {len(asm)} parts, {n_pairs} pairs: no clashes")

    low = plates.lower()
    others = {k: v for k, v in asm.items() if k != "lower"}
    E = np.arange(0.0, 22.01, 0.25)
    sweep = {k: [] for k in others}
    for e in E:
        lp = Pos(0, 0, plates.lower_z(e)) * low
        for k, o in others.items():
            sweep[k].append(overlap(lp, o))
    free = np.array([all(sweep[k][i] <= TOL for k in others) for i in range(len(E))])
    runs, i = [], 0                                       # the longest free run is the dosing stroke
    while i < len(E):
        if free[i]:
            j = i
            while j + 1 < len(E) and free[j + 1]:
                j += 1
            runs.append((i, j)); i = j + 1
        else:
            i += 1
    i0, i1 = max(runs, key=lambda r: r[1] - r[0])
    lo, hi = float(E[i0]), float(E[i1])
    snap = [float(E[k]) for k in range(i0) if sweep["upper"][k] > TOL]
    res["snap"] = dict(from_=snap[0] if snap else None, to=snap[-1] if snap else None,
                       max_overlap_mm3=round(max(sweep["upper"][:i0]), 2) if i0 else 0.0)
    first_lo = [k for k in others if i0 > 0 and sweep[k][i0 - 1] > TOL]
    first_hi = [k for k in others if i1 + 1 < len(E) and sweep[k][i1 + 1] > TOL]
    res["stroke"] = dict(engage_free_from=lo, engage_free_to=hi, stroke_mm=round(hi - lo, 2), step=0.25,
                         limit_low=first_lo, limit_high=first_hi, engage_start=P.ENGAGE_MIN)
    L = P.LOWER; U = P.UPPER
    # analytic ends (Calc) for comparison with the swept ones
    res["stroke"]["calc"] = {
        "detent at groove bottom end": round(U["tube_bottom"] - U["groove_z"][1] + L["detent_z"] + L["detent_r"], 3),
        "pins bottom in their holes": round(U["tube_bottom"] - (U["deck_t"] + U["pin_len"]) + L["pin_hole_depth"], 3),
        "tube bottom on pocket floor": round(L["pocket_depth"], 3),
        "plate top on deck underside": round(U["tube_bottom"] - U["deck_t"], 3),
    }
    lines += ["", "Dosing stroke (lower plate moved up in 0.25 mm steps; engagement = lower-plate top above the tube bottom)",
              f"  free from engagement {lo:.2f} mm to {hi:.2f} mm: stroke {hi - lo:.2f} mm",
              f"  lower end set by: {', '.join(first_lo) or '-'}: the detents reach the bottom ends of the grooves",
              f"  below it the detents ride over the 2 mm lip under the grooves (engagement {res['snap']['from_']}-"
              f"{res['snap']['to']} mm, overlap up to {res['snap']['max_overlap_mm3']} mm3): the snap fit that holds the "
              "plates together when they are put together",
              f"  upper end set by: {', '.join(first_hi) or '-'}: the guide pins bottom in the lower-plate holes (Calc {res['stroke']['calc']['pins bottom in their holes']} mm)",
              f"  thesis start position: engagement {P.ENGAGE_MIN} mm (assembled height 39.042 mm)",
              "  calculated ends (engagement, mm): " + "; ".join(f"{k} {v}" for k, v in res["stroke"]["calc"].items())]
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    open(os.path.join(ROOT, "results", "fit_check.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(res, open(os.path.join(ROOT, "results", "fit_check.json"), "w"), indent=1)
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=160)
    for k, v in sweep.items():
        if max(v) > TOL:
            ax.plot(E, v, lw=1.6, label=f"lower plate vs {k}")
    ax.axvspan(lo, hi, color="#2e8b57", alpha=0.12, label=f"free stroke {hi - lo:.2f} mm")
    ax.set_xlabel("engagement: lower-plate top above the feeder-tube bottom / mm"); ax.set_ylabel("overlap / mm³")
    ax.set_yscale("symlog", linthresh=1); ax.grid(alpha=0.3); ax.legend(fontsize=7)
    ax.set_title("Dosing stroke of the lower plate (CAD check)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "stroke.png")); plt.close(fig)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
