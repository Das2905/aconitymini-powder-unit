"""Rev. B: motorised, closed-loop dosing axis and an adjustable (tilt + height) substrate seat.

Rev. B keeps the powder path that was tested in rev. A: the same feeder channel and 25 mm tube, the same
45.5 x 18.5 mm powder pocket and the same overflow. What changes:
  - the pocket is a compact dosing cup on its own lead-screw axis (stepper + encoder) instead of the whole lower
    plate pushed by the build platform, so the unit doses by itself, in small steps, and logs every dose;
  - two guide rods replace the rev. A pins and detents;
  - the fixed 1.0 mm chip recess becomes a carrier on three fine-thread screws: chip height and tilt are set on
    the bench (the rev. A stack-up shows a fixed recess cannot hold the chip within 0-50 um of the deck);
  - the upper plate is 316L (PBF-LB/M), the cup and carrier 316L, the base 6061 aluminium.
Same frame as rev. A: deck top z = 0, feeder at +y, recoater travels along -y. Units mm.

Values marked SIZED come from tools/revb_sizing.py; ASSUMED values are not documented anywhere and are stated.
"""
from cad import params as P

U = P.UPPER

REVB = dict(
    # upper plate PB-110: rev. A rim, deck, skirt, feeder tube, overflow box; no pins or detent grooves
    seat=52.4, seat_depth=6.0,                 # pocket for the chip carrier
    seat_block=58.0, seat_block_h=4.0,         # block under the deck that carries the pocket floor (deck is only 5)
    rod_xy=[(34.0, U["feed_y"]), (-34.0, U["feed_y"])], rod_d=6.0, rod_tap_d=3.3, rod_tap_depth=4.0,   # M4 into the deck
    spring_xy=[(23.0, 0.0), (-23.0, 0.0)], spring_hole_d=3.4,   # M3 + compression spring hold the carrier down
    # dosing cup PB-120 (pocket as rev. A)
    cup_in=P.LOWER["pocket"], cup_depth=P.LOWER["pocket_depth"], cup_wall=1.5, cup_floor=4.0,
    lug_x=(24.25, 40.0), lug_y=12.0,           # guide lugs from the cup wall out to x = 40, 12 mm deep in y
    bush_d=10.0, bush_len=20.0,                # pressed dry plain bushings 6 x 10 x 20 (ASSUMED type)
    stem_d=16.0, stem_h=25.0, stem_bore_d=9.0, stem_bore_depth=18.0,
    engage_start=6.0,                          # cup top above the tube bottom at the bottom of the stroke (rev. A 5.958)
    stroke=13.5,                               # SIZED: cup top stops 0.5 mm below the deck underside
    # base PB-130 (6061)
    base=(80.0, 44.0, 6.0), base_r=68.0,       # trimmed to r 68 to stay inside the Ø140.6 build cylinder
    base_gap=2.5,                              # nut bottom to base top at the bottom of the stroke
    # drive (bought, SIZED)
    motor=42.3, motor_l=34.0, motor_holes=31.0, motor_pilot_d=22.0,     # NEMA 17, 34 mm body, integrated lead screw
    screw_d=8.0, screw_lead=2.0, screw_top_margin=2.5,                  # Tr8 x 2, single start
    nut_flange_d=22.0, nut_flange_t=3.5, nut_l=15.0, nut_d=10.2,        # flange nut, anti-backlash (ASSUMED type)
    encoder_h=12.0,                                                     # 12-bit magnetic encoder on the rear shaft
    # chip carrier PB-150 (316L) on three M4 x 0.35 grub screws
    carrier=52.0, carrier_t=3.0, chip=U["recess"], chip_seat=0.5, chip_t=1.0, chip_top_set=0.025,
    adjusters=[(-23.0, -23.0), (23.0, -23.0), (0.0, 23.0)], adj_d=4.0, adj_pitch=0.35,
)

PART_NOS_B = {"upper": "PB-110", "cup": "PB-120", "base": "PB-130", "rod": "PB-131", "carrier": "PB-150"}
MATERIALS_B = {"upper": "316L", "cup": "316L", "base": "6061", "rod": "316L", "carrier": "316L"}
RHO = {"316L": 7.98, "6061": 2.70}   # g/cm3
