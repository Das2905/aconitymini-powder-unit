# AconityMINI powder application unit

Spreading a thin layer on a small ceramic chip usually coats the entire 140 mm build platform. For my FAPS project thesis (November 2024 – October 2025), I designed a removable two-plate insert that uses the machine’s existing lift to meter powder in front of the recoater. It fits without modifying the printer.

**Machine trials.** The standard feed lost 18.72 g and the PLA insert lost 1.03 g. Each configuration ran once with different starting masses and feed steps. These measurements show the scale of the loss in each run, with repeatability still open.

I built and tested both the unit and the adjustable seat that replaced its fixed chip recess. FAPS uses the 316L upper plate. Monte Carlo analysis predicted that the share of chips outside the height tolerance would fall from 59% to 0%. These percentages describe simulated variation.

[Results](#results) · [The design](#the-design) · [Calculations and FEA](#calculations-and-fea) · [Repo layout](#repo-layout) · [Case study](https://das2905.github.io/projects/powder-unit.html) · [All projects](https://github.com/Das2905)

![DEM of the powder spreading over the unit](docs/images/demo.gif)

A short video of the whole project is attached to the [latest release](../../releases/latest).

The rev. A unit:

- The **upper plate** rests on the cylinder edge. It holds the ceramic chip in a recess, flush with the spreading surface.
- The **lower plate** is screwed to the build platform (2 × M5) and rises with it. Each 1 mm step of the platform pushes about 3.8 g of powder up a feeder channel in front of the recoater blade.
- An overflow box with a removable tray catches the powder the blade carries past the chip.

![Upper plate in the AconityMINI](docs/images/upper_plate_in_machine.jpg)

> **Evidence and scope.** I built the unit in PLA and tested it in the AconityMINI. One trial was run per configuration, so every Test number below comes from a single run. The CAD, drawings and calculations in this repo are scripted from my thesis CAD. The complete all-metal revision B shown below is a design study. The physical seat tests belong to the thesis unit. Every number is labelled **Test** (measured in the thesis), **Calc** (calculated here) or **Sim** (simulated here). Values that are not documented anywhere are marked **ASSUMED**.

## Results

| | standard feed | this unit | label |
|---|---|---|---|
| powder in | 1615.00 g (incl. container) | 128.93 g | Test |
| powder recovered | 1596.28 g (incl. container) | 127.90 g | Test |
| **powder lost** | **18.72 g** | **1.03 g** | Test |
| feed step | 5 mm | 1 mm (3.79 g per step) | Test / Calc |
| layer on the Al₂O₃ chip | uneven, edge thinning, powder outside the build zone | even, no recoater drag seen | Test (visual) |

The absolute loss is the number to compare. My thesis also quotes retention as 98.84 % (standard) vs 99.20 % (this unit). The standard-feed figure divides by a mass that includes the powder container, which was not weighed separately. So that percentage looks better than it is, and the two percentages should not be compared. For this unit, 0.8 % of the powder put in was lost. The two runs also used different amounts of powder and different feed steps, so they are not like-for-like. A fair repeat is on the list under [Next steps](#next-steps). Details: [results/test_results.txt](results/test_results.txt).

| standard feed: powder spread over the whole platform | this unit: powder kept on the spreading surface |
|---|---|
| ![standard](docs/images/standard_spread.jpg) | ![retrofit](docs/images/retrofit_spread.jpg) |

## The design

![Section through the assembly](docs/images/assembly_section.png)

Section through the feeder (right), the substrate recess (centre) and the overflow (left). Part 1 is the upper plate, part 2 the lower plate and part 3 the overflow tray.

- **Dosing:** the lower plate's powder pocket (45.5 × 18.5 mm) slides up around the feeder tube of the upper plate, so each 1 mm rise pushes 841.75 mm³ of powder out (3.79 g at 4.5 g/cm³, Calc).
- **Guiding and holding:** five pins on the upper plate run in holes in the lower plate. Two small half-sphere detents snap into grooves on the feeder tube and hold the plates together.
- **Stroke:** 13.77 mm from the detent stop to the pins bottoming in their holes (Calc). That is about 52 g of powder per fill (Calc). The fit check confirms the stroke in the CAD at 0.25 mm steps.
- **Capacity:** 125.1 g of powder at the start position (Calc, from the CAD). The thesis estimated about 128.93 g.
- **Materials:** for the tests everything was printed in PLA on a Prusa MK4. I also printed the upper plate in 316L by PBF-LB/M.

| part | | mass PLA (Calc) |
|---|---|---|
| PA-110 upper plate | spreading deck, chip recess, feeder tube, overflow box, guide pins | 111.3 g |
| PA-120 lower plate | powder pocket with detents, pin holes; screwed to the build platform with 2 × M5 | 183.5 g |
| PA-130 overflow tray + 2× PA-131 pins | catches the overflow powder | 4.5 g |
| PA-140 feeder plug | fits the feeder channel | 15.1 g |

Full list: [docs/bom.md](docs/bom.md). Drawings (one PDF per part plus the assembly): [docs/drawings/powder_unit_drawings.pdf](docs/drawings/powder_unit_drawings.pdf).

| 3D printed prototype | standard build chamber, before the change |
|---|---|
| ![printed](docs/images/printed_unit.jpg) | ![chamber](docs/images/build_chamber.jpg) |

## How I checked the CAD

| check | result | label |
|---|---|---|
| scripted CAD vs my thesis STEP files | upper plate 0.125 % of the volume differs (a 0.17 mm recess offset and an R5 flare modelled as a taper); lower plate 0.006 % | Calc |
| interference, 5 parts / 10 pairs at the start position | no clashes | Calc |
| stroke sweep 0–22 mm in 0.25 mm steps | free 6.00–19.75 mm; the detent snap zone is 2.25–5.75 mm | Calc |
| depth below the rim seat at the start | 39.042 mm, same as the thesis drawing | Calc |
| lower plate on the AconityMINI build platform (measured on the photo) | Ø136.4 on the Ø140 platform leaves 1.8 mm all round and covers all 12 screw heads and the cross-shaped plate. The platform's 8 outer screws sit on a circle of r ≈ 57 mm (±3 mm from the photo); the photo cannot show which holes took my M5 screws | Calc |

Reports: [results/cad_vs_original.txt](results/cad_vs_original.txt), [results/fit_check.txt](results/fit_check.txt), [results/platform_check.txt](results/platform_check.txt).

![Lower plate footprint over the build platform](results/platform_check.png)

### Assumptions (not documented in the thesis)

- The build-cylinder bore is at least Ø140.6 mm, because the prototype's skirt fitted.
- The length of the two M5 screws that held the lower plate to the platform was not recorded.
- The tray floor is 1.5 mm, the same as its walls.
- The use of the feeder plug (PA-140) is not described in the thesis.

## Calculations and FEA

After the thesis I went back over the design with numbers ([tools/analysis.py](tools/analysis.py), full report with every ASSUMED input in [results/analysis.txt](results/analysis.txt)).

| question | answer | label |
|---|---|---|
| Is a 1 mm step a good dose? | No. It gives 6.3–10.5× the powder a 30–50 µm layer needs, so 84–90 % of it ends up in the overflow. Steps of 0.2–0.3 mm give 1.3–3.2×. | Calc |
| How hard is it to push the powder up the feeder? | Between 0.87 and 89.7 N (Janssen, active to passive state). The wall friction makes this a wide band, not one number. | Calc |
| Does the deck sag under the recoater? | PLA: 14.1 µm under the chip, about half of a 30 µm layer. 316L: 0.37 µm. Blade load 10 N down + 5 N along the travel (ASSUMED). | Sim (FE) |
| Is a 316L plate fine at 200 °C preheat? | The skirt grows 0.42 mm in diameter (FE within 1.5 % of the hand calc). Resting on the rim lets it grow freely; clamped, it would see 819 MPa. The skirt needs 0.11–0.42 mm cold clearance in the bore, depending on how warm the cylinder wall gets. PLA is for cold runs only. | Sim / Calc |
| Can a fixed recess keep the chip flush? | No. A 1.0 ±0.05 mm chip in a printed 1.0 mm recess ends up outside "0–0.05 mm below the deck" 59 % of the time. A machined 1.025 mm recess still misses 16 %. An adjustable seat misses none. | Calc (Monte Carlo) |
| Do printed guide pins keep the feeder tube off the pocket wall? | 1.9 % of assemblies would touch. Machined dowel pins: none. | Calc (Monte Carlo) |

![FEA of the upper plate](results/fea_upper.png)

I also measured the powder fan on the photo of my test ([tools/photo_fan.py](tools/photo_fan.py), scale from the 41.1 mm feeder slot, ±5 %). It is 29 mm wide plus 0.61 mm for every mm of travel (a half-angle of 16.9°). It is 67 mm wide at the overflow and 92.6 mm long (Test). This is what the DEM below is compared with.

These numbers shaped rev. B: smaller platform steps, metal plates, machined guide pins and an adjustable chip seat.

## DEM simulation of the spreading

To see whether a simulation can predict where the powder goes, I wrote a 3D discrete element model of the spreading over the rev. A geometry ([sim/dem_spread.py](sim/dem_spread.py)). It models the feeder, the deck with its openings, the overflow, the rim and the blade. The lower plate rises 1 mm per stroke, then the blade sweeps across the plate, 12 strokes per run.

The real copper powder is 15–45 µm. Simulating that would take billions of grains, so I used about 7,500 grains of 0.8–1.2 mm (coarse graining) with a blade gap of 1.5 grain diameters. This makes the layer far thicker than the real one, so layer thickness and surface quality are not compared. The contact parameters are ASSUMED (typical values for metal powder), and I ran three cases: rolling resistance μr 0.1 and 0.2 without cohesion, and μr 0.1 with cohesion (Bond number 3).

![DEM top view after 12 strokes](results/dem_topview.png)

| | μr 0.1 | μr 0.2 | μr 0.1 + cohesion | Test / Calc |
|---|---|---|---|---|
| fan width at the overflow | 72.2 mm | 65.8 mm | (streaks) | 67.5 mm (Test, photo) |
| fan length | 93.0 mm | 87.0 mm | (streaks) | 92.6 mm (Test, photo) |
| fan width in the first 10 mm | 62.8 mm | 61.2 mm | (streaks) | 30.1 mm (Test, photo) |
| powder off the rim | 0.03 % | 0.01 % | 0.00 % | ≤ 0.8 % (Test, weighed) |
| powder into the overflow | 56 % | 58 % | 88 % | not measured |
| powder out of the feeder per stroke | 3.44 g | 3.49 g | 3.45 g | 3.79 g (Calc) |

All Sim. What the model gets right and what it does not:

- **Right:** the far end of the fan (its width at the overflow and its length, within the photo's ±5 % scale plus 3 mm), the very small loss off the rim, and the mass per stroke (8–9 % below the Calc, set by how the coarse grains pack).
- **Wrong:** the start of the fan. Without cohesion the powder slumps sideways out of the feeder before the blade arrives, so the fan is about 62 mm wide where the photo shows 30 mm. Doubling the rolling resistance hardly changes that.
- **Cohesion did not fix it.** With cohesion the 1 mm grains stick to the heap in front of the blade, which carries 88 % of the powder into the overflow and leaves only streaks. Cohesion acts between 30 µm grains in reality, and one cohesive 1 mm grain does not behave like a cluster of them. I tried one value (Bo 3, ASSUMED from a van der Waals estimate scaled to the grain size).
- **Limitation:** the contact springs are soft to keep the run time down (about 45 min per case on a laptop). The largest overlap reaches 8–10 % of a grain diameter, above the usual 1–2 % guideline.

Both the model and the test say the powder goes to the deck and the overflow, not off the plate. The narrow start of the real fan needs a finer model (smaller grains near the feeder, or a calibrated cohesion model) to reproduce. Full comparison: [results/dem_vs_test.txt](results/dem_vs_test.txt).

![DEM vs Test](results/dem_vs_test.png)

## Revision B · All-metal assembly design

![Rev. B, cut at x = 0](docs/images/revb_render.png)

Rev. B keeps the working principle I built and tested, with no extra actuator:

1. The upper plate stays still on its rim. Its deck is the spreading surface.
2. The lower plate is screwed to the AconityMINI build platform and moves up and down with it.
3. Each upward step pushes powder from the lower plate's pocket up the feeder channel onto the deck.
4. The recoater spreads it into an even layer.

What changes from rev. A:

- Both plates are 316L, so the unit can stay in the chamber for preheated runs and both plates grow alike.
- The platform steps are scripted in 0.25 mm doses instead of 1 mm steps set by hand.
- The guide pins are machined (Ø5 h6, centre Ø7 h6). The centre pin locates the lower plate. The four outer holes are short radial slots, because the lower plate sits on the hot platform and grows more than the upper plate; round holes would bind.
- The detents are gone: rigid metal cannot snap over them, and the screwed-on plate needs nothing to hold its height.
- A chip carrier on three M4 × 0.35 grub screws replaces the fixed 1.0 mm recess, so I can set the chip height and tilt on the bench.

| check | result | label |
|---|---|---|
| fit | no clashes at the bottom, middle and top of the 13.25 mm stroke, with the platform and the M5 screws in the check; at the top, the pins stop 0.52 mm above their hole bottoms and the pocket floor is 0.75 mm below the tube | Calc (CAD) |
| platform load | powder push up to 89.7 N + 316L plate 1176 g + powder 76 g = 102 N worst case; a full Ø140 × 190 mm powder bed is 129 N on the same platform | Calc |
| dose | 0.25 mm = 0.95 g, which is 1.6–2.6× a 30–50 µm layer (rev. A: 6.3–10.5×); 53 doses per fill | Calc |
| heat | the feeder-tube gap closes if the lower plate is 160 K hotter than the upper plate; the slots allow 202 K | Calc |
| M5 screws | the powder force pushes the plate onto the platform, so it does not pull on the screws | Calc |
| chip carrier | 9.7 µm of height per 10° turn of a grub screw; tilt up to 2.7° | Calc |

Drawings (assembly and three parts): [docs/drawings/revb/revb_drawings.pdf](docs/drawings/revb/revb_drawings.pdf). BOM: [docs/bom_revb.md](docs/bom_revb.md). Reports: [results/revb_sizing.txt](results/revb_sizing.txt), [results/fit_check_revb.txt](results/fit_check_revb.txt).

Still open, to be checked on the machine (ASSUMED for now):

- that the build platform can be stepped by 0.25 mm from a script;
- that its drive takes the 102 N worst case (it is sized for powder beds, but I have no rating);
- how far apart the two plates' temperatures get during preheat (let the unit soak before dosing).

## Next steps

- Repeat the loss test like-for-like: the same powder mass and feed step for both systems, the container weighed on its own, at least three runs each.
- Measure the layer on the chip (thickness and coverage), not only the loss.
- Build rev. B in 316L and weigh the dose per 0.25 mm platform step against the 0.95 g Calc.

## Repo layout

```
cad/params.py            every rev. A dimension, with its source (STEP / DWG / THESIS / ASSUMED)
cad/plates.py            rev. A scripted CAD (build123d)
cad/build.py             -> cad/step/*.step, cad/stl/*.stl, cad/mass_properties.json
cad/params_revb.py       rev. B dimensions
cad/revb.py              rev. B scripted CAD, assembly at any stroke position
original/                my thesis STEP files, unchanged
tools/compare_original.py    scripted CAD vs the thesis STEP
tools/check_fit.py       rev. A interference and stroke sweep -> results/fit_check.*
tools/platform_check.py  lower plate vs the build platform, from the photo -> results/platform_check.*
tools/drawings.py        rev. A drawings -> docs/drawings/*.pdf
tools/bom.py             -> docs/bom.md, docs/bom_revb.md (+ .csv)
tools/test_results.py    thesis tests and dosing numbers -> results/test_results.*
tools/fea.py             small FE helper (gmsh mesh, scikit-fem P2 tetrahedra)
tools/analysis.py        dosing, push force, FEA, thermal, stack-ups -> results/analysis.*
tools/photo_fan.py       powder fan measured on the test photo -> results/fan_photo.*
sim/dem_spread.py        DEM of the spreading (numba) -> results/dem/<case>.json
tools/dem_report.py      DEM vs Test -> results/dem_vs_test.*, results/dem_topview.png
tools/check_fit_revb.py  rev. B fit check -> results/fit_check_revb.*
tools/revb_sizing.py     rev. B platform load, dose, heat, screws, carrier -> results/revb_sizing.*
tools/drawings_revb.py   rev. B drawings -> docs/drawings/revb/*.pdf
tools/render.py          shaded cut-away renders -> docs/images/rev*_render.png
tools/make_video.py      demo video and README GIF
```

Run it (Python 3.12, [uv](https://docs.astral.sh/uv/)):

```
uv sync
uv run python cad/build.py
uv run python tools/compare_original.py
uv run python tools/check_fit.py
uv run python tools/platform_check.py
uv run python tools/drawings.py
uv run python tools/bom.py
uv run python tools/test_results.py
uv run python tools/analysis.py
uv run python tools/photo_fan.py
uv run python sim/dem_spread.py --mur 0.1 --strokes 12 --tag mur0.1            # about 45 min each on a 10-core laptop
uv run python sim/dem_spread.py --mur 0.2 --strokes 12 --tag mur0.2
uv run python sim/dem_spread.py --mur 0.1 --bond 3 --strokes 12 --tag mur0.1_bo3
uv run python tools/dem_report.py
uv run python tools/check_fit_revb.py
uv run python tools/revb_sizing.py
uv run python tools/drawings_revb.py
uv run python tools/render.py
uv run python tools/make_video.py
```

## Status

| part | content | state |
|---|---|---|
| rev. A as built | scripted CAD, drawings, BOM, fit check, thesis test data | done |
| calculations and FEA | dosing, push force, PLA vs 316L under the recoater, 200 °C preheat, stack-ups | done |
| DEM | powder spreading over the unit, compared with the test photo and the weighed loss | done |
| rev. B | same principle in 316L (lower plate screwed to the platform), pins in radial slots, adjustable chip carrier: CAD, sizing, drawings, BOM | complete all-metal assembly remains unbuilt |
| write-up | README, renders, demo video | done |
