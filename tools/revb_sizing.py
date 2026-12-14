"""Rev. B sizing (Calc): lower-plate lift axis (lead screw, motor, encoder), dose resolution, chip carrier (height, tilt).

Loads come from the phase 2 results (results/analysis.json): the push force on the feeder powder is only known as a
band (Janssen, active to passive). The drive is sized for the top of the band with a margin, so it cannot stall
even in the worst case it has to expect; the control simulation (sim/dosing_control.py) shows what happens when
the motor current is turned down to keep the motor cool in the chamber.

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
    "screw/nut friction": "mu 0.15 (steel screw, polymer anti-backlash nut)",
    "bushing friction": "mu 0.2 (dry polymer plain bushings on ground steel rods); the side load comes from the"
                        " plate weight acting off the screw axis (CAD centre of mass)",
    "motor": "NEMA 17, 34 mm body, 1.0 A/phase, holding torque 0.28 N m, pull-out torque at 30 rpm 0.22 N m"
             " (typical datasheet values for this size; a part is to be picked against them)",
    "encoder": "12-bit magnetic, 4096 counts/rev on the motor's rear shaft",
    "driver": "16 microsteps",
    "margin": "1.5 on the worst-case push force",
    "layer": "30-50 um (as phase 2)",
    "chip": "Al2O3, 40 x 40 x 1.0 mm, flatness and thickness +-0.05",
}


def main():
    an = json.load(open(os.path.join(ROOT, "results", "analysis.json")))
    jan = an["push"]["janssen"]
    F_pow_max = max(v["passive"] for v in jan.values()); F_pow_typ = jan["mu 0.4"]["active"]
    s0 = revb.stack()
    from build123d import CenterOf
    plate = revb.lower()
    m_plate = plate.volume * 1e-3 * RHO[MATERIALS_B["lower"]]
    m_powder = POCKET_AREA * P.LOWER["pocket_depth"] * P.POWDER["rho_bulk"] * 1e-3
    F_w = (m_plate + m_powder + 30.0) * 1e-3 * G                       # + nut and three bushings ~30 g
    # the screw is under the pocket (0, feed_y); the powder force acts there, the plate weight at its centre of mass:
    # the offset tilts the plate and three bushings of length bush_len take it as edge forces 2 M / bush_len
    ecc = abs(P.UPPER["feed_y"] - plate.center(CenterOf.MASS).Y)   # mm
    M_tilt = m_plate * 1e-3 * G * ecc * 1e-3                           # N m
    F_bush = round(0.2 * 2 * M_tilt / (B["bush_len"] * 1e-3) + 1.0, 2)  # + 1 N for fit and dirt
    F_max = F_pow_max + F_w + F_bush
    F_design = 1.5 * F_max

    # lead screw Tr8 x 2, single start
    lead = B["screw_lead"]; d2 = B["screw_d"] - lead / 2                # pitch diameter (trapezoidal)
    lam = math.atan(lead / (math.pi * d2)); mu = 0.15
    rho_ = math.atan(mu / math.cos(math.radians(15)))
    eta = math.tan(lam) / math.tan(lam + rho_)
    T_req = F_design * lead * 1e-3 / (2 * math.pi * eta)
    T_typ = (F_pow_typ + F_w + F_bush) * lead * 1e-3 / (2 * math.pi * eta)
    T_pullout = 0.22; T_hold = 0.28
    d_root = B["screw_d"] - lead
    I_ = math.pi * d_root ** 4 / 64
    L_free = s0["screw_top"] - s0["base_bottom"]
    P_cr = math.pi ** 2 * 200e3 * I_ / (2.0 * L_free) ** 2               # N, fixed-free (K = 2), E 200 GPa
    steps = 200 * 16
    res_step = lead / steps * 1e3                                       # um per microstep
    res_enc = lead / 4096 * 1e3
    area = POCKET_AREA
    g_per_um = area * 1e-3 * P.POWDER["rho_bulk"] * 1e-3
    strip = an["dosing"]["strip_mm"]
    need = {t: strip[0] * strip[1] * t * P.POWDER["rho_bulk"] * 1e-3 for t in (0.03, 0.05)}
    dose_step = 0.25
    dose_g = area * dose_step * P.POWDER["rho_bulk"] * 1e-3
    v_dose = 1.0                                                        # mm/s
    rpm = v_dose / lead * 60

    # chip carrier: 3 points, M4 x 0.35
    pitch = B["adj_pitch"]
    pts = B["adjusters"]
    base_x = pts[1][0] - pts[0][0]; base_y = pts[2][1] - pts[0][1]
    drop = B["seat_depth"] - (B["chip_top_set"] + B["chip_t"] - B["chip_seat"] + B["carrier_t"])   # free travel below
    # tilt about one edge kept at the nominal height (so the whole chip stays below the deck): the opposite edge of
    # the carrier goes down by carrier width x tan(tilt) and must not reach the seat floor
    tilt_max = math.degrees(math.atan(drop / B["carrier"]))
    tilt_res = math.degrees(math.atan(pitch / 36 / base_y)) * 3600      # 10 deg of screw turn, arcsec

    out = dict(assumed=ASSUMED, loads=dict(F_powder_typ=F_pow_typ, F_powder_max=F_pow_max, m_plate_g=round(m_plate, 1), ecc_mm=round(ecc, 1),
                                           M_tilt_Nm=round(M_tilt, 3),
                                           m_powder_g=round(m_powder, 1), F_weight=round(F_w, 2), F_bushings=F_bush,
                                           F_max=round(F_max, 1), F_design=round(F_design, 1)),
               screw=dict(lead_mm=lead, d2_mm=d2, lead_angle_deg=round(math.degrees(lam), 2),
                          friction_angle_deg=round(math.degrees(rho_), 2), efficiency=round(eta, 3),
                          self_locking=bool(lam < rho_), T_design_Nm=round(T_req, 3), T_typ_Nm=round(T_typ, 4),
                          buckling_N=round(P_cr), buckling_margin=round(P_cr / F_design)),
               motor=dict(T_pullout_Nm=T_pullout, T_hold_Nm=T_hold, margin=round(T_pullout / T_req, 2),
                          rpm_at_dose_speed=rpm, current_for_design_pct=round(100 * T_req / T_pullout)),
               resolution=dict(um_per_microstep=round(res_step, 3), um_per_count=round(res_enc, 3),
                               mg_per_count=round(res_enc * g_per_um * 1e3, 2)),
               dosing=dict(step_mm=dose_step, g_per_dose=round(dose_g, 3), need_g=[round(v, 2) for v in need.values()],
                           dose_factor=[round(dose_g / v, 2) for v in need.values()],
                           doses_per_fill=int(B["stroke"] // dose_step), g_per_fill=round(area * B["stroke"] * P.POWDER["rho_bulk"] * 1e-3, 1),
                           time_per_dose_s=dose_step / v_dose),
               carrier=dict(pitch_mm=pitch, um_per_10deg_turn=round(pitch / 36 * 1e3, 1), free_drop_mm=round(drop, 3),
                            tilt_max_deg=round(tilt_max, 1), tilt_res_arcsec=round(tilt_res, 1),
                            span_mm=[base_x, base_y]),
               envelope=json.load(open(os.path.join(ROOT, "results", "fit_check_revb.json"))))
    json.dump(out, open(os.path.join(ROOT, "results", "revb_sizing.json"), "w"), indent=1)
    L = out["loads"]; S = out["screw"]; Mo = out["motor"]; R = out["resolution"]; D = out["dosing"]; C = out["carrier"]
    lines = ["Rev. B sizing (Calc)", "", "ASSUMED"] + [f"  {k}: {v}" for k, v in ASSUMED.items()] + [
        "", "Loads on the lift axis (it raises the whole lower plate, as the manual 1 mm steps did in rev. A)",
        f"  powder push force {L['F_powder_typ']} N (active, mu 0.4) to {L['F_powder_max']} N (passive, mu 0.5): phase 2",
        f"  lower plate {L['m_plate_g']} g (6061) + full pocket of powder {L['m_powder_g']} g + nut/bushings -> "
        f"{L['F_weight']} N",
        f"  the plate's centre of mass is {L['ecc_mm']} mm off the screw -> {L['M_tilt_Nm']} N m on the bushings ->"
        f" friction {L['F_bushings']} N (incl. 1 N for fit and dirt)",
        f"  worst case {L['F_max']} N; design force x1.5 = {L['F_design']} N", "",
        f"Lead screw Tr{B['screw_d']:g} x {lead:g}: lead angle {S['lead_angle_deg']} deg < friction angle "
        f"{S['friction_angle_deg']} deg -> self-locking ({S['self_locking']}): the plate holds its position with the motor off",
        f"  efficiency {S['efficiency']}; torque {S['T_design_Nm']} N m at the design force, {S['T_typ_Nm']} N m typical",
        f"  buckling (fixed-free, {L_free:.0f} mm free): {S['buckling_N']} N, {S['buckling_margin']}x the design force", "",
        f"Motor NEMA 17 / 34 mm: pull-out {T_pullout} N m at {Mo['rpm_at_dose_speed']:.0f} rpm -> margin {Mo['margin']} at the "
        f"design force; {Mo['current_for_design_pct']} % of full torque is needed in the worst case",
        f"  resolution: {R['um_per_microstep']} um per microstep, encoder {R['um_per_count']} um per count = "
        f"{R['mg_per_count']} mg of powder", "",
        f"Dosing: {D['step_mm']} mm per dose -> {D['g_per_dose']} g; one layer needs {D['need_g'][0]}-{D['need_g'][1]} g "
        f"(30-50 um) -> dose factor {D['dose_factor'][1]}-{D['dose_factor'][0]} (rev. A, 1 mm: 6.3-10.5)",
        f"  {D['doses_per_fill']} doses ({D['g_per_fill']} g) per fill; {D['time_per_dose_s']} s per dose at 1 mm/s", "",
        f"Chip carrier on three M4 x {pitch} screws ({C['span_mm'][0]:g} x {C['span_mm'][1]:g} mm triangle)",
        f"  height: {C['um_per_10deg_turn']} um per 10 deg of screw turn; free travel {C['free_drop_mm']} mm below the "
        "nominal setting",
        f"  tilt: up to {C['tilt_max_deg']} deg about either axis (high edge at the nominal height, the low edge of "
        f"the carrier clear of the seat floor); "
        f"{C['tilt_res_arcsec']} arcsec per 10 deg of screw turn",
        "  set on the bench with a dial gauge across deck and chip: chip top 0-50 um below the deck (phase 2 stack-up:"
        " a fixed recess cannot hold this)", "",
        f"Envelope (CAD): {out['envelope']['depth_below_deck']} mm below the deck, r {out['envelope']['r_max_below_skirt']}"
        f" mm below the skirt, no clashes over the stroke"]
    open(os.path.join(ROOT, "results", "revb_sizing.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
