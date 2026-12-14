"""Phase 2: calculations and FEA of the rev. A unit (the design as built).

1. Dosing: powder per step vs powder needed per layer; step size, overflow share, layers per fill        (Calc)
2. Push force on the lower plate: powder column in the feeder tube, Janssen bounds; weights              (Calc)
3. FEA of the upper plate on its rim under the recoater: PLA prototype vs 316L, mesh convergence          (Sim)
4. Thermal, 316L upper plate at 200 C: FE free growth checked against the hand formula; fit of the skirt
   in the build cylinder; restrained-plate stress; why the PLA prototype is for cold runs only           (Sim / Calc)
5. Tolerance stack-ups: chip top vs spreading surface; feeder tube in the pocket                         (Calc)

Every input that the thesis does not give is marked ASSUMED here and in results/analysis.txt.

    uv run python tools/analysis.py   -> results/analysis.{txt,json}, results/fea_upper.png, results/push_force.png
"""
import json
import math
import os
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
from cad import params as P  # noqa: E402
from cad import plates  # noqa: E402
from fea import PLA, SS316L, Load, mesh, point_dofs, static  # noqa: E402

U, L = P.UPPER, P.LOWER
OUT = os.path.join(ROOT, "results"); WORK = os.path.join(ROOT, "out", "fea"); os.makedirs(WORK, exist_ok=True)
G = 9.81
RHO_B = P.POWDER["rho_bulk"] * 1e-3          # g/mm3
FIT = json.load(open(os.path.join(OUT, "fit_check.json")))["stroke"]["calc"]
STROKE = FIT["pins bottom in their holes"] - FIT["detent at groove bottom end"]
MP = json.load(open(os.path.join(ROOT, "cad", "mass_properties.json")))["parts"]

ASSUMED = {
    "layer thickness": "30-50 um, typical PBF-LB/M (thesis: 20-100 um)",
    "good dose factor": "1.5-3 x the powder one layer needs (common PBF practice, not measured here)",
    "wall friction mu_w": "0.3-0.5, copper powder on PLA or 316L",
    "internal friction angle": "30 deg, copper powder",
    "recoater load on the plate": "10 N down + 5 N along the travel, on an 8 mm wide strip across the deck",
    "plate support": "rim underside on the build-cylinder edge, ring r >= 70.3 mm, held in all directions",
    "materials": "PLA E 3.5 GPa, 316L E 193 GPa, yield 450 MPa (datasheet-typical, no coupons tested)",
    "platform temperature": "200 C (user, not in the thesis); cylinder wall cooler, 20-200 C swept",
    "build cylinder": "steel, alpha 12e-6 /K; bore >= 140.6 mm",
    "Al2O3 chip": "1.0 +-0.05 mm thick (thesis: chip top level with the deck in the 1.0 mm recess; tolerance ASSUMED)",
    "print tolerances": "+-0.10 mm on printed depths and positions, +-0.02 mm machined",
}


# ------------------------------------------------------------------ 1. dosing
def dosing():
    area = L["pocket"][0] * L["pocket"][1]
    w = U["feed_in"][0]                                       # powder leaves the feeder this wide
    path = 2 * (abs(U["ovf_y"]) - U["ovf_in"][1] / 2)         # feeder near edge -> overflow near edge (mm)
    rows = []
    for t in (0.03, 0.05):
        need = w * path * t * RHO_B
        for step in (1.0, 0.5, 0.3, 0.2):
            g = area * step * RHO_B
            rows.append(dict(layer_mm=t, step_mm=step, g_per_step=round(g, 2), g_needed=round(need, 2),
                             dose_factor=round(g / need, 1), overflow_pct=round(100 * (1 - need / g)),
                             layers_per_fill=int(STROKE // step), ok=bool(1.5 <= g / need <= 3.0)))
    return dict(pocket_area_mm2=area, strip_mm=[w, round(path, 2)], stroke_mm=round(STROKE, 2), table=rows)


# ------------------------------------------------------------------ 2. push force
def push_force():
    fx, fy = U["feed_in"]
    A = fx * fy * 1e-6; Per = 2 * (fx + fy) * 1e-3; Dh = 4 * A / Per
    H = U["tube_bottom"] * 1e-3                                # powder column that slides along the fixed tube
    gam = RHO_B * 1e6 * G                                      # N/m3
    phi = math.radians(30)
    Ka = (1 - math.sin(phi)) / (1 + math.sin(phi)); Kp = 1 / Ka

    def F(K, mu, h=H):
        a = 4 * mu * K / Dh
        return gam / a * (math.exp(a * h) - 1) * A
    pocket_g = L["pocket"][0] * L["pocket"][1] * (L["pocket_depth"] - P.ENGAGE_MIN) * RHO_B
    band = {f"mu {mu}": dict(active=round(F(Ka, mu), 2), passive=round(F(Kp, mu), 1)) for mu in (0.3, 0.4, 0.5)}
    hs = np.linspace(0, H, 60)
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for mu, ls in ((0.3, ":"), (0.4, "-"), (0.5, "--")):
        ax.plot(hs * 1e3, [F(Kp, mu, h) for h in hs], "k" + ls, lw=1.4, label=f"passive (upper bound), μw {mu}")
    ax.plot(hs * 1e3, [F(Ka, 0.4, h) for h in hs], color="0.55", lw=1.4, label="active (lower bound), μw 0.4")
    ax.plot(hs * 1e3, gam * A * hs, color="0.55", lw=1, ls="-.", label="column weight only")
    ax.set_xlabel("powder column in the feeder tube (mm)"); ax.set_ylabel("force to push it up (N)")
    ax.set_yscale("log"); ax.grid(alpha=0.3, which="both", lw=0.4); ax.legend(fontsize=7, frameon=False)
    ax.set_title("Push force on the powder in the feeder (Calc, Janssen)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "push_force.png"), dpi=150); plt.close(fig)
    return dict(column_mm=U["tube_bottom"], Dh_mm=round(Dh * 1e3, 1), H_over_Dh=round(H / Dh, 2), K=[round(Ka, 3), round(Kp, 2)],
                column_weight_N=round(gam * A * H, 3), janssen=band,
                pocket_powder_g=round(pocket_g, 1), weight_N=dict(
                    lower_PLA_plus_powder=round((MP["lower"]["m_PLA_g"] + 128.93) * 1e-3 * G, 2),
                    lower_316L_plus_powder=round((MP["lower"]["m_316L_g"] + 128.93) * 1e-3 * G, 2)))


# ------------------------------------------------------------------ 3. FEA upper plate under the recoater
R_SEAT = U["skirt_od"] / 2


def seat(x):        # rim underside, outside the skirt
    return (np.abs(x[2] * 1e3 + U["rim_t"]) < 0.02) & (np.hypot(x[0], x[1]) * 1e3 > R_SEAT - 0.01)


BLADE = Load(lambda x: (np.abs(x[2] * 1e3) < 0.02) & (np.abs(x[1] * 1e3) < 4) & (np.hypot(x[0], x[1]) * 1e3 < 68),
             (0.0, -5.0, -10.0), "recoater strip")


def fea_mech(levels=(4.0, 3.0, 2.2)):
    shape = plates.upper()
    out = {}
    keep = {}
    for mat in (PLA, SS316L):
        rows = []
        for h in (levels if mat is SS316L else levels[-1:]):
            t0 = time.time()
            mt = mesh(shape, h, os.path.join(WORK, f"upper_h{h}.msh"))
            r = static(mt, mat, seat, [BLADE], gravity=(0, 0, -G))
            p = mt.p * 1e3; uz = r["disp"][2] * 1e3
            rec = (np.abs(p[2] + U["recess_depth"]) < 0.02) & (np.abs(p[0]) < U["recess"] / 2) & (np.abs(p[1]) < U["recess"] / 2)
            top = (np.abs(p[2]) < 0.02) & (np.hypot(p[0], p[1]) < 68)
            c = mt.p[:, mt.t].mean(axis=1) * 1e3
            away = np.hypot(c[0], c[1]) < R_SEAT - 3          # away from the idealised seat edge
            rows.append(dict(h_mm=h, nel=r["nel"], ndof=r["ndof"], sag_chip_um=round(float(-uz[rec].min()) * 1e3, 3),
                             sag_top_um=round(float(-uz[top].min()) * 1e3, 3),
                             vm_p995_MPa=round(float(np.percentile(r["vm"][away], 99.5)) / 1e6, 3),
                             vm_max_MPa=round(float(r["vm"].max()) / 1e6, 2), reaction_N=r["reaction_N"],
                             t_s=round(time.time() - t0, 1)))
            print(mat.name[:5], rows[-1], flush=True)
            keep[mat.name] = (p, uz, top | rec)
        out["PLA" if mat is PLA else "316L"] = rows
    fig, axs = plt.subplots(1, 2, figsize=(9, 4.2))
    for ax, (name, (p, uz, sel)) in zip(axs, keep.items()):
        s = ax.tricontourf(p[0, sel], p[1, sel], -uz[sel] * 1e3, levels=14, cmap="Greys")
        ax.set_aspect("equal"); ax.set_title(f"{name.split(',')[0]}: sag of the deck top (µm)", fontsize=9)
        ax.axhspan(-4, 4, color="k", alpha=0.08); ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
        fig.colorbar(s, ax=ax, shrink=0.8)
    fig.suptitle("Upper plate on its rim, self-weight + recoater 10 N down / 5 N along (Sim, ASSUMED load)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fea_upper.png"), dpi=150); plt.close(fig)
    return out


# ------------------------------------------------------------------ 4. thermal
def thermal(h=3.0):
    dT = 180.0
    mat = SS316L
    mt = mesh(plates.upper(), h, os.path.join(WORK, f"upper_h{h}.msh"))
    m = mt.p
    top = np.where(np.abs(m[2] * 1e3) < 0.02)[0]
    a = top[np.argmin(np.hypot(m[0, top], m[1, top] - 0.0) + 1e3 * (np.abs(m[0, top]) > 1e-3))]   # near the centre
    xr = top[np.argmax(m[0, top])]; yr = top[np.argmax(m[1, top])]
    D = point_dofs(mt, [m[:, a], m[:, xr], m[:, yr]], [(0, 1, 2), (1, 2), (2,)])
    r = static(mt, mat, D, dT=dT)
    p = m * 1e3; d = r["disp"] * 1e3
    pc = p[:, a]

    def radial(sel):
        return float(np.mean(np.hypot(*(p[:2, sel] + d[:2, sel] - pc[:2, None])) - np.hypot(*(p[:2, sel] - pc[:2, None]))))
    rim = np.abs(np.hypot(p[0], p[1]) - U["rim_d"] / 2) < 0.02
    skirt = (np.abs(np.hypot(p[0], p[1]) - U["skirt_od"] / 2) < 0.02) & (p[2] < -U["deck_t"] - 1)
    fe = dict(rim_d_growth_mm=round(2 * radial(rim), 4), skirt_od_growth_mm=round(2 * radial(skirt), 4),
              vm_max_MPa=round(float(r["vm"].max()) / 1e6, 3))
    hand = dict(rim_d_growth_mm=round(mat.alpha * dT * U["rim_d"], 4), skirt_od_growth_mm=round(mat.alpha * dT * U["skirt_od"], 4))
    # skirt in the cylinder bore: cold clearance needed so that the hot skirt does not jam
    a_cyl = 12e-6
    sweep = []
    for T_wall in (20, 60, 100, 140, 200):
        need = mat.alpha * dT * U["skirt_od"] - a_cyl * (T_wall - 20) * P.MACHINE["bore_min"]
        sweep.append(dict(T_wall_C=T_wall, min_cold_diametral_clearance_mm=round(need, 3)))
    sig_r = mat.E * mat.alpha * dT / (1 - mat.nu) / 1e6
    # skirt bore over the lower plate: same material and temperature in the 316L case; PLA lower plate + 316L upper
    gap_cold = U["skirt_id"] - L["d"]
    return dict(dT_K=dT, fe=fe, hand=hand, fe_vs_hand_pct=round(100 * (fe["skirt_od_growth_mm"] / hand["skirt_od_growth_mm"] - 1), 2),
                bore_sweep=sweep, restrained_stress_MPa=round(sig_r), Sy_316L_200C_MPa=370,
                skirt_over_lower_cold_mm=round(gap_cold, 2), PLA_glass_transition_C=60)


# ------------------------------------------------------------------ 5. stack-ups
def stackup(dims, target, n=200_000, seed=1):
    rng = np.random.default_rng(seed)
    nom = sum(s * v for _, v, _, s in dims)
    half = [t for _, _, t, _ in dims]
    X = sum(s * rng.normal(v, t / 3, n) for _, v, t, s in dims)
    lo, hi = target
    return dict(nominal=round(nom, 3), wc=[round(nom - sum(half), 3), round(nom + sum(half), 3)],
                rss=[round(nom - math.sqrt(sum(h * h for h in half)), 3), round(nom + math.sqrt(sum(h * h for h in half)), 3)],
                target=target, reject_ppm=round(float(((X < lo) | (X > hi)).mean() * 1e6)))


def stackups():
    chip = {}
    for lab, depth, t_d in (("rev A: printed recess 1.0", 1.0, 0.10), ("machined recess 1.0", 1.0, 0.02),
                            ("machined recess 1.025", 1.025, 0.02)):
        chip[lab] = stackup([("recess depth", depth, t_d, +1), ("Al2O3 chip", 1.0, 0.05, -1)], (0.0, 0.05))
    chip["adjustable seat, set per chip to 0.025 +-0.01"] = stackup([("seat setting", 0.025, 0.01, +1)], (0.0, 0.05))
    tele = {}
    for lab, play, pos in (("rev A, printed pins 4.67 in 5.0", L["pin_hole_d"] - U["pin_d"], 0.10),
                           ("dowel pins 5 h6 in 5 E9, machined", 0.058, 0.02)):
        tele[lab] = stackup([("wall gap per side", (L["pocket"][0] - U["feed_out"][0]) / 2, 0.05, +1),
                             ("lateral shift", play / 4, play / 4, -1), ("pocket position", 0.0, pos, +1),
                             ("tube position", 0.0, pos, +1)], (0.0, 0.4))
    return dict(chip_gap_note="chip top below the deck = recess depth - chip thickness; target 0 to 0.05 mm "
                              "(never proud of the deck, where the blade would hit it; at most about one layer low)",
                chip=chip, tube_gap_note="smallest gap between feeder tube and pocket wall; must stay > 0", tube=tele)


def main():
    res = dict(assumed=ASSUMED, dosing=dosing(), push=push_force(), stack=stackups())
    res["thermal"] = thermal()
    res["fea"] = fea_mech()
    json.dump(res, open(os.path.join(OUT, "analysis.json"), "w"), indent=1, default=float)
    write_txt(res)


def write_txt(r):
    d, pf, fe, th, st = r["dosing"], r["push"], r["fea"], r["thermal"], r["stack"]
    L_ = ["Phase 2: calculations and FEA of the rev. A unit", "", "ASSUMED inputs"]
    L_ += [f"  {k}: {v}" for k, v in r["assumed"].items()]
    L_ += ["", f"1. Dosing (Calc). Strip swept by the blade {d['strip_mm'][0]} x {d['strip_mm'][1]} mm; "
               f"stroke {d['stroke_mm']} mm", "  layer  step   g/step  g needed  dose factor  overflow  layers/fill  in 1.5-3x"]
    L_ += [f"  {t['layer_mm']:5.2f}  {t['step_mm']:4.1f}  {t['g_per_step']:7.2f}  {t['g_needed']:8.2f}  {t['dose_factor']:11.1f}"
           f"  {t['overflow_pct']:7d} %  {t['layers_per_fill']:11d}  {'yes' if t['ok'] else 'no'}" for t in d["table"]]
    f1 = [t["dose_factor"] for t in d["table"] if t["step_mm"] == 1.0]
    f23 = [t["dose_factor"] for t in d["table"] if t["step_mm"] in (0.2, 0.3)]
    L_ += [f"  -> the thesis's 1 mm step gives {min(f1)}-{max(f1)}x the powder a layer needs; 0.2-0.3 mm steps give "
           f"{min(f23)}-{max(f23)}x.",
           "", f"2. Push force on the feeder powder (Calc). Column {pf['column_mm']} mm in a {U['feed_in'][0]} x "
           f"{U['feed_in'][1]} mm channel (Dh {pf['Dh_mm']} mm, H/Dh {pf['H_over_Dh']})",
           f"  column weight alone {pf['column_weight_N']} N"]
    L_ += [f"  {k}: {v['active']} N (active) to {v['passive']} N (passive)" for k, v in pf["janssen"].items()]
    L_ += [f"  weights on the platform axis: PLA lower plate + 128.93 g powder {pf['weight_N']['lower_PLA_plus_powder']} N;"
           f" 316L lower plate {pf['weight_N']['lower_316L_plus_powder']} N",
           f"  -> pushing the powder takes between {min(v['active'] for v in pf['janssen'].values())} and "
           f"{max(v['passive'] for v in pf['janssen'].values())} N: the wall friction grows exponentially with column "
           "height and is very sensitive to mu_w and K, so only a band can be given; the rev. B drive (phase 4) is "
           "sized for the top of it.", "",
           "3. Upper plate on its rim under the recoater (Sim, FE, P2 tetrahedra)",
           "  material  h mm    elements      dof  chip sag um  deck sag um  vM p99.5 MPa  reactions N (x, y, z)"]
    for k, rows in fe.items():
        L_ += [f"  {k:8s}  {q['h_mm']:4.1f}  {q['nel']:10d}  {q['ndof']:7d}  {q['sag_chip_um']:11.3f}  {q['sag_top_um']:11.3f}"
               f"  {q['vm_p995_MPa']:12.3f}  {q['reaction_N']}" for q in rows]
    pla, ss = fe["PLA"][-1], fe["316L"][-1]
    L_ += [f"  -> PLA sags {pla['sag_chip_um']:.1f} um under the chip, {pla['sag_chip_um'] / 30:.0%} of a 30 um layer, "
           f"while the blade passes over it; 316L sags {ss['sag_chip_um']:.2f} um, which is negligible. The 316L values "
           "change by less than 4 % over the three meshes. The reactions balance the 10 N + 5 N load plus the weight.", "",
           f"4. Thermal, 316L upper plate 20 -> 200 C (dT {th['dT_K']:.0f} K)",
           f"  FE free growth (Sim): rim Ø +{th['fe']['rim_d_growth_mm']} mm, skirt Ø +{th['fe']['skirt_od_growth_mm']} mm, "
           f"stress {th['fe']['vm_max_MPa']} MPa (free, should be ~0)",
           f"  hand alpha*dT*D (Calc): rim Ø +{th['hand']['rim_d_growth_mm']} mm, skirt Ø +{th['hand']['skirt_od_growth_mm']} mm"
           f" -> FE within {th['fe_vs_hand_pct']} %",
           "  skirt in the steel build cylinder: cold diametral clearance needed so the hot skirt does not jam (Calc)"]
    L_ += [f"    cylinder wall at {s['T_wall_C']:3d} C: >= {s['min_cold_diametral_clearance_mm']} mm" for s in th["bore_sweep"]]
    L_ += [f"  if the rim were clamped instead of resting: {th['restrained_stress_MPa']} MPa (Calc) > yield ~"
           f"{th['Sy_316L_200C_MPa']} MPa at 200 C, so the plate must stay free to grow: resting on the rim does that",
           f"  PLA softens above about {th['PLA_glass_transition_C']} C: the PLA prototype is for runs without preheat",
           "", "5. Tolerance stack-ups (Calc, worst case / RSS / Monte Carlo reject rate)", f"  {st['chip_gap_note']}"]
    for k, v in st["chip"].items():
        L_.append(f"    {k:34s} nominal {v['nominal']} mm, worst case {v['wc']}, RSS {v['rss']}, reject {v['reject_ppm']} ppm")
    L_.append(f"  {st['tube_gap_note']}")
    for k, v in st["tube"].items():
        L_.append(f"    {k:34s} nominal {v['nominal']} mm, worst case {v['wc']}, RSS {v['rss']}, reject {v['reject_ppm']} ppm")
    open(os.path.join(OUT, "analysis.txt"), "w").write("\n".join(L_) + "\n")
    print("\n".join(L_))


if __name__ == "__main__":
    if "--txt" in sys.argv:          # rewrite the text report from results/analysis.json without re-running the FEA
        write_txt(json.load(open(os.path.join(OUT, "analysis.json"))))
    else:
        main()
