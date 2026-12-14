"""Rev. B lower-plate lift axis: open-loop vs closed-loop (encoder) control over many doses (Sim).

Why closed loop: a stepper inside the build chamber should run at low current to stay cool. At low current a
powder jam (the top of the Janssen band from phase 2) can make the motor lose steps; open loop never notices, so
that dose and every later dose position are short. With the encoder the controller sees the lag, raises the current
for that move and finishes it. The simulation runs 500 doses of 0.25 mm in three set-ups:
  A  open loop, 100 % current          (safe but hot)
  B  open loop, 25 % current           (cool, loses steps on jams)
  C  closed loop, 25 % current, boost to 100 % when the encoder lags by more than 2 full steps

Model (Sim): 5 kHz time steps; the rotor follows the commanded position while the load torque is below the
available pull-out torque; above it the rotor slips every electrical cycle and does not advance (stall). Open
loop does not know; closed loop sees the lag on the encoder, boosts the current and finishes the move. Load torque = (powder force + weight + bushings) x lead / (2 pi eta), from
results/revb_sizing.json. Encoder: 4096 counts/rev. Dose mass = pocket area x real plate travel x bulk density.

ASSUMED (no measurement exists): powder force per dose 1 N (active Janssen) and, in 5 % of doses, a jam force
drawn between 20 and 90 N (up to the passive bound); bulk density scatter +-3 % (1 sigma 1 %); motor losses
scale with current squared, 5.6 W at 100 %.

    uv run python sim/dosing_control.py   -> results/dosing_control.{json,png}
"""
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad.params_revb import POCKET_AREA, REVB as B  # noqa: E402

SZ = json.load(open(os.path.join(ROOT, "results", "revb_sizing.json")))
LEAD = B["screw_lead"] * 1e-3                  # m/rev
ETA = SZ["screw"]["efficiency"]
T_PO = SZ["motor"]["T_pullout_Nm"]
F_OTHER = SZ["loads"]["F_weight"] + SZ["loads"]["F_bushings"]
AREA = POCKET_AREA                             # mm2, the rev. A pocket
RHO = P.POWDER["rho_bulk"] * 1e-3              # g/mm3
FULL = LEAD / 200                              # m per full step
USTEP = FULL / 16
CNT = LEAD / 4096
DT = 2e-4
V, ACC = 1e-3, 20e-3                           # m/s, m/s2
STEP_MM = 0.25
P_FULL_W = 5.6


def profile(dist):
    """trapezoid position command (m) for a move of dist."""
    ta = V / ACC; da = 0.5 * ACC * ta ** 2
    if 2 * da > dist:
        ta = math.sqrt(dist / ACC); tc = 0.0; vmax = ACC * ta
    else:
        tc = (dist - 2 * da) / V; vmax = V
    T = 2 * ta + tc
    t = np.arange(0, T + DT, DT)
    x = np.where(t < ta, 0.5 * ACC * t ** 2,
                 np.where(t < ta + tc, 0.5 * ACC * ta ** 2 + vmax * (t - ta),
                          dist - 0.5 * ACC * np.clip(T - t, 0, None) ** 2))
    return np.minimum(x, dist)


def torque(F):
    return (F + F_OTHER) * LEAD / (2 * math.pi * ETA)


def do_dose(F, current, closed, trace=False):
    """one dose of STEP_MM against a powder force F (N). Returns the real travel (m), slip flag, boost flag, trace."""
    cmd = profile(STEP_MM * 1e-3)
    target = cmd[-1]
    true = 0.0; cur = current; boosted = False; stalled = False; tr = []
    k = 0
    while True:
        c = cmd[min(k, len(cmd) - 1)]
        ok = torque(F) <= cur * T_PO
        if not ok:
            stalled = True                        # overloaded: the rotor slips cycle after cycle and does not advance
        if k < len(cmd):
            if ok:
                true = min(c, true + 1.5 * V * DT) if closed else (c if not stalled else true)
        elif closed and ok:
            true = min(target, true + V * DT)    # follow-up move to the target the encoder has not reached yet
        enc = math.floor(true / CNT + 1e-9) * CNT
        if closed and not boosted and c - enc > 2 * FULL:
            cur = 1.0; boosted = True             # lag seen on the encoder: boost the current
        if trace:
            tr.append((k * DT, c * 1e3, true * 1e3))
        k += 1
        if k >= len(cmd) and (not closed or target - enc <= CNT or k > 20 * len(cmd)):
            break
    return true, stalled, boosted, tr


def run(case, n=500, seed=3):
    rng = np.random.default_rng(seed)
    current, closed = case
    out = []
    for i in range(n):
        F = 1.0 if rng.random() > 0.05 else rng.uniform(20, 90)
        rho = RHO * (1 + np.clip(rng.normal(0, 0.01), -0.03, 0.03))
        travel, stalled, boosted, _ = do_dose(F, current, closed)
        travel *= 1e3
        out.append(dict(F=F, travel_mm=travel, mass_g=AREA * travel * rho, slips=int(stalled), boosted=boosted))
    return out


def stats(rows):
    m = np.array([r["mass_g"] for r in rows]); nom = AREA * STEP_MM * RHO
    err = 100 * (m - nom) / nom
    return dict(dose_nominal_g=round(nom, 3), mean_g=round(float(m.mean()), 3), sd_pct=round(float(err.std()), 2),
                worst_short_pct=round(float(err.min()), 1), doses_short_gt_5pct=int((err < -5).sum()),
                stalls=int(sum(r["slips"] for r in rows)), boosts=int(sum(r["boosted"] for r in rows)),
                travel_missing_mm=round(float(len(rows) * STEP_MM - sum(r["travel_mm"] for r in rows)), 3),
                jams=int(sum(r["F"] > 10 for r in rows)))


def main():
    cases = {"A open loop, 100 % current": (1.0, False), "B open loop, 25 % current": (0.25, False),
             "C closed loop, 25 % current + boost": (0.25, True)}
    res = dict(label="Sim", assumed="powder force 1 N, 5 % jams 20-90 N; bulk density +-3 %; losses ~ current^2",
               cases={}, power_W={})
    runs = {}
    for name, c in cases.items():
        rows = run(c); runs[name] = rows
        res["cases"][name] = stats(rows)
        boost_share = res["cases"][name]["boosts"] / len(rows)
        res["power_W"][name] = round(P_FULL_W * (c[0] ** 2 * (1 - boost_share) + boost_share), 2)
        print(name, res["cases"][name], res["power_W"][name], "W")
    json.dump(res, open(os.path.join(ROOT, "results", "dosing_control.json"), "w"), indent=1)

    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
    F_jam = 70.0
    for (name, c), ls in zip(cases.items(), ("-", "--", ":")):
        _, _, _, tr = do_dose(F_jam, c[0], c[1], trace=True)
        tr = np.array(tr)
        axs[0].plot(tr[:, 0], tr[:, 2], "k" + ls, lw=1.3, label=name)
    axs[0].plot(tr[:, 0], tr[:, 1], color="0.7", lw=0.8, label="command")
    axs[0].set_xlabel("time (s)"); axs[0].set_ylabel("lower-plate travel (mm)"); axs[0].legend(fontsize=6.5, frameon=False)
    axs[0].set_title("one 0.25 mm dose against a 70 N jam", fontsize=9)
    for (name, rows), col in zip(runs.items(), ("0.15", "0.55", "0.8")):
        pos = np.cumsum([r["travel_mm"] for r in rows])
        axs[1].plot(np.arange(1, len(rows) + 1) * STEP_MM - pos, color=col, lw=1.4, label=name)
    axs[1].set_xlabel("dose number (0.25 mm each)"); axs[1].set_ylabel("travel missing (mm)")
    axs[1].set_title("lost travel accumulates in open loop", fontsize=9); axs[1].legend(fontsize=6.5, frameon=False)
    nom = AREA * STEP_MM * RHO
    for (name, rows), col in zip(runs.items(), ("0.15", "0.55", "0.8")):
        e = [100 * (r["mass_g"] - nom) / nom for r in rows]
        axs[2].hist(e, bins=np.arange(-104, 6, 2), color=col, alpha=0.8, label=name)
    axs[2].set_yscale("log"); axs[2].set_xlabel("dose mass error (%)"); axs[2].set_ylabel("doses")
    axs[2].set_title("500 doses (bulk density ±3 % in all)", fontsize=9); axs[2].legend(fontsize=6.5, frameon=False)
    for a in axs:
        a.grid(alpha=0.3, lw=0.4)
    fig.suptitle("Rev. B lift axis: open loop vs closed loop (Sim; jam forces ASSUMED)", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "dosing_control.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
