"""Bill of materials of the powder application unit (rev. A, as built in the thesis).

Masses from the CAD volume (cad/mass_properties.json). Print times are not listed: they depend on the slicer settings.

    uv run python tools/bom.py   -> docs/bom.md, docs/bom.csv
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MP = json.load(open(os.path.join(ROOT, "cad", "mass_properties.json")))["parts"]

ROWS = [  # item, part no., name, qty, material / process, source of the geometry, note
    ("1", "upper", "Upper plate", 1, "PLA, FDM (Prusa MK4); also built in 316L by PBF-LB/M", "thesis STEP",
     "spreading deck, substrate recess, feeder tube, overflow box, guide pins"),
    ("2", "lower", "Lower plate", 1, "PLA, FDM (Prusa MK4)", "thesis STEP",
     "powder pocket with detents, guide-pin holes, screwed to the build platform"),
    ("3", "tray", "Overflow tray", 1, "PLA, FDM", "thesis drawing", "floor thickness ASSUMED"),
    ("4", "tray_pin", "Tray pin", 2, "PLA, FDM", "thesis drawing", "holds the tray on the overflow box"),
    ("5", "plug", "Feeder plug", 1, "PLA, FDM", "thesis drawing", "fits the feeder channel; use not documented"),
]
BOUGHT = [("6", "-", "Screw M5, cap head (ASSUMED size)", 2, "steel", "-", "lower plate to build platform; length to suit")]


def fmt_m(m):
    return f"{m:.1f}" if m >= 1 else f"{m:.3f}"


def main():
    head = ["item", "part no.", "name", "qty", "material / process", "geometry from", "mass PLA g", "mass 316L g", "note"]
    rows = []
    for it, key, name, q, mat, src, note in ROWS:
        m = MP[key]
        rows.append([it, m["part_no"], name, q, mat, src, fmt_m(m["m_PLA_g"]), fmt_m(m["m_316L_g"]), note])
    for it, pn, name, q, mat, src, note in BOUGHT:
        rows.append([it, pn, name, q, mat, src, "-", "-", note])
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "bom.csv"), "w", newline="") as f:
        csv.writer(f).writerows([head] + rows)
    tot = sum(MP[k]["m_PLA_g"] * q for _, k, _, q, *_ in ROWS)
    md = ["# Bill of materials, PA-100 powder application unit (rev. A)", "",
          "Masses are Calc from the CAD volume (PLA 1.24 g/cm3, 316L 7.98 g/cm3). The thesis built every part in PLA and",
          "the upper plate also in 316L.", "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    md += ["", f"Printed parts, all PLA: {tot:.1f} g (Calc)."]
    open(os.path.join(ROOT, "docs", "bom.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
