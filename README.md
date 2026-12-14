# A powder application unit I designed for the AconityMINI

The AconityMINI is a small metal printer that works by laser powder bed fusion (PBF-LB/M). Its standard powder feed spreads powder over the whole Ø140 mm build platform. That is fine for normal builds. It wastes powder when you only want a thin layer on a small ceramic chip, and the powder costs a lot (copper, active brazing alloys).

For my project thesis (May 2025) I designed, 3D printed and tested a two-plate unit that sits in the build cylinder:

- The **upper plate** rests on the cylinder edge. It holds the ceramic chip in a recess, flush with the spreading surface.
- The **lower plate** is screwed to the build platform. Each 1 mm step of the platform pushes about 3.8 g of powder up a feeder channel in front of the recoater blade.
- An overflow box with a removable tray catches the powder the blade carries past the chip.

![Upper plate in the AconityMINI](docs/images/upper_plate_in_machine.jpg)

> **What is real and what is not.** I built the unit in PLA and tested it in the AconityMINI. One trial was run per configuration, so every Test number below comes from a single run. The CAD, drawings and calculations in this repo are scripted from my thesis CAD. Every number is labelled **Test** (measured in the thesis), **Calc** (calculated here) or **Sim** (simulated here). Values that are not documented anywhere are marked **ASSUMED**.

## Results

| | standard feed | this unit | label |
|---|---|---|---|
| powder in | 1615.00 g (incl. container) | 128.93 g | Test |
| powder recovered | 1596.28 g (incl. container) | 127.90 g | Test |
| **powder lost** | **18.72 g** | **1.03 g** | Test |
| feed step | 5 mm | 1 mm (3.79 g per step) | Test / Calc |
| layer on the Al₂O₃ chip | uneven, edge thinning, powder outside the build zone | even, no recoater drag seen | Test (visual) |

The absolute loss is the number to compare. My thesis also quotes retention as 98.84 % (standard) vs 99.20 % (this unit). The standard-feed figure divides by a mass that includes the powder container, which was not weighed separately. So that percentage looks better than it is, and the two percentages should not be compared. For this unit, 0.8 % of the powder put in was lost. The two runs also used different amounts of powder and different feed steps, so they are not like-for-like. A fair repeat is planned (see below). Details: [results/test_results.txt](results/test_results.txt).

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
| PA-120 lower plate | powder pocket with detents, pin holes, 2 mounting screws | 183.5 g |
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

Reports: [results/cad_vs_original.txt](results/cad_vs_original.txt), [results/fit_check.txt](results/fit_check.txt).

### Assumptions (not documented in the thesis)

- The build-cylinder bore is at least Ø140.6 mm, because the prototype's skirt fitted.
- The mounting screws are M5, judged from the Ø5.85 clearance holes and Ø9.5 counterbores.
- The tray floor is 1.5 mm, the same as its walls.
- The use of the feeder plug (PA-140) is not described in the thesis.

## Repo layout

```
cad/params.py          every dimension, with its source (STEP / DWG / THESIS / ASSUMED)
cad/plates.py          scripted CAD (build123d)
cad/build.py           -> cad/step/*.step, cad/stl/*.stl, cad/mass_properties.json
original/              my thesis STEP files, unchanged
tools/compare_original.py   scripted CAD vs the thesis STEP
tools/check_fit.py     interference and stroke sweep -> results/fit_check.*
tools/drawings.py      -> docs/drawings/*.pdf
tools/bom.py           -> docs/bom.md, docs/bom.csv
tools/test_results.py  thesis tests and dosing numbers -> results/test_results.*
```

Run it (Python 3.12, [uv](https://docs.astral.sh/uv/)):

```
uv sync
uv run python cad/build.py
uv run python tools/compare_original.py
uv run python tools/check_fit.py
uv run python tools/drawings.py
uv run python tools/bom.py
uv run python tools/test_results.py
```

## Status

| phase | content | state |
|---|---|---|
| 1 | design as built: scripted CAD, drawings, BOM, fit check, thesis test data | done |
| 2 | calculations and FEA: dosing, push force on the powder column, PLA vs 316L under recoater load, 200 °C preheat | planned |
| 3 | DEM simulation of the powder spreading, compared with the tests | planned |
| 4 | rev. B: motorised dosing axis with an encoder (closed loop) and a substrate tilt stage | planned |
| 5 | write-up and demo video | planned |
