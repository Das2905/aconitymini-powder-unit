"""Scripted CAD (build123d) of rev. B, built from cad/params.py and cad/params_revb.py.

    upper()    PB-110 upper plate (fixed): rev. A rim, deck, skirt, feeder tube, overflow and guide pins; carrier seat
    lower()    PB-120 lower plate: the rev. A plate (dish, pocket, pin bosses, 2 counterbored M5 holes), no detents;
               screwed to the AconityMINI build platform and moved by it
    carrier()  PB-150 chip carrier on three fine-thread screws
    bought()   M5 screws, grub screws: simple solids for the fit check and drawings
    platform() simplified AconityMINI build platform (not part of the unit; fit check and pictures)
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
    """z of the moving levels for a lower-plate engagement e."""
    top = plate_top(e)
    bottom = top - L["h"]
    return dict(plate_top=top, pocket_floor=top - L["pocket_depth"], plate_bottom=bottom,
                platform_bottom=bottom - B["platform_t"])


def _trimmed_pins():
    """guide pins whose lower-plate boss lies under the seat block: (x, y, boss_d)."""
    a = B["seat_block"] / 2 + 0.5
    pins = [(x, y, L["pin_boss_d"]) for x, y in U["pins"]] + [(0.0, 0.0, L["pin_c_boss_d"])]
    return [(x, y, d) for x, y, d in pins if abs(x) - d / 2 < a and abs(y) - d / 2 < a]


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
    for x, y in U["pins"]:                                                                 # rev. A guide pins, machined
        body += Pos(x, y, -d) * Cylinder(B["pin_d"] / 2, U["pin_len"], align=MAX)
    body += Pos(0, 0, -d) * Cylinder(B["pin_c_d"] / 2, U["pin_len"], align=MAX)
    body += Pos(0, 0, -d) * Box(B["seat_block"], B["seat_block"], B["seat_block_h"], align=MAX)
    body -= Box(B["seat"], B["seat"], B["seat_depth"], align=MAX)                          # carrier seat
    body -= Pos(0, FY, 1) * Box(*U["feed_in"], U["tube_bottom"] + 2, align=MAX)
    fx, fyy = U["feed_in"]; zb = -U["tube_bottom"]
    body -= loft([Plane.XY.offset(zb + U["flare_h"]) * Pos(0, FY) * Rectangle(fx, fyy),
                  Plane.XY.offset(zb - 0.01) * Pos(0, FY) * Rectangle(fx + 2 * U["flare_w"], fyy + 2 * U["flare_w"])])
    body -= Pos(0, oy, 1) * Box(*U["ovf_in"], U["ovf_bottom"] + 2, align=MAX)
    body -= Pos(0, oy, -U["ovf_hole_z"]) * Rot(0, 90, 0) * Cylinder(U["ovf_hole_d"] / 2, U["ovf_out"][0] + 4)
    for x, y in B["spring_xy"]:                                                            # carrier hold-down screws
        body -= Pos(x, y, -B["seat_depth"] + 0.5) * Cylinder(B["spring_hole_d"] / 2, B["seat_block_h"] + 2, align=MAX)
    return body


def lower():
    """The rev. A lower plate without the detent bumps; pin bosses under the seat block trimmed by boss_trim.
    Origin: centre of the underside, as rev. A."""
    h, f = L["h"], L["floor_t"]
    body = Cylinder(L["d"] / 2, h, align=MIN)
    body -= Pos(0, 0, f) * Cylinder(L["dish_d"] / 2, h - f + 1, align=MIN)                 # catch dish
    body += Pos(0, FY, f) * Box(*L["boss"], h - f, align=MIN)                               # wall round the pocket
    holes = [(x, y, L["pin_boss_d"]) for x, y in U["pins"]] + [(0, 0, L["pin_c_boss_d"])]
    for x, y, bd in holes:
        body += Pos(x, y, f) * Cylinder(bd / 2, h - f, align=MIN)
    for x, y, bd in _trimmed_pins():
        body -= Pos(x, y, h - B["boss_trim"]) * Cylinder(bd / 2 + 0.1, B["boss_trim"] + 1, align=MIN)
    body -= Pos(0, FY, h - L["pocket_depth"]) * Box(*L["pocket"], L["pocket_depth"] + 1, align=MIN)
    z0, dz = h - L["pin_hole_depth"], L["pin_hole_depth"] + 1
    body -= Pos(0, 0, z0) * Cylinder(B["pin_c_hole_d"] / 2, dz, align=MIN)                 # centre pin: locates
    w, ex = B["pin_hole_d"], B["slot_extra"]
    for x, y in U["pins"]:                                                                   # outer pins: radial slots
        ang = math.degrees(math.atan2(y, x)); r = math.hypot(x, y)
        slot = Box(ex, w, dz, align=MIN) + Pos(-ex / 2, 0, 0) * Cylinder(w / 2, dz, align=MIN) \
            + Pos(ex / 2, 0, 0) * Cylinder(w / 2, dz, align=MIN)
        body -= Rot(0, 0, ang) * Pos(r, 0, z0) * slot
    for x, y in L["mount"]:                                                                  # 2 x M5 to the platform
        body -= Pos(x, y, -1) * Cylinder(L["mount_d"] / 2, f + 2, align=MIN)
        body -= Pos(x, y, f - L["mount_cb_depth"]) * Cylinder(L["mount_cb_d"] / 2, L["mount_cb_depth"] + 1, align=MIN)
    return body


def platform():
    """Simplified AconityMINI build platform: Ø140 disc with two M5 holes under the lower plate's holes.
    Origin: centre of its top face. Thickness ASSUMED; for the fit check and pictures only."""
    body = Cylinder(B["platform_d"] / 2, B["platform_t"], align=MAX)
    for x, y in L["mount"]:
        body -= Pos(x, y, 1) * Cylinder(2.55, B["platform_t"] + 2, align=MAX)
    return body


def m5():
    """ISO 4762 M5 cap screw, simplified. Origin: under the head, on the axis; shank along -z."""
    return Cylinder(B["m5_head_d"] / 2, B["m5_head_h"], align=MIN) + Cylinder(2.5, B["m5_len"], align=MAX)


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
    s = stack(e)
    out = {}
    for i, (x, y) in enumerate(L["mount"]):
        out[f"m5_{i + 1}"] = Pos(x, y, s["plate_bottom"] + L["floor_t"] - L["mount_cb_depth"]) * m5()
    cz = carrier_z()
    for i, (x, y) in enumerate(B["adjusters"]):
        top = cz - 0.3                                       # grub screw 0.3 below the carrier top, tip on the seat floor
        out[f"adjuster_{i + 1}"] = Pos(x, y, top) * Cylinder(B["adj_d"] / 2 * 0.85, top + B["seat_depth"], align=MAX)
    return out


MOVING = ("lower", "platform", "m5_1", "m5_2")   # parts that move with the build platform
MACHINE_PARTS = ("platform",)                    # not part of the unit


def assembly(e=B["engage_start"]):
    s = stack(e)
    parts = {"upper": upper(), "lower": Pos(0, 0, s["plate_bottom"]) * lower(),
             "platform": Pos(0, 0, s["plate_bottom"]) * platform(),
             "carrier": Pos(0, 0, carrier_z()) * carrier(), "chip": Pos(0, 0, -B["chip_top_set"]) * chip()}
    parts.update(bought(e))
    from cad import plates                                   # the rev. A overflow tray and its pins are reused
    a = plates.assembly()
    parts.update({k: a[k] for k in ("tray", "tray_pin_1", "tray_pin_2")})
    return parts


if __name__ == "__main__":
    s = stack()
    print({k: round(v, 2) for k, v in s.items()})
    print("trimmed bosses:", _trimmed_pins())
    for n, f in (("upper", upper), ("lower", lower), ("carrier", carrier), ("platform", platform)):
        sh = f(); bb = sh.bounding_box()
        print(f"{n:8s} V {sh.volume / 1e3:8.3f} cm3  bbox {[round(v, 2) for v in bb.min]} .. {[round(v, 2) for v in bb.max]}"
              f"  solids {len(sh.solids())}")
