"""Compare the DEM runs (Sim) with what was measured (Test).

    uv run python tools/dem_report.py
        reads  results/dem/mur*.json, out/dem_<tag>_frames.npz (if present), results/fan_photo.json,
               results/test_results.json
        writes results/dem_vs_test.{txt,json}, results/dem_vs_test.png, results/dem_topview.png

What can be compared, and what cannot:
  fan growth   the sideways growth of the powder fan along the travel (mm of width per mm of travel) depends on
               the heap's angle of repose, not on the layer thickness, so it survives the coarse graining. Compared
               with the photo fit (Test).
  fan width    the absolute width is NOT like-for-like: in the sim the whole 41.1 mm feeder opening is full, on the
               photo the powder leaves the opening about 25 mm wide (the column top was not level). Reported, not
               used as a pass/fail.
  loss         powder off the rim as % of what left the feeder (Sim) vs the weighed loss of the retrofit test
               (Test, 0.8 % of 128.93 g). The test loss also includes powder left in the unit, so it is an upper bound
               for "off the rim".
  dose         mass that left the feeder per 1 mm stroke (Sim) vs the 3.79 g Calc (bulk density 4.5 g/cm3).
"""
import glob
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402

U = P.UPPER
STYLES = ("-", "--", ":", "-.")
GRAYS = ("0.1", "0.45", "0.65", "0.3")


def fit_growth(prof, lo=5.0, hi=60.0, key="width_mm"):
    d = np.array([p["dist_mm"] for p in prof]); w = np.array([p[key] for p in prof])
    s = (d >= lo) & (d <= hi)
    if s.sum() < 3:
        return None
    k, c = np.polyfit(d[s], w[s], 1)
    return dict(width_at_0_mm=round(float(c), 1), growth_mm_per_mm=round(float(k), 3),
                half_angle_deg=round(math.degrees(math.atan(k / 2)), 1), range_mm=[lo, round(float(d[s].max()), 1)])


def best_stroke(run):
    """The stroke whose fan reaches furthest (the one most like the photo, which shows a fan running past the
    overflow); ties go to the later stroke."""
    return max(run["strokes"], key=lambda r: (max([p["dist_mm"] for p in r["fan"]] or [0]), r["stroke"]))


def case_label(par):
    return f"μr {par['mur']}" + (f", Bo {par.get('bond', 0.0):g}" if par.get("bond", 0.0) else ", no cohesion")


def band(prof, lo, hi):
    w = [p["width_mm"] for p in prof if lo <= p["dist_mm"] <= hi]
    return round(float(np.mean(w)), 1) if w else None


def main():
    photo = json.load(open(os.path.join(ROOT, "results", "fan_photo.json")))
    test = json.load(open(os.path.join(ROOT, "results", "test_results.json")))
    runs = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "results", "dem", "mur*.json"))):
        tag = os.path.basename(f)[:-5]
        runs[tag] = json.load(open(f))
    if not runs:
        sys.exit("no results/dem/mur*.json yet")
    tags = sorted(runs, key=lambda t: (runs[t]["par"].get("bond", 0.0), runs[t]["par"]["mur"]))
    ovf = photo["overflow_near_edge_dist_mm"]
    tp = photo["profile"]
    test_m = dict(near=band(tp, 0, 10), at_ovf=band(tp, ovf - 5, ovf + 1), length=photo["fan_length_mm"],
                  growth=photo["fit"]["growth_mm_per_mm"], loss=test["tests"]["retrofit"]["loss_of_powder_pct"])

    out = dict(label="Sim (coarse-grained DEM) vs Test", test=test_m, test_fan=photo["fit"],
               calc_dose_g_per_mm=test["calc"]["dose_per_mm_g"], runs={})
    for tag in tags:
        r = runs[tag]; st = r["strokes"]
        b = best_stroke(r)
        out_g = [s["deck_g"] + s["overflow_g"] + s["lost_g"] for s in st]
        per = np.diff([0.0] + out_g)
        fed = out_g[-1]
        out["runs"][tag] = dict(
            case=case_label(r["par"]), mur=r["par"]["mur"], bond=r["par"].get("bond", 0.0), n_particles=r["n_particles"],
            strokes=len(st), gap_mm=r["gap_mm"], max_overlap_pct_d50=r["max_overlap_pct_d50"],
            fan_stroke=b["stroke"], fan_length_mm=max(p["dist_mm"] for p in b["fan"]) if b["fan"] else 0.0,
            width_near_feeder_mm=band(b["fan"], 0, 10), width_at_overflow_mm=band(b["fan"], ovf - 5, ovf + 1),
            fan=fit_growth(b["fan"]),
            out_of_feeder_g=round(fed, 2), deck_g=st[-1]["deck_g"], overflow_g=st[-1]["overflow_g"],
            lost_g=st[-1]["lost_g"], lost_pct=round(100 * st[-1]["lost_g"] / fed, 2) if fed > 0 else None,
            overflow_pct=round(100 * st[-1]["overflow_g"] / fed, 1) if fed > 0 else None,
            dose_per_stroke_g_mean_last_half=round(float(np.mean(per[len(per) // 2:])), 2),
            dose_per_stroke_g=[round(float(x), 2) for x in per])

    # ---- text
    nan = float("nan")
    L = ["DEM (Sim, coarse-grained: 0.8-1.2 mm grains standing in for ~15-45 um copper) vs Test", ""]
    tf = photo["fit"]
    L.append(f"Test fan (photo, ±{photo['perspective_uncertainty_pct']} % scale): width {tf['width_at_0_mm']} mm + "
             f"{tf['growth_mm_per_mm']} x distance ({tf['range_mm'][0]}-{tf['range_mm'][1]} mm), half-angle {tf['half_angle_deg']} deg, "
             f"fan length {photo['fan_length_mm']} mm")
    L.append(f"Test loss: {test_m['loss']} % of the powder (retrofit, one trial; includes powder left in the unit)")
    L.append(f"Calc dose: {out['calc_dose_g_per_mm']} g per 1 mm stroke (bulk 4.5 g/cm3)")
    L.append("")
    hdr = (f"{'case':<22} {'w 0-10':>7} {'w ovf':>6} {'length':>7} {'growth':>7} {'lost %':>7} {'ovf %':>6} "
           f"{'g/stroke':>8} {'overlap':>8}")
    L += [hdr, "-" * len(hdr)]
    for tag in tags:
        o = out["runs"][tag]; f = o["fan"] or {}
        L.append(f"{o['case']:<22} {o['width_near_feeder_mm'] or nan:>7.1f} {o['width_at_overflow_mm'] or nan:>6.1f} "
                 f"{o['fan_length_mm']:>7.1f} {f.get('growth_mm_per_mm', nan):>7.3f} "
                 f"{o['lost_pct'] if o['lost_pct'] is not None else nan:>7.2f} {o['overflow_pct'] or nan:>6.1f} "
                 f"{o['dose_per_stroke_g_mean_last_half']:>8.2f} {o['max_overlap_pct_d50']:>7.1f}%")
    L.append(f"{'Test':<22} {test_m['near']:>7.1f} {test_m['at_ovf']:>6.1f} {test_m['length']:>7.1f} "
             f"{test_m['growth']:>7.3f} {test_m['loss']:>7.2f} {'':>6} {out['calc_dose_g_per_mm']:>8.2f}  (g/stroke: Calc)")
    L.append("")
    L.append("Widths in mm, on the stroke whose fan reaches furthest (12 strokes of 1 mm). w 0-10: mean width over the")
    L.append(f"  first 10 mm after the feeder; w ovf: mean width {ovf - 5:.0f}-{ovf + 1:.0f} mm, at the near edge of the overflow;")
    L.append("  growth: slope of a line fit over 5-60 mm (mm of width per mm of travel); ovf %: share of the powder out of")
    L.append("  the feeder that went into the overflow; g/stroke: mean mass out of the feeder per stroke, second half of")
    L.append("  the run; overlap: largest grain overlap seen in the run, % of d50 (guideline: below about 1-2 %).")
    L.append("")
    # verdicts, computed (tolerance: photo scale ±5 % plus 3 mm for the grain size and the edge detection, ASSUMED)
    def ok(sim, t):
        return sim is not None and abs(sim - t) <= 0.05 * t + 3.0
    for key, name in (("width_at_overflow_mm", "width at the overflow"), ("fan_length_mm", "fan length"),
                      ("width_near_feeder_mm", "width near the feeder")):
        tv = dict(width_at_overflow_mm=test_m["at_ovf"], fan_length_mm=test_m["length"],
                  width_near_feeder_mm=test_m["near"])[key]
        good = [out["runs"][t]["case"] for t in tags if ok(out["runs"][t][key], tv)]
        L.append(f"{name.capitalize()} (Test {tv:.1f} mm, ±{0.05 * tv + 3:.1f}): "
                 + (f"matched by {', '.join(good)}." if good else "matched by no case."))
    lp = [out["runs"][t]["lost_pct"] for t in tags if out["runs"][t]["lost_pct"] is not None]
    if lp:
        L.append(f"Loss off the rim: Sim {min(lp):.2f}-{max(lp):.2f} % vs Test {test_m['loss']} % (an upper bound): "
                 f"{'consistent, the loss is small in both' if max(lp) <= test_m['loss'] else 'Sim higher than Test'}.")
    dp = [out["runs"][t]["dose_per_stroke_g_mean_last_half"] for t in tags]
    L.append(f"Mass per stroke: Sim {min(dp):.2f}-{max(dp):.2f} g vs Calc {out['calc_dose_g_per_mm']} g "
             f"({100 * (min(dp) / out['calc_dose_g_per_mm'] - 1):+.0f} to {100 * (max(dp) / out['calc_dose_g_per_mm'] - 1):+.0f} %; "
             f"the packing of the coarse grains, not the 4.5 g/cm3 bulk density, sets it).")
    for t in tags:
        o = out["runs"][t]
        if o["bond"] and o["overflow_pct"] and o["overflow_pct"] > 75:
            L.append(f"Cohesion ({o['case']}): the coarse grains stick to the heap in front of the blade, which carries")
            L.append(f"  {o['overflow_pct']:.0f} % of the powder into the overflow and leaves only streaks on the deck. Its widths")
            L.append("  are the edges of those streaks, not of a fan. At this one value tried, cohesion between the 1 mm")
            L.append("  stand-in grains does not reproduce how 15-45 um copper behaves in a 1.5 mm blade gap.")
    nr = [out["runs"][t]["width_near_feeder_mm"] for t in tags if not out["runs"][t]["bond"]]
    if nr and not any(ok(w, test_m["near"]) for w in nr):
        L.append(f"Near the feeder the cohesionless powder slumps sideways out of the opening before the blade arrives")
        L.append(f"  ({min(nr):.0f}-{max(nr):.0f} mm wide vs {test_m['near']:.0f} mm on the photo), from the first strokes on; rolling")
        L.append("  resistance (μr 0.1 vs 0.2) hardly changes this.")
    ov = max(out["runs"][t]["max_overlap_pct_d50"] for t in tags)
    if ov > 2:
        L.append(f"Contact stiffness: the largest overlap is {ov:.1f} % of d50, above the usual 1-2 % guideline. The soft")
        L.append("  spring (kn 200 N/m) keeps the time step affordable; it makes the packing softer than real powder.")
    L.append("")
    L.append("Not compared: layer thickness and surface quality (the grains are ~33x too large for that).")
    txt = "\n".join(L)
    print(txt)
    open(os.path.join(ROOT, "results", "dem_vs_test.txt"), "w").write(txt + "\n")
    json.dump(out, open(os.path.join(ROOT, "results", "dem_vs_test.json"), "w"), indent=1)

    # ---- figure: fan width vs distance, mass split per stroke
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.2))
    pp = photo["profile"]
    axs[0].plot([p["dist_mm"] for p in pp], [p["width_mm"] for p in pp], "o", color="k", ms=2.5, label="Test (photo)")
    dd = np.linspace(0, photo["fan_length_mm"], 2)
    axs[0].plot(dd, tf["width_at_0_mm"] + tf["growth_mm_per_mm"] * dd, color="k", lw=0.8,
                label=f"Test fit, {tf['growth_mm_per_mm']:.2f} mm/mm")
    for tag, ls, c in zip(tags, STYLES, GRAYS):
        o = out["runs"][tag]; b = best_stroke(runs[tag])
        lab = f"Sim {o['case']}"
        axs[0].plot([p["dist_mm"] for p in b["fan"]], [p["width_mm"] for p in b["fan"]], ls, color=c, lw=1.4, label=lab)
    ovf = photo["overflow_near_edge_dist_mm"]
    axs[0].axvline(ovf, color="0.5", lw=0.8, ls=":"); axs[0].text(ovf + 1, 12, "overflow\nnear edge", fontsize=7)
    axs[0].set_xlabel("distance from the feeder edge along the travel (mm)"); axs[0].set_ylabel("fan width (mm)")
    axs[0].set_title("fan width along the travel: Sim vs Test", fontsize=9); axs[0].legend(fontsize=6.5, frameon=False, loc="upper left")
    axs[0].set_ylim(0, None)

    for ax, key, name in ((axs[1], "deck_g", "on the deck"), (axs[2], "overflow_g", "in the overflow")):
        for tag, ls, c in zip(tags, STYLES, GRAYS):
            st = runs[tag]["strokes"]
            ax.plot([s_["stroke"] for s_ in st], [s_[key] for s_ in st], ls, color=c, lw=1.4, marker="o", ms=2.5,
                    label=f"Sim {out['runs'][tag]['case']}")
        ax.plot(np.arange(1, 13), np.arange(1, 13) * out["calc_dose_g_per_mm"], color="0.75", lw=0.8,
                label="Calc: all dosed powder, 3.79 g per stroke")
        ax.set_xlabel("stroke (1 mm dose each)"); ax.set_ylabel("powder (g, cumulative)")
        ax.set_title(f"powder {name}", fontsize=9); ax.legend(fontsize=6.5, frameon=False, loc="upper left")
        ax.set_ylim(0, 48)
    fig.suptitle("Sim = coarse-grained DEM (grains 0.8-1.2 mm); Test = thesis photo and weighing", fontsize=8, y=0.995)
    fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "dem_vs_test.png"), dpi=150); plt.close(fig)

    # ---- top view after the last stroke, one panel per case, with the Test fan outline
    have = [t for t in tags if os.path.exists(os.path.join(ROOT, "out", f"dem_{t}_frames.npz"))]
    if have:
        fig, axs = plt.subplots(1, len(have), figsize=(5.2 * len(have), 5.6), squeeze=False)
        for ax, t in zip(axs[0], have):
            z = np.load(os.path.join(ROOT, "out", f"dem_{t}_frames.npz"))
            i = len(z["t"]) - 1
            top_view(ax, z[f"X{i}"] * 1e3, z[f"R{i}"] * 1e3, photo, f"Sim {case_label(runs[t]['par'])}, {z['label'][i]}")
        fig.tight_layout(); fig.savefig(os.path.join(ROOT, "results", "dem_topview.png"), dpi=130); plt.close(fig)
    print("wrote results/dem_vs_test.{txt,json,png}, results/dem_topview.png")


def top_view(ax, X, Rr, photo, title):
    rr = U["rim_d"] / 2
    ax.add_patch(plt.Circle((0, 0), rr, fill=False, color="k", lw=0.8))
    for (hx, yc, hy) in ((U["feed_in"][0] / 2, U["feed_y"], U["feed_in"][1] / 2),
                         (U["ovf_in"][0] / 2, U["ovf_y"], U["ovf_in"][1] / 2)):
        ax.add_patch(plt.Rectangle((-hx, yc - hy), 2 * hx, 2 * hy, fill=False, color="k", lw=0.8))
    s = U["recess"] / 2
    ax.add_patch(plt.Rectangle((-s, -s), 2 * s, 2 * s, fill=False, color="0.5", lw=0.6, ls="--"))
    on = X[:, 2] > -1.0
    ax.scatter(X[on, 0], X[on, 1], s=1.5, c=np.clip(X[on, 2], -0.5, 4), cmap="Greys", vmin=-2, vmax=4, linewidths=0)
    f = photo["fit"]; ye = U["feed_y"] - U["feed_in"][1] / 2
    d = np.linspace(0, photo["fan_length_mm"], 50); w = f["width_at_0_mm"] + f["growth_mm_per_mm"] * d
    ax.plot(w / 2, ye - d, color="k", lw=1.0, ls="--"); ax.plot(-w / 2, ye - d, color="k", lw=1.0, ls="--",
                                                                label="Test fan (photo fit)")
    ax.text(0, U["feed_y"] + 10, "feeder", ha="center", fontsize=7)
    ax.text(0, U["ovf_y"] - 13, "overflow", ha="center", fontsize=7)
    ax.annotate("recoater travel", xy=(-60, -20), xytext=(-60, 20), fontsize=7, ha="center",
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_aspect("equal"); ax.set_xlim(-80, 80); ax.set_ylim(-80, 80)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.legend(fontsize=7, frameon=False, loc="lower right")
    ax.set_title(title + "\ngrains on the deck, darker = higher", fontsize=8)


if __name__ == "__main__":
    main()
