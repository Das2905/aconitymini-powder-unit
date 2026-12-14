"""Powder-loss tests from the thesis (Test), and the dosing numbers behind them (Calc).

Test: two trials on the AconityMINI with copper powder, one per configuration, weighed on the same lab scale.
  standard system  the machine's own feed cylinder; 5 mm feed steps; masses INCLUDE the powder container
  retrofit         this unit; 1 mm steps of the lower plate; masses are powder only
Calc: dosing per 1 mm step, feeder capacity and the deliverable powder per fill, from the CAD and cad/params.py.

The two tests are not like for like (different powder quantities, container included in one, one trial each), so the
absolute loss in grams is the number to compare. The thesis's retention percentages are reproduced and marked: the
standard-system percentage divides by a mass that includes the container, which makes it look better than it is.

    uv run python tools/test_results.py   -> results/test_results.{txt,json}
"""
import json
import os
import sys

from build123d import Align, Box, Pos

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad import plates  # noqa: E402

U, L, RHO = P.UPPER, P.LOWER, P.POWDER["rho_bulk"] / 1000.0   # g/mm3

TESTS = {
    "standard": dict(label="standard AconityMINI feed system", step_mm=5.0, m_in_g=1615.00, m_out_g=1596.28,
                     container_included=True, trials=1, thesis_retention_pct=98.84),
    "retrofit": dict(label="this unit (rev. A, PLA)", step_mm=1.0, m_in_g=128.93, m_out_g=127.90,
                     container_included=False, trials=1, thesis_retention_pct=99.20),
}


def capacity(engage):
    """Powder space at a given engagement (Calc, from the CAD): the lower-plate pocket below its top face plus the
    feeder channel up to the spreading surface, minus both plates."""
    asm = plates.assembly(engage)
    zl = plates.lower_z(engage)
    floor, top = zl + L["h"] - L["pocket_depth"], zl + L["h"]
    px, py = L["pocket"]; fx, fy = U["feed_in"]
    pocket = Pos(0, L["pocket_y"], floor) * Box(px, py, top - floor, align=(Align.CENTER, Align.CENTER, Align.MIN))
    chan = Pos(0, U["feed_y"], top) * Box(fx, fy, -top, align=(Align.CENTER, Align.CENTER, Align.MIN))
    space = (pocket + chan) - asm["upper"] - asm["lower"]
    return space.volume


def main():
    out = {"tests": {}, "calc": {}}
    lines = ["Powder-loss tests (Test, thesis; one trial each)", ""]
    for k, t in TESTS.items():
        loss = round(t["m_in_g"] - t["m_out_g"], 2)
        r = dict(t, loss_g=loss, retention_recomputed_pct=round(100 * t["m_out_g"] / t["m_in_g"], 2))
        if not t["container_included"]:
            r["loss_of_powder_pct"] = round(100 * loss / t["m_in_g"], 2)
        out["tests"][k] = r
        lines.append(f"  {t['label']:34s} in {t['m_in_g']:8.2f} g  out {t['m_out_g']:8.2f} g  loss {loss:5.2f} g"
                     f"  ({'container included' if t['container_included'] else 'powder only'}, {t['step_mm']:g} mm steps)")
    s, r = out["tests"]["standard"], out["tests"]["retrofit"]
    lines += ["",
              f"  absolute loss: {s['loss_g']} g (standard) vs {r['loss_g']} g (this unit) (Test, one trial each; the powder"
              " quantities and feed steps differ, so this is not a like-for-like ratio)",
              f"  retrofit: {r['loss_of_powder_pct']} % of the powder put in was lost (Test)",
              f"  thesis retention {s['thesis_retention_pct']} % (standard) is out/in with the container in both masses;"
              " the powder-only figure is unknown because the container mass was not recorded",
              "  thesis note: most of the standard-system loss went into gaps in the machine in the first run;"
              " later runs lost less once those were full (observation, not measured)"]

    area = L["pocket"][0] * L["pocket"][1]
    step_g = area * 1.0 * RHO
    fc = json.load(open(os.path.join(ROOT, "results", "fit_check.json")))["stroke"]["calc"]
    stroke = fc["pins bottom in their holes"] - fc["detent at groove bottom end"]
    cap_start = capacity(P.ENGAGE_MIN)
    out["calc"] = dict(rho_bulk_g_cm3=P.POWDER["rho_bulk"], pocket_area_mm2=area, dose_per_mm_g=round(step_g, 2),
                       thesis_dose_per_mm_g=3.79, stroke_mm=round(stroke, 2),
                       deliverable_per_fill_g=round(area * stroke * RHO, 1),
                       capacity_at_start_mm3=round(cap_start, 0), capacity_at_start_g=round(cap_start * RHO, 1),
                       thesis_capacity_g=128.93)
    c = out["calc"]
    lines += ["", f"Dosing (Calc, bulk density {P.POWDER['rho_bulk']} g/cm3 from the thesis)", "",
              f"  per 1 mm rise of the lower plate: pocket {L['pocket'][0]} x {L['pocket'][1]} mm = {area:.2f} mm2"
              f" -> {c['dose_per_mm_g']} g (thesis: 3.79 g)",
              f"  dosing stroke {c['stroke_mm']} mm (results/fit_check.txt) -> {c['deliverable_per_fill_g']} g can be pushed"
              " out per fill",
              f"  powder space at the start position (CAD): {c['capacity_at_start_mm3']:.0f} mm3 -> {c['capacity_at_start_g']} g"
              f" (thesis: about 128.93 g, the mass used in the retrofit test)",
              "  so one fill of the retrofit test was more powder than one stroke can deliver; the rest stays in the"
              " feeder and is recovered with it"]
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    open(os.path.join(ROOT, "results", "test_results.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(out, open(os.path.join(ROOT, "results", "test_results.json"), "w"), indent=1)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
