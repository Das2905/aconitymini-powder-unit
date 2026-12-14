"""Rev. B: the rev. A lower plate lifted by its own closed-loop axis, and an adjustable (tilt + height) substrate seat.

Rev. B keeps the rev. A concept and powder path: the whole lower plate moves up and its 45.5 x 18.5 mm pocket slides
over the 25 mm feeder tube; same feeder channel, same overflow. What changes (the thesis's future work: "a motorized
vertical actuator with encoder-based feedback"):
  - the lower plate is lifted by its own stepper + lead screw + encoder instead of the build platform, so the unit
    doses by itself in small steps and logs every dose; the axis hangs from the upper plate, so the dose does not
    depend on where the machine's platform is;
  - three guide rods with plain bushings replace the rev. A printed pins and detents;
  - the fixed 1.0 mm chip recess becomes a carrier on three fine-thread screws: chip height and tilt are set on
    the bench (the rev. A stack-up shows a fixed recess cannot hold the chip within 0-50 um of the deck);
  - metal parts: upper plate, rods and carrier 316L; lower plate and base 6061 aluminium (ASSUMED choice: the
    lower plate is the largest moving part, 6061 keeps it at about a third of the 316L mass).
Same frame as rev. A: deck top z = 0, feeder at +y, recoater travels along -y. Units mm.

Values marked SIZED come from tools/revb_sizing.py; ASSUMED values are not documented anywhere and are stated.
"""
import math

from cad import params as P

U = P.UPPER
L = P.LOWER
_r = 58.0                                       # guide-rod circle: clear of the seat block, feeder tube, overflow, tray

REVB = dict(
    # upper plate PB-110: rev. A rim, deck, skirt, feeder tube, overflow box; no pins or detent grooves
    seat=52.4, seat_depth=6.0,                 # pocket for the chip carrier
    seat_block=56.0, seat_block_h=4.0,         # block under the deck that carries the pocket floor (deck is only 5)
    rod_xy=[(0.0, _r), (round(_r * math.cos(math.radians(210)), 3), round(_r * math.sin(math.radians(210)), 3)),
            (round(_r * math.cos(math.radians(330)), 3), round(_r * math.sin(math.radians(330)), 3))],
    rod_d=6.0, rod_tap_d=3.3, rod_tap_depth=4.0,                  # Ø6 h6 rods, M4 ends into the deck and the base
    spring_xy=[(23.0, 0.0), (-23.0, 0.0)], spring_hole_d=3.4,   # M3 + compression spring hold the carrier down
    # lower plate PB-120: rev. A outline, dish and pocket (cad/params.py LOWER); pins, detents and holes removed
    rod_boss_d=16.0, bush_d=10.0, bush_len=20.0,                 # pressed dry plain bushings 6 x 10 x 20 (ASSUMED type)
    nut_boss_d=26.0, nut_boss_h=20.0, nut_bore_d=9.0, nut_bore_depth=18.0, nut_pcd=16.0,   # under the pocket
    engage_start=6.0,                          # plate top above the tube bottom at the bottom of the stroke (rev. A 5.958)
    stroke=13.5,                               # SIZED: pocket floor stops 0.5 mm below the tube bottom
    # base PB-130 (6061): disc at the bottom of the rods, carries the motor under the pocket
    base_r=64.0, base_t=6.0,                   # r 64 stays inside the Ø140.6 build cylinder
    base_gap=2.5,                              # nut bottom to base top at the bottom of the stroke
    # drive (bought, SIZED), on the pocket axis (0, feed_y) so the powder force acts in line with the screw
    motor=42.3, motor_l=34.0, motor_holes=31.0, motor_pilot_d=22.0,     # NEMA 17, 34 mm body, integrated lead screw
    screw_d=8.0, screw_lead=2.0, screw_top_margin=2.5,                  # Tr8 x 2, single start
    nut_flange_d=22.0, nut_flange_t=3.5, nut_l=15.0, nut_d=10.2,        # flange nut, anti-backlash (ASSUMED type)
    encoder_h=12.0,                                                     # 12-bit magnetic encoder on the rear shaft
    # chip carrier PB-150 (316L) on three M4 x 0.35 grub screws
    carrier=52.0, carrier_t=3.0, chip=U["recess"], chip_seat=0.5, chip_t=1.0, chip_top_set=0.025,
    adjusters=[(-23.0, -23.0), (23.0, -23.0), (0.0, 23.0)], adj_d=4.0, adj_pitch=0.35,
)
POCKET_AREA = L["pocket"][0] * L["pocket"][1]   # mm2, as rev. A (thesis L2 x B2)

PART_NOS_B = {"upper": "PB-110", "lower": "PB-120", "base": "PB-130", "rod": "PB-131", "carrier": "PB-150"}
MATERIALS_B = {"upper": "316L", "lower": "6061", "base": "6061", "rod": "316L", "carrier": "316L"}
RHO = {"316L": 7.98, "6061": 2.70}   # g/cm3
