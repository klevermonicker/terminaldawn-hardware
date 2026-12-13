"""Terminal Dawn v3 (Dune variant) - side flanks (CadQuery).

One heavy cheek down each side of the case: it runs from beside the keys to the block's back and from the table to
the block top. Its top edge rises parallel to the console slope, a fixed height above it, then runs flat over the block
and drops away at the back on a 45 deg bevel; its outer face leans in (battered, like a fortress wall) and carries
horizontal strata grooves. The right flank has deep-set openings for the charge port and the panel jacks.

Each flank screws to the case through three counterbored M3s (bronze button heads, left visible): two into the block's
corner columns, one into the console's back corner boss. Printed lying on its flat inner face.
"""
import math

import cadquery as cq

import block as B
import deck as DK
import terminal_dawn as T
from terminal_dawn import box, xcyl

# =============================================================================
# PARAMETERS
# =============================================================================

T_BOT = 12.0                # thickness at the table
LEAN = 5.0                  # outer face leans in this many degrees from vertical
RISE = 11.0                 # top edge above the console's slope line
NOSE = 6.0                  # height of the blunt nose at the front
BACK_BEVEL = 25.0           # 45 deg drop at the back
STRATA_PITCH, STRATA_H, STRATA_D = 7.0, 2.0, 1.2
STRATA_TOP_CLR = 6.0        # no grooves within this of the top edge
SCREW_ZS = (50.0, 25.0)     # block corner columns, console back boss
PLINTH = (4.0, 6.0)         # the flank's foot steps out this far (x), this tall
CBORE_D, CBORE_LEFT = 6.8, 3.0  # counterbore for the button head; wall left under it
PORT_CLR = 3.0              # deep-set port openings: this much bigger than the plug cut-outs all round

# =============================================================================
# DERIVED
# =============================================================================

W = T.HALF_W
Z0 = -T.BAY_H
Z1 = B.BLK_TOP
TAN_S = math.tan(math.radians(T.CONSOLE_SLOPE))
TAN_L = math.tan(math.radians(LEAN))
Y1 = B.Y1


def top_z(y):
    """Top edge of the flank at y (front slope part)."""
    return T.CONSOLE_FRONT_Z + RISE + (y - T.DECK_D) * TAN_S


Y_NOSE = T.DECK_D - (T.CONSOLE_FRONT_Z + RISE - (Z0 + NOSE)) / TAN_S       # where the slope meets the nose
Y_TOP = T.DECK_D + (Z1 - T.CONSOLE_FRONT_Z - RISE) / TAN_S                 # where it reaches the block top


def thickness(z):
    return T_BOT - (z - Z0) * TAN_L


def profile():
    return [(Y_NOSE, Z0), (Y1, Z0), (Y1, Z1 - BACK_BEVEL), (Y1 - BACK_BEVEL, Z1), (Y_TOP, Z1), (Y_NOSE, Z0 + NOSE)]


def screw_points():
    """(y, z) of the flank screws: block corner columns (front and back) + the console's back corner boss."""
    fb = B.cover_screws("right")[0][1]
    bb = B.cover_screws("right")[1][1]
    cy = max(y for _, y in DK.CONSOLE_SCREWS)
    return [(fb, SCREW_ZS[0]), (bb, SCREW_ZS[0]), (cy, SCREW_ZS[1])]


def _lean_cut(offset=0.0):
    """Everything outside the leaning outer face (moved in by offset), for the +X flank."""
    hs = box(0, 100, -100, 500, -100, 300).rotate((0, 0, 0), (0, 1, 0), -LEAN)
    return hs.translate((W + T_BOT - offset, 0, Z0))


def lean_and_strata(f, z_from=Z0):
    """Cut the leaning outer face and the strata grooves (on one shared z grid, so flank and tower cores line up)."""
    f = f.cut(_lean_cut())
    deep = _lean_cut(STRATA_D)
    ty0, ty1 = B.AXIS_Y - B.TOWER_D_BOT / 2, B.AXIS_Y + B.TOWER_D_BOT / 2
    z = Z0 + STRATA_PITCH
    while z + STRATA_H <= B.TOWER_TOP - STRATA_TOP_CLR:
        if z >= z_from + 1.0:
            y0, y1 = (Y_NOSE - 1, Y1 + 1) if z + STRATA_H <= Z1 - STRATA_TOP_CLR else (ty0 - 1, ty1 + 1)
            f = f.cut(box(W - 30, W + T_BOT + 1, y0, y1, z, z + STRATA_H).intersect(deep))
        z += STRATA_PITCH
    return f


def tower_outer():
    """YZ outline of a gate tower's outer part: it sits on the flank's sloped top and rises past the block top."""
    ay, db, dt = B.AXIS_Y, B.TOWER_D_BOT / 2, B.TOWER_D_TOP / 2
    return [(ay - db, top_z(ay - db)), (ay + db, top_z(ay + db)), (ay + db, Z1), (ay + dt, B.TOWER_TOP),
            (ay - dt, B.TOWER_TOP), (ay - db, Z1)]


def flank(side):
    """side = +1 right, -1 left."""
    f = cq.Workplane("YZ").polyline(profile()).close().extrude(T_BOT + 1).translate((W, 0, 0))
    f = f.edges("|X").chamfer(1.5)
    f = lean_and_strata(f)
    px, ph = PLINTH          # stepped foot: the plinth's second step
    foot = box(W, W + T_BOT + px, Y_NOSE + ph, Y1, Z0, Z0 + ph).edges("|Y and >Z and >X").chamfer(1.5)
    f = f.union(foot)
    # screws: clearance through, counterbore from the outside leaving CBORE_LEFT of wall
    for y, z in screw_points():
        f = f.cut(xcyl(W - 1, y, z, T_BOT + 2, T.M3_CLEAR_D))
        f = f.cut(xcyl(W + CBORE_LEFT, y, z, T_BOT, CBORE_D))
    if side > 0:
        for y0, y1, z0, z1 in port_openings():
            f = f.cut(box(W - 1, W + T_BOT + 1, y0, y1, z0, z1).edges("|X").chamfer(1.5))
    return f if side > 0 else f.mirror("YZ")


def port_openings():
    """(y0, y1, z0, z1) of the deep-set openings in the right flank."""
    y, z, cw, ch, _ = B.USBC_PANEL
    out = [(B.Y0 + y - cw / 2 - PORT_CLR, B.Y0 + y + cw / 2 + PORT_CLR, z - ch / 2 - PORT_CLR, z + ch / 2 + PORT_CLR)]
    for y, z in B.PANEL_JACK_YZ:
        r = B.PANEL_JACK_D / 2 + PORT_CLR
        out.append((B.Y0 + y - r, B.Y0 + y + r, z - r, z + r))
    return out


def flanks_world():
    return T.union_all([flank(1), flank(-1)])


def block_inserts():
    """Horizontal insert holes in the block and console walls for the flank screws (both sides)."""
    holes = []
    for sx in (-1, 1):
        for y, z in screw_points():
            x0 = W - T.M3_INSERT_L - 1.0
            h = xcyl(x0, y, z, T.M3_INSERT_L + 1.1, T.M3_INSERT_D)
            holes.append(h if sx > 0 else h.mirror("YZ"))
    return T.union_all(holes)
