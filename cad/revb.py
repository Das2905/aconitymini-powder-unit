"""Scripted CAD (build123d) of rev. B, built from cad/params.py and cad/params_revb.py.

    upper()    PB-110 upper plate: rev. A rim, deck, skirt, feeder tube and overflow; carrier seat; rod holes
    lower()    PB-120 lower plate: the rev. A plate (dish, pocket), moves up as a whole on three rods; nut boss
    base()     PB-130 base: disc at the bottom of the rods, carries the motor under the pocket
    rod()      PB-131 guide rod, Ø6
    carrier()  PB-150 chip carrier on three fine-thread screws
    bought()   motor, encoder, lead screw, nut, bushings, grub screws: simple solids for the fit check and drawings
    assembly(e)  everything in the upper-plate frame with the lower plate at engagement e (its top above the tube bottom)
"""
import math
import os
import sys

from build123d import Align, Box, Cylinder, Plane, Pos, Rectangle, Rot, loft

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cad import params as P  # noqa: E402
from cad.params_revb import REVB as B  # noqa: E402

U = P.UPPER
L = P.LOWER
MAX = (Align.CENTER, Align.CENTER, Align.MAX)
MIN = (Align.CENTER, Align.CENTER, Align.MIN)
FY = U["feed_y"]


# ------------------------------------------------------------------ heights (upper-plate frame)
def plate_top(e):
    return -U["tube_bottom"] + e


def stack(e=B["engage_start"]):
    """z of the moving and fixed levels for a lower-plate engagement e."""
    top = plate_top(e)
    bottom = top - L["h"]
    boss_bot = bottom - B["nut_boss_h"]
    z0 = plate_top(B["engage_start"]) - L["h"] - B["nut_boss_h"]          # nut-boss bottom at the start
    base_top = z0 - B["nut_l"] - B["base_gap"]
    base_bot = base_top - B["base_t"]
    screw_top = z0 + B["stroke"] + B["screw_top_margin"]
    return dict(plate_top=top, pocket_floor=top - L["pocket_depth"], plate_bottom=bottom, boss_bottom=boss_bot,
                nut_bottom=boss_bot - B["nut_l"], base_top=base_top, base_bottom=base_bot, motor_bottom=base_bot - B["motor_l"],
                encoder_bottom=base_bot - B["motor_l"] - B["encoder_h"], screw_top=screw_top)


# ------------------------------------------------------------------ parts
def upper():
    t, d = U["rim_t"], U["deck_t"]
    body = Cylinder(U["rim_d"] / 2, t, align=MAX)
    body += Pos(0, 0, -t) * Cylinder(U["skirt_od"] / 2, d - t, align=MAX)
    h_sk = U["skirt_bottom"] - d
    body += Pos(0, 0, -d) * (Cylinder(U["skirt_od"] / 2, h_sk, align=MAX) - Cylinder(U["skirt_id"] / 2, h_sk, align=MAX))
    oy = U["ovf_y"]
    body += Pos(0, FY, -d) * Box(*U["feed_out"], U["tube_bottom"] - d, align=MAX)
    body += Pos(0, oy, -d) * Box(*U["ovf_out"], U["ovf_bottom"] - d, align=MAX)
    body += Pos(0, 0, -d) * Box(B["seat_block"], B["seat_block"], B["seat_block_h"], align=MAX)
    body -= Box(B["seat"], B["seat"], B["seat_depth"], align=MAX)                          # carrier seat
    body -= Pos(0, FY, 1) * Box(*U["feed_in"], U["tube_bottom"] + 2, align=MAX)
    fx, fyy = U["feed_in"]; zb = -U["tube_bottom"]
    body -= loft([Plane.XY.offset(zb + U["flare_h"]) * Pos(0, FY) * Rectangle(fx, fyy),
                  Plane.XY.offset(zb - 0.01) * Pos(0, FY) * Rectangle(fx + 2 * U["flare_w"], fyy + 2 * U["flare_w"])])
    body -= Pos(0, oy, 1) * Box(*U["ovf_in"], U["ovf_bottom"] + 2, align=MAX)
    body -= Pos(0, oy, -U["ovf_hole_z"]) * Rot(0, 90, 0) * Cylinder(U["ovf_hole_d"] / 2, U["ovf_out"][0] + 4)
    for x, y in B["rod_xy"]:                                                               # M4 tapped, blind from below
        body -= Pos(x, y, -d) * Cylinder(B["rod_tap_d"] / 2, B["rod_tap_depth"], align=MIN)
    for x, y in B["spring_xy"]:                                                            # carrier hold-down screws
        body -= Pos(x, y, -B["seat_depth"] + 0.5) * Cylinder(B["spring_hole_d"] / 2, B["seat_block_h"] + 2, align=MAX)
    return body


def lower():
    """The rev. A lower plate (outline, dish, pocket and its wall) with the rev. A pins, detents and holes replaced by
    three bushed rod bosses and a nut boss under the pocket. Origin: centre of the underside, as rev. A."""
    h, f = L["h"], L["floor_t"]
    body = Cylinder(L["d"] / 2, h, align=MIN)
    body -= Pos(0, 0, f) * Cylinder(L["dish_d"] / 2, h - f + 1, align=MIN)                 # catch dish
    body += Pos(0, FY, f) * Box(*L["boss"], h - f, align=MIN)                               # wall round the pocket
    for x, y in B["rod_xy"]:
        body += Pos(x, y, f) * Cylinder(B["rod_boss_d"] / 2, h - f, align=MIN)
    body += Pos(0, FY, 0) * Cylinder(B["nut_boss_d"] / 2, B["nut_boss_h"], align=MAX)      # nut boss below
    body &= Cylinder(L["d"] / 2, h + B["nut_boss_h"] + 2, align=MIN).moved(Pos(0, 0, -B["nut_boss_h"] - 1))
    body -= Pos(0, FY, h - L["pocket_depth"]) * Box(*L["pocket"], L["pocket_depth"] + 1, align=MIN)
    for x, y in B["rod_xy"]:
        body -= Pos(x, y, -1) * Cylinder(B["bush_d"] / 2, h + 2, align=MIN)                 # bushing bores, through
    body -= Pos(0, FY, -B["nut_boss_h"] - 1) * Cylinder(B["nut_bore_d"] / 2, B["nut_bore_depth"] + 1, align=MIN)
    for k in range(4):                                                                       # M3 for the nut flange
        a_ = math.radians(45 + 90 * k)
        body -= Pos(B["nut_pcd"] / 2 * math.cos(a_), FY + B["nut_pcd"] / 2 * math.sin(a_), -B["nut_boss_h"] - 1) * \
            Cylinder(1.25, 9.0, align=MIN)
    return body


def base():
    """Origin: centre of the base top face, on the plate axis (0, 0)."""
    bt = B["base_t"]
    body = Cylinder(B["base_r"], bt, align=MAX)
    body -= Pos(0, FY, 1) * Cylinder(B["motor_pilot_d"] / 2 + 0.2, bt + 2, align=MAX)
    for sx in (1, -1):
        for sy in (1, -1):
            body -= Pos(sx * B["motor_holes"] / 2, FY + sy * B["motor_holes"] / 2, 1) * Cylinder(1.7, bt + 2, align=MAX)
    for x, y in B["rod_xy"]:
        body -= Pos(x, y, 1) * Cylinder(4.5 / 2, bt + 2, align=MAX)                               # M4 clearance
    for a_ in (210, 330):                                                                    # lightening windows
        c = Pos(30 * math.cos(math.radians(a_)), 30 * math.sin(math.radians(a_)), 1)
        body -= c * Cylinder(15.0, bt + 2, align=MAX)
    return body


def rod(length=None):
    s = stack()
    L = length or (-U["deck_t"] - s["base_top"])          # deck underside to base top; M4 ends
    return Cylinder(B["rod_d"] / 2, L, align=MAX)


def carrier():
    """Origin: centre of the carrier top face."""
    c, t = B["carrier"], B["carrier_t"]
    body = Box(c, c, t, align=MAX)
    body -= Pos(0, 0, 1) * Box(B["chip"], B["chip"], B["chip_seat"] + 1, align=MAX)
    for x, y in B["adjusters"]:
        body -= Pos(x, y, 1) * Cylinder(B["adj_d"] / 2 * 0.85, t + 2, align=MAX)               # tapped M4 x 0.35
    for x, y in B["spring_xy"]:
        body -= Pos(x, y, -t + 1.5) * Cylinder(1.25, 2.0, align=MAX)                          # M3 tapped from below
    return body


def chip():
    return Box(B["chip"] - 0.15, B["chip"] - 0.15, B["chip_t"], align=MAX)


def carrier_z():
    """carrier top face z with the chip top set chip_top_set below the deck."""
    return -B["chip_top_set"] - B["chip_t"] + B["chip_seat"]


def bought(e=B["engage_start"]):
    s = stack(e); s0 = stack()
    m = B["motor"]
    out = {
        "motor": Pos(0, FY, s0["base_bottom"]) * Box(m, m, B["motor_l"], align=MAX),
        "encoder": Pos(0, FY, s0["motor_bottom"]) * Cylinder(14.0, B["encoder_h"], align=MAX),
        "lead_screw": Pos(0, FY, s0["base_bottom"]) * Cylinder(B["screw_d"] / 2, s0["screw_top"] - s0["base_bottom"], align=MIN),
        "nut": Pos(0, FY, s["boss_bottom"]) * (Cylinder(B["nut_flange_d"] / 2, B["nut_flange_t"], align=MAX)
                                                + Cylinder(B["nut_d"] / 2, B["nut_l"], align=MAX)
                                                - Cylinder(B["screw_d"] / 2 + 0.05, B["nut_l"] + 1, align=MAX)),
    }
    for i, (x, y) in enumerate(B["rod_xy"]):
        out[f"bushing_{i + 1}"] = Pos(x, y, s["plate_top"] - 0.5) * (Cylinder(B["bush_d"] / 2, B["bush_len"], align=MAX)
                                                                     - Cylinder(B["rod_d"] / 2 + 0.01, B["bush_len"], align=MAX))
    cz = carrier_z()
    for i, (x, y) in enumerate(B["adjusters"]):
        top = cz - 0.3                                       # grub screw 0.3 below the carrier top, tip on the seat floor
        out[f"adjuster_{i + 1}"] = Pos(x, y, top) * Cylinder(B["adj_d"] / 2 * 0.85, top + B["seat_depth"], align=MAX)
    return out


MOVING = ("lower", "nut", "bushing_1", "bushing_2", "bushing_3")   # parts that ride up with the lower plate


def assembly(e=B["engage_start"]):
    s = stack(e); s0 = stack()
    parts = {"upper": upper(), "lower": Pos(0, 0, s["plate_bottom"]) * lower(), "base": Pos(0, 0, s0["base_top"]) * base(),
             "carrier": Pos(0, 0, carrier_z()) * carrier(), "chip": Pos(0, 0, -B["chip_top_set"]) * chip()}
    for i, (x, y) in enumerate(B["rod_xy"]):
        parts[f"rod_{i + 1}"] = Pos(x, y, -U["deck_t"]) * rod()
    parts.update(bought(e))
    from cad import plates                                   # the rev. A overflow tray and its pins are reused
    a = plates.assembly()
    parts.update({k: a[k] for k in ("tray", "tray_pin_1", "tray_pin_2")})
    return parts


if __name__ == "__main__":
    s = stack()
    print({k: round(v, 2) for k, v in s.items()})
    for n, f in (("upper", upper), ("lower", lower), ("base", base), ("rod", rod), ("carrier", carrier)):
        sh = f(); bb = sh.bounding_box()
        print(f"{n:8s} V {sh.volume / 1e3:8.3f} cm3  bbox {[round(v, 2) for v in bb.min]} .. {[round(v, 2) for v in bb.max]}"
              f"  solids {len(sh.solids())}")
