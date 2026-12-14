"""Rev. B sizing (Calc): load on the build platform, dose per platform step, thermal play between the plates,
M5 screws, chip carrier (height and tilt).

Rev. B has no actuator of its own: the lower plate is screwed to the AconityMINI build platform and the machine's
z-axis lifts it, as in rev. A. Loads come from the phase 2 results (results/analysis.json): the push force on the
feeder powder is only known as a band (Janssen, active to passive).

    uv run python tools/revb_sizing.py   -> results/revb_sizing.{txt,json}
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad import revb  # noqa: E402
from cad.params_revb import MATERIALS_B, POCKET_AREA, REVB as B, RHO  # noqa: E402

G = 9.81
ASSUMED = {
    "layer": "30-50 um (as phase 2)",
    "full powder bed": "the platform normally carries a powder bed up to the full Ø140 x 190 mm build space"
                       " (thesis envelope) at the 4.5 g/cm3 bulk density; its drive is taken to be sized for that",
    "platform step": "the build platform can be stepped by 0.25 mm from a script (its minimum layer is 10 um,"
                     " published machine data)",
    "M5 screws": "2 x ISO 4762 M5 x 12, A2-70, into tapped holes in the platform (as built in rev. A); preload"
                 " 2.5 kN each (hand-tight with a hex key)",
    "temperature": "lower plate at the platform temperature (up to 200 C, user value from phase 2); upper plate"
                   " cooler by dT between the plates",
    "chip": "Al2O3, 40 x 40 x 1.0 mm, flatness and thickness +-0.05",
}


def main():
    an = json.load(open(os.path.join(ROOT, "results", "analysis.json")))
    jan = an["push"]["janssen"]
    F_pow_max = max(v["passive"] for v in jan.values()); F_pow_typ = jan["mu 0.4"]["active"]
    rho = P.POWDER["rho_bulk"]

    # --- load on the build platform (the machine's z-axis lifts plate + powder and pushes the feeder column)
    m_plate = revb.lower().volume * 1e-3 * RHO[MATERIALS_B["lower"]]
    m_pocket = POCKET_AREA * P.LOWER["pocket_depth"] * rho * 1e-3
    F_up = F_pow_max + (m_plate + m_pocket) * 1e-3 * G
    bed_g = math.pi * (P.MACHINE["platform_d"] / 2) ** 2 * 190.0 * rho * 1e-3
    F_bed = bed_g * 1e-3 * G

    # --- dosing by platform steps
    strip = an["dosing"]["strip_mm"]
    need = {t: strip[0] * strip[1] * t * rho * 1e-3 for t in (0.03, 0.05)}
    step = B["dose_step"]
    dose_g = POCKET_AREA * step * rho * 1e-3
    g_10um = POCKET_AREA * 0.010 * rho * 1e-3

    # --- thermal: lower plate on the hot platform, upper plate cooler by dT
    th = an["thermal"]
    alpha = th["hand"]["rim_d_growth_mm"] / (th["dT_K"] * P.UPPER["rim_d"])        # 316L, as phase 2
    tube_gap_min = an["stack"]["tube"]["dowel pins 5 h6 in 5 E9, machined"]["wc"][0]   # mm, worst case, cold
    # the hotter plate grows outward from the centre pin: the pocket's inner wall (nearest the centre) moves
    # towards the cooler feeder tube, its outer wall away from it
    y_pocket = P.UPPER["feed_y"] - P.LOWER["pocket"][1] / 2
    dT_tube = tube_gap_min / (alpha * y_pocket)
    r_pin = max(math.hypot(x, y) for x, y in P.UPPER["pins"])
    slot_play = B["slot_extra"] / 2
    dT_slot = slot_play / (alpha * r_pin)
    skirt_gap = (P.UPPER["skirt_id"] - P.LOWER["d"]) / 2
    dT_skirt = skirt_gap / (alpha * P.LOWER["d"] / 2)

    # --- M5 screws: the powder pushes the plate down onto the platform, so the screws are not pulled by it;
    # they locate the plate and hold it against the recoater's drag through the powder (small)
    F_pre = 2500.0                                                                    # N per screw, ASSUMED (hand-tight)
    slip = 0.15 * 2 * F_pre                                                           # N, friction under 2 heads, mu 0.15

    # --- chip carrier: 3 points, M4 x 0.35
    pitch = B["adj_pitch"]
    pts = B["adjusters"]
    base_x = pts[1][0] - pts[0][0]; base_y = pts[2][1] - pts[0][1]
    drop = B["seat_depth"] - (B["chip_top_set"] + B["chip_t"] - B["chip_seat"] + B["carrier_t"])   # free travel below
    # tilt about one edge kept at the nominal height (so the whole chip stays below the deck): the opposite edge of
    # the carrier goes down by carrier width x tan(tilt) and must not reach the seat floor
    tilt_max = math.degrees(math.atan(drop / B["carrier"]))
    tilt_res = math.degrees(math.atan(pitch / 36 / base_y)) * 3600      # 10 deg of screw turn, arcsec

    fit = json.load(open(os.path.join(ROOT, "results", "fit_check_revb.json")))
    out = dict(assumed=ASSUMED,
               platform=dict(m_plate_g=round(m_plate, 1), m_pocket_powder_g=round(m_pocket, 1),
                             F_powder_typ=F_pow_typ, F_powder_max=F_pow_max, F_up_max=round(F_up, 1),
                             full_bed_g=round(bed_g), F_full_bed=round(F_bed), ratio=round(F_up / F_bed, 2)),
               dosing=dict(step_mm=step, g_per_dose=round(dose_g, 3), need_g=[round(v, 2) for v in need.values()],
                           dose_factor=[round(dose_g / v, 2) for v in need.values()],
                           g_per_10um=round(g_10um, 3), doses_per_fill=int(B["stroke"] // step),
                           g_per_fill=round(POCKET_AREA * B["stroke"] * rho * 1e-3, 1), stroke_mm=B["stroke"],
                           revA_step_mm=1.0, revA_g_per_step=round(POCKET_AREA * 1.0 * rho * 1e-3, 2)),
               thermal=dict(alpha_316L=round(alpha * 1e6, 2), tube_gap_min_mm=tube_gap_min, dT_tube_K=round(dT_tube),
                            slot_play_mm=slot_play, r_pin_mm=r_pin, dT_slot_K=round(dT_slot),
                            skirt_gap_mm=skirt_gap, dT_skirt_K=round(dT_skirt)),
               screws=dict(preload_N=round(F_pre), slip_N=round(slip)),
               carrier=dict(pitch_mm=pitch, um_per_10deg_turn=round(pitch / 36 * 1e3, 1), free_drop_mm=round(drop, 3),
                            tilt_max_deg=round(tilt_max, 1), tilt_res_arcsec=round(tilt_res, 1), span_mm=[base_x, base_y]),
               envelope=fit)
    json.dump(out, open(os.path.join(ROOT, "results", "revb_sizing.json"), "w"), indent=1)
    Pl = out["platform"]; D = out["dosing"]; T = out["thermal"]; S = out["screws"]; C = out["carrier"]
    lines = ["Rev. B sizing (Calc)", "", "ASSUMED"] + [f"  {k}: {v}" for k, v in ASSUMED.items()] + [
        "", "Load on the build platform (it lifts the lower plate, as in rev. A; no extra actuator)",
        f"  powder push force {Pl['F_powder_typ']} N (active, mu 0.4) to {Pl['F_powder_max']} N (passive, mu 0.5): phase 2",
        f"  lower plate {Pl['m_plate_g']} g (316L) + full pocket of powder {Pl['m_pocket_powder_g']} g -> worst case "
        f"{Pl['F_up_max']} N",
        f"  for scale: a full Ø140 x 190 mm powder bed is {Pl['full_bed_g']} g = {Pl['F_full_bed']} N on the same platform;"
        f" rev. B asks for {Pl['ratio']} of that", "",
        f"Dosing by platform steps: {D['step_mm']} mm per dose -> {D['g_per_dose']} g; one layer needs "
        f"{D['need_g'][0]}-{D['need_g'][1]} g (30-50 um) -> dose factor {D['dose_factor'][1]}-{D['dose_factor'][0]}",
        f"  rev. A: {D['revA_step_mm']:g} mm steps by hand = {D['revA_g_per_step']} g (dose factor 6.3-10.5)",
        f"  finest step the platform allows (10 um): {D['g_per_10um']} g",
        f"  stroke {D['stroke_mm']} mm -> {D['doses_per_fill']} doses ({D['g_per_fill']} g) per fill", "",
        f"Thermal (316L, alpha {T['alpha_316L']}e-6/K): lower plate hotter than the upper plate by dT",
        f"  feeder tube in the pocket: the pocket's inner wall (r {y_pocket:g} mm) moves towards the tube; the "
        f"{T['tube_gap_min_mm']} mm worst-case cold gap (phase 2, machined) closes at dT "
        f"{T['dT_tube_K']} K",
        f"  guide pins: radial slots give +-{T['slot_play_mm']} mm, enough up to dT {T['dT_slot_K']} K at r {T['r_pin_mm']} mm"
        " (round 5 E9 holes on 5 h6 pins, 0.02 mm minimum clearance, would bind at about 20 K)",
        f"  skirt over the lower plate: {T['skirt_gap_mm']} mm radial gap closes at dT {T['dT_skirt_K']} K",
        "  -> let the unit soak at temperature before dosing; keep dT below the tube limit (to check on the machine)", "",
        f"M5 screws: the powder force pushes the plate onto the platform, so it does not pull on the screws; "
        f"a preload of {S['preload_N']} N each holds {S['slip_N']} N sideways by friction", "",
        f"Chip carrier on three M4 x {pitch} screws ({C['span_mm'][0]:g} x {C['span_mm'][1]:g} mm triangle)",
        f"  height: {C['um_per_10deg_turn']} um per 10 deg of screw turn; free travel {C['free_drop_mm']} mm below the "
        "nominal setting",
        f"  tilt: up to {C['tilt_max_deg']} deg about either axis (high edge at the nominal height, the low edge of "
        f"the carrier clear of the seat floor); {C['tilt_res_arcsec']} arcsec per 10 deg of screw turn",
        "  set on the bench with a dial gauge across deck and chip: chip top 0-50 um below the deck (phase 2 stack-up:"
        " a fixed recess cannot hold this)", "",
        f"Envelope (CAD): no clashes over the stroke; r {fit['r_max_below_skirt']} mm below the skirt; the platform top is "
        f"{fit['depth_below_deck']} mm below the deck at the start"]
    open(os.path.join(ROOT, "results", "revb_sizing.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
