"""Terminal Dawn - power base (CadQuery).

The base bolts under the deck and carries:
  - 12 x 18650 cells (1S12P) in single-cell holders on a drop-out battery tray.  Every cell is
    located by tray walls on all four sides, pressed down by its own TPU bumper, and kept apart
    from its neighbours by tall row walls, so nothing can rattle.
  - a sleeve for 2 x Voltaic P105 ETFE panels (slides out of the right side; the panels stay
    tethered to two panel jacks so the deck can be used while they charge).
  - a gasketed media cassette: 10 USB sticks (dummy USB-A sockets) + 24 microSD + desiccant.
  - bays for the 1S MPPT charger, 5 V 3 A+ boost, 1S BMS, the bq24074 (USB-C charging),
    the LC709203F fuel gauge, the e-ink status display + its MCU, a main power switch and
    a status button.

Same world frame as terminal_dawn.py: deck underside at Z = 0, so the base spans
Z = -BASE_H .. 0.  Every dimension is a named variable in the PARAMETERS block.
"""
import math

import cadquery as cq

import terminal_dawn as T
from terminal_dawn import box, cyl, prism

# =============================================================================
# PARAMETERS
# =============================================================================

# --- Shell ------------------------------------------------------------------
BASE_WALL = 2.5
BASE_FLOOR = 2.5
BASE_CHAMFER = 1.5          # bottom edge chamfer
PLATE_T = 3.0               # cell ceiling / sleeve floor plates
TRAY_PLATE_T = 2.5          # battery tray + media cassette floor plates (screw on from below)
OPEN_CLR = 0.3              # floor opening around tray walls
SEAM_KEY = (6.0, 6.0, 4.0)  # X=0 seam tongue: length, width, height (front zone floor)
SEAM_KEY_Y = 41.0

# --- Cells: 12 x 18650, 1S12P, in single-cell holders -------------------------
CELL_D, CELL_L = 18.6, 65.2
CELL_COLS, CELL_ROWS = 2, 6           # 2 holders end to end along X, 6 rows along Y
HOLDER_L, HOLDER_W = 76.5, 20.7       # single 18650 holder footprint. CONFIRM against your holders
HOLDER_BASE_T = 1.2                   # holder floor under the cell. CONFIRM
HOLDER_CLR = 0.3
POCKET_WALL = 1.2
ROW_WALL_BELOW_TOP = 3.0              # row walls stop this far below the cell tops
END_NOTCH_W = 8.0                     # wire notch in the pocket end walls (holder tabs / leads)
BUS_GAP = 1.6                         # between the two holder columns (plate joint sits over it)
BAY_X0, BAY_Y0 = -158.0, 57.6         # outer corner of the pocket grid
PILLAR_Y = 3.0                        # tray pillars that carry the plates (at the row walls)
BUMPER_W, BUMPER_L = 6.0, 50.0        # TPU bumper per cell (press-fits into the plate)
BUMPER_H = 2.5                        # below the plate
BUMPER_TONGUE = 1.2                   # into the plate slot
BUMPER_SQUEEZE = 0.5                  # preload on the cell
CELL_WH = 3.6 * 3.45                  # per cell (3400-3500 mAh class)

# --- Solar panels: Voltaic P105 (Adafruit 5367), 2 stacked ------------------
PANEL_L, PANEL_W, PANEL_T = 222.0, 137.0, 4.0     # CONFIRMED 13.7 x 22.2 x 0.4 cm
PANEL_N = 2
SLEEVE_CLR_XY = 0.75
SLEEVE_CLR_Z = 1.5
SLEEVE_LIP_T = 2.0
SLEEVE_X1 = 157.0           # inner face of the TPU mouth plug (panels end 0.5 short; clears the corner facet)
PANEL_JACK_D = 8.2          # panel-mount 3.5 x 1.1 DC jack. CONFIRM thread size
PANEL_JACK_Y = (160.0, 180.0)
PANEL_JACK_Z = 12.0         # above the base underside
PANEL_JACK_BODY = (12.0, 16.0)   # dia, depth behind the wall (keep-out)
PLUG_NOTCH = (7.0, 3.5)     # cable notches in the mouth plug

# --- Fastening --------------------------------------------------------------
COL_D = 10.0                # base -> deck/spine columns (M3 button head from below)
COL_CB_D = 6.8              # counterbore for the head
COL_CLAMP = 6.0             # solid column under the deck
POST_D = 7.6                # plate posts: M3 insert at the bottom (tray screw) and top (plate screw)
POSTS = ((-135.0, 47.5), (-112.0, 47.5), (-30.0, 47.5), (10.0, 47.5), (60.0, 47.5), (100.0, 47.5),
         (161.0, 100.0),
         (-135.0, 198.4), (-85.0, 198.4), (-33.0, 198.4), (33.0, 198.4), (85.0, 198.4), (135.0, 198.4))
LOW_BOSS_D, LOW_BOSS_H = 7.2, 6.0
BATT_LOW_BOSSES = ((8.4, 90.0), (8.4, 160.0))
MEDIA_LOW_BOSSES = ((17.3, 80.0), (17.3, 125.0), (150.0, 144.3))
BATT_SCREWS = ((-135.0, 47.5), (-112.0, 47.5), (-30.0, 47.5),
               (-135.0, 198.4), (-85.0, 198.4), (-33.0, 198.4)) + BATT_LOW_BOSSES
MEDIA_SCREWS = ((60.0, 47.5), (100.0, 47.5), (161.0, 100.0)) + MEDIA_LOW_BOSSES
PLATE_TAB_W = 12.0          # plate tabs reaching back to the rear posts

# --- Media cassette -----------------------------------------------------------
CAS_X = (21.3, 156.7)
CAS_Y = (57.6, 140.2)
CAS_WALL = 3.0
GASKET_W, GASKET_GROOVE, GASKET_PROUD, GASKET_SQUEEZE = 1.2, 1.0, 0.8, 0.4
STICKS_PER_ROW, STICK_ROWS = 5, 2
STICK_PITCH = 20.5
STICK_PLUG = (12.0, 4.5, 12.0)      # USB-A plug: width, thickness, length (USB spec)
STICK_SOCKET_CLR = 0.15
STICK_ROW_Z = (6.0, 16.0)           # socket centres above the cassette floor
STICK_BODY = (20.0, 60.0, 9.5)      # largest stick body that fits: width, length, thickness
SOCKET_BLOCK_D = 14.0
SD_CARD = (11.0, 15.0, 0.76)        # microSD
SD_SLOT = (11.4, 1.0, 9.0)          # slot: length, width, depth
SD_COLS, SD_PER_COL, SD_PITCH = 2, 12, 2.6
SD_X0, SD_Y0 = 24.8, 61.5
DESICCANT_Y0 = 98.0

# --- Electronics bays (board envelopes; CONFIRM against the boards you buy) ---
# name: (x0, y0, length X, width Y, height above the floor incl. standoff, standoff)
BOARDS = {
    "mppt": (91.0, 150.0, 50.0, 40.0, 16.0, 3.0),       # 1S solar MPPT charger, 3 A+ (generic)
    "boost": (12.0, 146.0, 30.0, 45.0, 14.0, 3.0),      # 5 V 3 A+ boost
    "bms": (45.0, 150.0, 20.0, 40.0, 6.0, 2.0),         # 1S protection board, 10 A+
    "fuel_gauge": (68.0, 152.0, 20.3, 25.4, 9.0, 2.0),  # Adafruit 4712 LC709203F (CONFIRMED 25.4 x 20.3)
    "eink_mcu": (72.0, 37.5, 21.0, 17.5, 7.0, 2.0),     # e.g. Seeed XIAO-size MCU
}
CRADLE_ARM, CRADLE_T, CRADLE_LIP = 6.0, 1.6, 3.0
RIB_Y = (141.5, 143.5)      # support wall between cassette and the rear bay row
RIB_GAPS = ((24.0, 36.0), (138.0, 148.0))

# --- Front: the I/O panel lives on the wrist rest (wrist_rest.py); the base has wire passes -----
FRONT_PASS = ((-1, -66.0, 36.0, 4.0, 30.0),      # side, facet X, half-width, z0, z1 (above the underside)
              (1, 95.0, 22.0, 6.0, 26.0))
WR_SCREWS = ((-100.0, 37.0), (-60.0, 22.0), (60.0, 22.0), (100.0, 37.0))   # wrist-rest flange -> base floor inserts

# --- Feet -------------------------------------------------------------------
PLATE_FEET = ((-148.0, 72.0), (-148.0, 186.0), (-12.0, 186.0), (40.0, 70.0), (145.0, 70.0))
FLOOR_FEET = ((60.0, 176.0), (150.0, 176.0))   # front feet are on the wrist rest
FLOOR_VENTS = ((18.0, 36.0, 158.0, 182.0), (97.0, 135.0, 158.0, 182.0))   # under the boost and the MPPT

# --- Audio bar interface (rear wall) ----------------------------------------------
BAR_SCREW_X = (-148.0, -20.0, 20.0, 148.0)       # M3 from inside the bar into rear-wall inserts
BAR_SCREW_Z = 12.0
BAR_BOSS = (8.0, 6.0)                            # width, depth inside the rear wall
BASE_PASS_LOW = (38.0, 54.0, 5.0, 15.0)          # x0, x1, z0, z1 (above underside): power + data to the bar
BASE_PASS_TOP_X = (-80.0, -69.0)                 # above the cell ceiling: USB leads to the left facet

# =============================================================================
# DERIVED
# =============================================================================

BASE_H = HOLDER_BASE_T + CELL_D + BUMPER_H - BUMPER_SQUEEZE + PLATE_T + PANEL_N * PANEL_T + SLEEVE_CLR_Z
Z0 = -BASE_H                              # base underside
FLOOR_TOP = Z0 + BASE_FLOOR
CELL_AXIS_Z = Z0 + HOLDER_BASE_T + CELL_D / 2
CELL_TOP_Z = Z0 + HOLDER_BASE_T + CELL_D
CEIL_Z0 = CELL_TOP_Z + BUMPER_H - BUMPER_SQUEEZE     # plate underside
SLEEVE_Z0 = CEIL_Z0 + PLATE_T                         # sleeve floor (plate top)
ROW_TOP_Z = CELL_TOP_Z - ROW_WALL_BELOW_TOP

POCKET_L = HOLDER_L + 2 * HOLDER_CLR
POCKET_W = HOLDER_W + 2 * HOLDER_CLR
COL_X = [BAY_X0 + POCKET_WALL, BAY_X0 + 3 * POCKET_WALL + POCKET_L + BUS_GAP]   # pocket inner x0 per column
BAY_X1 = COL_X[1] + POCKET_L + POCKET_WALL
JOINT_X = BAY_X0 + 2 * POCKET_WALL + POCKET_L + BUS_GAP / 2
BUS_X = (COL_X[0] + POCKET_L, COL_X[1])               # outer faces of the two bus-side walls
ROW_Y = [BAY_Y0 + POCKET_WALL + k * (POCKET_W + POCKET_WALL) for k in range(CELL_ROWS)]  # pocket inner y0
BAY_Y1 = ROW_Y[-1] + POCKET_W + POCKET_WALL
BATT_OPEN = (BAY_X0 - 1.5, BAY_X1 + 1.5, BAY_Y0 - OPEN_CLR, BAY_Y1 + OPEN_CLR)

REAR_COLUMNS = [(x, y) for x, y in T.spine_boss_positions() if y > (T.SPINE_Y0 + T.SPINE_Y1) / 2]
COLUMNS = REAR_COLUMNS + list(T.BASE_FRONT_COLUMNS)

SLEEVE_Y1 = min(y for _, y in REAR_COLUMNS) - COL_D / 2 - 0.3 - SLEEVE_LIP_T
SLEEVE_Y0 = SLEEVE_Y1 - (PANEL_W + 2 * SLEEVE_CLR_XY)
PANEL_X1 = SLEEVE_X1 - 0.5
SLEEVE_X0 = PANEL_X1 - PANEL_L - 0.5
PLATE_Y0 = 44.0

MEDIA_OPEN = (CAS_X[0] - OPEN_CLR, CAS_X[1] + OPEN_CLR, CAS_Y[0] - OPEN_CLR, CAS_Y[1] + OPEN_CLR)
CAS_TOP_Z = CEIL_Z0 - GASKET_PROUD + GASKET_SQUEEZE
FOOT_RECESS_D = T.FOOT_D / math.cos(math.radians(22.5)) + 2 * T.FIT_CLR   # octagon feet


# =============================================================================
# HELPERS
# =============================================================================

def planform(offset=0.0):
    wp = cq.Workplane("XY").polyline(T.DECK_PLANFORM).close()
    return wp.offset2D(offset, "intersection") if offset else wp


def planform_prism(z0, h, offset=0.0):
    return planform(offset).extrude(h).translate((0, 0, z0))


def ycyl(x, y0, z, length, d):
    """Cylinder along +Y."""
    return cyl(0, 0, 0, length, d).rotate((0, 0, 0), (1, 0, 0), -90).translate((x, y0, z))


def xcyl(x0, y, z, length, d):
    """Cylinder along +X."""
    return cyl(0, 0, 0, length, d).rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, y, z))


def _facet_points():
    pts = T.DECK_PLANFORM
    i = next(k for k, (x, y) in enumerate(pts) if abs(y) < 1e-6 and x > 0)
    return pts[i], pts[(i + 1) % len(pts)]


def facet(side, x):
    """Point on the left (-1) / right (+1) front facet at X = x, and the local->world rotation.

    Local frame: X' along the facet, Y' into the case (outer face at Y' = 0), Z up."""
    (ax, ay), (bx, by) = _facet_points()
    t = (abs(x) - ax) / (bx - ax)
    px, py = side * abs(x), ay + t * (by - ay)
    ang = math.degrees(math.atan2(by - ay, bx - ax))
    return (px, py), (ang if side > 0 else -ang)


def on_facet(shape, side, x, offset=0.0):
    """offset > 0 moves the frame outward (the wrist rest's front face is the facet pushed out by WR_D)."""
    (px, py), ang = facet(side, x)
    a = math.radians(ang)
    ix, iy = -math.sin(a), math.cos(a)          # local +Y' (into the case) in world
    return shape.rotate((0, 0, 0), (0, 0, 1), ang).translate((px - offset * ix, py - offset * iy, 0))


def board_cradle(x0, y0, L, W, standoff, floor=None):
    """Corner Ls + standoff pads for a board without known holes (secure with foam tape / a tie)."""
    c, out = CRADLE_T, None
    g = 0.4
    FLOOR_TOP = globals()["FLOOR_TOP"] if floor is None else floor  # noqa: N806
    for cx, sx in ((x0 - g, -1), (x0 + L + g, 1)):
        for cy, sy in ((y0 - g, -1), (y0 + W + g, 1)):
            a = box(min(cx, cx + sx * c), max(cx, cx + sx * c), min(cy - sy * CRADLE_ARM, cy + sy * c),
                    max(cy - sy * CRADLE_ARM, cy + sy * c), FLOOR_TOP - 0.01, FLOOR_TOP + standoff + CRADLE_LIP)
            b = box(min(cx - sx * CRADLE_ARM, cx + sx * c), max(cx - sx * CRADLE_ARM, cx + sx * c),
                    min(cy, cy + sy * c), max(cy, cy + sy * c), FLOOR_TOP - 0.01, FLOOR_TOP + standoff + CRADLE_LIP)
            pad = box(min(cx, cx - sx * 4), max(cx, cx - sx * 4), min(cy, cy - sy * 4), max(cy, cy - sy * 4),
                      FLOOR_TOP - 0.01, FLOOR_TOP + standoff)
            for s_ in (a, b, pad):
                out = s_ if out is None else out.union(s_)
    return out


# =============================================================================
# BASE SHELL (two halves, split at X = 0)
# =============================================================================

def base_full():
    outer = planform_prism(Z0, BASE_H)
    try:
        outer = outer.faces("<Z").edges().chamfer(BASE_CHAMFER)
    except Exception:
        pass
    sh = outer.cut(planform_prism(FLOOR_TOP, BASE_H, -BASE_WALL))
    inner_clip = planform_prism(Z0 - 1, BASE_H + 2, -0.01)


    # columns (base -> deck / spine), plate posts, low tray bosses, support rib
    for x, y in COLUMNS:
        sh = sh.union(cyl(x, y, Z0 + 0.5, BASE_H - 0.5, COL_D).intersect(inner_clip))
    for x, y in POSTS:
        sh = sh.union(cyl(x, y, FLOOR_TOP - 0.01, CEIL_Z0 - FLOOR_TOP, POST_D).intersect(inner_clip))
    for x, y in BATT_LOW_BOSSES + MEDIA_LOW_BOSSES:
        sh = sh.union(cyl(x, y, FLOOR_TOP - 0.01, LOW_BOSS_H, LOW_BOSS_D))
    rib = box(MEDIA_OPEN[0], MEDIA_OPEN[1], RIB_Y[0], RIB_Y[1], FLOOR_TOP - 0.01, CEIL_Z0)
    for g0, g1 in RIB_GAPS:
        rib = rib.cut(box(g0, g1, RIB_Y[0] - 1, RIB_Y[1] + 1, FLOOR_TOP - 1, FLOOR_TOP + 8))
    sh = sh.union(rib)

    for x in BAR_SCREW_X:
        bw, bd = BAR_BOSS
        sh = sh.union(box(x - bw / 2, x + bw / 2, T.SPINE_Y1 - BASE_WALL - bd, T.SPINE_Y1 - 0.5,
                          FLOOR_TOP - 0.01, Z0 + BAR_SCREW_Z + bw / 2))
    for x, y in WR_SCREWS:
        sh = sh.union(cyl(x, y, FLOOR_TOP - 0.01, LOW_BOSS_H, LOW_BOSS_D).intersect(inner_clip))

    # board cradles
    for name, (x0, y0, L, W, H, so) in BOARDS.items():
        sh = sh.union(board_cradle(x0, y0, L, W, so).intersect(inner_clip))

    # seam key at X = 0 (front zone): socket block in the right half, tongue on the left
    kl, kw, kh = SEAM_KEY
    ky = SEAM_KEY_Y
    sh = sh.union(box(-0.01, kl + 4, ky - kw / 2 - 3, ky + kw / 2 + 3, FLOOR_TOP - 0.01, FLOOR_TOP + kh))

    # --- cuts ---------------------------------------------------------------
    # floor openings
    bx0, bx1, by0, by1 = BATT_OPEN
    sh = sh.cut(box(bx0, bx1, by0, by1, Z0 - 1, FLOOR_TOP + 0.5))
    mx0, mx1, my0, my1 = MEDIA_OPEN
    sh = sh.cut(box(mx0, mx1, my0, my1, Z0 - 1, CEIL_Z0))
    # column holes + counterbores
    for x, y in COLUMNS:
        sh = sh.cut(cyl(x, y, Z0 - 1, BASE_H + 2, T.M3_CLEAR_D))
        sh = sh.cut(cyl(x, y, Z0 - 1, BASE_H - COL_CLAMP + 1, COL_CB_D))
    # inserts: post bottoms (tray screws), post tops (plate screws), low bosses
    for x, y in POSTS:
        sh = sh.cut(cyl(x, y, Z0 - 1, T.M3_INSERT_L + 1, T.M3_INSERT_D))
        sh = sh.cut(cyl(x, y, CEIL_Z0 - T.M3_INSERT_L, T.M3_INSERT_L + 1, T.M3_INSERT_D))
    for x, y in BATT_LOW_BOSSES + MEDIA_LOW_BOSSES:
        sh = sh.cut(cyl(x, y, Z0 - 1, T.M3_INSERT_L + 1, T.M3_INSERT_D))
    # wrist-rest flange inserts and wire passes into the wrist rest
    for x, y in WR_SCREWS:
        sh = sh.cut(cyl(x, y, Z0 - 1, T.M3_INSERT_L + 1, T.M3_INSERT_D))
    for side, x, hw, za, zb in FRONT_PASS:
        sh = sh.cut(on_facet(box(-hw, hw, -1, BASE_WALL + 1, Z0 + za, Z0 + zb), side, x))
    # panel jacks (right wall)
    for y in PANEL_JACK_Y:
        sh = sh.cut(xcyl(150.0, y, Z0 + PANEL_JACK_Z, 30.0, PANEL_JACK_D))
    # sleeve mouth (right wall, above the plate)
    sh = sh.cut(box(SLEEVE_X1 - 6.0, 200.0, SLEEVE_Y0, SLEEVE_Y1, SLEEVE_Z0, 1.0))   # also clears the corner facet
    # floor vents under the boost and the MPPT (the audio bar covers the rear wall)
    for x0, x1, y0, y1 in FLOOR_VENTS:
        x = x0
        while x + 2.5 <= x1:
            sh = sh.cut(box(x, x + 2.5, y0, y1, Z0 - 1, FLOOR_TOP + 0.5))
            x += 5.5
    # audio bar: rear-wall inserts and wire passes
    for x in BAR_SCREW_X:
        sh = sh.cut(ycyl(x, T.SPINE_Y1 - BASE_WALL - BAR_BOSS[1] + 1.5, Z0 + BAR_SCREW_Z, 10, T.M3_INSERT_D))
    x0, x1, za, zb = BASE_PASS_LOW
    sh = sh.cut(box(x0, x1, T.SPINE_Y1 - BASE_WALL - 1, T.SPINE_Y1 + 1, Z0 + za, Z0 + zb))
    sh = sh.cut(box(BASE_PASS_TOP_X[0], BASE_PASS_TOP_X[1], T.SPINE_Y1 - BASE_WALL - 1, T.SPINE_Y1 + 1,
                    SLEEVE_Z0 + 0.5, -1.0))
    # feet recesses (floor feet)
    for x, y in FLOOR_FEET:
        sh = sh.cut(cyl(x, y, Z0 - 1, T.FOOT_RECESS + 1, FOOT_RECESS_D))
    return sh


def base_parts():
    sh = base_full()
    left = sh.intersect(box(-500, 0, -10, 400, -100, 10))
    right = sh.intersect(box(0, 500, -10, 400, -100, 10))
    kl, kw, kh = SEAM_KEY
    ky = SEAM_KEY_Y
    tongue = box(-0.01, kl, ky - kw / 2, ky + kw / 2, FLOOR_TOP + 0.6, FLOOR_TOP + kh - 0.6)
    left = left.union(box(-kl - 4, 0.01, ky - kw / 2 - 3, ky + kw / 2 + 3, FLOOR_TOP - 0.01, FLOOR_TOP + kh)).union(tongue)
    right = right.cut(box(-0.01, kl + T.TOL_KEY, ky - kw / 2 - T.TOL_KEY, ky + kw / 2 + T.TOL_KEY,
                          FLOOR_TOP + 0.6 - T.TOL_KEY, FLOOR_TOP + kh - 0.6 + T.TOL_KEY))
    return {"base_left": left, "base_right": right}


# =============================================================================
# PLATES (cell ceiling = left, sleeve floor = right; joint over the bus gap)
# =============================================================================

def _plate_outline(x0, x1, tab_xs):
    p = box(x0, x1, PLATE_Y0, SLEEVE_Y1 + SLEEVE_LIP_T, CEIL_Z0, SLEEVE_Z0)
    for x in tab_xs:
        p = p.union(box(x - PLATE_TAB_W / 2, x + PLATE_TAB_W / 2, SLEEVE_Y1, 201.5, CEIL_Z0, SLEEVE_Z0))
    p = p.intersect(planform_prism(CEIL_Z0 - 1, 20, -(BASE_WALL + 0.3)))
    for x, y in COLUMNS:
        p = p.cut(cyl(x, y, CEIL_Z0 - 1, 30, COL_D + 0.8))
    return p


def _plate_screws_and_slots(p, x0, x1):
    for x, y in POSTS:
        if x0 < x < x1:
            p = p.cut(cyl(x, y, CEIL_Z0 - 1, PLATE_T + 2, T.M3_CLEAR_D))
            p = p.cut(cq.Workplane("XY").circle(T.M3_CLEAR_D / 2).workplane(offset=T.M3_CSK_DEPTH)
                      .circle(T.M3_HEAD_D / 2).loft().translate((x, y, SLEEVE_Z0 - T.M3_CSK_DEPTH + 0.01)))
    for cx, cy in cell_centres():
        if x0 < cx < x1:
            p = p.cut(box(cx - BUMPER_L / 2 - 0.2, cx + BUMPER_L / 2 + 0.2, cy - BUMPER_W / 2 - 0.1, cy + BUMPER_W / 2 + 0.1,
                          CEIL_Z0 - 0.01, CEIL_Z0 + BUMPER_TONGUE))
    return p


def cell_ceiling():
    x0, x1 = -170.0, JOINT_X - 0.1
    p = _plate_outline(x0, x1, [x for x, y in POSTS if y > 190 and x < JOINT_X])
    return _plate_screws_and_slots(p, x0, x1)


def sleeve_floor():
    x0, x1 = JOINT_X + 0.1, 170.0
    p = _plate_outline(x0, x1, [x for x, y in POSTS if y > 190 and x > JOINT_X])
    lip_top = -0.3
    lips = box(SLEEVE_X0 - SLEEVE_LIP_T, SLEEVE_X1, SLEEVE_Y0 - SLEEVE_LIP_T, SLEEVE_Y0, SLEEVE_Z0 - 0.01, lip_top)
    lips = lips.union(box(SLEEVE_X0 - SLEEVE_LIP_T, SLEEVE_X1, SLEEVE_Y1, SLEEVE_Y1 + SLEEVE_LIP_T, SLEEVE_Z0 - 0.01, lip_top))
    lips = lips.union(box(SLEEVE_X0 - SLEEVE_LIP_T, SLEEVE_X0, SLEEVE_Y0 - SLEEVE_LIP_T, SLEEVE_Y1 + SLEEVE_LIP_T,
                          SLEEVE_Z0 - 0.01, lip_top))
    for x, y in COLUMNS:
        lips = lips.cut(cyl(x, y, CEIL_Z0 - 1, 30, COL_D + 0.8))
    p = p.union(lips.intersect(planform_prism(CEIL_Z0 - 1, 20, -(BASE_WALL + 0.3))))
    return _plate_screws_and_slots(p, x0, x1)


def cell_bumper():
    b = box(-BUMPER_L / 2, BUMPER_L / 2, -BUMPER_W / 2, BUMPER_W / 2, 0, BUMPER_H + BUMPER_TONGUE)
    return b.faces("<Z").edges().chamfer(0.8)


def cell_centres():
    out = []
    for c in range(CELL_COLS):
        for r in range(CELL_ROWS):
            out.append((COL_X[c] + POCKET_L / 2, ROW_Y[r] + POCKET_W / 2))
    return out


# =============================================================================
# BATTERY TRAY + MEDIA CASSETTE (drop out of the underside)
# =============================================================================

def _tray_plate(x0, x1, y0, y1, screws):
    p = box(x0, x1, y0, y1, Z0 - TRAY_PLATE_T, Z0)
    p = p.intersect(planform_prism(Z0 - 5, 10, -1.0))
    p = p.edges("|Z").fillet(2.0) if False else p
    for x, y in COLUMNS:
        p = p.cut(cyl(x, y, Z0 - 5, 10, COL_CB_D + 1.2))
    for x, y in screws:
        p = p.cut(cyl(x, y, Z0 - 5, 10, T.M3_CLEAR_D))
        p = p.cut(cq.Workplane("XY").circle(T.M3_HEAD_D / 2).workplane(offset=T.M3_CSK_DEPTH)
                  .circle(T.M3_CLEAR_D / 2).loft().translate((x, y, Z0 - TRAY_PLATE_T - 0.01)))
    return p


def battery_tray():
    p = _tray_plate(-170.0, 12.9, PLATE_Y0, 203.0, BATT_SCREWS)
    grid = box(BAY_X0, BAY_X1, BAY_Y0, BAY_Y1, Z0 - 0.01, ROW_TOP_Z)
    for c in range(CELL_COLS):
        for r in range(CELL_ROWS):
            grid = grid.cut(box(COL_X[c], COL_X[c] + POCKET_L, ROW_Y[r], ROW_Y[r] + POCKET_W, Z0, ROW_TOP_Z + 1))
            cy = ROW_Y[r] + POCKET_W / 2
            for xw in (COL_X[c] - POCKET_WALL - 0.5, COL_X[c] + POCKET_L - 0.5):
                grid = grid.cut(box(xw, xw + POCKET_WALL + 1, cy - END_NOTCH_W / 2, cy + END_NOTCH_W / 2,
                                    Z0 + 2.0, ROW_TOP_Z + 1))
    # bus gap between the columns stays open except for the pillars
    grid = grid.cut(box(BUS_X[0] + POCKET_WALL, BUS_X[1] - POCKET_WALL, BAY_Y0 - 1, BAY_Y1 + 1, Z0, ROW_TOP_Z + 1))
    tray = p.union(grid)
    # pillars at every row wall: bus gap + both outer ends, up to the plates
    for k in range(CELL_ROWS + 1):
        yw = BAY_Y0 + k * (POCKET_W + POCKET_WALL) + POCKET_WALL / 2
        for xa, xb in ((BUS_X[0], BUS_X[1]), (BAY_X0 - 1.2, BAY_X0 + POCKET_WALL), (BAY_X1 - POCKET_WALL, BAY_X1 + 1.2)):
            ya = min(max(yw - PILLAR_Y / 2, BAY_Y0), BAY_Y1 - PILLAR_Y)
            tray = tray.union(box(xa, xb, ya, ya + PILLAR_Y, Z0 - 0.01, CEIL_Z0 - 0.2))
    for x, y in PLATE_FEET:
        if x < 12.9:
            tray = tray.cut(cyl(x, y, Z0 - TRAY_PLATE_T - 1, T.FOOT_RECESS + 1, FOOT_RECESS_D))
    return tray


def media_cassette():
    p = _tray_plate(13.1, 170.0, PLATE_Y0, 148.0, MEDIA_SCREWS)
    x0, x1 = CAS_X
    y0, y1 = CAS_Y
    w = CAS_WALL
    walls = box(x0, x1, y0, y1, Z0 - 0.01, CAS_TOP_Z).cut(box(x0 + w, x1 - w, y0 + w, y1 - w, Z0, CAS_TOP_Z + 1))
    g = GASKET_W + 2 * 0.1
    groove = box(x0 + w / 2 - g / 2, x1 - w / 2 + g / 2, y0 + w / 2 - g / 2, y1 - w / 2 + g / 2,
                 CAS_TOP_Z - GASKET_GROOVE, CAS_TOP_Z + 1).cut(
        box(x0 + w / 2 + g / 2, x1 - w / 2 - g / 2, y0 + w / 2 + g / 2, y1 - w / 2 - g / 2, CAS_TOP_Z - 5, CAS_TOP_Z + 2))
    cas = p.union(walls).cut(groove)

    # USB stick socket block (sockets open toward -Y)
    sb_y1 = y1 - w
    sb_y0 = sb_y1 - SOCKET_BLOCK_D
    xs = stick_x_centres()
    sb = box(xs[-1] - STICK_PITCH / 2, x1 - w + 0.01, sb_y0, sb_y1 + 0.01, Z0 - 0.01, Z0 + STICK_ROW_Z[1] + 5.0)
    pw, pt, pl = STICK_PLUG
    for xc in xs:
        for zc in STICK_ROW_Z:
            sb = sb.cut(box(xc - pw / 2 - STICK_SOCKET_CLR, xc + pw / 2 + STICK_SOCKET_CLR, sb_y0 - 1, sb_y0 + pl,
                            Z0 + zc - pt / 2 - STICK_SOCKET_CLR, Z0 + zc + pt / 2 + STICK_SOCKET_CLR))
    cas = cas.union(sb)
    # microSD rack: 2 columns x 12 slots, cards stand on edge
    sl, sw_, sd = SD_SLOT
    rack_h = sd + 1.0
    rack = box(SD_X0, SD_X0 + SD_COLS * (sl + 1.0) + 1.0, SD_Y0, SD_Y0 + SD_PER_COL * SD_PITCH + 1.6,
               Z0 - 0.01, Z0 + rack_h)
    for c in range(SD_COLS):
        for k in range(SD_PER_COL):
            sx = SD_X0 + 1.0 + c * (sl + 1.0)
            sy = SD_Y0 + 1.6 + k * SD_PITCH
            rack = rack.cut(box(sx, sx + sl, sy, sy + sw_, Z0 + rack_h - sd, Z0 + rack_h + 1))
    cas = cas.union(rack)
    # desiccant pocket with slotted walls
    dx0, dx1 = x0 + w, SD_X0 + SD_COLS * (SD_SLOT[0] + 1.0) + 1.0
    dy0, dy1 = DESICCANT_Y0, sb_y1
    dp = box(dx0, dx1, dy0, dy1, Z0 - 0.01, Z0 + 14.0).cut(box(dx0, dx1 - 1.2, dy0 + 1.2, dy1, Z0, Z0 + 15))
    for k in range(5):
        dp = dp.cut(box(dx1 - 2, dx1 + 1, dy0 + 5 + k * 6, dy0 + 7.5 + k * 6, Z0 + 3, Z0 + 12))
    cas = cas.union(dp)
    for x, y in PLATE_FEET:
        if x > 13.1:
            cas = cas.cut(cyl(x, y, Z0 - TRAY_PLATE_T - 1, T.FOOT_RECESS + 1, FOOT_RECESS_D))
    return cas


def stick_x_centres():
    x1 = CAS_X[1] - CAS_WALL
    return [x1 - STICK_PITCH / 2 - k * STICK_PITCH for k in range(STICKS_PER_ROW)]


def media_gasket():
    x0, x1 = CAS_X
    y0, y1 = CAS_Y
    w = CAS_WALL
    g = GASKET_W
    h = GASKET_GROOVE + GASKET_PROUD
    ring = box(x0 + w / 2 - g / 2, x1 - w / 2 + g / 2, y0 + w / 2 - g / 2, y1 - w / 2 + g / 2, CAS_TOP_Z - GASKET_GROOVE,
               CAS_TOP_Z - GASKET_GROOVE + h)
    return ring.cut(box(x0 + w / 2 + g / 2, x1 - w / 2 - g / 2, y0 + w / 2 + g / 2, y1 - w / 2 - g / 2, -100, 100))


# =============================================================================
# SMALL PARTS
# =============================================================================

def sleeve_plug():
    """TPU plug for the sleeve mouth, with cable notches (panels can stay plugged into the jacks)."""
    p = box(SLEEVE_X1, 175.0, SLEEVE_Y0 + 0.1, SLEEVE_Y1 - 0.1, SLEEVE_Z0 + 0.1, -0.1)
    p = p.intersect(planform_prism(SLEEVE_Z0 - 1, 20))
    nw, nh = PLUG_NOTCH
    for y in (SLEEVE_Y0 + 12.0, SLEEVE_Y0 + 24.0):
        p = p.cut(box(SLEEVE_X1 - 1, 180, y - nw / 2, y + nw / 2, SLEEVE_Z0, SLEEVE_Z0 + nh))
    # finger pull
    p = p.cut(box(162.0, 180, SLEEVE_Y1 - 30, SLEEVE_Y1 - 10, -2.5, 1))
    return p


def foot_tall():
    f = cq.Workplane("XY").polygon(8, T.FOOT_D / math.cos(math.radians(22.5))).extrude(T.FOOT_H + TRAY_PLATE_T)
    return f.faces("<Z").edges().chamfer(1.0)


# =============================================================================
# REFERENCE COMPONENTS (not printed)
# =============================================================================

def ref_components():
    ref = {}
    cells = holders = None
    for cx, cy in cell_centres():
        c = xcyl(cx - CELL_L / 2, cy, CELL_AXIS_Z, CELL_L, CELL_D)
        h = box(cx - HOLDER_L / 2, cx + HOLDER_L / 2, cy - HOLDER_W / 2, cy + HOLDER_W / 2, Z0, Z0 + HOLDER_BASE_T)
        cells = c if cells is None else cells.union(c)
        holders = h if holders is None else holders.union(h)
    ref["cells"] = cells
    ref["holder_floors"] = holders
    pan = None
    for k in range(PANEL_N):
        z = SLEEVE_Z0 + SLEEVE_CLR_Z / 2 + k * PANEL_T
        b = box(PANEL_X1 - PANEL_L, PANEL_X1, SLEEVE_Y0 + SLEEVE_CLR_XY, SLEEVE_Y1 - SLEEVE_CLR_XY, z, z + PANEL_T)
        pan = b if pan is None else pan.union(b)
    ref["panels"] = pan
    boards = None
    for name, (x0, y0, L, W, H, so) in BOARDS.items():
        b = box(x0, x0 + L, y0, y0 + W, FLOOR_TOP + so, FLOOR_TOP + H)
        ref["board_" + name] = b
        boards = b if boards is None else boards.union(b)
    ref["boards"] = boards
    jacks = None
    for y in PANEL_JACK_Y:
        j = xcyl(T.DECK_HALF_W - BASE_WALL - PANEL_JACK_BODY[1] - 1.0, y, Z0 + PANEL_JACK_Z,
                 PANEL_JACK_BODY[1], PANEL_JACK_BODY[0])
        jacks = j if jacks is None else jacks.union(j)
    ref["jacks"] = jacks
    sticks = None
    bw, bl, bt = STICK_BODY
    pw, pt, pl = STICK_PLUG
    sb_y0 = CAS_Y[1] - CAS_WALL - SOCKET_BLOCK_D
    for xc in stick_x_centres():
        for zc in STICK_ROW_Z:
            s = box(xc - bw / 2, xc + bw / 2, sb_y0 - bl, sb_y0 - 0.2, Z0 + zc - bt / 2, Z0 + zc + bt / 2)
            s = s.union(box(xc - pw / 2, xc + pw / 2, sb_y0 - 0.3, sb_y0 + pl - 0.5, Z0 + zc - pt / 2, Z0 + zc + pt / 2))
            sticks = s if sticks is None else sticks.union(s)
    ref["sticks"] = sticks
    cards = None
    sl, sw_, sd = SD_SLOT
    cw, ch, ct = SD_CARD
    rack_h = sd + 1.0
    for c in range(SD_COLS):
        for k in range(SD_PER_COL):
            sx = SD_X0 + 1.0 + c * (sl + 1.0) + (sl - cw) / 2
            sy = SD_Y0 + 1.6 + k * SD_PITCH + (sw_ - ct) / 2
            cd = box(sx, sx + cw, sy, sy + ct, Z0 + rack_h - sd + 0.1, Z0 + rack_h - sd + 0.1 + ch)
            cards = cd if cards is None else cards.union(cd)
    ref["microsd"] = cards
    return ref
