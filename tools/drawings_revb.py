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
    zc = -68.0
    vA = View(*SEC_X, (115, 190), k, (0, 0, zc))
    vB = View(*SEC_Y, (305, 190), k, (0, FY, zc))
    hatch = {"upper": "////", "cup": "\\\\\\\\", "base": "xx", "carrier": "\\\\\\\\", "chip": "....", "tray": "xxxx",
             "motor": "++", "encoder": "++", "lead_screw": "", "nut": "////", "rod_1": "", "rod_2": ""}
    for n, sh in parts.items():
        s.section(sh, vA, axis="x", at=0.0, keep="neg", hatch=hatch.get(n, "...."))
        s.section(sh, vB, axis="y", at=FY, keep="pos", hatch=hatch.get(n, "...."))
    s.label(vA, "section A-A (x = 0), cup at the bottom of its stroke", 82)
    s.label(vB, "section B-B (through the dosing axis)", 82)
    s.dim("v", vA, (0, -U["rim_d"] / 2, st["encoder_bottom"]), (0, -U["rim_d"] / 2, 0), -8, fmt(-st["encoder_bottom"]))
    s.dim("v", vB, (40, FY, st["cup_top"]), (40, FY, -U["deck_t"]), 22, fmt(-U["deck_t"] - st["cup_top"]))
    for t, pt, d in (("1", (60, FY, -3), (25, 12)), ("2", (-22, FY, -41), (-50, 0)), ("3", (-30, FY, st["base_top"] - 3), (-45, 0)),
                     ("4", (-34, FY, -70), (-40, 0)), ("7", (21, FY, -108), (35, 0)), ("8", (5, FY, -75), (55, 0)),
                     ("9", (10, FY, st["encoder_bottom"] + 6), (45, 0)), ("10", (37, FY, -25), (50, -10))):
        s.note(vB, pt, t, dx=d[0], dy=d[1])
    for t, pt, d in (("5", (0, -12, -2), (-40, 14)), ("6", (0, -40, -14), (-30, -15))):
        s.note(vA, pt, t, dx=d[0], dy=d[1])
    items = [("1", PN["upper"], "Upper plate rev. B", "1", "316L"), ("2", PN["cup"], "Dosing cup", "1", "316L"),
             ("3", PN["base"], "Base (motor mount)", "1", "6061"), ("4", PN["rod"], "Guide rod Ø6, M4 ends", "2", "316L"),
             ("5", PN["carrier"], "Chip carrier", "1", "316L"), ("6", "PA-130/131", "Overflow tray + 2 pins (rev. A)", "1", "PLA / 316L"),
             ("7", "bought", "Stepper NEMA 17, 34 mm, Tr8 x 2 integrated screw", "1", "-"),
             ("8", "bought", "Anti-backlash flange nut Tr8 x 2", "1", "polymer"),
             ("9", "bought", "Magnetic encoder 12 bit, rear shaft", "1", "-"),
             ("10", "bought", "Dry plain bushing 6 x 10 x 20", "2", "polymer"),
             ("11", "bought", "Grub screw M4 x 0.35, flat point", "3", "A2"),
             ("12", "bought", "Screw M3 + compression spring (carrier hold-down)", "2", "A2"),
             ("13", "bought", "Screws M4 (rods), M3 (motor, nut)", "8", "A2")]
    s.table(22, 112, ["item", "part no.", "description", "qty", "material"], [list(r) for r in items], [10, 20, 92, 10, 22])
    s.notes(225, 112, [
        "Powder path as rev. A: feeder channel, 25 mm tube, 45.5 x 18.5 pocket, overflow and tray.",
        f"Dosing cup on 2 guide rods and its own lead screw; stroke {fmt(B['stroke'])} mm, cup shown at the bottom.",
        "Doses of 0.25 mm = 0.95 g (Calc) with encoder feedback: see results/revb_sizing.txt.",
        "Self-locking screw: the cup holds its position with the motor current off.",
        "Chip carrier on 3 M4 x 0.35 grub screws: height and tilt (up to 2.7 deg) set on the bench.",
        "Home: cup at the bottom of the stroke (limit switch or stall homing, to be chosen).",
        "Needs a chamber feedthrough and the platform lowered out of the way (ASSUMED, to confirm)."])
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
    s.note(vT, (B["rod_xy"][0][0], FY, -U["deck_t"]), f"2x M4, depth {fmt(B['rod_tap_depth'])} from below (guide rods)",
           to=(175, 262))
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
        "Rev. A guide pins, detent grooves and the fixed 1.0 mm recess are removed.",
        f"Carrier seat {fmt(B['seat'])} x {fmt(B['seat'])}, {fmt(B['seat_depth'])} deep; floor carried by a "
        f"{fmt(B['seat_block'])} x {fmt(B['seat_block'])} block under the deck.",
        "Seat floor and the deck top: parallel within 0.02 (machined in one set-up).",
        "Build: 316L by PBF-LB/M, then machine the deck top, seat and tapped holes."])
    s.title_block("Upper plate rev. B", PN["upper"], MAT["316L"], mass("upper", part), "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['upper']}_upper_plate")


def cup(pdf):
    s = Sheet("A4"); part = revb.cup(); k = 1.5
    vT = View(*TOP, (85, 172), k, (0, 0, 0))
    vB = View(*SEC_Y, (85, 98), k, (0, 0, -24.5))
    s.shape(part, vT, hidden=False)
    s.section(part, vB, axis="y", at=0.0, keep="pos")
    ix, iy = B["cup_in"]
    s.dim("h", vT, (-ix / 2, -iy / 2, 0), (ix / 2, -iy / 2, 0), -8, fmt(ix))
    s.dim("v", vT, (ix / 2, -iy / 2, 0), (ix / 2, iy / 2, 0), 4, fmt(iy))
    s.dim("h", vT, (-34, 0, 0), (34, 0, 0), 14, fmt(68))
    s.label(vT, "from above", 24)
    h = B["cup_depth"] + B["cup_floor"]
    s.dim("v", vB, (40, 0, -B["bush_len"]), (40, 0, 0), 6, fmt(B["bush_len"]))
    s.dim("v", vB, (0, 0, -h - B["stem_h"]), (0, 0, -h), 20, fmt(B["stem_h"]))
    s.label(vB, "section B-B", 44)
    s.notes(165, 185, [f"Pocket {fmt(ix)} x {fmt(iy)} x {fmt(B['cup_depth'])} as rev. A.",
                       f"Lug bores Ø{fmt(B['bush_d'])} H7 for the plain bushings.",
                       f"Stem bore Ø{fmt(B['stem_bore_d'])} x {fmt(B['stem_bore_depth'])} (lead screw clearance).",
                       "Nut flange: 4x M3 on Ø16 (to suit the nut).",
                       "Inside of the pocket: Ra 1.6 (powder slides on it)."])
    s.title_block("Dosing cup", PN["cup"], MAT["316L"], mass("cup", part), "3:2", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['cup']}_dosing_cup")


def base(pdf):
    s = Sheet("A4"); part = revb.base(); k = 1.5
    vT = View(*TOP, (85, 150), k, (0, 0, 0))
    vB = View(*SEC_Y, (85, 80), k, (0, 0, -3))
    s.shape(part, vT, hidden=False)
    s.section(part, vB, axis="y", at=0.0, keep="pos")
    bx, by, bt = B["base"]
    s.dim("h", vT, (-bx / 2, -by / 2, 0), (bx / 2, -by / 2, 0), -8, fmt(bx))
    s.dim("v", vT, (bx / 2, -by / 2, 0), (bx / 2, by / 2, 0), 6, fmt(by))
    s.dim("h", vT, (-34, 0, 0), (34, 0, 0), 30, fmt(68))
    s.label(vT, "from above", 44)
    s.dim("v", vB, (bx / 2, 0, -bt), (bx / 2, 0, 0), 6, fmt(bt))
    s.label(vB, "section through the axis", 12)
    s.notes(165, 185, [f"Outline trimmed to R{fmt(B['base_r'])} about the plate centre (inside the build cylinder).",
                       f"Motor pilot Ø{fmt(B['motor_pilot_d'] + 0.4)}, 4x Ø3.4 on {fmt(B['motor_holes'])} square.",
                       "2x Ø4.5 for the M4 rod screws.", "Hangs from the two guide rods and carries the motor."])
    s.title_block("Base (motor mount)", PN["base"], MAT["6061"], mass("base", part), "3:2", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['base']}_base")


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
        for f in (assembly, upper, cup, base, carrier):
            f(pdf); print("drawn", f.__name__)


if __name__ == "__main__":
    main()
