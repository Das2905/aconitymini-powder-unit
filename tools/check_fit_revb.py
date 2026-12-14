"""Rev. B fit check (CAD): pairwise interference over the platform stroke, envelope in the build cylinder.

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
    U = P.UPPER
    gap_top = -U["deck_t"] - se["plate_top"]
    floor_below_tube = -U["tube_bottom"] - se["pocket_floor"]
    gap_block = -U["deck_t"] - B["seat_block_h"] - (se["plate_top"] - B["boss_trim"])
    pin_bottom = -U["deck_t"] - U["pin_len"]
    pin_room = pin_bottom - (se["plate_top"] - P.LOWER["pin_hole_depth"])
    pin_in_start = pin_bottom - s["plate_top"]
    parts = revb.assembly(e0)
    unit = {n: v for n, v in parts.items() if n not in revb.MACHINE_PARTS}
    r_max = 0.0
    for n, sh in unit.items():
        if sh.bounding_box().min.Z < -U["skirt_bottom"]:
            for v in sh.vertices():
                if v.Z < -U["skirt_bottom"]:
                    r_max = max(r_max, math.hypot(v.X, v.Y))
    depth = -s["plate_bottom"]
    res.update(plate_top_to_deck_at_end=round(gap_top, 2), pocket_floor_below_tube_at_end=round(floor_below_tube, 2),
               trimmed_bosses_to_seat_block_at_end=round(gap_block, 2), pin_end_to_hole_bottom_at_end=round(pin_room, 2),
               pins_below_plate_top_at_start=round(-pin_in_start, 2),
               r_max_below_skirt=round(r_max, 2), bore_min=P.MACHINE["bore_min"], depth_below_deck=round(depth, 1))
    lines += ["", "  (the simplified build platform and the 2 M5 screws move with the lower plate and are in the check)",
              f"  stroke {B['stroke']} mm: at the top end the lower-plate top is {gap_top:.2f} mm below the deck"
              f" underside, the pocket floor {floor_below_tube:.2f} mm below the feeder-tube bottom and the trimmed pin"
              f" bosses {gap_block:.2f} mm below the seat block",
              f"  guide pins: {-pin_in_start:.2f} mm into the plate at the bottom end; {pin_room:.2f} mm above the hole"
              " bottoms at the top end",
              f"  widest point of the unit below the skirt: r {r_max:.2f} mm (build cylinder bore >= Ø{P.MACHINE['bore_min']}, r "
              f"{P.MACHINE['bore_min'] / 2:.2f}, ASSUMED)",
              f"  lower-plate underside (= build-platform top) {depth:.1f} mm below the deck top at the bottom of the stroke"
              f", {depth - B['stroke']:.1f} mm at the top (thesis: assembled height 39.042 mm)"]
    json.dump(res, open(os.path.join(ROOT, "results", "fit_check_revb.json"), "w"), indent=1)
    open(os.path.join(ROOT, "results", "fit_check_revb.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
