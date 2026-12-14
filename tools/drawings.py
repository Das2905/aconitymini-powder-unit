"""2D drawings of the powder application unit, generated from the CAD (cad/plates.py) and cad/params.py.

Views are hidden-line projections of the CAD solids; sections are cut from the same solids and hatched. Dimensions
come from the same parameters the CAD uses, so a drawing cannot drift from the model. First-angle projection.

The drawings document the design as built in the thesis (rev. A): PLA prototypes printed by FDM, and the upper
plate also in 316L by PBF-LB/M.

    uv run python tools/drawings.py      -> docs/drawings/PA-1xx_*.pdf, docs/drawings/powder_unit_drawings.pdf
"""
import json
import os
import sys

from matplotlib.backends.backend_pdf import PdfPages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from cad import params as P  # noqa: E402
from cad import plates  # noqa: E402
from drawing_lib import OUT, Sheet, View, bbox  # noqa: E402

U, L, T, TP, PL = P.UPPER, P.LOWER, P.TRAY, P.TRAY_PIN, P.PLUG
MP = json.load(open(os.path.join(ROOT, "cad", "mass_properties.json")))["parts"]
TOP = ((0, 0, -1), (0, 1, 0))          # view from above: x right, y up
SEC_X = ((-1, 0, 0), (0, 0, 1))        # section A-A at x = 0, looking along -x: y right, z up
SEC_Y = ((0, 1, 0), (0, 0, 1))         # section B-B at y = 0, y > 0 kept, looking along +y: x right, z up


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def mass_text(name):
    m = MP[name]
    return m["m_PLA_g"], f"PLA {m['m_PLA_g']} g / 316L {m['m_316L_g']} g"


def upper(pdf):
    s = Sheet("A3"); part = plates.upper(); k = 1.0
    vT = View(*TOP, (115, 175), k, (0, 0, 0))
    vA = View(*SEC_X, (305, 215), k, (0, 0, -12.5))
    s.shape(part, vT, hidden=False)
    s.section(part, vA, axis="x", at=0.0)
    s.line(vT, (0, -80, 0), (0, 80, 0), "centre"); s.line(vT, (-80, 0, 0), (80, 0, 0), "centre")
    s.text(vT.p((0, 80, 0))[0] + 2, vT.p((0, 80, 0))[1], "A", size=9, weight="bold")
    s.text(vT.p((0, -80, 0))[0] + 2, vT.p((0, -80, 0))[1] - 4, "A", size=9, weight="bold")
    s.dim("h", vT, (-U["rim_d"] / 2, 0, 0), (U["rim_d"] / 2, 0, 0), -82, f"Ø{fmt(U['rim_d'])}")
    r = U["recess"] / 2
    s.dim("h", vT, (-r, -r, 0), (r, -r, 0), -6, fmt(U["recess"]))
    s.dim("v", vT, (r, -r, 0), (r, r, 0), 6, fmt(U["recess"]))
    fx, fy = U["feed_in"]; ox, oy = U["ovf_in"]
    s.dim("h", vT, (-fx / 2, U["feed_y"] + fy / 2, 0), (fx / 2, U["feed_y"] + fy / 2, 0), 5, fmt(fx))
    s.dim("h", vT, (-ox / 2, U["ovf_y"] - oy / 2, 0), (ox / 2, U["ovf_y"] - oy / 2, 0), -5, fmt(ox))
    s.dim("v", vT, (-fx / 2, U["feed_y"] - fy / 2, 0), (-fx / 2, U["feed_y"] + fy / 2, 0), -5, fmt(fy))
    s.dim("v", vT, (-ox / 2, U["ovf_y"] - oy / 2, 0), (-ox / 2, U["ovf_y"] + oy / 2, 0), -5, fmt(oy))
    s.dim("v", vT, (-56, 0, 0), (-56, U["feed_y"], 0), 0.01, fmt(U["feed_y"]))
    s.dim("v", vT, (-56, U["ovf_y"], 0), (-56, 0, 0), 0.01, fmt(-U["ovf_y"]))
    s.note(vT, (fx / 2 - 3, U["feed_y"], 0), "feeder channel, THRU", to=(185, 255))
    s.note(vT, (ox / 2 - 3, U["ovf_y"], 0), "overflow, THRU (open below)", to=(160, 62))
    s.note(vT, (r - 4, r - 4, -1), f"substrate recess, depth {fmt(U['recess_depth'])}", to=(168, 200))
    s.label(vT, "from above", 88)
    # section A-A
    zt, zs, zb = 0.0, -U["skirt_bottom"], -U["tube_bottom"]
    yl, yr = -U["rim_d"] / 2, U["rim_d"] / 2
    s.dim("v", vA, (0, yl, -U["rim_t"]), (0, yl, 0), -5, fmt(U["rim_t"]))
    s.dim("v", vA, (0, yl, -U["deck_t"]), (0, yl, 0), -12, fmt(U["deck_t"]))
    s.dim("v", vA, (0, yl, -U["ovf_bottom"]), (0, yl, 0), -19, fmt(U["ovf_bottom"]))
    s.dim("v", vA, (0, yl, zs), (0, yl, 0), -26, fmt(U["skirt_bottom"]))
    s.dim("v", vA, (0, yr, zb), (0, yr, 0), 6, fmt(U["tube_bottom"]))
    s.dim("h", vA, (0, -U["skirt_od"] / 2, zs), (0, U["skirt_od"] / 2, zs), -10, f"Ø{fmt(U['skirt_od'])}")
    s.dim("h", vA, (0, -U["skirt_id"] / 2, zs), (0, U["skirt_id"] / 2, zs), -20, f"Ø{fmt(U['skirt_id'])}")
    s.dim("h", vA, (0, U["feed_y"] - U["feed_out"][1] / 2, zb), (0, U["feed_y"] + U["feed_out"][1] / 2, zb), -30,
          fmt(U["feed_out"][1]))
    s.note(vA, (0, U["feed_y"] - U["feed_in"][1] / 2 - U["flare_w"] / 2, zb + 1.5),
           f"bell-mouth {fmt(U['flare_h'])} high, +{fmt(U['flare_w'])} per side", to=(330, 150))
    s.label(vA, "section A-A", 30)
    rows = [[f"P{i + 1}", f"Ø{fmt(U['pin_d'])}", fmt(x), fmt(y), fmt(U["pin_len"])] for i, (x, y) in enumerate(U["pins"])]
    rows.append(["P5", f"Ø{fmt(U['pin_c_d'])}", "0", "0", fmt(U["pin_len"])])
    s.table(250, 128, ["pin", "size", "x", "y", "length"], rows, [12, 18, 14, 14, 16])
    s.notes(250, 92, [
        "Guide pins on the deck underside; positions from the plate centre, length from the deck underside.",
        f"Feeder tube outside {fmt(U['feed_out'][0])} x {fmt(U['feed_out'][1])}; overflow box outside "
        f"{fmt(U['ovf_out'][0])} x {fmt(U['ovf_out'][1])}.",
        f"Detent grooves R{fmt(U['groove_r'])} on both x faces of the feeder tube, {fmt(U['groove_z'][0])} to "
        f"{fmt(U['groove_z'][1])} below the top face.",
        f"Ø{fmt(U['ovf_hole_d'])} cross hole through both x walls of the overflow box, {fmt(U['ovf_hole_z'])} below the "
        "top face (tray pins PA-131).",
        "Rim rests on the build-cylinder edge; skirt centres the plate (no screws).",
        "Recoater direction: from the feeder (+y) over the recess to the overflow (-y).",
        "Thesis version: PLA (FDM, Prusa MK4) and 316L (PBF-LB/M)."])
    m, mt = mass_text("upper")
    s.title_block("Upper plate", P.PART_NOS["upper"], "PLA (FDM) / 316L (PBF-LB/M)", m, "1:1", extra=mt)
    s.save(pdf, f"{P.PART_NOS['upper']}_upper_plate")


def lower(pdf):
    s = Sheet("A3"); part = plates.lower(); k = 1.0
    vT = View(*TOP, (110, 180), k, (0, 0, L["h"]))
    vA = View(*SEC_X, (300, 230), k, (0, 0, L["h"] / 2))
    vB = View(*SEC_Y, (300, 160), k, (0, 0, L["h"] / 2))
    s.shape(part, vT, hidden=False)
    s.section(part, vA, axis="x", at=0.0)
    s.section(part, vB, axis="y", at=0.0, keep="pos", hatch="\\\\\\\\")
    s.line(vT, (0, -75, L["h"]), (0, 75, L["h"]), "centre"); s.line(vT, (-75, 0, L["h"]), (75, 0, L["h"]), "centre")
    for lab, p0, p1 in (("A", (0, 73, 0), (0, -73, 0)), ("B", (75, 0, 0), (-75, 0, 0))):
        for q in (p0, p1):
            pp = vT.p((q[0], q[1], L["h"])); s.text(pp[0] + 1.5, pp[1] + 1.5, lab, size=9, weight="bold")
    h = L["h"]
    s.dim("h", vT, (-L["d"] / 2, 0, h), (L["d"] / 2, 0, h), -88, f"Ø{fmt(L['d'])}")
    s.dim("h", vT, (-L["dish_d"] / 2, 0, h), (L["dish_d"] / 2, 0, h), -80, f"Ø{fmt(L['dish_d'])}")
    px, py = L["pocket"]; bx, by = L["boss"]; y0 = L["pocket_y"]
    s.dim("h", vT, (-px / 2, y0 - py / 2, h), (px / 2, y0 - py / 2, h), -5, fmt(px))
    s.dim("h", vT, (-bx / 2, y0 - by / 2, h), (bx / 2, y0 - by / 2, h), -10, fmt(bx))
    s.dim("v", vT, (bx / 2, y0 - py / 2, h), (bx / 2, y0 + py / 2, h), 6, fmt(py))
    s.dim("v", vT, (bx / 2, y0 - by / 2, h), (bx / 2, y0 + by / 2, h), 13, fmt(by))
    s.label(vT, "from above", 88)
    s.dim("v", vA, (0, L["d"] / 2, 0), (0, L["d"] / 2, h), 8, fmt(h))
    s.dim("v", vA, (0, -L["d"] / 2, 0), (0, -L["d"] / 2, L["floor_t"]), -6, fmt(L["floor_t"]))
    s.dim("v", vA, (0, y0 + py / 2, h - L["pocket_depth"]), (0, y0 + py / 2, h), 10, fmt(L["pocket_depth"]))
    s.note(vA, (0, y0 - 6, 1.0 + 0.5), f"pocket floor {fmt(h - L['pocket_depth'])} thick", to=(345, 205))
    s.label(vA, "section A-A", 22)
    s.note(vB, (L["mount"][0][0], 0, L["floor_t"] - L["mount_cb_depth"] / 2),
           f"2x Ø{fmt(L['mount_d'])} THRU, counterbore Ø{fmt(L['mount_cb_d'])} depth {fmt(L['mount_cb_depth'])} "
           "(M5, as built)", to=(250, 128))
    s.label(vB, "section B-B", 22)
    rows = [[f"H{i + 1}", f"Ø{fmt(L['pin_hole_d'])}", f"Ø{fmt(L['pin_boss_d'])}", fmt(x), fmt(y), fmt(L["pin_hole_depth"])]
            for i, (x, y) in enumerate(P.UPPER["pins"])]
    rows.append(["H5", f"Ø{fmt(L['pin_c_hole_d'])}", f"Ø{fmt(L['pin_c_boss_d'])}", "0", "0", fmt(L["pin_hole_depth"])])
    rows += [[f"M{i + 1}", f"Ø{fmt(L['mount_d'])}", f"cb Ø{fmt(L['mount_cb_d'])}", fmt(x), fmt(y), "THRU"]
             for i, (x, y) in enumerate(L["mount"])]
    s.table(240, 110, ["hole", "size", "boss", "x", "y", "depth"], rows, [11, 14, 18, 13, 13, 13])
    s.notes(28, 58, [
        "Guide holes for the upper plate's pins (H), in bosses from the dish floor to the top face.",
        f"Detents: half-spheres R{fmt(L['detent_r'])} on both x walls of the pocket, centre {fmt(L['detent_z'])} below "
        "the top face; they snap into the feeder-tube grooves.",
        "Counterbored holes (M): 2 x M5 to the build platform (as built; the screw length was not recorded).",
        "Thesis version: PLA (FDM, Prusa MK4)."])
    m, mt = mass_text("lower")
    s.title_block("Lower plate", P.PART_NOS["lower"], "PLA (FDM)", m, "1:1", extra=mt)
    s.save(pdf, f"{P.PART_NOS['lower']}_lower_plate")


def tray(pdf):
    s = Sheet("A4"); part = plates.tray(); k = 2.0
    ox, oy = T["out"]
    vT = View(*TOP, (90, 140), k, (0, 0, T["h"]))
    vB = View(*SEC_Y, (90, 70), k, (0, 0, T["h"] / 2))
    s.shape(part, vT, hidden=False)
    s.section(part, vB, axis="y", at=0.0, keep="pos")
    s.dim("h", vT, (-ox / 2, oy / 2, T["h"]), (ox / 2, oy / 2, T["h"]), 6, fmt(ox))
    s.dim("v", vT, (ox / 2, -oy / 2, T["h"]), (ox / 2, oy / 2, T["h"]), 6, fmt(oy))
    s.dim("h", vT, (-ox / 2 + T["wall"], -oy / 2 + T["wall"], T["h"]), (ox / 2 - T["wall"], -oy / 2 + T["wall"], T["h"]),
          -8, fmt(ox - 2 * T["wall"]))
    s.label(vT, "from above", 36)
    s.dim("v", vB, (ox / 2, 0, 0), (ox / 2, 0, T["h"]), 8, fmt(T["h"]))
    s.dim("v", vB, (-ox / 2, 0, 0), (-ox / 2, 0, T["hole_z"]), -8, fmt(T["hole_z"]))
    s.note(vB, (ox / 2 - 0.75, 0, T["hole_z"]), f"2x Ø{fmt(T['hole_d'])} THRU (tray pins PA-131)", to=(165, 58))
    s.label(vB, "section through the pin holes (y = 0)", 18)
    s.notes(165, 185, [f"Walls {fmt(T['wall'])}; floor {fmt(T['floor'])} (ASSUMED, not on the thesis drawing).",
                     "Slides over the overflow box of the upper plate; held by two tray pins.",
                     "Collects the overflow powder; take out and weigh after a run."])
    m, mt = mass_text("tray")
    s.title_block("Overflow tray", P.PART_NOS["tray"], "PLA (FDM)", m, "2:1", extra=mt)
    s.save(pdf, f"{P.PART_NOS['tray']}_overflow_tray")


def tray_pin(pdf):
    s = Sheet("A4"); part = plates.tray_pin(); k = 10.0
    v = View((0, 1, 0), (0, 0, 1), (100, 130), k, (TP["head_h"] + TP["l"]) / 2 * __import__("numpy").array([1, 0, 0]))
    s.shape(part, v)
    s.dim("h", v, (0, 0, -TP["head_d"] / 2), (TP["head_h"] + TP["l"], 0, -TP["head_d"] / 2), -12,
          fmt(TP["head_h"] + TP["l"]))
    s.dim("h", v, (TP["head_h"], 0, TP["head_d"] / 2), (TP["head_h"] + TP["l"], 0, TP["head_d"] / 2), 8, fmt(TP["l"]))
    s.dim("v", v, (0, 0, -TP["head_d"] / 2), (0, 0, TP["head_d"] / 2), -8, f"Ø{fmt(TP['head_d'])}")
    s.dim("v", v, (TP["head_h"] + TP["l"], 0, -TP["d"] / 2), (TP["head_h"] + TP["l"], 0, TP["d"] / 2), 8,
          f"Ø{fmt(TP['d'])}")
    s.notes(165, 185, ["Holds the overflow tray on the overflow box.", "Goes through the tray wall and the box wall.",
                       "Two per tray."])
    s.title_block("Tray pin", P.PART_NOS["tray_pin"], "PLA (FDM)", MP["tray_pin"]["m_PLA_g"], "10:1",
                  extra=mass_text("tray_pin")[1])
    s.save(pdf, f"{P.PART_NOS['tray_pin']}_tray_pin")


def plug(pdf):
    s = Sheet("A4"); part = plates.plug(); k = 2.0
    a, b, c = PL["size"]
    vT = View(*TOP, (80, 150), k, (0, 0, c))
    vF = View((0, 1, 0), (0, 0, 1), (80, 80), k, (0, 0, c / 2))
    s.shape(part, vT); s.shape(part, vF)
    s.dim("h", vT, (-a / 2, b / 2, c), (a / 2, b / 2, c), 6, fmt(a))
    s.dim("v", vT, (a / 2, -b / 2, c), (a / 2, b / 2, c), 6, fmt(b))
    s.dim("v", vF, (a / 2, 0, 0), (a / 2, 0, c), 6, fmt(c))
    s.label(vT, "from above", 30); s.label(vF, "front", 26)
    s.notes(165, 185, [f"Fits the feeder channel {fmt(U['feed_in'][0])} x {fmt(U['feed_in'][1])} of the upper plate.",
                     "Its use is not described in the thesis text (drawing 'Block')."])
    s.title_block("Feeder plug", P.PART_NOS["plug"], "PLA (FDM)", MP["plug"]["m_PLA_g"], "2:1",
                  extra=mass_text("plug")[1])
    s.save(pdf, f"{P.PART_NOS['plug']}_feeder_plug")


def assembly(pdf):
    s = Sheet("A3"); k = 1.5
    asm = plates.assembly()
    vA = View(*SEC_X, (175, 205), k, (0, 0, -20))
    hatches = {"upper": "////", "lower": "\\\\\\\\", "tray": "xxxx", "tray_pin_1": "....", "tray_pin_2": "...."}
    for n, sh in asm.items():
        s.section(sh, vA, axis="x", at=0.0, hatch=hatches[n])
    zl = plates.lower_z(P.ENGAGE_MIN)
    s.dim("v", vA, (0, 75.25, zl), (0, 75.25, -U["rim_t"]), 10, f"{-zl - U['rim_t']:.2f}")
    s.label(vA, "section A-A, lower plate at the start position (lowest)", 62)
    bal = [("1", (0, 60, -5), (300, 270)), ("2", (0, 60, zl + 5), (300, 140)), ("3", (0, -46, -13), (75, 262))]
    for t, pt, to in bal:
        s.note(vA, pt, t, to=to)
    rows = [["1", P.PART_NOS["upper"], "Upper plate", "1", "PLA / 316L"], ["2", P.PART_NOS["lower"], "Lower plate", "1", "PLA"],
            ["3", P.PART_NOS["tray"], "Overflow tray", "1", "PLA"], ["4", P.PART_NOS["tray_pin"], "Tray pin", "2", "PLA"],
            ["5", P.PART_NOS["plug"], "Feeder plug (loose)", "1", "PLA"],
            ["6", "bought", "Cap screw ISO 4762 M5 (lower plate to the platform)", "2", "steel"]]
    s.table(30, 110, ["item", "part no.", "description", "qty", "material"], rows, [10, 20, 80, 10, 25])
    fc = json.load(open(os.path.join(ROOT, "results", "fit_check.json")))["stroke"]
    s.notes(200, 110, [
        "The upper plate rests with its rim on the build-cylinder edge.",
        "The lower plate is screwed to the build platform (2 x M5) and rises with it; each 1 mm rise pushes powder up the feeder.",
        f"Depth below the rim seat {-zl - U['rim_t']:.3f} mm at the start position (thesis drawing: 39.042 mm).",
        f"Dosing stroke {fc['calc']['pins bottom in their holes'] - fc['calc']['detent at groove bottom end']:.2f} mm (Calc): "
        f"engagement {fc['calc']['detent at groove bottom end']} (detent stop) to {fc['calc']['pins bottom in their holes']} "
        "(guide pins bottom); see results/fit_check.txt.",
        "The recoater moves from the feeder (+y) over the substrate recess to the overflow (-y).",
        "Overflow powder falls through the open overflow box into the tray (item 3)."])
    s.title_block("Powder application unit, assembly", "PA-100", "see parts list", None, "3:2")
    s.save(pdf, "PA-100_assembly")


def main():
    os.makedirs(OUT, exist_ok=True)
    with PdfPages(os.path.join(OUT, "powder_unit_drawings.pdf")) as pdf:
        for f in (assembly, upper, lower, tray, tray_pin, plug):
            f(pdf)
            print("drawn", f.__name__)


if __name__ == "__main__":
    main()
