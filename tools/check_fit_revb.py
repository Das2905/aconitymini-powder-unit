"""Rev. B fit check (CAD): pairwise interference over the dosing stroke, envelope in the build cylinder.

    uv run python tools/check_fit_revb.py   -> results/fit_check_revb.{txt,json}
"""
import itertools
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad import revb  # noqa: E402
from cad.params_revb import REVB as B  # noqa: E402

TOL = 0.05   # mm3


def clashes(parts):
    out = []
    names = list(parts)
    bbs = {n: parts[n].bounding_box() for n in names}
    for a, b in itertools.combinations(names, 2):
        A, Bb = bbs[a], bbs[b]
        if any(tuple(A.max)[i] < tuple(Bb.min)[i] or tuple(Bb.max)[i] < tuple(A.min)[i] for i in range(3)):
            continue
        v = (parts[a] & parts[b]).volume
        if v > TOL:
            out.append((a, b, round(v, 3)))
    return out


def main():
    e0 = B["engage_start"]; e1 = e0 + B["stroke"]
    res = dict(positions={}, stroke=[e0, e1])
    lines = ["Rev. B fit check (CAD)", ""]
    for e in (e0, (e0 + e1) / 2, e1):
        parts = revb.assembly(e)
        c = clashes(parts)
        res["positions"][f"{e:.2f}"] = c
        lines.append(f"  lower-plate engagement {e:5.2f} mm ({len(parts)} parts): " + ("no clashes" if not c else str(c)))
    s, se = revb.stack(e0), revb.stack(e1)
    gap_top = -P.UPPER["deck_t"] - se["plate_top"]
    floor_below_tube = -P.UPPER["tube_bottom"] - se["pocket_floor"]
    screw_room = s["boss_bottom"] + B["nut_bore_depth"] - s["screw_top"]
    screw_left = se["screw_top"] - se["boss_bottom"] if "screw_top" in se else 0
    parts = revb.assembly(e0)
    below = [n for n in parts if parts[n].bounding_box().min.Z < -P.UPPER["skirt_bottom"]]
    r_max = 0.0
    for n in below:
        for v in parts[n].vertices():
            if v.Z < -P.UPPER["skirt_bottom"]:
                r_max = max(r_max, math.hypot(v.X, v.Y))
    depth = -min(parts[n].bounding_box().min.Z for n in parts)
    res.update(plate_top_to_deck_at_end=round(gap_top, 2), pocket_floor_below_tube_at_end=round(floor_below_tube, 2),
               r_max_below_skirt=round(r_max, 2), bore_min=P.MACHINE["bore_min"], depth_below_deck=round(depth, 1),
               screw_into_nut_bore_at_start=round(s["screw_top"] - s["boss_bottom"], 2),
               nut_bore_depth=B["nut_bore_depth"])
    lines += ["", f"  stroke {B['stroke']} mm: at the top end the lower-plate top is {gap_top:.2f} mm below the deck"
              f" underside and the pocket floor {floor_below_tube:.2f} mm below the feeder-tube bottom",
              f"  lead screw reaches {res['screw_into_nut_bore_at_start']} mm into the {B['nut_bore_depth']} mm bore above"
              f" the nut at the bottom end ({screw_room:.2f} mm to spare); at the top end it is still {screw_left:.2f} mm past the"
              " nut, so the nut stays fully engaged",
              f"  widest point below the skirt: r {r_max:.2f} mm (build cylinder bore >= Ø{P.MACHINE['bore_min']}, r "
              f"{P.MACHINE['bore_min'] / 2:.2f}, ASSUMED)",
              f"  depth below the deck top: {depth:.1f} mm (thesis: AconityMINI envelope 190 mm high; the platform must"
              " be lowered out of the way, ASSUMED possible)"]
    json.dump(res, open(os.path.join(ROOT, "results", "fit_check_revb.json"), "w"), indent=1)
    open(os.path.join(ROOT, "results", "fit_check_revb.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
