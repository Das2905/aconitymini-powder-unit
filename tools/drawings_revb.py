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
    zc = -64.0
    vA = View(*SEC_X, (115, 190), k, (0, 0, zc))
    vB = View(*SEC_Y, (305, 190), k, (0, FY, zc))
    hatch = {"upper": "////", "lower": "\\\\\\\\", "base": "xx", "carrier": "\\\\\\\\", "chip": "....", "tray": "xxxx",
             "motor": "++", "encoder": "++", "lead_screw": "", "nut": "////"}
    for n, sh in parts.items():
        h = "" if n.startswith(("rod_", "bushing_", "adjuster_", "tray_pin")) else hatch.get(n, "....")
        s.section(sh, vA, axis="x", at=0.0, keep="neg", hatch=h)
        s.section(sh, vB, axis="y", at=FY, keep="pos", hatch=h)
    s.label(vA, "section A-A (x = 0), lower plate at the bottom of its stroke", 82)
    s.label(vB, "section B-B (y = 40, through the pocket and the lead screw)", 82)
    s.dim("v", vA, (0, -U["rim_d"] / 2, st["encoder_bottom"]), (0, -U["rim_d"] / 2, 0), -8, fmt(-st["encoder_bottom"]))
    s.dim("v", vB, (62, FY, st["plate_top"]), (62, FY, -U["deck_t"]), 14, fmt(-U["deck_t"] - st["plate_top"]))
    for t, pt, d in (("1", (60, FY, -3), (25, 12)), ("2", (-40, FY, -30), (-35, 0)), ("3", (-40, FY, st["base_top"] - 3), (-30, 0)),
                     ("7", (21, FY, -100), (40, 0)), ("8", (6, FY, st["nut_bottom"] + 4), (58, 0)),
                     ("9", (10, FY, st["encoder_bottom"] + 6), (45, 0))):
        s.note(vB, pt, t, dx=d[0], dy=d[1])
    for t, pt, d in (("5", (0, -12, -2), (-40, 14)), ("6", (0, -40, -14), (-30, -15)), ("4", (0, 58, -62), (25, 0)),
                     ("10", (0, 61, st["plate_top"] - 8), (22, 8))):
        s.note(vA, pt, t, dx=d[0], dy=d[1])
    items = [("1", PN["upper"], "Upper plate rev. B", "1", "316L"), ("2", PN["lower"], "Lower plate rev. B (moves)", "1", "6061"),
             ("3", PN["base"], "Base (motor mount)", "1", "6061"), ("4", PN["rod"], "Guide rod Ø6, M4 ends", "3", "316L"),
             ("5", PN["carrier"], "Chip carrier", "1", "316L"), ("6", "PA-130/131", "Overflow tray + 2 pins (rev. A)", "1", "PLA / 316L"),
             ("7", "bought", "Stepper NEMA 17, 34 mm, Tr8 x 2 integrated screw", "1", "-"),
             ("8", "bought", "Anti-backlash flange nut Tr8 x 2", "1", "polymer"),
             ("9", "bought", "Magnetic encoder 12 bit, rear shaft", "1", "-"),
             ("10", "bought", "Dry plain bushing 6 x 10 x 20", "3", "polymer"),
             ("11", "bought", "Grub screw M4 x 0.35, flat point", "3", "A2"),
             ("12", "bought", "Screw M3 + compression spring (carrier hold-down)", "2", "A2"),
             ("13", "bought", "Screws M4 (rods), M3 (motor, nut)", "14", "A2")]
    s.table(22, 112, ["item", "part no.", "description", "qty", "material"], [list(r) for r in items], [10, 20, 92, 10, 22])
    s.notes(225, 112, [
        "Powder path as rev. A: feeder channel, 25 mm tube, 45.5 x 18.5 pocket, overflow and tray.",
        f"The whole lower plate moves up, as in rev. A, now on 3 guide rods and its own lead screw; stroke "
        f"{fmt(B['stroke'])} mm.",
        "The lift axis hangs from the upper plate: the dose does not depend on the build-platform position.",
        "Doses of 0.25 mm = 0.95 g (Calc) with encoder feedback: see results/revb_sizing.txt.",
        "Self-locking screw: the plate holds its position with the motor current off.",
        "Chip carrier on 3 M4 x 0.35 grub screws: height and tilt (up to 2.7 deg) set on the bench.",
        "Home: plate at the bottom of the stroke (limit switch or stall homing, to be chosen).",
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
    s.note(vT, (*B["rod_xy"][0], -U["deck_t"]), f"3x M4, depth {fmt(B['rod_tap_depth'])} from below (guide rods)",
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


def lower(pdf):
    s = Sheet("A3"); part = revb.lower(); k = 1.0
    L = P.LOWER; h = L["h"]; nb = B["nut_boss_h"]
    vT = View(*TOP, (110, 180), k, (0, 0, h))
    vA = View(*SEC_X, (300, 215), k, (0, 0, h / 2 - nb / 2))
    s.shape(part, vT, hidden=False)
    s.section(part, vA, axis="x", at=0.0)
    s.line(vT, (0, -75, h), (0, 75, h), "centre"); s.line(vT, (-75, 0, h), (75, 0, h), "centre")
    for q in ((0, 73, 0), (0, -73, 0)):
        pp = vT.p((q[0], q[1], h)); s.text(pp[0] + 1.5, pp[1] + 1.5, "A", size=9, weight="bold")
    s.dim("h", vT, (-L["d"] / 2, 0, h), (L["d"] / 2, 0, h), -88, f"Ø{fmt(L['d'])}")
    s.dim("h", vT, (-L["dish_d"] / 2, 0, h), (L["dish_d"] / 2, 0, h), -80, f"Ø{fmt(L['dish_d'])}")
    px, py = L["pocket"]
    s.dim("h", vT, (-px / 2, FY - py / 2, h), (px / 2, FY - py / 2, h), -5, fmt(px))
    s.dim("v", vT, (px / 2, FY - py / 2, h), (px / 2, FY + py / 2, h), 6, fmt(py))
    s.label(vT, "from above", 88)
    s.dim("v", vA, (0, -L["d"] / 2, 0), (0, -L["d"] / 2, h), -8, fmt(h))
    s.dim("v", vA, (0, FY + py / 2, h - L["pocket_depth"]), (0, FY + py / 2, h), 10, fmt(L["pocket_depth"]))
    s.dim("v", vA, (0, FY - B["nut_boss_d"] / 2, -nb), (0, FY - B["nut_boss_d"] / 2, 0), -8, fmt(nb))
    s.dim("h", vA, (0, FY - B["nut_boss_d"] / 2, -nb), (0, FY + B["nut_boss_d"] / 2, -nb), -6, f"Ø{fmt(B['nut_boss_d'])}")
    s.label(vA, "section A-A", 35)
    rows = [[f"B{i + 1}", f"Ø{fmt(B['bush_d'])} H7 THRU", f"Ø{fmt(B['rod_boss_d'])}", fmt(round(x, 2)), fmt(round(y, 2))]
            for i, (x, y) in enumerate(B["rod_xy"])]
    rows.append(["N", f"Ø{fmt(B['nut_bore_d'])} x {fmt(B['nut_bore_depth'])} from below", f"Ø{fmt(B['nut_boss_d'])}", "0", fmt(FY)])
    rows.append(["N1-4", "M3 x 8, on Ø16 about N, at 45 deg", "-", "-", "-"])
    s.table(235, 120, ["hole", "size", "boss", "x", "y"], rows, [12, 50, 14, 14, 14])
    s.notes(28, 58, [
        "Rev. A lower plate (PA-120): outline, catch dish, pocket and pocket wall unchanged.",
        "Rev. A guide-pin holes, detents and counterbored holes are removed.",
        f"Three bosses with pressed bushings 6 x 10 x 20 (B1-B3, on R{fmt(B['rod_xy'][0][1])} at 90/210/330 deg) ride on the"
        " guide rods.",
        "Nut boss under the pocket (N): the lead screw is in line with the powder force on the pocket.",
        "Inside of the pocket: Ra 1.6 (powder slides on it). Bushing bores coaxial within 0.02.",
        "6061 is lighter than 316L for the motor; it grows 0.17 mm more than the skirt at 200 C (1.0 mm clearance)."])
    s.title_block("Lower plate rev. B", PN["lower"], MAT["6061"], mass("lower", part), "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
    s.save(pdf, f"{PN['lower']}_lower_plate")


def base(pdf):
    s = Sheet("A3"); part = revb.base(); k = 1.0
    vT = View(*TOP, (110, 180), k, (0, 0, 0))
    vB = View(*SEC_X, (300, 215), k, (0, 0, -3))
    s.shape(part, vT, hidden=False)
    s.section(part, vB, axis="x", at=0.0)
    r, bt = B["base_r"], B["base_t"]
    s.dim("h", vT, (-r, 0, 0), (r, 0, 0), -70, f"Ø{fmt(2 * r)}")
    s.label(vT, "from above", 70)
    s.dim("v", vB, (0, -r, -bt), (0, -r, 0), -6, fmt(bt))
    s.label(vB, "section A-A (x = 0)", 15)
    s.line(vT, (0, -70, 0), (0, 70, 0), "centre"); s.line(vT, (-70, 0, 0), (70, 0, 0), "centre")
    s.notes(28, 58, [f"Disc Ø{fmt(2 * r)} x {fmt(bt)}, centred on the plate axis (inside the build cylinder).",
                     f"Motor pilot Ø{fmt(B['motor_pilot_d'] + 0.4)} at (0, {fmt(FY)}), 4x Ø3.4 on {fmt(B['motor_holes'])} square.",
                     f"3x Ø4.5 for the M4 rod screws, on R{fmt(B['rod_xy'][0][1])} at 90/210/330 deg.",
                     "2x Ø30 lightening holes. Hangs from the three guide rods and carries the motor."])
    s.title_block("Base (motor mount)", PN["base"], MAT["6061"], mass("base", part), "1:1", extra="design, not built", surface="Ra 3.2 unless noted")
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
        for f in (assembly, upper, lower, base, carrier):
            f(pdf); print("drawn", f.__name__)


if __name__ == "__main__":
    main()
