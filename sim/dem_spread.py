"""3D DEM of the recoater spreading copper powder from the feeder over the upper plate (rev. A, as tested).

What it models (geometry from cad/params.py, mm, upper-plate frame: deck top z = 0, blade travels along -y)
  deck       flat top face out to the rim (Ø150.5), with the feeder and overflow openings; the chip sits level
             with the deck (thesis), so it is part of the deck here
  feeder     41.1 x 15.1 mm channel with walls; its floor (the powder pushed by the lower plate) rises 1 mm per dose
  overflow   48.1 x 15.1 mm opening; powder that falls below its box bottom (12.7 mm) is counted in the overflow
  blade      straight blade across the full plate, a gap above the deck, moving at a constant speed
  loss       powder that falls off the rim of the plate

Coarse graining (ASSUMED, stated in the results): the real copper powder is about 15-45 um; here the grains are
0.8-1.2 mm so that one dose (3.79 g, the real mass per 1 mm step) is a few thousand grains. The blade gap is scaled
with the grains (1.5 x d50). So each stroke lays down a far thicker layer than the real one and a dose runs out
sooner: the simulation needs more strokes than the test to cover the same length. What the comparison uses is the
fan's sideways spread, which is set by the heap's angle of repose rather than the layer thickness.

Contact model: linear spring-dashpot normal force, viscous-regularised Coulomb friction, constant rolling
resistance and, optionally, cohesion: a constant pull-off force (Bond number x the weight of a d50 grain) in contact,
fading to zero over 0.02 d50 of separation; cohesion also raises the friction and rolling limits. Default: no
cohesion. Parameters in PAR (ASSUMED, typical for coarse-grained metal powder).
Cohesion scale (ASSUMED): van der Waals between 15-45 um copper grains with surface roughness gives a Bond number of
about 30-600; keeping the bulk strength (force / d^2) when the grains are ~33x larger divides it by ~33, so Bo ~ 1-18
for the coarse grains.

    uv run python sim/dem_spread.py [--mur 0.1] [--bond 0] [--strokes 10] [--tag base]
        -> results/dem/<tag>.json, results/dem/<tag>_frames.npz
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
from numba import njit, prange

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402

U = P.UPPER
MM = 1e-3
PAR = dict(d_min=0.8, d_max=1.2, rho=8960.0, kn=200.0, e=0.3, mu=0.5, mu_wall=0.4, mur=0.1, bond=0.0,
           gap_d50=1.5, v_blade=0.10, v_piston=0.010, dose_mm=1.0, column_mm=24.0)

R_RIM = U["rim_d"] / 2 * MM
FEED = (U["feed_in"][0] / 2 * MM, U["feed_y"] * MM, U["feed_in"][1] / 2 * MM)        # half-x, centre y, half-y
OVF = (U["ovf_in"][0] / 2 * MM, U["ovf_y"] * MM, U["ovf_in"][1] / 2 * MM)
WALL_T = 2.0 * MM


def boxes():
    """Static walls as axis-aligned boxes (xlo, xhi, ylo, yhi, zlo, zhi), metres: the feeder and overflow walls
    below the deck. Their tops at z = 0 give the openings their edges."""
    B = []
    for (hx, yc, hy), zb in ((FEED, -U["tube_bottom"] * MM), (OVF, -U["ovf_bottom"] * MM)):
        B += [(-hx - WALL_T, -hx, yc - hy - WALL_T, yc + hy + WALL_T, zb, 0.0),
              (hx, hx + WALL_T, yc - hy - WALL_T, yc + hy + WALL_T, zb, 0.0),
              (-hx, hx, yc - hy - WALL_T, yc - hy, zb, 0.0),
              (-hx, hx, yc + hy, yc + hy + WALL_T, zb, 0.0)]
    return np.array(B)


@njit(cache=True)
def in_hole(x, y, F, O):
    if abs(x) < F[0] and abs(y - F[1]) < F[2]:
        return True
    if abs(x) < O[0] and abs(y - O[1]) < O[2]:
        return True
    return False


@njit(cache=True)
def box_contact(px, py, pz, b):
    qx = min(max(px, b[0]), b[1]); qy = min(max(py, b[2]), b[3]); qz = min(max(pz, b[4]), b[5])
    return px - qx, py - qy, pz - qz


@njit(cache=True)
def wall_force(i, dx, dy, dz, r, vx, vy, vz, wx, wy, wz, m, wvx, wvy, wvz, kn, gn, mu, mur, F, T):
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    ov = r - d
    if ov <= 0.0 or d == 0.0:
        return 0.0
    nx, ny, nz = dx / d, dy / d, dz / d
    # contact point velocity relative to the wall: v + w x (-r n) - v_wall
    cvx = vx + (wy * (-r * nz) - wz * (-r * ny)) - wvx
    cvy = vy + (wz * (-r * nx) - wx * (-r * nz)) - wvy
    cvz = vz + (wx * (-r * ny) - wy * (-r * nx)) - wvz
    vn = cvx * nx + cvy * ny + cvz * nz
    fn = kn * ov - gn * math.sqrt(m) * vn
    if fn < 0.0:
        fn = 0.0
    tvx, tvy, tvz = cvx - vn * nx, cvy - vn * ny, cvz - vn * nz
    vt = math.sqrt(tvx * tvx + tvy * tvy + tvz * tvz)
    fx, fy, fz = fn * nx, fn * ny, fn * nz
    if vt > 1e-12:
        ft = min(2.0 * gn * math.sqrt(m) * vt, mu * fn)
        ftx, fty, ftz = -ft * tvx / vt, -ft * tvy / vt, -ft * tvz / vt
        fx += ftx; fy += fty; fz += ftz
        # torque = (-r n) x ft
        T[i, 0] += -r * (ny * ftz - nz * fty); T[i, 1] += -r * (nz * ftx - nx * ftz); T[i, 2] += -r * (nx * fty - ny * ftx)
    w = math.sqrt(wx * wx + wy * wy + wz * wz)
    if w > 1e-9:
        tr = mur * fn * r
        T[i, 0] -= tr * wx / w; T[i, 1] -= tr * wy / w; T[i, 2] -= tr * wz / w
    F[i, 0] += fx; F[i, 1] += fy; F[i, 2] += fz
    return ov


@njit(parallel=True, cache=True)
def forces(X, V, W, R, M, alive, B, F_, O_, zp, vzp, blade, vb, kn, gn, mu, muw, mur, coh, dc, cs, lo, nc, start, order, cell,
           F, T):
    n = X.shape[0]
    ovmax = np.zeros(n)
    bb = np.array([-0.08, 0.08, blade[0], blade[0] + 0.003, blade[1], 0.05])   # blade: front face at y = blade[0]
    for i in prange(n):
        F[i, 0] = 0.0; F[i, 1] = 0.0; F[i, 2] = -9.81 * M[i]
        T[i, 0] = 0.0; T[i, 1] = 0.0; T[i, 2] = 0.0
        if not alive[i]:
            continue
        xi, yi, zi = X[i, 0], X[i, 1], X[i, 2]
        cx = int((xi - lo[0]) / cs); cy = int((yi - lo[1]) / cs); cz = int((zi - lo[2]) / cs)
        for ax in range(cx - 1, cx + 2):
            if ax < 0 or ax >= nc[0]:
                continue
            for ay in range(cy - 1, cy + 2):
                if ay < 0 or ay >= nc[1]:
                    continue
                for az in range(cz - 1, cz + 2):
                    if az < 0 or az >= nc[2]:
                        continue
                    c = ax + nc[0] * (ay + nc[1] * az)
                    for k in range(start[c], start[c + 1]):
                        j = order[k]
                        if j == i or not alive[j]:
                            continue
                        dx = X[j, 0] - xi; dy = X[j, 1] - yi; dz = X[j, 2] - zi
                        d = math.sqrt(dx * dx + dy * dy + dz * dz)
                        ov = R[i] + R[j] - d
                        if ov <= -dc or d == 0.0 or (ov <= 0.0 and coh == 0.0):
                            continue
                        nx, ny, nz = dx / d, dy / d, dz / d
                        if ov <= 0.0:                  # cohesion only, fading to zero over dc of separation
                            fc = coh * (1.0 + ov / dc)
                            F[i, 0] += fc * nx; F[i, 1] += fc * ny; F[i, 2] += fc * nz
                            continue
                        F[i, 0] += coh * nx; F[i, 1] += coh * ny; F[i, 2] += coh * nz      # constant pull-off in contact
                        # contact-point velocity of j relative to i
                        rvx = V[j, 0] - V[i, 0] + (W[j, 1] * (-R[j] * nz) - W[j, 2] * (-R[j] * ny)) - (W[i, 1] * (R[i] * nz) - W[i, 2] * (R[i] * ny))
                        rvy = V[j, 1] - V[i, 1] + (W[j, 2] * (-R[j] * nx) - W[j, 0] * (-R[j] * nz)) - (W[i, 2] * (R[i] * nx) - W[i, 0] * (R[i] * nz))
                        rvz = V[j, 2] - V[i, 2] + (W[j, 0] * (-R[j] * ny) - W[j, 1] * (-R[j] * nx)) - (W[i, 0] * (R[i] * ny) - W[i, 1] * (R[i] * nx))
                        vn = rvx * nx + rvy * ny + rvz * nz
                        meff = M[i] * M[j] / (M[i] + M[j])
                        fn = kn * ov - gn * math.sqrt(meff) * vn
                        if fn < 0.0:
                            fn = 0.0
                        F[i, 0] -= fn * nx; F[i, 1] -= fn * ny; F[i, 2] -= fn * nz
                        tvx, tvy, tvz = rvx - vn * nx, rvy - vn * ny, rvz - vn * nz
                        vt = math.sqrt(tvx * tvx + tvy * tvy + tvz * tvz)
                        if vt > 1e-12:
                            ft = min(2.0 * gn * math.sqrt(meff) * vt, mu * (fn + coh))
                            ftx, fty, ftz = ft * tvx / vt, ft * tvy / vt, ft * tvz / vt     # on i, along the slip of j
                            F[i, 0] += ftx; F[i, 1] += fty; F[i, 2] += ftz
                            T[i, 0] += R[i] * (ny * ftz - nz * fty); T[i, 1] += R[i] * (nz * ftx - nx * ftz)
                            T[i, 2] += R[i] * (nx * fty - ny * ftx)
                        wrx, wry, wrz = W[i, 0] - W[j, 0], W[i, 1] - W[j, 1], W[i, 2] - W[j, 2]
                        wr = math.sqrt(wrx * wrx + wry * wry + wrz * wrz)
                        if wr > 1e-9:
                            tr = mur * (fn + coh) * R[i] * R[j] / (R[i] + R[j])
                            T[i, 0] -= tr * wrx / wr; T[i, 1] -= tr * wry / wr; T[i, 2] -= tr * wrz / wr
                        if ov > ovmax[i]:
                            ovmax[i] = ov
        r = R[i]
        # deck top (z = 0) where there is no opening and inside the rim
        if zi < r and zi > -r and math.sqrt(xi * xi + yi * yi) < R_RIM and not in_hole(xi, yi, F_, O_):
            o = wall_force(i, 0.0, 0.0, zi, r, V[i, 0], V[i, 1], V[i, 2], W[i, 0], W[i, 1], W[i, 2], M[i], 0.0, 0.0, 0.0,
                           kn, gn, muw, mur, F, T)
            ovmax[i] = max(ovmax[i], o)
        for b in range(B.shape[0]):
            dx, dy, dz = box_contact(xi, yi, zi, B[b])
            if dx * dx + dy * dy + dz * dz < r * r:
                o = wall_force(i, dx, dy, dz, r, V[i, 0], V[i, 1], V[i, 2], W[i, 0], W[i, 1], W[i, 2], M[i], 0.0, 0.0, 0.0,
                               kn, gn, muw, mur, F, T)
                ovmax[i] = max(ovmax[i], o)
        # feeder floor (piston)
        if abs(xi) < F_[0] and abs(yi - F_[1]) < F_[2] and zi - zp < r:
            o = wall_force(i, 0.0, 0.0, zi - zp, r, V[i, 0], V[i, 1], V[i, 2], W[i, 0], W[i, 1], W[i, 2], M[i], 0.0, 0.0, vzp,
                           kn, gn, muw, mur, F, T)
            ovmax[i] = max(ovmax[i], o)
        dx, dy, dz = box_contact(xi, yi, zi, bb)
        if dx * dx + dy * dy + dz * dz < r * r:
            o = wall_force(i, dx, dy, dz, r, V[i, 0], V[i, 1], V[i, 2], W[i, 0], W[i, 1], W[i, 2], M[i], 0.0, -vb, 0.0,
                           kn, gn, muw, mur, F, T)
            ovmax[i] = max(ovmax[i], o)
    return ovmax.max()




@njit(cache=True)
def build_cells(X, alive, cs, lo, nc, start, order, cell):
    n = X.shape[0]
    ncell = nc[0] * nc[1] * nc[2]
    cnt = np.zeros(ncell + 1, np.int64)
    for i in range(n):
        if not alive[i]:
            cell[i] = ncell
            continue
        cx = min(max(int((X[i, 0] - lo[0]) / cs), 0), nc[0] - 1)
        cy = min(max(int((X[i, 1] - lo[1]) / cs), 0), nc[1] - 1)
        cz = min(max(int((X[i, 2] - lo[2]) / cs), 0), nc[2] - 1)
        c = cx + nc[0] * (cy + nc[1] * cz)
        cell[i] = c; cnt[c] += 1
    start[0] = 0
    for c in range(ncell):
        start[c + 1] = start[c] + cnt[c]
    fill = start[:ncell].copy()
    for i in range(n):
        c = cell[i]
        if c < ncell:
            order[fill[c]] = i; fill[c] += 1


@njit(parallel=True, cache=True)
def integrate(X, V, W, F, T, M, I, alive, dt):
    for i in prange(X.shape[0]):
        if not alive[i]:
            continue
        for k in range(3):
            V[i, k] += F[i, k] / M[i] * dt
            W[i, k] += T[i, k] / I[i] * dt
            X[i, k] += V[i, k] * dt


def run(mur=PAR["mur"], strokes=10, tag="base", seed=1, frames_every=0.05, bond=PAR["bond"]):
    par = dict(PAR, mur=mur, bond=bond)
    rng = np.random.default_rng(seed)
    d50 = (par["d_min"] + par["d_max"]) / 2 * MM
    gap = par["gap_d50"] * d50
    coh = par["bond"] * par["rho"] * math.pi / 6 * d50 ** 3 * 9.81     # pull-off force = Bond number x d50 grain weight
    dc = 0.02 * d50
    hx, yc, hy = FEED
    z0 = -par["column_mm"] * MM
    # fill the feeder channel on a jittered lattice, then settle
    pts = []
    s = par["d_max"] * MM * 1.02
    z = z0 + s / 2
    while z < -s / 2:
        for x in np.arange(-hx + s / 2, hx - s / 2 + 1e-9, s):
            for y in np.arange(yc - hy + s / 2, yc + hy - s / 2 + 1e-9, s):
                pts.append((x + rng.uniform(-0.05, 0.05) * MM, y + rng.uniform(-0.05, 0.05) * MM, z))
        z += s
    X = np.array(pts); n = len(X)
    R = rng.uniform(par["d_min"], par["d_max"], n) * MM / 2
    M = par["rho"] * 4 / 3 * np.pi * R ** 3; I = 0.4 * M * R ** 2
    V = np.zeros_like(X); W = np.zeros_like(X); F = np.zeros_like(X); T = np.zeros_like(X)
    alive = np.ones(n, np.bool_)
    lne = math.log(par["e"])
    gn = 2 * (-lne) / math.sqrt(lne ** 2 + math.pi ** 2) * math.sqrt(par["kn"])
    dt = math.pi * math.sqrt(M.min() / 2 / par["kn"]) / 25
    cs = 2.0 * R.max() + 0.2 * MM
    lo = np.array([-0.085, -0.095, -0.027]); hi = np.array([0.085, 0.065, 0.015])   # feeder floor starts at -24 mm
    nc = np.ceil((hi - lo) / cs).astype(np.int64)
    start = np.zeros(nc.prod() + 2, np.int64); order = np.zeros(n, np.int64); cell = np.zeros(n, np.int64)
    B = boxes(); Fa = np.array(FEED); Oa = np.array(OVF)
    blade_y0, blade_y1 = (U["feed_y"] + U["feed_in"][1] / 2 + 4) * MM, -(R_RIM + 6 * MM)
    t_settle, t_dose = 0.15, par["dose_mm"] * MM / par["v_piston"]
    t_sweep = (blade_y0 - blade_y1) / par["v_blade"]
    state = dict(zp=z0, phase="settle")
    frames, log = [], []
    t = 0.0; ovmax = 0.0; t_wall = time.time()

    nstep = [0]

    def step(zp, vzp, by, vb):
        nonlocal ovmax
        if nstep[0] % 10 == 0:                 # cells padded by 0.2 mm: rebuilt every 10 steps (< 0.1 mm of travel)
            build_cells(X, alive, cs, lo, nc, start, order, cell)
        nstep[0] += 1
        o = forces(X, V, W, R, M, alive, B, Fa, Oa, zp, vzp, np.array([by, gap]), vb, par["kn"], gn, par["mu"],
                   par["mu_wall"], mur, coh, dc, cs, lo, nc, start, order, cell, F, T)
        integrate(X, V, W, F, T, M, I, alive, dt)
        ovmax = max(ovmax, o)

    def classify():
        x, y, z = X[:, 0], X[:, 1], X[:, 2]
        rr = np.hypot(x, y)
        in_ovf = (np.abs(x) < OVF[0]) & (np.abs(y - OVF[1]) < OVF[2]) & (z < -U["ovf_bottom"] * MM)
        lost = (rr > R_RIM) & (z < -2 * MM)
        alive[in_ovf | lost] = False
        return in_ovf, lost

    ovf_mask = np.zeros(n, bool); lost_mask = np.zeros(n, bool)
    last_frame = -1.0

    def snap(label):
        frames.append(dict(t=t, label=label, X=X[alive].astype(np.float32).copy(), R=R[alive].astype(np.float32).copy(),
                           zp=state["zp"], blade=state.get("by", blade_y0)))

    # settle
    t_settle = float(os.environ.get('DEM_SETTLE', t_settle))
    while t < t_settle:
        step(z0, 0.0, blade_y0 + 0.05, 0.0); t += dt
    zp = z0
    top = float(np.max(X[alive, 2] + R[alive]))
    print(f"settled: {n} grains, z {X[:, 2].min() / MM:.2f}..{top / MM:.2f} mm, piston {z0 / MM:.1f} mm, dt {dt:.2e} s", flush=True)
    # first lift the column level with the deck (not counted as a dose)
    # (the loose fill keeps compacting while it is pushed, so lift until the top of the column is at the deck)
    # (done by moving the settled column and the floor up together, which saves a second of simulated pushing)
    inch = alive & (np.abs(X[:, 0]) < FEED[0]) & (np.abs(X[:, 1] - FEED[1]) < FEED[2])
    shift = -float(np.percentile(X[inch, 2] + R[inch], 99.5))
    X[:, 2] += shift; zp += shift
    top = -1.0; k_ = 0
    while top < 0.0:                                   # prime: push until the compacting column is level again
        zp += par["v_piston"] * dt; step(zp, par["v_piston"], blade_y0 + 0.05, 0.0); t += dt; k_ += 1
        if k_ % 100 == 0:
            top = float(np.percentile(X[inch, 2] + R[inch], 99.5))
    tt = 0.0
    while tt < 0.05:                                  # let it come to rest
        step(zp, 0.0, blade_y0 + 0.05, 0.0); t += dt; tt += dt
    print(f"column level with the deck: piston {zp / MM:.2f} mm", flush=True)
    m_feeder0 = float(M[alive & (X[:, 2] < 0)].sum())
    per_stroke = []
    for k in range(strokes):
        state["zp"] = zp
        # dose: lower plate up 1 mm
        tt = 0.0
        while tt < t_dose:
            zp += par["v_piston"] * dt; step(zp, par["v_piston"], blade_y0 + 0.05, 0.0); t += dt; tt += dt
        state["zp"] = zp
        m_above = float(M[alive & (X[:, 2] > 0)].sum())
        print(f"stroke {k + 1}: piston {zp / MM:.2f} mm, column top {float(np.max(X[alive, 2] + R[alive])) / MM:.2f} mm, "
              f"{1e3 * m_above:.2f} g above the deck, alive {int(alive.sum())}, below piston {int((X[alive, 2] < zp).sum())}, zmin {X[alive, 2].min() / MM:.2f}", flush=True)
        # sweep
        tt = 0.0
        while tt < t_sweep:
            by = blade_y0 - par["v_blade"] * tt; state["by"] = by
            step(zp, 0.0, by, par["v_blade"]); t += dt; tt += dt
            if t - last_frame >= frames_every:
                o, l = classify(); ovf_mask |= o; lost_mask |= l
                snap(f"stroke {k + 1}"); last_frame = t
        # settle with the blade parked beyond the plate
        tt = 0.0
        while tt < 0.05:
            step(zp, 0.0, blade_y1 - 0.02, 0.0); t += dt; tt += dt
        o, l = classify(); ovf_mask |= o; lost_mask |= l
        state["by"] = blade_y0
        on_deck = alive & (X[:, 2] > -1 * MM) & ~((np.abs(X[:, 0]) < FEED[0]) & (np.abs(X[:, 1] - FEED[1]) < FEED[2]))
        rec = dict(stroke=k + 1, t=round(t, 3), deck_g=round(1e3 * float(M[on_deck].sum()), 3), overflow_g=round(1e3 * float(M[ovf_mask].sum()), 3),
                   lost_g=round(1e3 * float(M[lost_mask].sum()), 3), m_above_before_sweep_g=round(1e3 * m_above, 3),
                   front_mm=round(float((X[on_deck, 1].min() if on_deck.any() else 0) / MM), 1),
                   wall_s=round(time.time() - t_wall, 1))
        rec["fan"] = fan_profile(X[on_deck], R[on_deck])
        per_stroke.append(rec); print({k_: v for k_, v in rec.items() if k_ != "fan"}, flush=True)
        snap(f"after stroke {k + 1}")
    res = dict(label="Sim (coarse-grained DEM)", par=par, gap_mm=round(gap / MM, 3), dt_s=dt, n_particles=n,
               d50_mm=d50 / MM,
               max_overlap_pct_d50=round(100 * ovmax / d50, 2), feeder_mass_g=round(1e3 * m_feeder0, 2),
               strokes=per_stroke)
    os.makedirs(os.path.join(ROOT, "results", "dem"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "results", "dem", f"{tag}.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(ROOT, "out", f"dem_{tag}_frames.npz"),
                        t=np.array([f["t"] for f in frames]), label=np.array([f["label"] for f in frames]),
                        zp=np.array([f["zp"] for f in frames]), blade=np.array([f["blade"] for f in frames]),
                        **{f"X{i}": f["X"] for i, f in enumerate(frames)}, **{f"R{i}": f["R"] for i, f in enumerate(frames)})
    return res


def fan_profile(Xd, Rd, bin_mm=2.0):
    """Width of the powder on the deck per 2 mm band along the travel, measured like the photo: twice the distance
    from the centre line to the outermost grain on the -x side and, separately, the full extent."""
    y_edge = FEED[1] - FEED[2]
    out = []
    for y0 in np.arange(0, 100, bin_mm):
        sel = (Xd[:, 1] <= y_edge - y0 * MM) & (Xd[:, 1] > y_edge - (y0 + bin_mm) * MM) & (Xd[:, 2] > -0.5 * MM)
        if sel.sum() < 3:
            continue
        x = Xd[sel, 0]
        out.append(dict(dist_mm=y0 + bin_mm / 2, width_mm=round(float((x.max() - x.min()) / MM + 2 * Rd[sel].mean() / MM), 2),
                        width_left_mm=round(float(-2 * x.min() / MM + 2 * Rd[sel].mean() / MM), 2), n=int(sel.sum())))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mur", type=float, default=PAR["mur"])
    ap.add_argument("--strokes", type=int, default=10)
    ap.add_argument("--bond", type=float, default=PAR["bond"], help="cohesion: pull-off force / d50 grain weight")
    ap.add_argument("--tag", default="base")
    a = ap.parse_args()
    run(a.mur, a.strokes, a.tag, bond=a.bond)
