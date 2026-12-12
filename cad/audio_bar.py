"""Terminal Dawn - rear audio bar (CadQuery).

A full-width bar behind the spine and the power base:
  - two sealed boxes at the ends, each with a 3" driver firing up beside the screen through a slatted baffle
  - a middle bay with the class-D amp; the Pi's rear-edge ports (USB-C power, audio) open into it through the
    spine rear wall, and every lead between the base, the spine and the amp runs through it.

Same world frame as terminal_dawn.py.  The bar spans Y = SPINE_Y1 .. SPINE_Y1 + BAR_D and
Z = base underside .. spine top.  Every dimension is a named variable in the PARAMETERS block.
"""
import math

import cadquery as cq

import power_base as P
import terminal_dawn as T
from terminal_dawn import box, cyl

# =============================================================================
# PARAMETERS
# =============================================================================

BAR_D = 92.0
BAR_WALL = 4.0
BAR_FLOOR = 3.0
BAR_CORNER_CHAMFER = 6.0     # rear vertical corners
BAR_TOP_CHAMFER = 3.0        # rear top edge
PLATE_T = 3.0                # baffles + middle cover, flush in a rebate
REBATE_W = 2.0
PARTITION_T = 5.0
BOSS_D = 8.0
SEAM_KEY = (6.0, 8.0, 4.0)

# --- 3" drivers: generic round-frame full range. CONFIRM against the drivers you buy ---
SPK_FRAME = 80.0             # round frame diameter
SPK_HOLE_PCD = 74.0          # 4 mounting holes at 45 deg on this circle
SPK_CONE_D = 70.0            # grille area
SPK_DEPTH = 45.0             # frame face -> back of magnet
SPK_MAGNET_D = 50.0
GRILLE_SLOT, GRILLE_PITCH = 2.5, 5.0
SPK_TILT = 22.0              # drivers toe out: the box tops are bevelled down toward the bar ends
SPK_SLOPE_POS = 48.0         # driver centre, measured down the bevel from its top edge
BAR_RAISE = 10.0             # bar top above the spine top (more box height for the tilted magnets)

# --- Amp: stereo class-D (PAM8406 / MAX98306 class), CONFIRM -------------------
AMP = (15.0, 255.0, 40.0, 30.0, 14.0, 3.0)   # x0, y0, length X, width Y, height incl. standoff, standoff
SPK_WIRE_D = 4.0             # partition grommet hole (seal with hot glue)

BAR_FEET = ((-150.0, 282.0), (-40.0, 282.0), (40.0, 282.0), (150.0, 282.0))

# =============================================================================
# DERIVED
# =============================================================================

X_HALF = T.DECK_HALF_W
Y0 = T.SPINE_Y1
Y1 = Y0 + BAR_D
Z_BOT = P.Z0
Z_TOP = T.SPINE_TOP_Z + BAR_RAISE
SPK_X = X_HALF - BAR_WALL - SPK_FRAME / 2 - 2.0
SPK_Y = (Y0 + Y1) / 2
PART_X1 = SPK_X - SPK_FRAME / 2 - 2.0          # inner face of the box partition (box side)
PART_X0 = PART_X1 - PARTITION_T                 # middle-bay side
CAV_Y = (Y0 + BAR_WALL, Y1 - BAR_WALL)
TILT = math.radians(SPK_TILT)
BEVEL_X0 = PART_X1                              # bevel starts at the partition
BEVEL_L = (X_HALF - BEVEL_X0) / math.cos(TILT) + 10.0


def bevel_point(s_along, side=1):
    """Point on the baffle underside plane (P'), s_along measured down the bevel from its top edge."""
    x = BEVEL_X0 + s_along * math.cos(TILT)
    z = Z_TOP - PLATE_T / math.cos(TILT) - s_along * math.sin(TILT)
    return side * x, z


def on_bevel(shape, side, s_along=SPK_SLOPE_POS, y=None):
    """Local frame: origin on P' at s_along, x' down the bevel, z' out of the baffle."""
    x, z = bevel_point(s_along)
    out = shape.rotate((0, 0, 0), (0, 1, 0), SPK_TILT).translate((x, SPK_Y if y is None else y, z))
    return out if side > 0 else out.mirror("YZ")


def bevel_halfspace(side, lift=0.0):
    """Everything above the baffle underside plane (+ lift) beyond the bevel start."""
    big = box(-SPK_SLOPE_POS - 50, BEVEL_L, -1000, 1000, lift, 300).translate((0, -SPK_Y, 0))
    return on_bevel(big, side).intersect(box(min(side * BEVEL_X0, side * 500), max(side * BEVEL_X0, side * 500),
                                             -1000, 1000, -500, 500))


def box_cavity(s):
    xa, xb = sorted((s * PART_X1, s * (X_HALF - BAR_WALL)))
    return xa, xb


def boss_points():
    """Middle-bay cover bosses (flat top)."""
    i = BOSS_D / 2 + 0.5
    return [(x, y) for x in (-PART_X0 + i, PART_X0 - i) for y in (CAV_Y[0] + i, CAV_Y[1] - i)]


def baffle_boss_local():
    """(s_along, y) of the baffle screw bosses in each box (clear of the round driver frame)."""
    i = BOSS_D / 2 + 0.5
    s_end = (X_HALF - BAR_WALL - BEVEL_X0) / math.cos(TILT) - i
    return [(s, y) for s in (i, s_end) for y in (CAV_Y[0] + i, CAV_Y[1] - i)]


# =============================================================================
# BODY
# =============================================================================

def bar_outer():
    b = box(-X_HALF, X_HALF, Y0, Y1, Z_BOT, Z_TOP)
    b = b.edges("|Z and >Y").chamfer(BAR_CORNER_CHAMFER)
    b = b.faces(">Z").edges(">Y").chamfer(BAR_TOP_CHAMFER)
    return b.faces("<Z").edges().chamfer(P.BASE_CHAMFER)


def bar_full():
    b = bar_outer()
    b = b.cut(box(-X_HALF + BAR_WALL, X_HALF - BAR_WALL, CAV_Y[0], CAV_Y[1], Z_BOT + BAR_FLOOR, Z_TOP + 1))
    # partitions (sealed boxes at the ends)
    for s in (-1, 1):
        xa, xb = sorted((s * PART_X0, s * PART_X1))
        b = b.union(box(xa, xb, CAV_Y[0] - 0.01, CAV_Y[1] + 0.01, Z_BOT + 0.5, Z_TOP))
    for x, y in boss_points():
        b = b.union(cyl(x, y, Z_BOT + 0.5, Z_TOP - PLATE_T - Z_BOT - 0.5, BOSS_D))
    for side in (-1, 1):
        for sa, y in baffle_boss_local():
            x, z = bevel_point(sa, side)
            b = b.union(cyl(x, y, Z_BOT + 0.5, z - Z_BOT + 10.0, BOSS_D))
    # amp cradle (corner posts)
    ax, ay, al, aw, ah, aso = AMP
    for cx in (ax - 2.0, ax + al):
        for cy in (ay - 2.0, ay + aw):
            b = b.union(box(cx, cx + 2.0, cy, cy + 2.0, Z_BOT + BAR_FLOOR - 0.01, Z_BOT + BAR_FLOOR + aso + 3.0))
    # bevelled box tops (the baffles sit on them) + middle-bay rebate
    for side in (-1, 1):
        b = b.cut(bevel_halfspace(side))
        for sa, y in baffle_boss_local():
            b = b.cut(on_bevel(cyl(0, 0, -T.M3_INSERT_L, T.M3_INSERT_L + 1, T.M3_INSERT_D), side, sa, y))
    b = b.cut(box(-PART_X0 - REBATE_W, PART_X0 + REBATE_W, CAV_Y[0] - REBATE_W, CAV_Y[1] + REBATE_W,
                  Z_TOP - PLATE_T, Z_TOP + 1))
    for x, y in boss_points():
        b = b.cut(cyl(x, y, Z_TOP - PLATE_T - T.M3_INSERT_L, T.M3_INSERT_L + 1, T.M3_INSERT_D))
    # front wall: openings shared with the spine rear wall and the base rear wall
    for x0, x1, za, zb in T.rear_openings():
        b = b.cut(box(x0, x1, Y0 - 1, CAV_Y[0] + 1, za, zb))
    x0, x1, za, zb = P.BASE_PASS_LOW
    b = b.cut(box(x0, x1, Y0 - 1, CAV_Y[0] + 1, Z_BOT + za, Z_BOT + zb))
    b = b.cut(box(P.BASE_PASS_TOP_X[0], P.BASE_PASS_TOP_X[1], Y0 - 1, CAV_Y[0] + 1, P.SLEEVE_Z0 + 0.5, -1.0))
    # screws into the base rear wall (heads inside the bar)
    for x in P.BAR_SCREW_X:
        b = b.cut(P.ycyl(x, Y0 - 1, Z_BOT + P.BAR_SCREW_Z, BAR_WALL + 2, T.M3_CLEAR_D))
        b = b.cut(P.ycyl(x, Y0 + 2.0, Z_BOT + P.BAR_SCREW_Z, 10, T.M3_HEAD_D + 0.6))
    # speaker leads through the partitions
    for s in (-1, 1):
        b = b.cut(P.xcyl(min(s * PART_X0, s * PART_X1) - 1, SPK_Y, Z_BOT + BAR_FLOOR + 6, PARTITION_T + 2, SPK_WIRE_D))
    # feet
    for x, y in BAR_FEET:
        b = b.cut(cyl(x, y, Z_BOT - 1, T.FOOT_RECESS + 1, P.FOOT_RECESS_D))
    return b


def bar_parts():
    b = bar_full()
    left = b.intersect(box(-500, 0, 0, 500, -100, 100))
    right = b.intersect(box(0, 500, 0, 500, -100, 100))
    kl, kw, kh = SEAM_KEY
    for y in (Y0 + 30.0, Y1 - 30.0):
        tongue = box(-0.01, kl, y - kw / 2, y + kw / 2, Z_BOT + BAR_FLOOR, Z_BOT + BAR_FLOOR + kh)
        left = left.union(tongue)
        right = right.union(box(0, kl + 4, y - kw / 2 - 3, y + kw / 2 + 3, Z_BOT + BAR_FLOOR - 0.01, Z_BOT + BAR_FLOOR + kh + 2))
        right = right.cut(box(-0.01, kl + T.TOL_KEY, y - kw / 2 - T.TOL_KEY, y + kw / 2 + T.TOL_KEY,
                              Z_BOT + BAR_FLOOR - 0.1, Z_BOT + BAR_FLOOR + kh + T.TOL_KEY))
    return {"bar_left": left, "bar_right": right}


# =============================================================================
# TOP PLATES
# =============================================================================

def _csk(p, x, y):
    p = p.cut(cyl(x, y, Z_TOP - PLATE_T - 1, PLATE_T + 2, T.M3_CLEAR_D))
    return p.cut(cq.Workplane("XY").circle(T.M3_CLEAR_D / 2).workplane(offset=T.M3_CSK_DEPTH)
                 .circle(T.M3_HEAD_D / 2).loft().translate((x, y, Z_TOP - T.M3_CSK_DEPTH + 0.01)))


def _csk_local(p, x, y):
    p = p.cut(cyl(x, y, -1, PLATE_T + 2, T.M3_CLEAR_D))
    return p.cut(cq.Workplane("XY").circle(T.M3_CLEAR_D / 2).workplane(offset=T.M3_CSK_DEPTH)
                 .circle(T.M3_HEAD_D / 2).loft().translate((x, y, PLATE_T - T.M3_CSK_DEPTH + 0.01)))


def baffle_local():
    """Baffle in the bevel frame: x' down the bevel from the driver centre, y = world Y - SPK_Y, z' 0..PLATE_T."""
    p = box(-SPK_SLOPE_POS, BEVEL_L - SPK_SLOPE_POS, Y0 - SPK_Y - 1, Y1 - SPK_Y + 1, 0, PLATE_T)
    k = -SPK_CONE_D / 2
    while k + GRILLE_SLOT <= SPK_CONE_D / 2:              # louvres across the slope
        half = (max((SPK_CONE_D / 2) ** 2 - max(k ** 2, (k + GRILLE_SLOT) ** 2), 0.0)) ** 0.5
        if half > 3.0:
            p = p.cut(box(k, k + GRILLE_SLOT, -half, half, -1, PLATE_T + 1))
        k += GRILLE_PITCH
    h = SPK_HOLE_PCD / 2 / 2 ** 0.5
    for dx in (-h, h):
        for dy in (-h, h):
            p = _csk_local(p, dx, dy)
    for sa, y in baffle_boss_local():
        p = _csk_local(p, sa - SPK_SLOPE_POS, y - SPK_Y)
    return p


def speaker_baffle(side=1):
    p = on_bevel(baffle_local(), side)
    return p.intersect(bar_outer()).intersect(box(min(side * BEVEL_X0, side * 500), max(side * BEVEL_X0, side * 500),
                                                  -1000, 1000, -500, 500))


def middle_cover():
    c = 0.2
    p = box(-PART_X0 - REBATE_W + c, PART_X0 + REBATE_W - c, CAV_Y[0] - REBATE_W + c, CAV_Y[1] + REBATE_W - c,
            Z_TOP - PLATE_T, Z_TOP)
    x = -PART_X0 + 14.0
    while x + 2.5 <= PART_X0 - 14.0:
        p = p.cut(box(x, x + 2.5, CAV_Y[0] + 14.0, CAV_Y[1] - 14.0, Z_TOP - PLATE_T - 1, Z_TOP + 1))
        x += 5.5
    for bx, by in boss_points():
        if abs(bx) < PART_X0:
            p = _csk(p, bx, by)
    return p


# =============================================================================
# REFERENCE
# =============================================================================

def ref_components():
    ref = {}
    drv = None
    for s in (-1, 1):
        f = cyl(0, 0, -4.0, 4.0, SPK_FRAME).union(cyl(0, 0, -SPK_DEPTH, SPK_DEPTH - 4.0, SPK_MAGNET_D))
        f = on_bevel(f, s)
        drv = f if drv is None else drv.union(f)
    ref["drivers"] = drv
    ax, ay, al, aw, ah, aso = AMP
    ref["amp"] = box(ax, ax + al, ay, ay + aw, Z_BOT + BAR_FLOOR + aso, Z_BOT + BAR_FLOOR + ah)
    return ref


def box_volume_l():
    xa, xb = box_cavity(1)
    cav = box(xa, xb, CAV_Y[0], CAV_Y[1], Z_BOT + BAR_FLOOR, Z_TOP).cut(bevel_halfspace(1))
    return cav.val().Volume() / 1e6


def driver_axis(side):
    """Driver centre (on the baffle top) and the outward axis, world."""
    x, z = bevel_point(SPK_SLOPE_POS, side)
    n = (side * math.sin(TILT), 0.0, math.cos(TILT))
    return (x + n[0] * PLATE_T, SPK_Y, z + n[2] * PLATE_T), n
