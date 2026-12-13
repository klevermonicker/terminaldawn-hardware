"""Terminal Dawn (hand-wired slim layout) - keyboard deck (CadQuery).

A thin shell: the top is a printed MX plate (3 mm, relieved to 1.5 mm under the switch clips), the walls run down to
the table, and two flat floor plates close it from below. The 36 switches are hand-wired (diodes on the pins) to an
RP2040-Zero that also reads the Cirque pad over I2C. Nothing else sits under the keys.

Split for printing: the plate shell at DECK_SEAM_X (a column gap, crosses no cutout), the floor at FLOOR_SEAM_X (the
mirror line), so each floor plate bridges the other part's seam. The floor plates run on under the block and screw up
into it, which is what holds the deck to the block.

Same world frame as terminal_dawn.py.
"""
import math

import cadquery as cq

import terminal_dawn as T
from terminal_dawn import box, cyl, rot_rect, union_all

# =============================================================================
# PARAMETERS
# =============================================================================

FRONT_CORNER = 22.0         # big 45 deg facets on the front corners (the cadquery-case look)
PILLAR_D = 7.0              # floor screw pillars (M3 insert at the bottom)
PILLAR_CLR = 2.0            # pillar edge -> switch body / wiring keep-out
FLOOR_CLR = 0.3             # floor plate -> wall inner face
UNDER_BLOCK = 18.0          # floor tongue that runs under the console and on under the block (screws up into it)
TONGUE_SCREWS_X = (-128.0, -62.0, -20.0, 28.0, 134.0)   # into block floor bosses. Checked against the block bays
FEET = ()                   # the panel base carries the feet now
# console shell -> floor screws (inserts in console bosses): front row and back row
CONSOLE_SCREWS = tuple((x, T.DECK_D + 6.0) for x in (-128.0, -60.0, -22.0, 22.0, 60.0, 128.0)) + \
    tuple((x, T.BLOCK_Y0 - 6.0) for x in (-139.0, -40.0, 40.0, 139.0))
KMCU_POS = (0.0, 89.0)      # RP2040-Zero centre; USB-C toward the block (+Y)
REAR_PASS = (-9.0, 9.0, 3.0, 11.0)        # x0, x1, z0, z1: keyboard USB lead into the block
SEAM_KEY_Y = (20.0, 60.0, 98.0)           # tongues across the plate seam (in the wall band / under the plate)
SEAM_KEY = (10.0, 6.0)                    # length across the seam, width

# =============================================================================
# DERIVED
# =============================================================================

W = T.HALF_W
D = T.DECK_D
WALL = T.DECK_WALL
FT = T.DECK_FLOOR_T
Z_TOP = T.PLATE_TOP_Z
Z_PL0 = T.PLATE_Z0
SEAT_Z = Z_TOP - T.PAD_PCB_OVL_T
CAV_Z = SEAT_Z - (T.PAD_TOTAL_T - T.PAD_PCB_OVL_T) - T.PAD_WIRE_DEPTH


def body_keepout():
    """Switch bodies + wiring below the plate (one square per switch)."""
    s = T.MX_CUTOUT + 2 * 1.0
    return union_all(rot_rect(x, y, s, s, r, FT, Z_TOP) for x, y, r in T.switches())


def _clear_of_switches(x, y, r):
    for sx, sy, rot in T.switches():
        a = math.radians(rot)
        dx, dy = x - sx, y - sy
        u = dx * math.cos(a) + dy * math.sin(a)
        v = -dx * math.sin(a) + dy * math.cos(a)
        h = T.MX_CUTOUT / 2 + 1.0 + r
        if abs(u) < h and abs(v) < h:
            return False
    return True


def pillar_positions():
    """Floor screw pillars: perimeter (merged into the walls) + interior ones in the gaps between switches."""
    r = PILLAR_D / 2 + PILLAR_CLR
    inset = WALL + PILLAR_D / 2 - 0.5
    cand = []
    for x in (-W + inset, -40.0, 40.0, W - inset):
        cand += [(x, D - inset)]
    for x in (-40.0, 40.0):
        cand.append((x, inset))
    fc = (FRONT_CORNER + inset * math.sqrt(2)) / 2      # front-corner pillars sit against the facet walls
    cand += [(-W + fc, fc), (W - fc, fc)]
    for y in (35.0, 70.0):
        cand += [(-W + inset, y), (W - inset, y)]
    # interior: near both seams (so each floor plate is held right beside the other part's seam) + pad area
    for xs in (T.DECK_SEAM_X, T.FLOOR_SEAM_X):
        for dx in (-6.0, 6.0):
            for y in (8.0, 102.0):
                cand.append((xs + dx, y))
    cand += [(-30.0, 75.0), (30.0, 75.0), (-14.0, 100.0), (14.0, 100.0)]
    # then any clear spot between the switches, kept >= INTERIOR_SPACING from the pillars already chosen
    grid = [(x, y) for x in range(-136, 137, 3) for y in range(10, int(D) - 6, 3)]
    out = _filter(cand, r, min_gap=PILLAR_D + 1)
    _SCREW_SET.update((round(x, 3), round(y, 3)) for x, y in out)
    for x, y in grid:
        if all(math.hypot(x - a, y - b) >= INTERIOR_SPACING for a, b in out):
            out += _filter([(float(x), float(y))], r, min_gap=INTERIOR_SPACING, existing=out)
    return out


INTERIOR_SPACING = 26.0     # interior plate supports: no plate span much over this between pillars
_SCREW_SET = set()


def is_screw_pillar(x, y):
    """The perimeter and seam pillars take a floor screw; the interior ones just stand on the floor."""
    return (round(x, 3), round(y, 3)) in _SCREW_SET


def _filter(cand, r, min_gap, existing=()):
    out = list(existing)
    new = []
    for x, y in cand:
        if not _clear_of_switches(x, y, r - PILLAR_CLR + 1.0):
            continue
        if math.hypot(x, y - T.PAD_Y) < T.PAD_BOSS_R + PILLAR_D / 2 + 1.0:
            continue
        if abs(x - T.DECK_SEAM_X) < PILLAR_D / 2 + 1.0 or abs(x - T.FLOOR_SEAM_X) < PILLAR_D / 2 + 1.0:
            continue
        kx, ky = KMCU_POS
        if abs(x - kx) < T.KMCU[1] / 2 + 6 and abs(y - ky) < T.KMCU[0] / 2 + 6:
            continue
        if all(math.hypot(x - a, y - b) >= min_gap for a, b in out):
            out.append((x, y))
            new.append((x, y))
    return new


# =============================================================================
# PLATE SHELL
# =============================================================================

def outline(z0, h, inset=0.0):
    b = box(-W + inset, W - inset, inset, D - inset, z0, z0 + h)
    c = FRONT_CORNER - inset * 0.4
    return b.edges("|Z and <Y").chamfer(c) if c > 0.2 else b


def shell_full():
    sh = outline(0, Z_TOP)
    try:
        sh = sh.faces(">Z").edges("not >Y").chamfer(T.DECK_CHAMFER)
    except Exception:
        pass
    sh = sh.cut(outline(-1, Z_PL0 + 1, WALL))
    # pillars
    inner = outline(-1, Z_TOP + 2, 0.01)
    for x, y in pillar_positions():
        sh = sh.union(cyl(x, y, FT + 0.3, Z_PL0 - FT - 0.3 + 0.01, PILLAR_D).intersect(inner))
        if is_screw_pillar(x, y):
            sh = sh.cut(cyl(x, y, FT, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    # pad boss (carries the seat, the LED channel and the bezel keys)
    sh = sh.union(cyl(0, T.PAD_Y, CAV_Z - 1.5, Z_PL0 - CAV_Z + 1.5 + 0.01, 2 * T.PAD_BOSS_R))
    # switch cutouts + clip reliefs
    for x, y, r in T.switches():
        sh = sh.cut(rot_rect(x, y, T.MX_CUTOUT, T.MX_CUTOUT, r, Z_PL0 - 1, Z_TOP + 1))
        rw, rd = T.MX_CLIP_RELIEF
        sh = sh.cut(rot_rect(x, y, rw, T.MX_CUTOUT + 2 * rd, r, Z_PL0 - 1, Z_TOP - T.MX_CLIP_T))
    # trackpad: seat, component/wire cavity (open below), FFC notch, LED channel, LED wire drop
    py = T.PAD_Y
    sh = sh.cut(cyl(0, py, SEAT_Z, T.PAD_PCB_OVL_T + 1, T.PAD_D + 2 * T.PAD_CLR))
    sh = sh.cut(cyl(0, py, CAV_Z - 3, SEAT_Z - CAV_Z + 3.01, T.PAD_D - 2 * T.PAD_SEAT_W))
    notch = (box(0, T.PAD_R + T.PAD_CLR, -T.PAD_FFC_NOTCH_W / 2, T.PAD_FFC_NOTCH_W / 2, CAV_Z - 3, SEAT_Z + 0.01)
             .rotate((0, 0, 0), (0, 0, 1), T.PAD_FFC_ANGLE).translate((0, py, 0)))
    sh = sh.cut(notch)
    led = (cq.Workplane("XY").circle(T.DIFFUSER_R_OUT).circle(T.DIFFUSER_R_IN).extrude(T.LED_CH_DEPTH + 1)
           .translate((0, py, Z_TOP - T.LED_CH_DEPTH)))
    sh = sh.cut(led)
    sh = sh.cut(box(-1.5, 1.5, py + T.PAD_R - 2, py + T.DIFFUSER_R_IN + 0.5, Z_TOP - T.LED_CH_DEPTH, Z_TOP))
    # keyboard USB lead into the block
    x0, x1, z0, z1 = REAR_PASS
    sh = sh.cut(box(x0, x1, D - WALL - 1, D + 1, z0, z1))
    # the floor tongue runs under the block: the rear wall stops above it
    sh = sh.cut(box(-W - 1, W + 1, D - WALL - 1, D + 1, -1, FT + 0.05))
    return sh


def _seam_tongues(s):
    """Tongues across the plate seam: in the wall band (front/back) and on the plate underside."""
    kl, kw = SEAM_KEY
    out = []
    for y in SEAM_KEY_Y:
        z0, z1 = (Z_PL0 - 2.5, Z_PL0 + 0.01)
        out.append(box(s - kl / 2, s + kl / 2, y - kw / 2, y + kw / 2, z0, z1))
    return union_all(out)


def shell_parts():
    sh = shell_full()
    s = T.DECK_SEAM_X
    left = sh.intersect(box(-500, s, -10, 400, -10, 100))
    right = sh.intersect(box(s, 500, -10, 400, -10, 100))
    # tongues on the right piece, under solid plate only; the left piece gets a block with a groove for each
    ok = []
    kl, kw = SEAM_KEY
    for y in SEAM_KEY_Y:
        t = box(s - kl / 2, s + kl / 2, y - kw / 2, y + kw / 2, Z_PL0 - 2.5, Z_PL0 + 0.01)
        under = box(s - kl / 2, s + kl / 2, y - kw / 2, y + kw / 2, Z_PL0, Z_PL0 + 1).intersect(sh)
        if abs(under.val().Volume() - kl * kw) < 0.5 and _clear_of_switches(s, y, kw / 2):
            ok.append(t)
    if ok:
        right = right.union(union_all(ok).intersect(box(s - 0.01, 500, -10, 400, -10, 100)))
        right = right.union(union_all(ok))
        left = left.union(_groove_block(ok, s)).cut(_grooves(ok, s))
    return {"deck_plate_left": left, "deck_plate_right": right}, len(ok)


def _groove_block(tongues, s):
    """Material under the plate on the left piece that receives the tongues."""
    out = []
    for t in tongues:
        bb = t.val().BoundingBox()
        out.append(box(bb.xmin - 2.0, s, bb.ymin - 2.0, bb.ymax + 2.0, Z_PL0 - 3.5, Z_PL0 + 0.01))
    return union_all(out)


def _grooves(tongues, s):
    out = []
    for t in tongues:
        bb = t.val().BoundingBox()
        out.append(box(bb.xmin - T.TOL_KEY, s + 0.01, bb.ymin - T.TOL_KEY, bb.ymax + T.TOL_KEY,
                       bb.zmin - T.TOL_KEY, Z_PL0 + 0.01))
    return union_all(out)


# =============================================================================
# FLOOR PLATES
# =============================================================================

def floor_full():
    c = FLOOR_CLR
    p = outline(0, FT, WALL + c)
    # tongue under the console and on under the block
    p = p.union(box(-W + WALL + c, W - WALL - c, D - WALL - c - 0.01, T.BLOCK_Y0 + UNDER_BLOCK, 0, FT))
    for x, y in pillar_positions():
        if is_screw_pillar(x, y):
            if base_shared(x, y):
                p = p.cut(cyl(x, y, -1, FT + 2, T.M3_CLEAR_D))      # long screw from under the panel base
            else:
                p = T.csk_down(p, x, y, 0.0)
    for x in TONGUE_SCREWS_X:
        p = T.csk_down(p, x, T.BLOCK_Y0 + UNDER_BLOCK / 2, 0.0)
    for x, y in CONSOLE_SCREWS:
        p = T.csk_down(p, x, y, 0.0)
    for x, y in FEET:
        p = p.cut(cyl(x, y, -1, T.FOOT_RECESS + 1, T.FOOT_RECESS_D))
    # keyboard MCU cradle
    kx, ky = KMCU_POS
    L, Wm, _ = T.KMCU
    p = p.union(T.floor_cradle(kx - Wm / 2, ky - L / 2, Wm, L, FT, T.KMCU_CRADLE_H))
    p = p.cut(box(kx - 6.5, kx + 6.5, ky + L / 2 - 1.0, ky + L / 2 + 6.0, FT + 0.01, 30))   # USB-C end open
    return p


def base_shared(x, y):
    """Deck screw pillars in front of the panel slots: one long screw clamps panel base + floor + plate shell."""
    return is_screw_pillar(x, y) and y < T.PANEL_SLOT_Y0 - 6.0 and abs(x) < W - 6.0


def floor_parts():
    p = floor_full()
    s = T.FLOOR_SEAM_X
    left = p.intersect(box(-500, s, -10, 400, -10, 100))
    right = p.intersect(box(s, 500, -10, 400, -10, 100))
    # half-lap at the seam: left plate's lower half reaches under the right plate
    lap = 6.0
    y0, y1 = WALL + FLOOR_CLR + 0.5, T.BLOCK_Y0 + UNDER_BLOCK - 0.5
    left = left.union(box(s - 0.01, s + lap, y0, y1, 0, FT / 2))
    right = right.cut(box(s - 0.01, s + lap + T.TOL_KEY, y0 - 1, y1 + 1, -1, FT / 2 + 0.05))
    return {"deck_floor_left": left, "deck_floor_right": right}


# =============================================================================
# PAD BEZEL (same iris bezel as before)
# =============================================================================

def bezel_parts():
    """Iris bezel: opaque body + translucent diffuser (local, Z = 0 at the deck surface)."""
    r_in = T.PAD_R - T.BEZEL_OVERLAP
    ring = cq.Workplane("XY").circle(T.BEZEL_R).circle(r_in).extrude(T.BEZEL_H)
    cone = (cq.Workplane("XY").circle(T.BEZEL_R + 5).extrude(T.BEZEL_H + 1)
            .cut(cq.Workplane("XY").circle(T.BEZEL_R).workplane(offset=T.BEZEL_H - T.BEZEL_CHAMFER)
                 .circle(T.BEZEL_R).workplane(offset=T.BEZEL_CHAMFER).circle(T.BEZEL_R - T.BEZEL_CHAMFER).loft()
                 .union(cq.Workplane("XY").circle(T.BEZEL_R).extrude(T.BEZEL_H - T.BEZEL_CHAMFER))))
    ring = ring.cut(cone)
    diff = cq.Workplane("XY").circle(T.DIFFUSER_R_OUT).circle(T.DIFFUSER_R_IN).extrude(T.BEZEL_H)
    for k in range(T.BEZEL_SPOKES):
        spoke = box(T.DIFFUSER_R_IN - 1, T.DIFFUSER_R_OUT + 1, -T.BEZEL_SPOKE_W / 2, T.BEZEL_SPOKE_W / 2, -1,
                    T.BEZEL_H + 1).rotate((0, 0, 0), (0, 0, 1), 360.0 / T.BEZEL_SPOKES * k + 15)
        diff = diff.cut(spoke)
    diff = diff.intersect(ring)
    body = ring.cut(diff)
    key_w = T.DIFFUSER_R_OUT - T.DIFFUSER_R_IN - 2 * T.PRESS_CLR
    r_mid = (T.DIFFUSER_R_IN + T.DIFFUSER_R_OUT) / 2
    for ang in T.BEZEL_KEY_ANGLES:
        key = box(r_mid - key_w, r_mid + key_w, -T.BEZEL_KEY_ARC / 2, T.BEZEL_KEY_ARC / 2, -T.BEZEL_KEY_L, 0.01)
        key = key.intersect(cq.Workplane("XY").circle(T.DIFFUSER_R_OUT - T.PRESS_CLR)
                            .circle(T.DIFFUSER_R_IN + T.PRESS_CLR).extrude(T.BEZEL_KEY_L + 1)
                            .translate((0, 0, -T.BEZEL_KEY_L - 0.5)))
        body = body.union(key.rotate((0, 0, 0), (0, 0, 1), ang))
    return body, diff


# =============================================================================
# TEST PRINT: a corner of the plate with the pad seat + 4 switch cutouts at full height
# =============================================================================

def test_coupon(plate_right):
    """The pad boss and the two inner thumb keys + inner column bottom keys around it."""
    return plate_right.intersect(box(-T.BEZEL_R - 34, T.BEZEL_R + 34, 8.0, T.PAD_Y + T.BEZEL_R + 22.0, -1, 50))


# =============================================================================
# REFERENCE COMPONENTS
# =============================================================================

def ref_components():
    ref = {}
    sw = []
    for x, y, r in T.switches():
        sw.append(rot_rect(x, y, 13.9, 13.9, r, Z_TOP - T.MX_BELOW, Z_TOP))
    ref["switch_bodies"] = union_all(sw)
    ref["wiring"] = union_all(rot_rect(x, y, T.MX_CUTOUT, T.MX_CUTOUT, r, Z_TOP - T.MX_BELOW - T.WIRING_CLR + 0.5,
                                       Z_TOP - T.MX_BELOW) for x, y, r in T.switches())
    ref["switch_tops"] = union_all(rot_rect(x, y, 15.6, 15.6, r, Z_TOP, Z_TOP + 6.6) for x, y, r in T.switches())
    ref["keycaps"] = T.keycap_envelope(clr=0.0)
    ref["pad"] = cyl(0, T.PAD_Y, SEAT_Z, T.PAD_PCB_OVL_T, T.PAD_D).union(
        cyl(0, T.PAD_Y, SEAT_Z - (T.PAD_TOTAL_T - T.PAD_PCB_OVL_T), T.PAD_TOTAL_T - T.PAD_PCB_OVL_T, T.PAD_COMPONENT_D))
    kx, ky = KMCU_POS
    L, Wm, _ = T.KMCU
    ref["kb_mcu"] = box(kx - Wm / 2, kx + Wm / 2, ky - L / 2, ky + L / 2, FT + T.KMCU_CRADLE_H, FT + T.KMCU_CRADLE_H + T.KMCU_H)
    # USB-C plug + lead from the MCU to the rear pass
    ref["kb_usb_lead"] = box(-6.0, 6.0, ky + L / 2, D + 4.0, FT + 1.5, FT + 1.5 + 6.5)   # on through the console
    return ref
