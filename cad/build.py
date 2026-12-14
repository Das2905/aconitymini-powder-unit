"""Build every part from cad/params.py and export STEP + STL per part, the assembly STEP and the mass properties.

    uv run python cad/build.py    -> cad/step/*.step, cad/stl/*.stl, cad/mass_properties.json
"""
import json
import os
import sys

from build123d import Compound, export_step, export_stl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from cad import params as P  # noqa: E402
from cad import plates  # noqa: E402

STEP, STL = os.path.join(ROOT, "cad", "step"), os.path.join(ROOT, "cad", "stl")
PARTS = {"upper": plates.upper, "lower": plates.lower, "tray": plates.tray, "tray_pin": plates.tray_pin,
         "plug": plates.plug}
TITLES = {"upper": "upper plate", "lower": "lower plate", "tray": "overflow tray", "tray_pin": "tray pin",
          "plug": "feeder plug"}


def main():
    os.makedirs(STEP, exist_ok=True); os.makedirs(STL, exist_ok=True)
    mp = {"note": "masses from the CAD volume; PLA as the thesis prototype (FDM), 316L as the thesis upper plate "
                  "(PBF-LB/M); g, cm3", "parts": {}}
    for name, f in PARTS.items():
        s = f()
        fn = f"{P.PART_NOS[name]}_{name}"
        export_step(s, os.path.join(STEP, fn + ".step"))
        export_stl(s, os.path.join(STL, fn + ".stl"), tolerance=0.02, angular_tolerance=0.1)
        V = s.volume / 1e3
        mp["parts"][name] = dict(part_no=P.PART_NOS[name], title=TITLES[name], V_cm3=round(V, 3),
                                 **{f"m_{k}_g": round(V * m["rho"], 3 if V < 1 else 1) for k, m in P.MATERIALS.items()})
    asm = plates.assembly()
    export_step(Compound(list(asm.values())), os.path.join(STEP, "PA-100_assembly.step"))
    json.dump(mp, open(os.path.join(ROOT, "cad", "mass_properties.json"), "w"), indent=1)
    for n, r in mp["parts"].items():
        print(f"{r['part_no']} {r['title']:14s} {r['V_cm3']:8.3f} cm3  PLA {r['m_PLA_g']:7.1f} g  316L {r['m_316L_g']:7.1f} g")


if __name__ == "__main__":
    main()
