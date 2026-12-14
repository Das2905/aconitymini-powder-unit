"""Check the scripted CAD against the thesis CAD (original/*.step): volumes and the material that differs.

The thesis upper plate is modelled 0.17 mm off-centre in x (everything except the substrate recess) and with its top
face at z = +1; the lower plate has its top face at z = +5. The originals are moved into the scripted frames first.

    uv run python tools/compare_original.py      -> results/cad_vs_original.txt, results/cad_vs_original.json
"""
import json
import os
import sys

from build123d import Pos, import_step

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import plates  # noqa: E402

CASES = [("upper", "upper_plate_thesis.step", (-0.17, 0.0, -1.0), plates.upper),
         ("lower", "lower_plate_thesis.step", (0.0, 0.0, 16.0), plates.lower)]


def main():
    res, lines = {}, ["Scripted CAD vs. the thesis CAD (original/*.step), after moving the original into the scripted frame",
                      ""]
    for name, f, shift, build in CASES:
        orig = Pos(*shift) * import_step(os.path.join(ROOT, "original", f))
        new = build()
        common = (orig & new).volume                     # intersection: more robust than two cuts on coincident faces
        only_orig, only_new = orig.volume - common, new.volume - common
        bo, bn = orig.bounding_box(), new.bounding_box()
        r = dict(V_orig_cm3=round(orig.volume / 1e3, 3), V_new_cm3=round(new.volume / 1e3, 3),
                 only_in_original_mm3=round(only_orig, 1), only_in_scripted_mm3=round(only_new, 1),
                 differs_pct=round(100 * (only_orig + only_new) / orig.volume, 3),
                 bbox_orig=[round(v, 2) for v in (*bo.min, *bo.max)], bbox_new=[round(v, 2) for v in (*bn.min, *bn.max)])
        res[name] = r
        lines += [f"{name}: volume original {r['V_orig_cm3']} cm3, scripted {r['V_new_cm3']} cm3",
                  f"  material only in the original {r['only_in_original_mm3']} mm3, only in the scripted model "
                  f"{r['only_in_scripted_mm3']} mm3 ({r['differs_pct']} % of the part)",
                  f"  bounding box original {r['bbox_orig']}", f"  bounding box scripted {r['bbox_new']}", ""]
    lines += ["Known differences, upper plate: the thesis model's 0.17 mm x offset of the recess relative to the other",
              "features, and its R5 bell-mouth at the feeder-tube bottom, modelled here as a straight taper."]
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    open(os.path.join(ROOT, "results", "cad_vs_original.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(res, open(os.path.join(ROOT, "results", "cad_vs_original.json"), "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
