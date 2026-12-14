"""Rev. B: the rev. A unit in metal, still driven by the AconityMINI build platform, with an adjustable chip seat.

Working principle (unchanged from rev. A, as built and tested):
  - the upper plate stays still: its rim rests on the build-cylinder edge and its deck is the spreading surface;
  - the lower plate is screwed to the build platform (2 x M5 through its counterbored holes) and moves up and down
    with it; no extra actuator;
  - each upward step pushes powder from the lower plate's pocket up the feeder channel onto the deck, and the
    recoater spreads it into a layer.
What changes:
  - both plates in 316L (rev. A: PLA), so the unit can stay in the chamber for preheated runs and both plates grow
    alike with temperature;
  - the platform steps are scripted in small doses (0.25 mm) instead of 1 mm steps set by hand;
  - the detents (bumps on the pocket, grooves on the tube) are dropped: rigid metal cannot snap over them, and the
    screwed-on plate needs no detent to hold its height; the five guide pins stay;
  - the fixed 1.0 mm chip recess becomes a carrier on three fine-thread screws: chip height and tilt are set on the
    bench (the rev. A stack-up shows a fixed recess cannot hold the chip within 0-50 um of the deck).
Same frame as rev. A: deck top z = 0, feeder at +y, recoater travels along -y. Units mm.

Values marked SIZED come from tools/revb_sizing.py; ASSUMED values are not documented anywhere and are stated.
"""
from cad import params as P

U = P.UPPER
L = P.LOWER

REVB = dict(
    # upper plate PB-110: rev. A rim, deck, skirt, feeder tube, overflow box and guide pins; no detent grooves
    seat=52.4, seat_depth=6.0,                 # pocket for the chip carrier
    seat_block=56.0, seat_block_h=4.0,         # block under the deck that carries the pocket floor (deck is only 5)
    spring_xy=[(23.0, 0.0), (-23.0, 0.0)], spring_hole_d=3.4,   # M3 + compression spring hold the carrier down
    # lower plate PB-120: rev. A plate (dish, pocket, pin bosses, 2 counterbored M5 holes); no detent bumps;
    # the pin bosses under the seat block are trimmed so the plate can rise the full stroke
    # guide pins machined to the phase 2 dowel fit (5 h6 in 5 E9, centre 7 h6 in 7 E9); the four outer holes become
    # radial slots so the plates can grow by different amounts with temperature (only the centre pin locates)
    pin_d=5.0, pin_c_d=7.0, pin_hole_d=5.035, pin_c_hole_d=7.04,   # E9 mid-tolerance in the CAD
    slot_extra=0.4,                            # slot length - width: +-0.2 radial (0.17 at r 60 for dT 180 K)
    boss_trim=4.5,                             # trimmed below the plate top inside the seat-block footprint (+1 mm)
    engage_start=6.0,                          # plate top above the tube bottom at the bottom of the stroke (rev. A 5.958)
    stroke=13.25,                              # SIZED: at the top the pins stop 0.52 mm above their hole bottoms, the pocket floor 0.75 mm below the tube
    dose_step=0.25,                            # platform step per dose (rev. A: 1 mm by hand)
    # mounting (as built in rev. A): 2 x M5 socket head cap screws into the build platform
    m5_head_d=8.5, m5_head_h=5.0, m5_len=12.0,  # ISO 4762 M5; length ASSUMED (5 through the plate floor + 7 into the platform)
    # chip carrier PB-150 (316L) on three M4 x 0.35 grub screws
    carrier=52.0, carrier_t=3.0, chip=U["recess"], chip_seat=0.5, chip_t=1.0, chip_top_set=0.025,
    adjusters=[(-23.0, -23.0), (23.0, -23.0), (0.0, 23.0)], adj_d=4.0, adj_pitch=0.35,
    # simplified AconityMINI build platform, for the fit check and pictures only (not part of the unit)
    platform_d=P.MACHINE["platform_d"], platform_t=10.0,   # thickness ASSUMED (pictures only)
)
POCKET_AREA = L["pocket"][0] * L["pocket"][1]   # mm2, as rev. A (thesis L2 x B2)

PART_NOS_B = {"upper": "PB-110", "lower": "PB-120", "carrier": "PB-150"}
MATERIALS_B = {"upper": "316L", "lower": "316L", "carrier": "316L"}
RHO = {"316L": 7.98, "6061": 2.70}   # g/cm3
