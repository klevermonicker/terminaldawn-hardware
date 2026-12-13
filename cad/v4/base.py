"""Terminal Dawn (hand-wired slim layout) - panel base + tailgate stand (CadQuery).

Panel base: an 8 mm tray under the whole case (deck, console and block) with two side-by-side slots, one per
Voltaic P105 (222 x 137 x 4), open at the back. The TPU feet are on its underside. Four pieces (split at X = 0 and
at BASE_SPLIT_Y): the front ones are clamped by the deck's front floor screws, the back ones screw up into the block.

Tailgate: two halves (one per panel, like barn doors). Each is two leaves:
  - stowed: leaf A stands against the block's back face and closes its panel slot; leaf B is folded down over it
  - deployed: leaf A swings back on its hinge and is pinned at 30, 45 or 60 deg (index holes in the hinge brackets);
    leaf B unfolds to continue it, and the panel rests on the ledge at the bottom of leaf A. The hinge brackets' TPU-
    padded bottoms sit on the table behind the rear feet.

Same world frame as terminal_dawn.py: base top (= deck / block underside) at Z = 0.
"""
import math

import cadquery as cq

import block as B
import deck as DK
import terminal_dawn as T
from terminal_dawn import box, cyl, union_all

# =============================================================================
# PARAMETERS
# =============================================================================

BASE_FLOOR = 2.4
PANEL_L, PANEL_W, PANEL_T = 222.0, 137.0, 4.0   # CONFIRMED Voltaic P105 (Adafruit 5367)
SLOT_W = PANEL_W + 1.5
DIVIDER = 4.0
BASE_SPLIT_Y = 140.0
GRAB_NOTCH = (40.0, 10.0)   # finger notch in the floor at each slot mouth: width, depth
FEET = ((-116.0, 18.0), (116.0, 18.0), (-128.0, T.TOTAL_D - 14.0), (128.0, T.TOTAL_D - 14.0),
        (-40.0, T.TOTAL_D - 14.0), (40.0, T.TOTAL_D - 14.0), (0.0, 16.0))

# --- tailgate ------------------------------------------------------------------------------------
LEAF_T = 4.0
LEAF_GAP = 0.5              # block back face -> leaf A
BRACKET_R = 10.5
AXIS_Z = BRACKET_R          # hinge axis just above the slots: the panels slide out underneath the deployed tailgate
BRACKET_W = 10.0
BRACKET_X = (12.0, 128.0)   # |x| of the bracket centres in each half
INDEX_R = 7.0               # lock-pin hole along the leaf from the axis
DEPLOY_ANGLES = (30.0, 45.0, 60.0)   # from horizontal
BRACKET_ANGLES = {12.0: (30.0, 60.0), 128.0: (45.0, 90.0)}   # lock-pin holes per bracket (90 = stowed)
LEAF_A_TOP = B.BLK_TOP + 0.5
LEAF_B_L = 70.0             # folds down over leaf A clear of its hubs and ledge
LEDGE = (6.0, 3.0)          # panel ledge on leaf A: height off the face, thickness
LEDGE_S = 11.5              # ledge position along leaf A from the axis (just past the lock-pin hubs)
HALF_GAP = 1.0              # between the two halves at X = 0
DETENT = (2.0, 0.8)         # ridge across each slot mouth (keeps a stowed panel in): width, height

# =============================================================================
# DERIVED
# =============================================================================

W = T.HALF_W
Z0 = -T.BAY_H
SLOT_Z = Z0 + BASE_FLOOR
SLOT_X = [(-W + (2 * W - 2 * SLOT_W - DIVIDER) / 2, -DIVIDER / 2), (DIVIDER / 2, W - (2 * W - 2 * SLOT_W - DIVIDER) / 2)]
Y1 = T.TOTAL_D
AXIS_Y = Y1 + LEAF_GAP + 3.6          # knuckle (r 3.6) clears the base and block backs
LEAF_A_L = LEAF_A_TOP - AXIS_Z


def base_screws_deck():
    return [(x, y) for x, y in DK.pillar_positions() if DK.base_shared(x, y)]


# =============================================================================
# BASE
# =============================================================================

def base_full():
    b = box(-W, W, 0, Y1, Z0, 0).edges("|Z and >Y").chamfer(B.CORNER_CHAMFER)
    b = b.edges("|Z and <Y").chamfer(DK.FRONT_CORNER)
    b = b.faces("<Z").edges().chamfer(1.0)
    for x0, x1 in SLOT_X:
        b = b.cut(box(x0, x1, T.PANEL_SLOT_Y0, Y1 + 1, SLOT_Z, 1))
        xc = (x0 + x1) / 2
        gw, gd = GRAB_NOTCH
        b = b.cut(box(xc - gw / 2, xc + gw / 2, Y1 - gd, Y1 + 1, Z0 - 1, SLOT_Z + 0.01))
    for x, y in base_screws_deck() + B.base_screws():
        b = T.csk_down(b, x, y, Z0, depth=T.BAY_H + 2)
    for x, y in FEET:
        b = b.cut(cyl(x, y, Z0 - 1, T.FOOT_RECESS + 1, T.FOOT_RECESS_D))
    # detent ridge across each slot mouth (the panel rides over it with a push)
    for x0, x1 in SLOT_X:
        xc = (x0 + x1) / 2
        gw = GRAB_NOTCH[0]
        for xa, xb in ((x0, xc - gw / 2), (xc + gw / 2, x1)):
            b = b.union(box(xa, xb, Y1 - 4.0, Y1 - 4.0 + DETENT[0], SLOT_Z - 0.01, SLOT_Z + DETENT[1]))
    return b.union(deck_rim())


def deck_rim():
    """Lip round the deck's front and sides (up to the flank noses): the keys sit sunk in it, the closed brow lands
    on its front edge, and it reads as the first step of the plinth."""
    import flank as F
    t, h = T.DECK_RIM_T, T.DECK_RIM_H
    y1 = F.Y_NOSE - 0.5
    top = T.PLATE_TOP_Z + h
    o = box(-W - t, W + t, -t, y1, Z0, top).edges("|Z and <Y").chamfer(DK.FRONT_CORNER + t * 0.414)
    o = o.faces(">Z").edges("not >Y").chamfer(1.2)
    i = box(-W - 0.3, W + 0.3, -0.3, y1 + 1, 0.0, top + 1).edges("|Z and <Y").chamfer(DK.FRONT_CORNER + 0.12)
    i_low = box(-W + 0.5, W - 0.5, 0.5, y1 + 1, Z0 - 1, 0.01).edges("|Z and <Y").chamfer(DK.FRONT_CORNER)
    return o.cut(i).cut(i_low)            # below the deck it overlaps the base's edge by 0.5, so the two fuse


def hinge_brackets():
    """Tailgate hinge brackets on the block's back wall (printed with the block, bottom on the bed)."""
    out = []
    for side in (-1, 1):
        for bx in BRACKET_X:
            x = side * bx
            br = box(x - BRACKET_W / 2, x + BRACKET_W / 2, Y1 - 0.01, AXIS_Y, 0.0, AXIS_Z + BRACKET_R)
            br = br.union(T.xcyl(x - BRACKET_W / 2, AXIS_Y, AXIS_Z, BRACKET_W, 2 * BRACKET_R))
            br = br.cut(T.xcyl(x - BRACKET_W / 2 - 1, AXIS_Y, AXIS_Z, BRACKET_W + 2, T.M3_CLEAR_D))
            for ang in BRACKET_ANGLES[bx]:
                py, pz = index_point(ang)
                br = br.cut(T.xcyl(x - BRACKET_W / 2 - 1, py, pz, BRACKET_W + 2, 3.2))
            out.append(br.intersect(box(-500, 500, -500, 500, 0, 500)))
    return union_all(out)


def base_parts():
    b = base_full()
    out = {}
    for nm, (xa, xb) in (("left", (-500, 0)), ("right", (0, 500))):
        for fy, (ya, yb) in (("front", (-10, BASE_SPLIT_Y)), ("back", (BASE_SPLIT_Y, 500))):
            out[f"base_{fy}_{nm}"] = b.intersect(box(xa, xb, ya, yb, -50, 50))
    # half-lap across the Y split (front pieces reach under the back ones)
    lap = 8.0
    for nm in ("left", "right"):
        xa, xb = (-W, 0) if nm == "left" else (0, W)
        out[f"base_front_{nm}"] = out[f"base_front_{nm}"].union(
            box(xa, xb, BASE_SPLIT_Y - 0.01, BASE_SPLIT_Y + lap, Z0, Z0 + BASE_FLOOR / 2).intersect(b))
        out[f"base_back_{nm}"] = out[f"base_back_{nm}"].cut(
            box(xa - 1, xb + 1, BASE_SPLIT_Y - 1, BASE_SPLIT_Y + lap + T.TOL_KEY, Z0 - 1, Z0 + BASE_FLOOR / 2 + 0.05))
    return out


# =============================================================================
# TAILGATE (leaf frame: hinge axis along X at the origin, the leaf runs along +Y, panel face toward -Z)
# =============================================================================

LEAF_B_GAP = 0.6
HUB = (6.0, 11.0, 3.0)      # lock-pin hub beside each bracket: width (X), length along the leaf, extra thickness
PIN_Z = -LEAF_T / 2 - HUB[2] / 2


def _half_x(side):
    return (HALF_GAP / 2, W - 0.5) if side > 0 else (-W + 0.5, -HALF_GAP / 2)


def stow(shape):
    """Leaf frame -> world, stowed: the leaf stands against the block (+Y local -> up), panel face backward."""
    return shape.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, AXIS_Y, AXIS_Z))


def rot_about_axis(shape, deg):
    """Rotate about the tailgate axis; positive tips the top backward."""
    return shape.translate((0, -AXIS_Y, -AXIS_Z)).rotate((0, 0, 0), (1, 0, 0), -deg).translate((0, AXIS_Y, AXIS_Z))


def deploy(shape, ang):
    """Leaf frame -> world at `ang` deg from horizontal (90 = stowed)."""
    return rot_about_axis(stow(shape), 90.0 - ang)


def index_point(ang):
    """World (Y, Z) of the lock-pin hole when leaf A sits at `ang` deg (the bracket gets one hole per angle)."""
    p = deploy(cq.Workplane("XY").add(cq.Vertex.makeVertex(0, INDEX_R, PIN_Z)), ang).val()
    return p.Y, p.Z


def leaf_a_local(side):
    xa, xb = _half_x(side)
    L = LEAF_A_L
    lf = box(xa, xb, 0, L, -LEAF_T / 2, LEAF_T / 2).union(T.xcyl(xa, 0, 0, xb - xa, 2 * 3.6))
    for bx in BRACKET_X:
        x = side * bx
        for dx in (-1, 1):                  # lock-pin hubs beside each bracket notch (panel side only)
            hx = x + dx * (BRACKET_W / 2 + 0.4 + HUB[0] / 2)
            lf = lf.union(box(hx - HUB[0] / 2, hx + HUB[0] / 2, 0, HUB[1], -LEAF_T / 2 - HUB[2], 0))
        lf = lf.cut(box(x - BRACKET_W / 2 - 0.4, x + BRACKET_W / 2 + 0.4, -10, BRACKET_R + 1.0, -20, 20))
        lf = lf.cut(T.xcyl(x - BRACKET_W / 2 - HUB[0] - 2, INDEX_R, PIN_Z, BRACKET_W + 2 * HUB[0] + 4, 3.2))
    lf = lf.cut(T.xcyl(xa - 1, 0, 0, xb - xa + 2, T.M3_CLEAR_D))
    ld, lt = LEDGE
    lf = lf.union(box(xa + 2, xb - 2, LEDGE_S, LEDGE_S + lt, -LEAF_T / 2 - ld, -LEAF_T / 2 + 0.01))
    return lf


def leaf_b_local(side, folded=False):
    """Leaf B continues leaf A past its top (deployed) or folds down over its panel face (stowed)."""
    xa, xb = _half_x(side)
    lf = box(xa, xb, LEAF_A_L + LEAF_B_GAP, LEAF_A_L + LEAF_B_GAP + LEAF_B_L, -LEAF_T / 2, LEAF_T / 2)
    y = LEAF_A_L + LEAF_B_GAP + 5.0                 # strata grooves on the face that shows when folded for travel
    while y + 2.0 <= LEAF_A_L + LEAF_B_GAP + LEAF_B_L - 5.0:
        lf = lf.cut(box(xa + 4.0, xb - 4.0, y, y + 2.0, LEAF_T / 2 - 0.8, LEAF_T / 2 + 1))
        y += 7.0
    if folded:
        hy, hz = LEAF_A_L + LEAF_B_GAP / 2, -LEAF_T / 2 - 0.3
        lf = lf.translate((0, -hy, -hz)).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, hy, hz))
    return lf


def tailgate_world(state="stowed", ang=45.0):
    out = []
    for side in (-1, 1):
        if state == "stowed":
            out.append(stow(leaf_a_local(side).union(leaf_b_local(side, folded=True))))
        else:
            out.append(deploy(leaf_a_local(side).union(leaf_b_local(side)), ang))
    return union_all(out)


def panels_on_tailgate(ang=45.0):
    out = []
    for side in (-1, 1):
        xa, xb = _half_x(side)
        xc = (xa + xb) / 2
        y0 = LEDGE_S + LEDGE[1] + 0.3
        out.append(deploy(box(xc - PANEL_W / 2, xc + PANEL_W / 2, y0, y0 + PANEL_L, -LEAF_T / 2 - PANEL_T - 0.01,
                              -LEAF_T / 2 - 0.01), ang))
    return union_all(out)


def panels_stowed():
    out = []
    for x0, x1 in SLOT_X:
        xc = (x0 + x1) / 2
        out.append(box(xc - PANEL_W / 2, xc + PANEL_W / 2, Y1 - PANEL_L - 4.5, Y1 - 4.5, SLOT_Z + 0.4,
                       SLOT_Z + 0.4 + PANEL_T))
    return union_all(out)
