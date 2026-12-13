"""Terminal Dawn (hand-wired slim layout) - screen lid (CadQuery).

The lid holds the 10.1" screen and a microSD rack above it. It hinges on two posts at the block's front corners:

- open, it stands over the block (its weight sits over the block, so the case can't tip back) and you can tilt it
  0-30 deg
- closed, it folds forward into a wedge over the console and the keyboard; the visor along its top edge lands on the
  deck's front margin, so the keys and the screen are both covered for travel

The visor doubles as a glare hood when the lid is open. Parts: lid_body (front + walls + hinge lugs, printed face
down), lid_back (flat), visor (flat, screwed to the top wall), 4 display clamps, the TPU card rack and its access panel.

microSD rack: behind a flush magnetic panel in the front bezel, above the screen. The TPU rack snaps into a frame on
the inside of the back cover, slit mouths facing forward. Cards slide in flat, contacts first, and each slit pinches
down at a short throat. The panel closes over the card tails 1 mm clear, so nothing can back out while it's on; with
the lid shut the bezel faces down onto the keys, so the panel is covered too.

Local frame: x across, y up from the lid's bottom edge, z toward the viewer, front face at z = 0.
lid_to_world(shape, tilt) puts it on the hinge axis; positive tilt leans back, CLOSED_TILT folds it shut.
"""
import math

import cadquery as cq

import block as B
import terminal_dawn as T
from terminal_dawn import box, cyl

# =============================================================================
# PARAMETERS
# =============================================================================

LID_W = 254.0               # the print envelope (the outer pinky keycaps stand 11 mm past it when closed)
LID_D = 33.0                # front face -> back cover outer face (the panel is 20.2 deep, set 6 behind the face)
FRONT_T = 6.0               # thick front: the screen sits deep behind an angled reveal (the slit-window look)
WALL = 2.5
BACK_T = 2.5
CORNER = 5.0
FACE_CHAMFER = 3.0         # heavy bevel round the face (the cadquery-case look)
BOTTOM_BORDER = 14.0        # below the lens (hinge side)
VISOR_L = 20.0              # how far the visor stands out from the face
VISOR_T = 3.0               # brow thickness at its tip ...
BROW_T = 9.0                # ... and over the face: a heavy brow with a sloped top
CLOSE_CLR = 0.4             # visor -> deck surface when closed (TPU strip on the visor edge takes it up)
VISOR_LAND_Y = -T.DECK_RIM_T / 2   # the brow lands on the panel base's lip in front of the deck
LAND_Z = T.PLATE_TOP_Z + T.DECK_RIM_H

# --- display retention: four corner clamps, each screwed to a lid boss and into the panel's corner hole ----------
CLAMP_T = 3.0
CLAMP_W = 12.0
CLAMP_LAP = 10.0            # how far a clamp reaches over the panel's back (past its corner hole)
BACK_BOSS_D = 6.5

# --- microSD rack (TPU) + magnetic access panel -------------------------------------------------------------
RACK_ROWS, RACK_COLS = 8, 4
RACK_X = -45.5              # rack centre: left half of the top bezel (the label takes the right half)
ROW_PITCH = 2.6
SLIT_W = 0.9                # slit width; the 0.76 card slides freely ...
PINCH_W = 0.5               # ... until this throat. CONFIRM with the sd_slit_coupon (0.35 / 0.45 / 0.55 / 0.65)
PINCH_AT, PINCH_L = 3.0, 1.5    # throat: depth from the mouth, length
SLIT_L = 11.6               # across (card 11 wide)
RACK_WALL = 2.0
CARD_TAIL = 4.0             # card left standing out of the rack face, to grip
CARD_STOP = 1.0             # card tail -> access panel
RACK_CLR = 0.1              # rack -> frame, per side
FRAME_T, FRAME_H = 1.6, 11.5
SNAP = 0.8                  # 45 deg snap wedge on the frame's long walls, over a groove in the rack
PANEL_END = 9.0             # magnet pads at the window's ends
PAD_LAP = 2.0               # pads reach this far past the window into the bezel
MAGNET = (6.0, 2.0)
PANEL_CLR = 0.2

# --- hinge lugs (on the body's bottom wall, full depth so they print from the bed) ----------------------
AXIS_LOCAL = (-13.0, -13.0)        # (y, z): below the bottom edge, 13 behind the face (clears the saddle cheeks)
LUG_R = B.CHEEK_R

EXIT_X = B.DSI_SLOT_X               # HDMI ribbon + 2 USB leads leave through the bottom wall, over the cover slot
PANEL_SHIFT = 0.0                   # centred: slim (flat-ribbon) adapters in its right-edge ports
LABEL_TEXT = "TERMINAL DAWN"
LABEL_SIZE, LABEL_T = 5.5, 1.5   # cut deep into the bezel, letter-spaced
NAMEPLATE = (64.0, 11.0, 1.6)       # two-colour plate (dark base, orange letters) set into the top bezel
NAMEPLATE_CLR = 0.15
STATUS_SLIT = (80.0, 2.5, 7.0, 0.8)   # length, height, y of its centre, recess: the one amber light, under the screen
BACK_VENTS = dict(x=(-60.0, 60.0), y=(62.0, 136.0), slot=2.5, pitch=6.0)   # slatted field behind the panel speakers

# =============================================================================
# DERIVED
# =============================================================================

HX = LID_W / 2
LENS_X0 = -T.LENS_W / 2 + PANEL_SHIFT
LENS_Y0 = BOTTOM_BORDER


def _lid_h():
    """Lid height such that the closed visor lands on the deck's front margin (VISOR_LAND_Y, deck surface)."""
    ay, az = AXIS_LOCAL
    dy, dz = B.AXIS_Y - VISOR_LAND_Y, B.AXIS_Z - (LAND_Z + CLOSE_CLR)
    r = math.hypot(dy, dz)                      # axis -> landing point
    tip_dz = VISOR_L - az                       # visor tip, out of the face, relative to the axis
    return math.sqrt(r * r - tip_dz * tip_dz) + ay


LID_H = _lid_h()
TOP_BORDER = LID_H - LENS_Y0 - T.LENS_H
Z_BACK = -LID_D
Z_IN_BACK = -LID_D + BACK_T
DISP_BACK_Z = -FRONT_T - T.DISP_T

CARD_W, CARD_L, CARD_T = B.SD_CARD
TAIL_Z = -FRONT_T - CARD_STOP                      # card tails, just behind the bezel panel
MOUTH_Z = TAIL_Z - CARD_TAIL                       # rack face (slit mouths, facing forward)
SLIT_BOTTOM_Z = TAIL_Z - CARD_L - 0.5
RACK_W = RACK_COLS * SLIT_L + (RACK_COLS + 1) * RACK_WALL
RACK_H = (RACK_ROWS - 1) * ROW_PITCH + SLIT_W + 2 * RACK_WALL
RACK_Y = (LENS_Y0 + T.LENS_H + T.LENS_CLR + LID_H - WALL) / 2      # centred in the band above the glass
APERTURE = (RACK_W / 2 + 3.0, RACK_H / 2 + FRAME_T + RACK_CLR + 0.4)    # half sizes: finger room round the card tails
WINDOW = (APERTURE[0] + PANEL_END, APERTURE[1])


def lid_to_world(shape, tilt=None):
    tilt = T.SCREEN_TILT if tilt is None else tilt
    a = 90.0 - tilt
    ar = math.radians(a)
    ly, lz = AXIS_LOCAL
    ry = ly * math.cos(ar) - lz * math.sin(ar)
    rz = ly * math.sin(ar) + lz * math.cos(ar)
    return shape.rotate((0, 0, 0), (1, 0, 0), a).translate((0, B.AXIS_Y - ry, B.AXIS_Z - rz))


def lid_point_world(x, y, z, tilt=None):
    tilt = T.SCREEN_TILT if tilt is None else tilt
    ar = math.radians(90.0 - tilt)
    ly, lz = AXIS_LOCAL
    dy, dz = y - ly, z - lz
    return (x, B.AXIS_Y + dy * math.cos(ar) - dz * math.sin(ar), B.AXIS_Z + dy * math.sin(ar) + dz * math.cos(ar))


def _closed_tilt():
    """Tilt at which the visor tip reaches the deck surface (lid folded forward)."""
    lo, hi = -200.0, -90.0
    for _ in range(60):
        mid = (lo + hi) / 2
        z = lid_point_world(0, LID_H, VISOR_L, mid)[2]
        if z < LAND_Z + CLOSE_CLR:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


CLOSED_TILT = _closed_tilt()


def back_screws():
    i = WALL + 3.0
    # side screws clear the corner clamps (bottom) and the plugs in the panel's edge ports (right, y 34..98)
    return [(sx * (HX - i), y) for sx in (-1, 1) for y in (30.0, 110.0, LID_H - i)] + [(0.0, LID_H - i), (0.0, i)]


def display_holes():
    return [(LENS_X0 + x, LENS_Y0 + y) for x, y in T.DISP_HOLES]


def clamp_bosses():
    """In line with the panel's corner holes, below the glass (in the bottom border) and above it."""
    y_lo = (LENS_Y0 - T.LENS_CLR) / 2 + 0.5
    y_hi = LENS_Y0 + T.LENS_H + T.LENS_CLR + 5.0
    return [(x, y_lo if y < LID_H / 2 else y_hi) for x, y in display_holes()]


def slit_rows():
    """Slit centre y values (rack local, 0 = rack centre)."""
    return [(k - (RACK_ROWS - 1) / 2) * ROW_PITCH for k in range(RACK_ROWS)]


def slit_cols():
    return [(c - (RACK_COLS - 1) / 2) * (SLIT_L + RACK_WALL) for c in range(RACK_COLS)]


def panel_magnets():
    return [(RACK_X + sx * (APERTURE[0] + PANEL_END / 2), RACK_Y) for sx in (-1, 1)]


def visor_screws():
    return [(x, LID_H - WALL / 2) for x in (-90.0, 0.0, 90.0)]


# =============================================================================
# BODY
# =============================================================================

def outer():
    b = box(-HX, HX, 0, LID_H, Z_BACK + BACK_T, 0).edges("|Z").chamfer(CORNER)
    return b.faces(">Z").edges().chamfer(FACE_CHAMFER)


def body():
    o = outer()
    # the cavity's corners follow the outer corner chamfer, so the walls stay WALL thick round the corners
    b = o.cut(box(-HX + WALL, HX - WALL, WALL, LID_H - WALL, Z_BACK, -FRONT_T).edges("|Z").chamfer(CORNER - 1.0))
    clip = box(-HX + WALL - 0.01, HX - WALL + 0.01, WALL - 0.01, LID_H - WALL + 0.01, Z_BACK, 0)
    for x, y in back_screws():
        b = b.union(cyl(x, y, Z_IN_BACK, -FRONT_T - Z_IN_BACK + 0.01, BACK_BOSS_D).intersect(clip))
        b = b.cut(cyl(x, y, Z_IN_BACK - 0.1, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    for x, y in clamp_bosses():
        b = b.union(cyl(x, y, DISP_BACK_Z, -FRONT_T - DISP_BACK_Z + 0.01, 8.0).intersect(clip))
        b = b.cut(cyl(x, y, DISP_BACK_Z - 0.1, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    # hinge lugs: full-depth plates under the bottom wall
    ay, az = AXIS_LOCAL
    for sx in (-1, 1):
        x0 = sx * B.HINGE_X - B.HINGE_LUG_T / 2
        lug = (cq.Workplane("YZ").moveTo(0.01, Z_BACK + BACK_T).lineTo(0.01, -FACE_CHAMFER - 0.5)
               .lineTo(ay, az + LUG_R).threePointArc((ay - LUG_R, az), (ay, az - LUG_R)).close()
               .extrude(B.HINGE_LUG_T).translate((x0, 0, 0)))
        lug = lug.cut(cq.Workplane("YZ").circle(T.M6_CLEAR_D / 2).extrude(B.HINGE_LUG_T + 2)
                      .translate((x0 - 1, ay, az)))
        b = b.union(lug)
    # lens pocket + window
    lp = box(LENS_X0 - T.LENS_CLR, LENS_X0 + T.LENS_W + T.LENS_CLR, LENS_Y0 - T.LENS_CLR,
             LENS_Y0 + T.LENS_H + T.LENS_CLR, DISP_BACK_Z - 3.0, -FRONT_T)
    b = b.cut(lp)
    wx0 = LENS_X0 + T.AA_LEFT - T.WINDOW_MARGIN
    wy1 = LENS_Y0 + T.LENS_H - T.AA_TOP + T.WINDOW_MARGIN
    ww, wh = T.AA_W + 2 * T.WINDOW_MARGIN, T.AA_H + 2 * T.WINDOW_MARGIN
    # reveal: 45 deg where there's room, steeper on the left (the panel sits left) and under the card window
    x0, x1, y0, y1 = wx0, wx0 + ww, wy1 - wh, wy1
    rl = min(FRONT_T, x0 - (-HX + FACE_CHAMFER + 2.5))
    rt = min(FRONT_T, (RACK_Y - WINDOW[1] - 3.0) - y1)
    rr, rb = FRONT_T, FRONT_T

    def rect(a0, a1, b0, b1, z):
        return cq.Wire.makePolygon([cq.Vector(a0, b0, z), cq.Vector(a1, b0, z), cq.Vector(a1, b1, z),
                                    cq.Vector(a0, b1, z)], close=True)
    win = cq.Workplane("XY").newObject([cq.Solid.makeLoft([rect(x0, x1, y0, y1, -FRONT_T - 0.01),
                                                           rect(x0 - rl, x1 + rr, y0 - rb, y1 + rt, 0.01)], True)])
    b = b.cut(win)
    # leads out of the bottom wall; visor inserts in the top wall; engraved label in the top border
    b = b.cut(box(EXIT_X[0], EXIT_X[1], -1, WALL + 1, Z_IN_BACK + 2.0, Z_IN_BACK + 9.0))
    for x, y in visor_screws():
        b = b.cut(T.ycyl(x, LID_H - T.M3_INSERT_L - 0.5, -FRONT_T - 4.0, T.M3_INSERT_L + 1.0, T.M3_INSERT_D))
    # card window in the top bezel: the panel drops in flush and rests on two magnet pads bridging the window's ends
    wx, wy = WINDOW
    ax, _ = APERTURE
    pad_t = MAGNET[1] + 0.5
    for sx in (-1, 1):
        x0, x1 = sorted((RACK_X + sx * ax, RACK_X + sx * (wx + PAD_LAP)))
        b = b.union(box(x0, x1, RACK_Y - wy - 1.5, RACK_Y + wy + 1.5, -FRONT_T - pad_t, -FRONT_T + 0.01))
    b = b.cut(box(RACK_X - wx, RACK_X + wx, RACK_Y - wy, RACK_Y + wy, -FRONT_T, 1))
    for x, y in panel_magnets():        # pressed in from inside, 0.5 mm skin toward the panel
        b = b.cut(cyl(x, y, -FRONT_T - pad_t - 1.0, pad_t + 0.5, MAGNET[0] + 0.2))
    b = b.cut(box(RACK_X - 7.0, RACK_X + 7.0, RACK_Y - wy - 3.0, RACK_Y - wy + 0.01, -1.0, 1))     # thumbnail notch
    sl, sh_, sy, _ = STATUS_SLIT
    b = b.cut(box(-sl / 2, sl / 2, sy - sh_ / 2, sy + sh_ / 2, -FRONT_T - 0.01, 0.01))
    spaced = "  ".join(" ".join(w) for w in LABEL_TEXT.split())
    txt = (cq.Workplane("XY").text(spaced, LABEL_SIZE, -LABEL_T - 0.01, kind="regular", halign="center",
                                   valign="center").translate((-RACK_X, RACK_Y, 0.0)))
    return b.cut(txt)


def status_light():
    """Translucent amber bar pressed into the slit from behind, sitting back from the face; an LED behind it."""
    sl, sh_, sy, rec = STATUS_SLIT
    c = 0.1
    bar = box(-sl / 2 + c, sl / 2 - c, sy - sh_ / 2 + c, sy + sh_ / 2 - c, -FRONT_T, -rec)
    for sx in (-1, 1):       # stop ears at the ends (the centre back-cover boss sits right behind the middle)
        x0, x1 = sorted((sx * (sl / 2 - 6.0), sx * (sl / 2 + 2.0)))
        bar = bar.union(box(x0, x1, sy - sh_ / 2 - 1.0, sy + sh_ / 2 + 1.0, -FRONT_T - 1.2, -FRONT_T))
    return bar


def back_cover():
    c = box(-HX, HX, 0, LID_H, Z_BACK, Z_BACK + BACK_T).edges("|Z").chamfer(CORNER)
    c = c.faces("<Z").edges().chamfer(1.2)
    for x, y in back_screws():
        c = T.csk_down(c, x, y, Z_BACK, depth=BACK_T + 2)
    v = BACK_VENTS
    y = v["y"][0]
    while y + v["slot"] <= v["y"][1]:
        slot = box(v["x"][0], v["x"][1], y, y + v["slot"], Z_BACK - 1, Z_IN_BACK + 1)
        c = c.cut(slot.edges("|Z").fillet(v["slot"] / 2 - 0.01))
        y += v["pitch"]
    return c.union(rack_frame())


def access_panel():
    """Flush plug in the bezel window; its inner face stops the card tails."""
    wx, wy = WINDOW
    p = box(RACK_X - wx + PANEL_CLR, RACK_X + wx - PANEL_CLR, RACK_Y - wy + PANEL_CLR, RACK_Y + wy - PANEL_CLR,
            -FRONT_T, 0).faces(">Z").edges().chamfer(0.6)
    for x, y in panel_magnets():
        p = p.cut(cyl(x, y, -FRONT_T - 0.1, MAGNET[1] + 0.2, MAGNET[0] + 0.2))
    return p


# =============================================================================
# microSD RACK
# =============================================================================

def rack():
    """TPU block standing on the back cover: slit mouths face the bezel, card contacts go in first. Printed mouth up."""
    hw, hh = RACK_W / 2, RACK_H / 2
    r = box(RACK_X - hw, RACK_X + hw, RACK_Y - hh, RACK_Y + hh, Z_IN_BACK + 0.01, MOUTH_Z)
    for cx in slit_cols():
        for ry in slit_rows():
            x0, x1, y = RACK_X + cx - SLIT_L / 2, RACK_X + cx + SLIT_L / 2, RACK_Y + ry
            sl = box(x0, x1, y - SLIT_W / 2, y + SLIT_W / 2, SLIT_BOTTOM_Z, MOUTH_Z + 1)
            # throat: narrower band a short way in
            th0, th1 = MOUTH_Z - PINCH_AT - PINCH_L, MOUTH_Z - PINCH_AT
            sl = sl.cut(box(x0 - 1, x1 + 1, y - SLIT_W / 2 - 1, y - PINCH_W / 2, th0, th1))
            sl = sl.cut(box(x0 - 1, x1 + 1, y + PINCH_W / 2, y + SLIT_W / 2 + 1, th0, th1))
            r = r.cut(sl)
            r = r.cut(box(x0 + 1.0, x1 - 1.0, y - SLIT_W / 2 - 0.4, y + SLIT_W / 2 + 0.4, MOUTH_Z - 0.6, MOUTH_Z + 1))
    gz = Z_IN_BACK + FRAME_H                                    # groove for the frame's snap wedges
    for sy in (-1, 1):
        y0, y1 = sorted((RACK_Y + sy * (hh + 0.5), RACK_Y + sy * (hh - SNAP - 0.1)))
        r = r.cut(box(RACK_X - hw - 1, RACK_X + hw + 1, y0, y1, gz - 2 * SNAP - 0.1, gz + 0.1))
    return r


def rack_frame():
    """Walls on the inside of the back cover round the rack; the long walls end in 45 deg snap wedges."""
    hw, hh = RACK_W / 2 + RACK_CLR, RACK_H / 2 + RACK_CLR
    z0 = Z_IN_BACK - 0.01
    z1 = Z_IN_BACK + FRAME_H
    f = box(RACK_X - hw - FRAME_T, RACK_X + hw + FRAME_T, RACK_Y - hh - FRAME_T, RACK_Y + hh + FRAME_T, z0, z1)
    f = f.cut(box(RACK_X - hw, RACK_X + hw, RACK_Y - hh, RACK_Y + hh, z0 - 1, z1 + 1))
    for sy in (-1, 1):
        yw = RACK_Y + sy * hh
        wedge = (cq.Workplane("YZ").polyline([(yw, z1), (yw - sy * SNAP, z1 - SNAP), (yw - sy * SNAP, z1 - SNAP - 0.01),
                                               (yw, z1 - 2 * SNAP - 0.01)]).close()
                 .extrude(2 * hw - 4.0).translate((RACK_X - hw + 2.0, 0, 0)))
        f = f.union(wedge)
    return f


def slit_coupon():
    """Print first on the U1 in TPU: one card slot per throat width, the width engraved beside it."""
    widths = (0.35, 0.45, 0.55, 0.65)
    d = CARD_L - CARD_TAIL + 0.5
    c = box(0, 4 * (SLIT_L + RACK_WALL) + RACK_WALL, 0, 12.0, 0, d + 1.0)
    for i, pw in enumerate(widths):
        x0 = RACK_WALL + i * (SLIT_L + RACK_WALL)
        sl = box(x0, x0 + SLIT_L, 6.0 - SLIT_W / 2, 6.0 + SLIT_W / 2, 1.0, d + 2)
        th0 = d + 1.0 - PINCH_AT - PINCH_L
        sl = sl.cut(box(x0 - 1, x0 + SLIT_L + 1, 0, 6.0 - pw / 2, th0, th0 + PINCH_L))
        sl = sl.cut(box(x0 - 1, x0 + SLIT_L + 1, 6.0 + pw / 2, 12, th0, th0 + PINCH_L))
        c = c.cut(sl)
        for k in range(i + 1):          # 1..4 dots on the top face = 0.35 .. 0.65
            c = c.cut(box(x0 + 1.0 + 2.0 * k, x0 + 2.0 + 2.0 * k, 0.8, 1.8, d + 0.5, d + 2))
    return c


def visor():
    """Glare hood when open; the part that lands on the deck when closed. Screwed into the top wall."""
    zr = -FRONT_T - 8.0
    prof = [(LID_H, zr), (LID_H, VISOR_L), (LID_H + VISOR_T, VISOR_L), (LID_H + BROW_T, 0.0), (LID_H + BROW_T, zr)]
    v = cq.Workplane("YZ").polyline(prof).close().extrude(2 * HX - 2.0).translate((-HX + 1.0, 0, 0))
    v = v.edges("|Y").chamfer(1.5)
    for x, y in visor_screws():
        v = v.cut(T.ycyl(x, LID_H - 1, -FRONT_T - 4.0, BROW_T + 2, T.M3_CLEAR_D))
        v = v.cut(T.ycyl(x, LID_H + BROW_T - 3.0, -FRONT_T - 4.0, 4.0, T.M3_HEAD_D + 0.4))
    return v


def display_clamp(sx, sy):
    """Corner clamp: a tab from its boss over the panel back's corner, M2.5 into the corner hole (sx, sy = corner)."""
    i = [k for k, p in enumerate(display_holes()) if (p[0] > 0) == (sx > 0) and (p[1] > LID_H / 2) == (sy > 0)][0]
    (bx, by), (hx, hy) = clamp_bosses()[i], display_holes()[i]
    edge = LENS_Y0 + (T.LENS_H if sy > 0 else 0.0)
    y0, y1 = sorted((max(by + sy * 5.0, WALL + 0.3), edge - sy * CLAMP_LAP))
    c = box(bx - CLAMP_W / 2, bx + CLAMP_W / 2, y0, y1, DISP_BACK_Z - CLAMP_T, DISP_BACK_Z)
    cav = box(-HX + WALL + 0.3, HX - WALL - 0.3, WALL + 0.3, LID_H - WALL - 0.3, -100, 100).edges("|Z").chamfer(CORNER - 1.0)
    c = c.edges("|Z").chamfer(2.0).intersect(cav)
    c = c.cut(cyl(hx, hy, DISP_BACK_Z - CLAMP_T - 1, CLAMP_T + 2, T.DISP_HOLE_CLEAR_D))
    return T.csk_down(c, bx, by, DISP_BACK_Z - CLAMP_T, depth=CLAMP_T + 2)


def display_clamps():
    return T.union_all(display_clamp(sx, sy) for sx in (-1, 1) for sy in (-1, 1))


# =============================================================================
# REFERENCE COMPONENTS (local)
# =============================================================================

def ref_components_local():
    ref = {}
    ref["display"] = box(LENS_X0, LENS_X0 + T.LENS_W, LENS_Y0, LENS_Y0 + T.LENS_H, DISP_BACK_Z, -FRONT_T)
    ref["display_adapter"] = T.union_all(box(LENS_X0 + ax0, LENS_X0 + ax1, LENS_Y0 + ay0, LENS_Y0 + ay1,
                                             DISP_BACK_Z - ad, DISP_BACK_Z) for ax0, ax1, ay0, ay1, ad in T.ADAPTER_ENVS)
    ref["microsd"] = microsd_cards()
    return ref


def microsd_cards(dz=0.0):
    """Cards home in the rack (dz moves them out toward the bezel, for the retention check)."""
    cards = []
    for cx in slit_cols():
        for ry in slit_rows():
            x, y = RACK_X + cx, RACK_Y + ry
            cards.append(box(x - CARD_W / 2, x + CARD_W / 2, y - CARD_T / 2, y + CARD_T / 2, TAIL_Z - CARD_L + dz,
                             TAIL_Z + dz - 0.01))
    return T.union_all(cards)


def masses():
    """(g, local centre) for the stability check."""
    return [(T.DISP_MASS, (0.0, LENS_Y0 + T.LENS_H / 2, DISP_BACK_Z / 2)),
            (RACK_ROWS * RACK_COLS * 0.4 + 12.0, (RACK_X, RACK_Y, (MOUTH_Z + Z_IN_BACK) / 2))]     # cards + TPU rack
