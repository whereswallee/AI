"""Hand-entered model data, transcribed from the plan set.

All lengths are millimetres in the local frame used by extract_plan.py:
origin = front-left outer corner of the building, +X across the lot,
+Y from the street towards the rear, +Z up, Z = 0 at FFL "0c".

Levels on the drawings are in brick courses ("c") relative to FFL 0c.  The
site plan reduced levels (FFL 0c = 11.800, garage -4c = 11.457, living
8c = 12.486) give 85.75-86 mm per course, so the standard 86 mm is used.

Wall geometry itself comes from data/plan_extract.json (vector extraction);
this file holds what the plan only gives as annotations: levels, ceiling
heights, which way the roof falls, the joinery, the site, etc.
"""

COURSE = 86.0


def c(n):
    """Brick courses -> millimetres above FFL."""
    return n * COURSE


# ---------------------------------------------------------------------------
# Building outline (outer face of external walls), counter-clockwise.
# From the floor plan: 9,350 overall incl. the front pier, 7,190 rear width,
# 1,500 step-in for the kitchen/living wing, porch recess 1,400 x 2,710.
FOOTPRINT = [
    (0, 230), (9190, 230), (9190, 5330), (7790, 5330), (7790, 8040),
    (9190, 8040), (9190, 22230), (8690, 22230), (8690, 25630),
    (1500, 25630), (1500, 10830), (0, 10830),
]
EXT_WALL = 230          # cavity brick external walls
ZERO_LOT_GARAGE = dict(x0=90, y0=460, x1=230.1, y1=6840)  # garage boundary wall is a single 90 leaf

# ---------------------------------------------------------------------------
# Floor levels.  Each zone: (name, polygon, finished floor level mm, ceiling mm)
# Rectangles are given as (x0, y0, x1, y1).  Zone edges sit under walls.
LIVING_FL, LIVING_CL = c(8), c(39)
BED_FL, BED_CL = c(0), c(28)

FLOOR_ZONES = [
    # name,        rect,                          FL,        ceiling
    ("living_w",  (1500, 17825, 4765, 25630),     c(8),     c(39)),
    ("living_m",  (4765, 18570, 5855, 25630),     c(8),     c(39)),
    ("living_e",  (5855, 18625, 9190, 25630),     c(8),     c(39)),
    ("step_6c",   (4765, 18300, 5855, 18570),     c(6),     c(39)),
    ("step_4c",   (4765, 18040, 5855, 18300),     c(4),     c(39)),
    ("step_2c",   (4765, 17770, 5855, 18040),     c(2),     c(39)),
    ("garage",    (0, 230, 5915, 6155),           c(-4),    c(28)),
    ("garage_n",  (0, 6155, 5415, 6955),          c(-4),    c(28)),
    ("landing",   (4330, 5900, 5300, 6840),       c(-2),    c(28)),
    ("guest",     (5915, 230, 9190, 5200),        c(-3),    c(28)),
    ("guest_e",   (7650, 5200, 9190, 5330),       c(-3),    c(28)),
    ("guest_st1", (5915, 5200, 7650, 5490),       -130,     c(28)),
    ("bed_wing",  (0, 0, 9190, 25630),            c(0),     c(28)),   # everything else
]
PORCH = dict(rect=(7790, 5330, 9190, 8040), fl=c(-1), cl=c(28))
ALFRESCO = dict(rect=(1500, 25630, 6640, 28580), fl=c(7), cl=c(39))
ALFRESCO_POSTS = [(1550, 28490), (6550, 28490)]   # 90 SHS, south-west corner
SLAB_BOTTOM = -600

# Ceiling step where the 39c living ceiling meets the 28c hall over the steps.
BULKHEADS = [
    # (x0, y0, x1, y1, z0, z1)
    (4765, 17700, 5855, 17790, c(28), c(39)),
    # kitchen bulkhead, 292 high, over bench run (hatched on plan)
    (1730, 19650, 2400, 25400, c(39) - 292, c(39)),
]

# Door-width gaps the header probe would bridge but which are open passages
# (main hall at the master/WIR end, opposite the office, and the stair head).
HEADER_EXCLUDE = [(4700, 9500, 5830, 9700), (4800, 16850, 5820, 17000), (4800, 18550, 5910, 18700)]

# Stud/dryline walls shown dashed on the plan (not in the brick fill layer).
STUD_WALLS = [
    # (x0, y0, x1, y1, z0, z1)
    (1730, 21160, 2440, 21250, c(8), c(39)),
    (3290, 21160, 4720, 21250, c(8), c(39)),
]

# ---------------------------------------------------------------------------
# Openings.  Size labels on the plan are "HxW": H = courses high, W = mm wide.
# Rule (checked against all four elevations): tall units (H >= 25) start at
# floor level; smaller windows have their head at 25c in the 0c wing.  The
# two living-zone highlight windows are taken off elevation 2.
HEAD_OVERRIDES = {"8x2910": c(27), "6x1110": c(33)}
DEFAULT_HEAD = c(25)
INTERNAL_DOOR_HEAD = 2100      # above the local floor (2040 leaf + frame)
INTERNAL_DOOR_LEAF = 2040

# Openings with no size label on the plan.
MANUAL_OPENINGS = {
    "garage_door": dict(edge_y=230, x0=590, x1=5640, sill=c(-4), head=c(25), kind="garage"),
    "entry_door": dict(edge_x=7790, y0=6410, y1=8040, sill=c(0), head=c(25), kind="entry",
                       door_y0=6990, door_y1=8010),
}

FRONT_PIERS_TOP = c(28)
# Brick over the recessed garage-door and guest-window bays, in front of the wall.
FRONT_HEADERS = [(590, 0, 5640, 230), (6710, 0, 8760, 230)]

# ---------------------------------------------------------------------------
# Roof: Colorbond, 25 deg 38 min, hipped, 500 eaves.  Built as overlapping
# hipped rectangles whose upper envelope forms hips and valleys.  Eave height
# is set so the roof plane passes through the wall plate (28c / 39c).
import math
PITCH = math.radians(25 + 38 / 60)
SLOPE = math.tan(PITCH)
EAVE = 500
E_MAIN = c(28) - EAVE * SLOPE
E_LIVING = c(39) - EAVE * SLOPE
# The alfresco is lined at 39c right out to its posts, so its 300 eave sits a
# little higher than the rest of the living roof.
E_ALFRESCO = c(39) + 40 - 300 * SLOPE
ROOF_RECTS = [
    # name, (x0, y0, x1, y1), eave z, gable edges
    ("main_front", (-500, -150, 9690, 11330), E_MAIN, {"S"}),
    ("main_rear", (1000, 5000, 9690, 20500), E_MAIN, set()),   # rear hip buried in the living roof
    ("living_a", (1000, 17300, 9690, 22730), E_LIVING, set()),
    ("living_b", (1000, 17300, 9190, 26130), E_LIVING, set()),
    ("alfresco", (1000, 24500, 7140, 28880), E_ALFRESCO, set()),
]
ROOF_CLIP_X0 = 0          # nothing crosses the zero-lot boundary wall
GABLE_FRONT = dict(x0=0, x1=9190, y0=0, y1=230, z0=c(28))
ROOF_THICK = 40
FASCIA_H = 200

# ---------------------------------------------------------------------------
# Joinery (from the kitchen, laundry, bathroom and ensuite detail sheets).
# Each item: (group, material, x0, y0, x1, y1, z0, z1) with z relative to the
# room floor; FL is added in build_model from the zone at the item's centre.
BENCH_H = 943
KICK = 120
JOINERY = [
    # kitchen (sheet K/S): 650 bench run, 1,000 fridge recess, 900 island
    ("Kitchen", "Cabinet", 1730, 22150, 2350, 25400, KICK, BENCH_H - 20),
    ("Kitchen", "Benchtop", 1730, 22150, 2380, 25400, BENCH_H - 20, BENCH_H),
    ("Kitchen", "Cabinet", 1730, 22150, 2080, 25400, 1643, 2370),          # overheads
    ("Kitchen", "Appliance", 1780, 23380, 2290, 24180, BENCH_H, BENCH_H + 6),  # induction hob
    ("Kitchen", "Appliance", 1760, 21270, 2460, 22100, 0, 1800),          # fridge
    ("Kitchen", "Cabinet", 3650, 22180, 4260, 24380, KICK, BENCH_H - 20),  # island
    ("Kitchen", "Benchtop", 3630, 22160, 4530, 24400, BENCH_H - 20, BENCH_H),
    ("Kitchen", "Appliance", 3720, 23560, 4190, 24150, BENCH_H - 200, BENCH_H + 2),  # sink
    # scullery
    ("Kitchen", "Cabinet", 1730, 19700, 2350, 21100, KICK, BENCH_H - 20),
    ("Kitchen", "Benchtop", 1730, 19700, 2380, 21100, BENCH_H - 20, BENCH_H),
    ("Kitchen", "Cabinet", 1730, 19700, 2080, 21100, 1643, 2370),
    # pantry shelving
    ("Kitchen", "Shelving", 4270, 19700, 4720, 21110, 0, 1700),
    # laundry (sheet L): 750 WM recess, 1,000 trough cabinet
    ("Laundry", "Appliance", 1790, 17900, 2390, 18500, 0, 850),             # washing machine
    ("Laundry", "Cabinet", 2480, 17870, 3480, 18500, KICK, BENCH_H - 20),
    ("Laundry", "Benchtop", 2480, 17870, 3480, 18520, BENCH_H - 20, BENCH_H),
    ("Laundry", "Shelving", 4270, 17950, 4720, 19550, 0, 1800),            # WIL shelves
    # ensuite (sheet E): 1,410 vanity, 550 deep, top at 800
    ("Ensuite", "Cabinet", 2500, 13760, 3900, 14290, 150, 780),
    ("Ensuite", "Benchtop", 2490, 13740, 3910, 14290, 780, 800),
    ("Ensuite", "Sanitary", 3440, 14640, 3780, 15050, 0, 400),
    ("Ensuite", "Sanitary", 3430, 14880, 3790, 15050, 400, 800),
    ("Ensuite", "Glass", 2700, 14450, 2710, 15260, 0, 2000),               # shower screen
    # bathroom & WC (sheet B)
    ("Bathroom", "Sanitary", 7200, 12050, 8720, 12760, 0, 550),            # bath
    ("Bathroom", "Cabinet", 8440, 13360, 8940, 13820, 150, 780),
    ("Bathroom", "Benchtop", 8430, 13350, 8950, 13830, 780, 800),
    ("Bathroom", "Glass", 7000, 13900, 7900, 13910, 0, 2000),              # shower screen
    ("Bathroom", "Sanitary", 6190, 12050, 6560, 12460, 0, 400),            # WC pan
    ("Bathroom", "Sanitary", 6180, 12050, 6570, 12230, 400, 800),          # cistern
    # robes (sliding doors, 600 deep)
    ("Robes", "Robe", 6860, 14920, 8960, 15390, 0, 2100),
    ("Robes", "Robe", 6860, 11410, 8960, 11900, 0, 2100),
    ("Robes", "Shelving", 3270, 10780, 3720, 12550, 0, 1800),             # WIR
    ("Robes", "Shelving", 4270, 10780, 4720, 12550, 0, 1800),
]

# Floor finishes laid over the slab (x0, y0, x1, y1, material)
FINISHES = [
    (230, 7070, 4240, 10770, "Carpet"),      # master
    (3270, 10770, 4720, 12640, "Carpet"),    # WIR
    (5900, 8270, 8960, 11410, "Carpet"),     # bed 2
    (5900, 11410, 8960, 11900, "Carpet"),
    (5900, 15390, 8960, 18580, "Carpet"),    # bed 3
    (5900, 14920, 8960, 15390, "Carpet"),
    (1730, 15350, 4720, 17780, "Carpet"),    # office
    (5940, 460, 8960, 5100, "Carpet"),       # guest
    (1730, 12640, 4720, 15260, "Tile"),      # ensuite + WC
    (6000, 12000, 8960, 14920, "Tile"),      # bath + WC
    (1730, 17870, 3730, 19560, "Tile"),      # laundry
    (0, 230, 5915, 6955, "Concrete"),        # garage
]

# ---------------------------------------------------------------------------
# Site (feature survey + site plan).  Lot 11.45 m wide x 41.91 / 42.11 m deep.
# Boundaries relative to the building: zero-lot garage 50 mm off the left
# boundary, 6.06 m front setback to the garage, 2.708 m on the right.
LOT = dict(x0=-50, x1=11400, y_front=-6060, y_rear_left=35850, y_rear_right=36050)
VERGE_Y0 = -10000
ROAD = dict(y0=-18000, y1=VERGE_Y0 - 300)
KERB_W = 300
# Ground profile along Y (same across the lot), mm relative to FFL.  Natural
# contours 10.5 -> 13.35 m front to rear; the pad is benched at about -2c in
# front of the living step and about 6c around the living wing, with a
# retaining wall across both side setbacks where the bench steps.
GROUND = [
    (-18000, -1350), (-10000, -1300), (-6060, -1250), (-600, -400),
    (230, -360), (5300, -260), (17400, -170), (17500, 480),
    (28580, 520), (31500, 700), (36200, 1550),
]
RETAINING = [  # (x0, y0, x1, y1, z0, z1)
    (-50, 17400, 1500, 17500, -400, 560),
    (9190, 17400, 11400, 17500, -400, 560),
]
DRIVEWAY = [(0, 230), (5640, 230), (5345, -6060), (845, -6060)]
CROSSOVER = [(845, -6060), (5345, -6060), (5345, VERGE_Y0), (845, VERGE_Y0)]
PATHS = [  # paved areas (x0, y0, x1, y1)
    (5640, -1200, 9350, 0),
    (9190, -1200, 10400, 8040),
]
FENCES = [  # (x0, y0, x1, y1, height) thin boundary fences
    (11380, -400, 11400, 36050, 2000),
    (-50, 35850, 11400, 35870, 1800),
]
SITE_OBJECTS = [  # (name, material, x0, y0, x1, y1, height above ground)
    ("Rainwater tank", "Tank", 650, 19720, 1450, 22320, 1800),
    ("Heat pump HWS", "Steel", 700, 15050, 1250, 15600, 1800),
    ("AC unit", "Steel", 1060, 11450, 1450, 12460, 900),
    ("Letterbox", "Brick", 6200, -5900, 6600, -5500, 1200),
]

# ---------------------------------------------------------------------------
# Suggested walkthrough: camera keyframes (x, y, look-at x, look-at y, label).
# Shown in the model as orange floor arrows (group Walkthrough_Markers) whose
# poles get taller along the sequence.  Eye height ~1.6 m above the floor.
WALKTHROUGH = [
    (3000, -12000, 4600, 3000, "Street, facing the house"),
    (4200, -3800, 8800, 2500, "Driveway, turning towards the porch path"),
    (9900, 2200, 9900, 6500, "Side path to the porch"),
    (8600, 6400, 7700, 7400, "Porch, facing the front door"),
    (7100, 7500, 5300, 7600, "Entry, turning into the hall"),
    (5300, 8800, 5300, 16000, "Hall, looking down its length"),
    (5300, 16900, 5300, 19600, "Foot of the steps"),
    (5300, 19400, 7600, 23500, "Top of the steps, living opens up"),
    (7600, 20300, 2800, 23600, "Living, looking to the kitchen"),
    (5300, 23200, 2200, 23700, "Kitchen island"),
    (5200, 24600, 4300, 27500, "Dining, out through the sliding doors"),
    (4300, 27700, 4300, 33000, "Alfresco, looking over the back garden"),
]
