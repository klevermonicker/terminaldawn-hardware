"""Terminal Dawn (hand-wired slim layout) - console strip (CadQuery).

A sloped dashboard between the keyboard and the block, the full width of the case:

    [ 2" driver |  AUD  [ e-ink ]  PWR  | 2" driver ]
    [           |     status button     |           ]

- two Dayton CE54N-4 2" drivers in sealed ~0.1 L boxes at the ends; the slope (CONSOLE_SLOPE) points them up at a
  seated listener's ears
- the 2.13" e-ink status display in the middle, read at an easy angle, with the status button just below it
- the Nilight AUD / PWR buttons either side, each sunk in a recess so its head sits below the surface
- the door's bottom tongue runs in a groove along the flat back edge

It's an open-bottom shell that stands on the deck's floor tongue (screws up into its bosses) and prints slope-down.
Two pieces, split through the left box wall.

Slope frame (on_slope): x = world X, y = up the slope from the front edge, z = out of the surface.
"""
import math

import cadquery as cq

import deck as DK
import terminal_dawn as T
from terminal_dawn import box, cyl, union_all

# =============================================================================
# PARAMETERS
# =============================================================================

WALL = 2.5
TOP_T = 2.5
BOX_WALL = (66.0, 70.0)     # |x| of the speaker box walls (centre bay inside, boxes outside)
SPLIT_X = -68.0             # through the left box wall
FRONT_FACET = 10.0          # 45 deg facets on the front corners, echoing the deck's

# --- Dayton CE54N-4 (CONFIRMED daytonaudio.com: 55.5 x 53.5 frame, 49 cut-out, 32 deep) ----------------
SPK_FRAME = (55.5, 53.5)
SPK_CUTOUT = 49.0
SPK_DEPTH = 32.0
SPK_BASKET = (49.0, 26.0, 12.0)   # basket: dia at the frame, dia at the magnet, length. CONFIRM
SPK_MAGNET_D = 26.0         # neodymium motor. CONFIRM
SPK_FRAME_T = 3.0
SPK_S = 43.0                # driver centre, up the slope: the motor clears both the floor and the back wall
GRILLE_SLOT, GRILLE_PITCH = 2.2, 4.4
CLAMP_R = 31.5              # clamp-ring screw bosses either side of the frame (the driver's hole pattern isn't published)
CLAMP_ANG = 0.0             # boss pair direction (0 = across, either side of the frame)
CLAMP_RING = (60.0, 51.0, 2.5)   # ring OD, ID (clears the basket), thickness; two ears out to the bosses

# --- e-ink + buttons ---------------------------------------------------------------------------------
EINK_S = 38.0
EINK_MODULE = (65.0, 30.2, 4.5)     # 2.13" module: length (X), height (along the slope), thickness. CONFIRM
EINK_WINDOW = (50.0, 25.0)
EINK_RETAINER = (78.0, 8.0, 2.0)    # bar across the module's back, screwed to two bosses
BUTTON_X, BUTTON_S = 52.0, 38.0     # AUD at -X, PWR at +X
RECESS = (20.0, 4.0)                # dia, depth: the 2 mm head sits 2 mm below the surface
STATUS_S = 10.0
STATUS_HOLE_D, STATUS_BODY = 7.2, (12.0, 7.0)
LABELS = ("AUD", "PWR")
LABEL_SIZE, LABEL_T = 4.0, 0.6
EINK_MCU = (-10.5, 30.0, 21.0, 17.5, 7.0, 2.0)   # x0, y0 (from the console front), L, W, height, standoff

# =============================================================================
# DERIVED
# =============================================================================

W = T.HALF_W
CY0, CY1 = T.DECK_D, T.BLOCK_Y0
ZF, ZB = T.CONSOLE_FRONT_Z, T.CONSOLE_BACK_Z
A = math.radians(T.CONSOLE_SLOPE)
SLOPE_L = (CY1 - T.CONSOLE_BACK_FLAT - CY0) / math.cos(A)
SPK_X = (BOX_WALL[1] + W - WALL) / 2
FT = T.DECK_FLOOR_T


def clamp_points():
    """(dx, ds) of the two clamp bosses from the driver centre."""
    a = math.radians(CLAMP_ANG)
    return [(k * CLAMP_R * math.cos(a), k * CLAMP_R * math.sin(a)) for k in (-1, 1)]


def slope_pt(x, s, h=0.0):
    return (x, CY0 + s * math.cos(A) - h * math.sin(A), ZF + s * math.sin(A) + h * math.cos(A))


def on_slope(shape, x, s, h=0.0):
    return shape.rotate((0, 0, 0), (1, 0, 0), T.CONSOLE_SLOPE).translate(slope_pt(x, s, h))


def slope_z(y):
    return min(ZF + (y - CY0) * math.tan(A), ZB)


# =============================================================================
# SHELL
# =============================================================================

def profile_outer():
    return [(CY0, 0.0), (CY1, 0.0), (CY1, ZB), (CY1 - T.CONSOLE_BACK_FLAT, ZB), (CY0, ZF)]


def _front_facets(c):
    """Plan-view corner cuts: |x'| + (y - CY0) < c, where x' is the distance in from the end."""
    hs = box(0, 300, -300, 300, -10, 200).rotate((0, 0, 0), (0, 0, 1), -45).translate((W - c, CY0, 0))
    return hs.union(hs.mirror("YZ"))


def outer():
    o = cq.Workplane("YZ").polyline(profile_outer()).close().extrude(2 * W).translate((-W, 0, 0))
    return o.cut(_front_facets(FRONT_FACET))


def inner():
    off = TOP_T / math.cos(A)
    y_flat = CY0 + (ZB - TOP_T - ZF + off) / math.tan(A)
    prof = [(CY0 + WALL, -1.0), (CY1 - WALL, -1.0), (CY1 - WALL, ZB - TOP_T), (y_flat, ZB - TOP_T),
            (CY0 + WALL, ZF + WALL * math.tan(A) - off)]
    i = cq.Workplane("YZ").polyline(prof).close().extrude(2 * (W - WALL)).translate((-(W - WALL), 0, 0))
    return i.cut(_front_facets(FRONT_FACET + WALL * math.sqrt(2)))


def shell_full():
    o = outer()
    sh = o.cut(inner())
    # speaker box walls (sealed boxes outside, centre bay inside)
    for sx in (-1, 1):
        xa, xb = sorted((sx * BOX_WALL[0], sx * BOX_WALL[1]))
        sh = sh.union(box(xa, xb, CY0, CY1, FT + 0.3, ZB).intersect(o))
    # floor-screw bosses (inserts from below)
    for x, y in DK.CONSOLE_SCREWS:
        sh = sh.union(cyl(x, y, FT + 0.3, 60, 7.5).intersect(o))
        sh = sh.cut(cyl(x, y, FT + 0.2, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    # driver clamp bosses + e-ink retainer bosses, perpendicular to the slope underside
    for sx in (-1, 1):
        for dx, ds in clamp_points():
            bx, bs = sx * SPK_X + dx, SPK_S + ds
            sh = sh.union(on_slope(cyl(0, 0, -TOP_T - SPK_FRAME_T, SPK_FRAME_T + 0.01, 7.0), bx, bs).intersect(o))
            sh = sh.cut(on_slope(cyl(0, 0, -TOP_T - SPK_FRAME_T - 0.5, T.M2_INSERT_L + 0.5, T.M2_INSERT_D), bx, bs))
    for sx in (-1, 1):
        bx = sx * (EINK_MODULE[0] / 2 + 5.0)
        sh = sh.union(on_slope(cyl(0, 0, -TOP_T - EINK_MODULE[2] - 0.01, EINK_MODULE[2] + 0.02, 7.0), bx, EINK_S)
                      .intersect(o))
        sh = sh.cut(on_slope(cyl(0, 0, -TOP_T - EINK_MODULE[2] - 0.5, T.M2_INSERT_L + 0.5, T.M2_INSERT_D), bx, EINK_S))
    # e-ink locating lips (two short walls at the module's ends along the slope)
    ml, mh, mt = EINK_MODULE
    for ds in (-1, 1):
        ya, yb = sorted((ds * (mh / 2 + 0.3), ds * (mh / 2 + 1.5)))
        lip = box(-ml / 2, ml / 2, ya, yb, -TOP_T - mt, -TOP_T + 0.01)
        sh = sh.union(on_slope(lip, 0.0, EINK_S).intersect(o))
    # the deck's floor tongue runs under the console: the inner walls stand on it
    sh = sh.cut(box(-W + WALL + 0.25, W - WALL - 0.25, CY0 - 1, CY1 + 1, -1, FT + 0.05))
    return cuts(sh)


def cuts(sh):
    o = outer()
    # drivers: grille louvres over the cone, frame locating pocket underneath
    for sx in (-1, 1):
        k = -SPK_CUTOUT / 2 + 1.0
        while k + GRILLE_SLOT <= SPK_CUTOUT / 2 - 1.0:
            half = (max((SPK_CUTOUT / 2) ** 2 - max(k ** 2, (k + GRILLE_SLOT) ** 2), 0.0)) ** 0.5 - 1.0
            if half > 3.0:
                sh = sh.cut(on_slope(box(-half, half, k, k + GRILLE_SLOT, -TOP_T - 1, 1), sx * SPK_X, SPK_S))
            k += GRILLE_PITCH
        fw, fh = SPK_FRAME
        sh = sh.cut(on_slope(box(-fw / 2 - 0.3, fw / 2 + 0.3, -fh / 2 - 0.3, fh / 2 + 0.3, -TOP_T - 0.01, -TOP_T + 0.8),
                             sx * SPK_X, SPK_S))
    # e-ink window (tapered toward the viewer)
    ww, wh = EINK_WINDOW
    win = cq.Workplane("XY").rect(ww, wh).extrude(TOP_T + 0.02, taper=-35).translate((0, 0, -TOP_T - 0.01))
    sh = sh.cut(on_slope(win, 0.0, EINK_S))
    # buttons: recess + hole; status button hole; labels
    for sx, lab in ((-1, LABELS[0]), (1, LABELS[1])):
        sh = sh.cut(on_slope(cyl(0, 0, -RECESS[1], RECESS[1] + 1, RECESS[0]), sx * BUTTON_X, BUTTON_S))
        sh = sh.cut(on_slope(cyl(0, 0, -TOP_T - 1, TOP_T + 2, 12.2), sx * BUTTON_X, BUTTON_S))
        txt = cq.Workplane("XY").text(lab, LABEL_SIZE, -LABEL_T - 0.01, kind="bold", halign="center", valign="center")
        sh = sh.cut(on_slope(txt, sx * BUTTON_X, BUTTON_S + RECESS[0] / 2 + 4.0))
    sh = sh.cut(on_slope(cyl(0, 0, -TOP_T - 1, TOP_T + 2, STATUS_HOLE_D), 0.0, STATUS_S))
    # door groove along the back strip
    import block as B
    y1 = B.Y0 - B.DOOR_GAP
    sh = sh.cut(box(-B.DOOR_W / 2 - 2, B.DOOR_TRAVEL + B.DOOR_W / 2 + 2, y1 - B.DOOR_TONGUE[0] - 0.3, y1 + 0.3,
                    ZB - B.DOOR_GROOVE_D, ZB + 1))
    # lead passes: keyboard lead in the front wall, everything out through the back wall into the block,
    # speaker leads through the box walls (seal with hot glue)
    a, b_, za, zb = DK.REAR_PASS
    sh = sh.cut(box(a, b_, CY0 - 1, CY0 + WALL + 1, za, zb))
    sh = sh.cut(box(-40.0, 40.0, CY1 - WALL - 1, CY1 + 1, FT + 2.0, min(38.0, ZB - TOP_T - 2.0)))
    for sx in (-1, 1):
        sh = sh.cut(T.xcyl(min(sx * BOX_WALL[0], sx * BOX_WALL[1]) - 1, CY1 - 12.0, FT + 6.0, 6.0, 4.0))
    return sh.intersect(o)


def shell_parts():
    sh = shell_full()
    left = sh.intersect(box(-500, SPLIT_X, -10, 500, -10, 200))
    right = sh.intersect(box(SPLIT_X, 500, -10, 500, -10, 200))
    return {"console_left": left, "console_right": right}


# =============================================================================
# SMALL PARTS
# =============================================================================

def clamp_ring_local():
    od, id_, t = CLAMP_RING
    ear = box(-CLAMP_R - 4.0, CLAMP_R + 4.0, -5.0, 5.0, 0, t).rotate((0, 0, 0), (0, 0, 1), CLAMP_ANG)
    r = ear.union(cq.Workplane("XY").circle(od / 2).extrude(t))
    r = r.cut(cyl(0, 0, -1, t + 2, id_))
    for dx, ds in clamp_points():
        r = r.cut(cyl(dx, ds, -1, t + 2, 2.4))
    return r


def clamp_rings_world():
    z = -TOP_T - SPK_FRAME_T - CLAMP_RING[2]
    return union_all(on_slope(clamp_ring_local().translate((0, 0, z)), sx * SPK_X, SPK_S) for sx in (-1, 1))


def eink_retainer_local():
    L, w, t = EINK_RETAINER
    r = box(-L / 2, L / 2, -w / 2, w / 2, 0, t)
    for sx in (-1, 1):
        r = r.cut(cyl(sx * (EINK_MODULE[0] / 2 + 5.0), 0, -1, t + 2, 2.4))
    return r


def eink_retainer_world():
    return on_slope(eink_retainer_local().translate((0, 0, -TOP_T - EINK_MODULE[2] - EINK_RETAINER[2])), 0.0, EINK_S)


# =============================================================================
# REFERENCE COMPONENTS
# =============================================================================

NILIGHT = dict(head=14.0, head_h=2.0, nut=(14.0, 3.0), body_d=12.0, total=24.0, base_d=9.0, lead_clr=6.0)


def ref_components():
    ref = {}
    drv = []
    fw, fh = SPK_FRAME
    for sx in (-1, 1):
        f = box(-fw / 2, fw / 2, -fh / 2, fh / 2, -TOP_T - SPK_FRAME_T, -TOP_T)
        d0, d1, bl = SPK_BASKET
        z0 = -TOP_T - SPK_FRAME_T
        basket = (cq.Workplane("XY").workplane(offset=z0 - bl).circle(d1 / 2).workplane(offset=bl).circle(d0 / 2).loft())
        mag = cyl(0, 0, -TOP_T - SPK_DEPTH, SPK_DEPTH - SPK_FRAME_T - bl, SPK_MAGNET_D)
        drv.append(on_slope(f.union(basket).union(mag), sx * SPK_X, SPK_S))
    ref["drivers"] = union_all(drv)
    ml, mh, mt = EINK_MODULE
    ref["eink"] = on_slope(box(-ml / 2, ml / 2, -mh / 2, mh / 2, -TOP_T - mt, -TOP_T), 0.0, EINK_S)
    n = NILIGHT
    btn = []
    for sx in (-1, 1):
        head = cyl(0, 0, -RECESS[1], n["head_h"], n["head"])
        body = cyl(0, 0, -RECESS[1] - (n["total"] - n["head_h"]), n["total"] - n["head_h"], n["body_d"])
        nut = cq.Workplane("XY").polygon(6, n["nut"][0] / math.cos(math.radians(30))).extrude(n["nut"][1]).translate(
            (0, 0, -TOP_T - 0.3 - n["nut"][1]))
        leads = cyl(0, 0, -RECESS[1] - (n["total"] - n["head_h"]) - n["lead_clr"], n["lead_clr"], n["base_d"])
        btn.append(on_slope(head.union(body).union(nut).union(leads), sx * BUTTON_X, BUTTON_S))
    ref["buttons"] = union_all(btn)
    ref["status_button"] = on_slope(cyl(0, 0, -TOP_T - STATUS_BODY[1], STATUS_BODY[1], STATUS_BODY[0]), 0.0, STATUS_S)
    x0, y0, L, Wm, h, so = EINK_MCU
    ref["eink_mcu"] = box(x0, x0 + L, CY0 + y0, CY0 + y0 + Wm, FT + so, FT + h)
    return ref


def box_volume_l():
    xa, xb = BOX_WALL[1], W - WALL
    sec = inner().intersect(box(-1, 1, -100, 1000, FT, 500)).val().Volume() / 2.0
    drv = math.pi * (SPK_MAGNET_D / 2) ** 2 * (SPK_DEPTH - SPK_FRAME_T)
    return ((xb - xa) * sec - drv) / 1e6


def driver_axis_world(sx):
    c = slope_pt(sx * SPK_X, SPK_S, 0.0)
    n = (0.0, -math.sin(A), math.cos(A))
    return c, n
