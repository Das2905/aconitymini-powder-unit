"""Rev. B drawings, generated from cad/revb.py and cad/params_revb.py (first-angle, sections hatched).

    uv run python tools/drawings_revb.py   -> docs/drawings/revb/PB-1xx_*.pdf, docs/drawings/revb/revb_drawings.pdf
"""
import json
import os
import sys

from matplotlib.backends.backend_pdf import PdfPages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
import drawing_lib  # noqa: E402
from cad import params as P  # noqa: E402
from cad import revb  # noqa: E402
from cad.params_revb import MATERIALS_B, PART_NOS_B as PN, REVB as B, RHO  # noqa: E402
from drawing_lib import Sheet, View  # noqa: E402

drawing_lib.OUT = os.path.join(ROOT, "docs", "drawings", "revb")
U = P.UPPER
FY = U["feed_y"]
TOP = ((0, 0, -1), (0, 1, 0))
SEC_X = ((-1, 0, 0), (0, 0, 1))      # cut at x, x < cut kept: y right, z up
SEC_Y = ((0, 1, 0), (0, 0, 1))       # cut at y, y > cut kept: x right, z up
MAT = {"316L": "316L (PBF-LB/M or machined)", "6061": "EN AW-6061-T6"}


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def mass(key, shape):
    return shape.volume * 1e-3 * RHO[MATERIALS_B[key]]


def assembly(pdf):
    s = Sheet("A3"); k = 1.0
    parts = revb.assembly()
    st = revb.stack()
    zc = -24.0
    vA = View(*SEC_X, (115, 215), k, (0, 0, zc))
    vB = View(*SEC_Y, (305, 215), k, (0, FY, zc))
    hatch = {"upper": "////", "lower": "\\\\\\\\", "carrier": "\\\\\\\\", "chip": "....", "tray": "xxxx",
             "platform": "xx"}
    for n, sh in parts.items():
        h = "" if n.startswith(("m5_", "adjuster_", "tray_pin")) else hatch.get(n, "....")
        s.section(sh, vA, axis="x", at=0.0, keep="neg", hatch=h)
        s.section(sh, vB, axis="y", at=FY, keep="pos", hatch=h)
    s.label(vA, "section A-A (x = 0), lower plate at the bottom of its stroke", 52)
    s.label(vB, "section B-B (y = 40, through the feeder and the pocket)", 52)
    s.dim("v", vA, (0, -U["rim_d"] / 2, st["plate_bottom"]), (0, -U["rim_d"] / 2, 0), -8, fmt(-st["plate_bottom"]))
    s.dim("v", vB, (62, FY, st["plate_top"]), (62, FY, -U["deck_t"]), 14, fmt(-U["deck_t"] - st["plate_top"]))
    s.text(*vA.p((0, 40, st["platform_bottom"] - 4)), "AconityMINI build platform (simplified)", size=7)
    for t, pt, d in (("1", (60, FY, -3), (25, 12)), ("2", (-40, FY, st["plate_top"] - 8), (-35, -10))):
        s.note(vB, pt, t, dx=d[0], dy=d[1])
    for t, pt, d in (("4", (0, -12, -2), (-40, 14)), ("5", (0, -40, -14), (-30, -15)), ("3", (0, 0, -15), (30, 22))):
        s.note(vA, pt, t, dx=d[0], dy=d[1])
    items = [("1", PN["upper"], "Upper plate rev. B (fixed, rests on its rim)", "1", "316L"),
             ("2", PN["lower"], "Lower plate rev. B (screwed to the build platform)", "1", "316L"),
             ("3", PN["upper"], "Guide pins (part of item 1): centre Ø7 h6, 4 x Ø5 h6 in slots", "-", "316L"),
             ("4", PN["carrier"], "Chip carrier", "1", "316L"),
             ("5", "PA-130/131", "Overflow tray + 2 pins (rev. A)", "1", "PLA / 316L"),
             ("6", "bought", "Socket head cap screw ISO 4762 M5 x 12 (to the platform)", "2", "A2-70"),
             ("7", "bought", "Grub screw M4 x 0.35, flat point", "3", "A2"),
             ("8", "bought", "Screw M3 + compression spring (carrier hold-down)", "2", "A2")]
    s.table(22, 112, ["item", "part no.", "description", "qty", "material"], [list(r) for r in items], [10, 20, 92, 10, 22])
    s.notes(225, 112, [
        "As rev. A: the upper plate stays still; the lower plate is screwed to the build platform and moves with it.",
        "Each upward step pushes powder up the feeder onto the deck; the recoater spreads it.",
        "No actuator of its own: the platform steps are scripted (0.25 mm = 0.95 g per dose, Calc).",
        f"Stroke {fmt(B['stroke'])} mm from the position shown; see results/fit_check_revb.txt.",
        "Centre pin locates; the 4 outer pins run in radial slots so the hot lower plate can grow.",
        "Chip carrier on 3 M4 x 0.35 grub screws: height and tilt (up to 2.7 deg) set on the bench.",
        "Soak the unit at temperature before dosing (feeder-tube gap, see results/revb_sizing.txt)."])
    s.title_block("Powder unit rev. B, assembly", "PB-100", "see parts list", None, "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, "PB-100_assembly")


def upper(pdf):
    s = Sheet("A3"); part = revb.upper(); k = 1.0
    vT = View(*TOP, (115, 175), k, (0, 0, 0))
    vA = View(*SEC_X, (305, 215), k, (0, 0, -12.5))
    s.shape(part, vT, hidden=False)
    s.section(part, vA, axis="x", at=0.0)
    s.line(vT, (0, -80, 0), (0, 80, 0), "centre")
    s.dim("h", vT, (-U["rim_d"] / 2, 0, 0), (U["rim_d"] / 2, 0, 0), -82, f"Ø{fmt(U['rim_d'])}")
    a = B["seat"] / 2
    s.dim("h", vT, (-a, -a, 0), (a, -a, 0), -6, fmt(B["seat"]))
    s.dim("v", vT, (a, -a, 0), (a, a, 0), 6, fmt(B["seat"]))
    s.note(vT, (0, 60, -U["deck_t"]), f"guide pins below the deck: centre Ø{fmt(B['pin_c_d'])} h6, 4x Ø{fmt(B['pin_d'])}"
           f" h6, {fmt(U['pin_len'])} long (positions as rev. A)", to=(175, 262))
    s.note(vT, (B["spring_xy"][0][0], 0, -B["seat_depth"]), f"2x Ø{fmt(B['spring_hole_d'])} THRU (carrier hold-down)",
           to=(175, 135))
    s.label(vT, "from above", 88)
    s.dim("v", vA, (0, 0, -B["seat_depth"]), (0, 0, 0), 30, fmt(B["seat_depth"]))
    s.dim("v", vA, (0, U["rim_d"] / 2, -U["tube_bottom"]), (0, U["rim_d"] / 2, 0), 6, fmt(U["tube_bottom"]))
    s.dim("v", vA, (0, -U["rim_d"] / 2, -U["deck_t"] - B["seat_block_h"]), (0, -U["rim_d"] / 2, 0), -6,
          fmt(U["deck_t"] + B["seat_block_h"]))
    s.label(vA, "section A-A", 30)
    s.notes(250, 120, [
        "Rim, deck, skirt, feeder tube with bell-mouth, overflow box and tray-pin hole as rev. A (PA-110).",
        "Rev. A guide pins kept, finish-machined to h6; detent grooves and the fixed 1.0 mm recess are removed.",
        f"Carrier seat {fmt(B['seat'])} x {fmt(B['seat'])}, {fmt(B['seat_depth'])} deep; floor carried by a "
        f"{fmt(B['seat_block'])} x {fmt(B['seat_block'])} block under the deck.",
        "Seat floor and the deck top: parallel within 0.02 (machined in one set-up).",
        "Build: 316L by PBF-LB/M, then machine the deck top, seat, pins and holes."])
    s.title_block("Upper plate rev. B", PN["upper"], MAT["316L"], mass("upper", part), "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['upper']}_upper_plate")


def lower(pdf):
    s = Sheet("A3"); part = revb.lower(); k = 1.0
    L = P.LOWER; h = L["h"]
    vT = View(*TOP, (110, 180), k, (0, 0, h))
    vA = View(*SEC_X, (300, 225), k, (0, 0, h / 2))
    vB = View(*SEC_Y, (300, 165), k, (0, 0, h / 2))
    s.shape(part, vT, hidden=False)
    s.section(part, vA, axis="x", at=0.0)
    s.section(part, vB, axis="y", at=0.0, keep="pos", hatch="\\\\\\\\")
    s.line(vT, (0, -75, h), (0, 75, h), "centre"); s.line(vT, (-75, 0, h), (75, 0, h), "centre")
    for lab, p0, p1 in (("A", (0, 73, 0), (0, -73, 0)), ("B", (75, 0, 0), (-75, 0, 0))):
        for q in (p0, p1):
            pp = vT.p((q[0], q[1], h)); s.text(pp[0] + 1.5, pp[1] + 1.5, lab, size=9, weight="bold")
    s.dim("h", vT, (-L["d"] / 2, 0, h), (L["d"] / 2, 0, h), -88, f"Ø{fmt(L['d'])}")
    s.dim("h", vT, (-L["dish_d"] / 2, 0, h), (L["dish_d"] / 2, 0, h), -80, f"Ø{fmt(L['dish_d'])}")
    px, py = L["pocket"]
    s.dim("h", vT, (-px / 2, FY - py / 2, h), (px / 2, FY - py / 2, h), -5, fmt(px))
    s.dim("v", vT, (px / 2, FY - py / 2, h), (px / 2, FY + py / 2, h), 6, fmt(py))
    s.label(vT, "from above", 88)
    s.dim("v", vA, (0, -L["d"] / 2, 0), (0, -L["d"] / 2, h), -8, fmt(h))
    s.dim("v", vA, (0, FY + py / 2, h - L["pocket_depth"]), (0, FY + py / 2, h), 10, fmt(L["pocket_depth"]))
    s.label(vA, "section A-A", 22)
    s.note(vB, (L["mount"][0][0], 0, L["floor_t"] - L["mount_cb_depth"] / 2),
           f"2x Ø{fmt(L['mount_d'])} THRU, counterbore Ø{fmt(L['mount_cb_d'])} depth {fmt(L['mount_cb_depth'])}, "
           "M5 to the build platform", to=(250, 128))
    s.label(vB, "section B-B", 22)
    w = B["pin_hole_d"]
    rows = [[f"S{i + 1}", f"slot {fmt(B['pin_d'])} E9 x {fmt(B['pin_d'] + B['slot_extra'])}, radial", f"Ø{fmt(L['pin_boss_d'])}", fmt(x), fmt(y),
             fmt(L["pin_hole_depth"])] for i, (x, y) in enumerate(P.UPPER["pins"])]
    rows.append(["C", f"Ø{fmt(B['pin_c_d'])} E9", f"Ø{fmt(L['pin_c_boss_d'])}", "0", "0", fmt(L["pin_hole_depth"])])
    rows += [[f"M{i + 1}", f"Ø{fmt(L['mount_d'])}, cb Ø{fmt(L['mount_cb_d'])}", "-", fmt(x), fmt(y), "THRU"]
             for i, (x, y) in enumerate(L["mount"])]
    s.table(222, 112, ["hole", "size", "boss", "x", "y", "depth"], rows, [10, 44, 13, 11, 11, 13])
    s.notes(28, 58, [
        "Rev. A lower plate (PA-120) in 316L: outline, catch dish, pocket, pocket wall and M5 holes unchanged.",
        "Rev. A detent bumps removed (the platform holds the height). Depths from the top face.",
        "Centre hole C locates on the centre pin; S1-S4 are radial slots, so the plate can grow when hot.",
        f"Pin bosses at C, S1 and S2 trimmed {fmt(B['boss_trim'])} below the top face (clear of the carrier-seat block).",
        "Inside of the pocket: Ra 1.6 (powder slides on it). Underside flat within 0.05 (screwed to the platform)."])
    s.title_block("Lower plate rev. B", PN["lower"], MAT["316L"], mass("lower", part), "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['lower']}_lower_plate")


def carrier(pdf):
    s = Sheet("A4"); part = revb.carrier(); k = 1.5
    vT = View(*TOP, (80, 140), k, (0, 0, 0))
    vB = View(*SEC_Y, (80, 68), k, (0, -23, -1.5))
    s.shape(part, vT, hidden=False)
    s.section(part, vB, axis="y", at=-23.0, keep="pos")
    c = B["carrier"]
    s.dim("h", vT, (-c / 2, -c / 2, 0), (c / 2, -c / 2, 0), -8, fmt(c))
    s.dim("v", vT, (c / 2, -c / 2, 0), (c / 2, c / 2, 0), 6, fmt(c))
    s.dim("h", vT, (-B["chip"] / 2, c / 2, 0), (B["chip"] / 2, c / 2, 0), 5, fmt(B["chip"]))
    s.label(vT, "from above", 52)
    s.dim("v", vB, (c / 2, -23, -B["carrier_t"]), (c / 2, -23, 0), 6, fmt(B["carrier_t"]))
    s.label(vB, "section through two adjusters", 10)
    s.notes(165, 185, [f"Chip seat {fmt(B['chip'])} square, {fmt(B['chip_seat'])} deep.",
                       f"3x M4 x {fmt(B['adj_pitch'])} THRU at (-23, -23), (23, -23), (0, 23) for the grub screws.",
                       "Grub-screw tips rest on the seat floor; set height and tilt on the bench.",
                       "2x M3 from below at (+-23, 0): hold-down screws with springs.",
                       "Top face flat within 0.01."])
    s.title_block("Chip carrier", PN["carrier"], MAT["316L"], mass("carrier", part), "3:2", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['carrier']}_chip_carrier")


def main():
    os.makedirs(drawing_lib.OUT, exist_ok=True)
    with PdfPages(os.path.join(drawing_lib.OUT, "revb_drawings.pdf")) as pdf:
        for f in (assembly, upper, lower, carrier):
            f(pdf); print("drawn", f.__name__)


if __name__ == "__main__":
    main()
