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
     "powder pocket with detents, guide-pin holes; screwed to the build platform with 2 x M5"),
    ("3", "tray", "Overflow tray", 1, "PLA, FDM", "thesis drawing", "floor thickness ASSUMED"),
    ("4", "tray_pin", "Tray pin", 2, "PLA, FDM", "thesis drawing", "holds the tray on the overflow box"),
    ("5", "plug", "Feeder plug", 1, "PLA, FDM", "thesis drawing", "fits the feeder channel; use not documented"),
]
BOUGHT = [  # item, part no., name, qty, material, source, note
    ("6", "bought", "Socket head cap screw ISO 4762 M5", 2, "steel", "as built",
     "lower plate to the build platform, through its counterbored holes; length not recorded"),
]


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
          "Masses are Calc from the CAD volume (PLA 1.24 g/cm3, 316L 7.98 g/cm3). I built every part in PLA and",
          "the upper plate also in 316L. The upper plate rests on its rim (no screws); the lower plate is screwed to the build",
          "platform.", "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    md += ["", f"Printed parts, all PLA: {tot:.1f} g (Calc)."]
    open(os.path.join(ROOT, "docs", "bom.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


# ------------------------------------------------------------------ rev. B (design, not built)
def revb():
    import sys
    sys.path.insert(0, ROOT)
    from cad import revb as RB
    from cad.params_revb import MATERIALS_B, PART_NOS_B, RHO
    made = [("1", "upper", "Upper plate rev. B (fixed; guide pins machined h6)", 1,
             "316L, PBF-LB/M + machined deck, seat, pins and holes", RB.upper),
            ("2", "lower", "Lower plate rev. B (screwed to the build platform)", 1,
             "316L, PBF-LB/M or machined; slots and centre hole E9", RB.lower),
            ("3", "carrier", "Chip carrier", 1, "316L, machined, top flat 0.01", RB.carrier)]
    bought = [("4", "Socket head cap screw ISO 4762 M5 x 12, A2-70 (lower plate to the build platform)", 2),
              ("5", "Grub screw M4 x 0.35, flat point", 3),
              ("6", "Screw M3 x 10 + compression spring ~5 N", 2),
              ("7", "Overflow tray PA-130 + 2 pins PA-131 from rev. A", 1)]
    head = ["item", "part no.", "name", "qty", "material / process", "mass g (Calc)"]
    rows = []; tot = 0.0
    for it, key, name, q, mat, f in made:
        m = f().volume * 1e-3 * RHO[MATERIALS_B[key]]; tot += m * q
        rows.append([it, PART_NOS_B[key], name, q, mat, f"{m:.1f}"])
    for it, name, q in bought:
        rows.append([it, "bought", name, q, "-", "-"])
    with open(os.path.join(ROOT, "docs", "bom_revb.csv"), "w", newline="") as fh:
        csv.writer(fh).writerows([head] + rows)
    md = ["# Bill of materials, PB-100 powder unit rev. B (design, not built)", "",
          "Made parts: masses Calc from the CAD (316L 7.98 g/cm3). No actuator: the AconityMINI build platform lifts the",
          "lower plate, as in rev. A. Bought parts are specified by function and",
          "size, not by make; the values to buy against are in results/revb_sizing.txt.", "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    md += ["", f"Made parts: {tot:.0f} g (Calc)."]
    open(os.path.join(ROOT, "docs", "bom_revb.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
    revb()
