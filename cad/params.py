"""Parameters of the two-plate powder application unit for the AconityMINI (PBF-LB/M).

One file drives the CAD, the drawings, the calculations and the simulations. Units: mm, g, N, s unless noted.

Sources, marked per value:
  STEP     measured on the thesis CAD (original/upper_plate_thesis.step, original/lower_plate_thesis.step)
  DWG      the thesis drawing set (sheets for the overflow tray, its pins and the feeder plug, which are not in the STEP)
  THESIS   stated in the thesis text
  ASSUMED  not documented; chosen and marked, to be confirmed

Frames
  Upper plate: origin at the centre of the spreading surface (top face), z up. The recoater blade moves along -y:
  feeder (+y) -> substrate recess (centre) -> overflow (-y).
  Lower plate: origin at the centre of its underside, z up.
  Assembly: upper plate as above; the lower plate's top face sits at z = -TUBE_DEPTH + engagement.
"""

# ------------------------------------------------------------------ upper plate (fixed, rests on the build cylinder)
UPPER = dict(
    rim_d=150.5, rim_t=1.0,            # STEP: support rim on the build-cylinder edge (thesis text: "Ø145", CAD: Ø150.5)
    deck_t=5.0,                        # STEP: spreading deck, top face to underside
    skirt_od=140.6, skirt_id=137.4,    # STEP: skirt that centres the plate in the build cylinder
    skirt_bottom=20.85,                # STEP: skirt bottom below the top face
    recess=40.15, recess_depth=1.0,    # STEP: square recess for the ceramic substrate (chip)
    # feeder: rectangular channel through the deck, continued below the deck as a tube that dips into the lower plate
    feed_y=40.0,                       # STEP: channel centre (+y side, where the recoater starts)
    feed_in=(41.1, 15.1),              # STEP: channel inside, x by y (= thesis L1 x B1)
    feed_out=(45.1, 18.1),             # STEP: tube outside below the deck
    tube_bottom=25.0,                  # STEP: tube bottom below the top face
    flare_h=3.57, flare_w=1.46,        # STEP: inside bell-mouth at the tube bottom (R5 arc in the CAD, a taper here)
    groove_r=1.0, groove_z=(5.5, 23.0),  # STEP: vertical half-round grooves on the tube's x faces (detent track)
    # overflow: open-bottom box below the deck on the -y side; a removable tray clips under it
    ovf_y=-40.0,                       # STEP
    ovf_in=(48.1, 15.1),               # STEP: inside, x by y
    ovf_out=(51.1, 18.1),              # STEP: outside below the deck
    ovf_bottom=12.7,                   # STEP: box bottom below the top face (open)
    ovf_hole_d=2.0, ovf_hole_z=7.5,    # STEP: cross hole through both x walls for the tray pins
    # guide pins: the lower plate slides on them
    pins=[(30.0, 0.0), (-30.0, 0.0), (0.0, 60.0), (0.0, -55.0)],  # STEP
    pin_d=4.67, pin_c_d=6.67,          # STEP: four outer pins and the centre pin (at 0, 0)
    pin_len=19.98,                     # STEP: from the deck underside
)

# ------------------------------------------------------------------ lower plate (on the build platform, moves up)
LOWER = dict(
    d=136.4, h=21.0,                   # STEP
    dish_d=133.0, floor_t=10.0,        # STEP: catch dish inside the rim, floor thickness
    pocket=(45.5, 18.5), pocket_depth=20.0,   # STEP: powder pocket (= thesis L2 x B2 x H2)
    pocket_y=40.0,                     # STEP
    boss=(48.5, 21.5),                 # STEP: raised wall round the pocket, dish floor to top face
    detent_r=1.0, detent_z=3.0,        # STEP: half-sphere bumps on the pocket's x walls, centre 3 mm below the top
    pin_hole_d=5.0, pin_c_hole_d=7.0,  # STEP: guide holes for the pins
    pin_boss_d=7.0, pin_c_boss_d=10.0,  # STEP: bosses round the holes, dish floor to top face
    pin_hole_depth=19.75,              # STEP
    mount=[(60.87, 0.0), (-60.87, 0.0)],  # STEP: counterbored holes, screws from inside the dish into the platform
    mount_d=5.85, mount_cb_d=9.5, mount_cb_depth=5.0,  # STEP; screw size M5 ASSUMED (clearance and head fit)
)

# ------------------------------------------------------------------ small parts (drawing set only)
TRAY = dict(out=(54.5, 21.5), h=9.7, wall=1.5, floor=1.5,   # DWG ("Power Chamber"); floor thickness ASSUMED = wall
            hole_d=2.0, hole_z=7.3)                          # DWG: pin holes in the short walls, height above the bottom
TRAY_PIN = dict(head_d=4.0, head_h=2.0, d=2.0, l=3.9)       # DWG ("Bolt")
PLUG = dict(size=(40.55, 15.05, 20.0))                       # DWG ("Block"): fits the feeder channel; use not documented

# ------------------------------------------------------------------ assembly
ENGAGE_MIN = 5.958     # THESIS/STEP: lower-plate top this far above the tube bottom at the start (assembled height
#                        39.042 mm in the thesis = tube bottom 25.0 + pocket 20.0 - 5.958); the detents then sit at
#                        the bottom ends of the grooves, so this is also the lowest position the detents allow.

# ------------------------------------------------------------------ AconityMINI interface
MACHINE = dict(
    platform_d=140.0,       # THESIS: build platform diameter
    bore_min=140.6,         # ASSUMED lower bound: the thesis prototype's Ø140.6 skirt went into the build cylinder
    recoat_dir=(0.0, -1.0),  # THESIS/STEP: feeder at +y, overflow at -y
)

# ------------------------------------------------------------------ materials and powder
MATERIALS = {
    "PLA": dict(rho=1.24, note="thesis prototype, FDM (Prusa MK4)"),
    "316L": dict(rho=7.98, note="thesis 316L upper plate, PBF-LB/M"),
}
POWDER = dict(name="Cu", rho_bulk=4.5)   # THESIS: copper powder, bulk density g/cm3

PART_NOS = {"upper": "PA-110", "lower": "PA-120", "tray": "PA-130", "tray_pin": "PA-131", "plug": "PA-140"}
