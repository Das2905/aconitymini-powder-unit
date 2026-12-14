"""Scripted CAD (build123d) of the two-plate powder application unit, built only from cad/params.py.

    upper()     PA-110 upper plate: rim, deck with substrate recess, feeder tube, overflow box, skirt, guide pins
    lower()     PA-120 lower plate: catch dish, powder pocket with detents, guide-pin bosses, mounting holes
    tray()      PA-130 overflow tray ("Power Chamber" in the thesis drawings), clips under the overflow box
    tray_pin()  PA-131 tray pin ("Bolt"), two per tray
    plug()      PA-140 feeder plug ("Block"), fits the feeder channel
    assembly(engage)  all parts placed in the upper-plate frame, lower plate at the given engagement
"""
import os
import sys

from build123d import Align, Box, Cylinder, Location, Pos, Rot, Sphere, Rectangle, Plane, loft, Sketch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cad import params as P  # noqa: E402

MAX = (Align.CENTER, Align.CENTER, Align.MAX)
MIN = (Align.CENTER, Align.CENTER, Align.MIN)


def upper():
    U = P.UPPER
    t, d = U["rim_t"], U["deck_t"]
    body = Cylinder(U["rim_d"] / 2, t, align=MAX)                                       # rim + top skin, z -1..0
    body += Pos(0, 0, -t) * Cylinder(U["skirt_od"] / 2, d - t, align=MAX)               # deck, z -1..-5
    h_sk = U["skirt_bottom"] - d
    body += Pos(0, 0, -d) * (Cylinder(U["skirt_od"] / 2, h_sk, align=MAX) - Cylinder(U["skirt_id"] / 2, h_sk, align=MAX))
    fy, oy = U["feed_y"], U["ovf_y"]
    body += Pos(0, fy, -d) * Box(*U["feed_out"], U["tube_bottom"] - d, align=MAX)       # feeder tube
    body += Pos(0, oy, -d) * Box(*U["ovf_out"], U["ovf_bottom"] - d, align=MAX)         # overflow box
    for x, y in U["pins"]:
        body += Pos(x, y, -d) * Cylinder(U["pin_d"] / 2, U["pin_len"], align=MAX)
    body += Pos(0, 0, -d) * Cylinder(U["pin_c_d"] / 2, U["pin_len"], align=MAX)

    body -= Box(U["recess"], U["recess"], U["recess_depth"], align=MAX)                  # substrate recess
    body -= Pos(0, fy, 1) * Box(*U["feed_in"], U["tube_bottom"] + 2, align=MAX)         # feeder channel, through
    fx, fyy = U["feed_in"]; zb = -U["tube_bottom"]                                      # bell-mouth at the tube bottom
    flare = loft([Plane.XY.offset(zb + U["flare_h"]) * Pos(0, fy) * Rectangle(fx, fyy),
                  Plane.XY.offset(zb - 0.01) * Pos(0, fy) * Rectangle(fx + 2 * U["flare_w"], fyy + 2 * U["flare_w"])])
    body -= flare
    body -= Pos(0, oy, 1) * Box(*U["ovf_in"], U["ovf_bottom"] + 2, align=MAX)           # overflow, open at the bottom
    g0, g1 = U["groove_z"]
    for sx in (1, -1):                                                                   # detent grooves
        body -= Pos(sx * U["feed_out"][0] / 2, fy, -g0) * Cylinder(U["groove_r"], g1 - g0, align=MAX)
    body -= Pos(0, oy, -U["ovf_hole_z"]) * Rot(0, 90, 0) * Cylinder(U["ovf_hole_d"] / 2, U["ovf_out"][0] + 4)
    return body


def lower():
    L = P.LOWER
    h, f = L["h"], L["floor_t"]
    body = Cylinder(L["d"] / 2, h, align=MIN)
    body -= Pos(0, 0, f) * Cylinder(L["dish_d"] / 2, h - f + 1, align=MIN)              # catch dish
    py = L["pocket_y"]
    body += Pos(0, py, f) * Box(*L["boss"], h - f, align=MIN)                           # wall round the pocket
    holes = [(x, y, L["pin_boss_d"], L["pin_hole_d"]) for x, y in P.UPPER["pins"]] + [(0, 0, L["pin_c_boss_d"], L["pin_c_hole_d"])]
    for x, y, bd, _ in holes:
        body += Pos(x, y, f) * Cylinder(bd / 2, h - f, align=MIN)
    body -= Pos(0, py, h - L["pocket_depth"]) * Box(*L["pocket"], L["pocket_depth"] + 1, align=MIN)
    for x, y, _, hd in holes:
        body -= Pos(x, y, h - L["pin_hole_depth"]) * Cylinder(hd / 2, L["pin_hole_depth"] + 1, align=MIN)
    for sx in (1, -1):                                                                   # detent bumps
        body += Pos(sx * L["pocket"][0] / 2, py, h - L["detent_z"]) * Sphere(L["detent_r"])
    for x, y in L["mount"]:
        body -= Pos(x, y, -1) * Cylinder(L["mount_d"] / 2, f + 2, align=MIN)
        body -= Pos(x, y, f - L["mount_cb_depth"]) * Cylinder(L["mount_cb_d"] / 2, L["mount_cb_depth"] + 1, align=MIN)
    return body


def tray():
    T = P.TRAY
    ox, oy = T["out"]
    body = Box(ox, oy, T["h"], align=MIN)
    body -= Pos(0, 0, T["floor"]) * Box(ox - 2 * T["wall"], oy - 2 * T["wall"], T["h"], align=MIN)
    body -= Pos(0, 0, T["hole_z"]) * Rot(0, 90, 0) * Cylinder(T["hole_d"] / 2, ox + 2)
    return body


def tray_pin():
    """Axis along +x, head at x = 0..head_h, shank beyond it."""
    T = P.TRAY_PIN
    head = Rot(0, 90, 0) * Cylinder(T["head_d"] / 2, T["head_h"], align=MIN)
    shank = Pos(T["head_h"], 0, 0) * Rot(0, 90, 0) * Cylinder(T["d"] / 2, T["l"], align=MIN)
    return head + shank


def plug():
    return Box(*P.PLUG["size"], align=MIN)


def lower_z(engage):
    """z of the lower plate's underside in the upper-plate frame for a given engagement (top face above tube bottom)."""
    return -P.UPPER["tube_bottom"] + engage - P.LOWER["h"]


def tray_location():
    U, T = P.UPPER, P.TRAY
    return Location((0, U["ovf_y"], -U["ovf_hole_z"] - T["hole_z"]))


def assembly(engage=P.ENGAGE_MIN):
    """dict name -> located solid, in the upper-plate frame (top face z = 0). The feeder plug is not installed."""
    U, T, TP = P.UPPER, P.TRAY, P.TRAY_PIN
    parts = {"upper": upper(), "lower": Pos(0, 0, lower_z(engage)) * lower(), "tray": tray_location() * tray()}
    zp = -U["ovf_hole_z"]
    xo = T["out"][0] / 2
    parts["tray_pin_1"] = Pos(xo + TP["head_h"], U["ovf_y"], zp) * Rot(0, 0, 180) * tray_pin()
    parts["tray_pin_2"] = Pos(-xo - TP["head_h"], U["ovf_y"], zp) * tray_pin()
    return parts


if __name__ == "__main__":
    for n, f in (("upper", upper), ("lower", lower), ("tray", tray), ("tray_pin", tray_pin), ("plug", plug)):
        s = f()
        bb = s.bounding_box()
        print(f"{n:9s} V {s.volume / 1e3:8.3f} cm3  bbox {[round(v, 2) for v in bb.min]} .. {[round(v, 2) for v in bb.max]}  "
              f"solids {len(s.solids())}")
