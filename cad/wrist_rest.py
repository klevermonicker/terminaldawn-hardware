"""Terminal Dawn - wrist rest + front I/O panel (CadQuery).

The wrist rest is the front of the case: it follows the V of the deck, pushed out by WR_D, with its top
just above the keyboard deck and TPU palm pads inlaid. Its front face carries the user I/O:
  left:   full-size SD slot above 3 x USB-A (Pi ports on extension leads), USB-C charging (bq24074)
  right:  status button + 2.13" e-ink
Each half is a shell open at the back (it closes against the base front) with a floor flange that runs
under the base and is screwed up into base inserts. Same world frame as terminal_dawn.py.
"""
import cadquery as cq

import power_base as P
import terminal_dawn as T
from power_base import on_facet, ycyl
from terminal_dawn import box, cyl

# =============================================================================
# PARAMETERS
# =============================================================================

WR_D = 70.0                 # how far the rest extends in front of the deck
WR_RISE = 6.0               # top above the deck surface (keycaps stand ~20 above it)
WR_WALL = 2.5
WR_FLOOR = 2.5
WR_ROOF = 2.5
WR_TOP_CHAMFER = 3.0
WR_FLANGE_D = 14.0          # floor flange that runs under the base front
WR_FLANGE_Y_MAX = 43.5      # stays in front of the battery tray / cassette plates
RIB_PITCH, RIB_T, RIB_FRONT_GAP = 25.0, 1.6, 40.0
SEAM_KEY = (6.0, 8.0, 4.0)
SEAM_KEY_Y = -20.0
PAD_MARGIN, PAD_RECESS, PAD_CENTRE_GAP, PAD_CLR = 9.0, 1.5, 64.0, 0.2
WR_FEET = ((-25.0, -55.0), (25.0, -55.0), (-125.0, -20.0), (125.0, -20.0))

# --- I/O on the front face -------------------------------------------------------------
EINK_X = 95.0               # right facet station (X on the deck facet) of the e-ink centre
EINK_Z = 20.0               # centre above the base underside
EINK_MODULE = (65.0, 30.2, 4.5)     # 2.13" e-paper module: length, height, depth. CONFIRM
EINK_WINDOW = (50.0, 25.0)          # viewing window (active area 48.55 x 23.71)
EINK_FRONT_T = 1.2
EINK_BLOCK_L = 79.0
EINK_SCREW_U = 35.5
BUTTON = (40.0, 7.2, (12.0, 7.0), 20.0)          # facet X, hole, body (dia, depth), height. CONFIRM
USB_PORT_X = (-42.0, -62.0, -82.0)               # left facet stations
USB_CUT = (15.0, 7.5)
USB_FEMALE = (16.5, 9.0, 30.0)                   # extension-lead female end: width, height, length. CONFIRM
USB_PORT_Z = 11.0
USB_CLAMP_T = 1.6
SD_SLOT_X = -62.0                                # centred over the middle USB port
SD_CUT = (27.0, 3.6)                             # full-size SD (24 x 2.1) + clearance
SD_READER = (28.0, 28.0, 5.0)                    # USB SD reader board: width, length inward, height. CONFIRM
SD_SLOT_DZ = 3.0                                 # shelf top -> card centre. CONFIRM on your reader
SHELF_T = 2.0
BQ = (-38.0, 33.0, 26.0, 9.0, 3.0)               # bq24074: x0, length X, width Y, height, standoff (USB-C at -Y)
USBC_CUT = (12.0, 7.0)

# =============================================================================
# DERIVED
# =============================================================================

X_HALF = T.DECK_HALF_W
Z_BOT = P.Z0 - P.TRAY_PLATE_T
Z_TOP = T.DECK_H + WR_RISE
FLOOR_TOP = Z_BOT + WR_FLOOR
ROOF_Z = Z_TOP - WR_ROOF
FRONT_Y = -WR_D
Y_CLIP = 60.0


def _offset_prism(d, z0, h):
    wp = cq.Workplane("XY").polyline(T.DECK_PLANFORM).close()
    wp = wp.offset2D(d, "intersection") if d else wp
    return wp.extrude(h).translate((0, 0, z0))


def _clip(z0, h, inset=0.0):
    return box(-X_HALF + inset, X_HALF - inset, FRONT_Y - 10, Y_CLIP, z0, z0 + h)


def front(shape, side, x):
    """Facet frame on the rest's front face (outer face at Y' = 0, Y' into the rest)."""
    return on_facet(shape, side, x, WR_D)


def centre(shape):
    """Frame on the centre front face: same as world, outer face at y = FRONT_Y."""
    return shape.translate((0, FRONT_Y, 0))


def shelf_z0():
    return P.Z0 + USB_PORT_Z + USB_FEMALE[1] / 2 + 1.0


def eink_zc():
    return P.Z0 + EINK_Z


# =============================================================================
# BODY
# =============================================================================

def wrist_full():
    h = Z_TOP - Z_BOT
    band = _offset_prism(WR_D, Z_BOT, h).intersect(_clip(Z_BOT - 1, h + 2)).cut(_offset_prism(0, Z_BOT - 1, h + 2))
    try:
        band = band.faces(">Z").edges().chamfer(WR_TOP_CHAMFER)
    except Exception:
        pass
    inner = (_offset_prism(WR_D - WR_WALL, FLOOR_TOP, ROOF_Z - FLOOR_TOP)
             .intersect(_clip(FLOOR_TOP - 1, ROOF_Z - FLOOR_TOP + 2, WR_WALL))
             .cut(_offset_prism(0, FLOOR_TOP - 2, 100)))
    w = band.cut(inner)
    # ribs carry the roof (stop short of the front wall where the I/O lives)
    zone = (_offset_prism(WR_D - WR_WALL - RIB_FRONT_GAP, FLOOR_TOP - 0.01, ROOF_Z - FLOOR_TOP + 0.02)
            .cut(_offset_prism(0, FLOOR_TOP - 2, 100)).intersect(_clip(FLOOR_TOP - 1, 100, WR_WALL)))
    x = -X_HALF + RIB_PITCH
    while x < X_HALF - 5:
        if abs(x) > 8:
            w = w.union(box(x - RIB_T / 2, x + RIB_T / 2, FRONT_Y - 10, Y_CLIP, FLOOR_TOP - 0.01, ROOF_Z + 0.01)
                        .intersect(zone))
        x += RIB_PITCH
    # floor flange under the base
    fl = (_offset_prism(0, Z_BOT, P.TRAY_PLATE_T).cut(_offset_prism(-WR_FLANGE_D, Z_BOT - 1, 10))
          .intersect(box(-X_HALF, X_HALF, -10, WR_FLANGE_Y_MAX, Z_BOT - 1, P.Z0)))
    w = w.union(fl)
    for x, y in P.COLUMNS:
        w = w.cut(cyl(x, y, Z_BOT - 1, P.TRAY_PLATE_T + 1.01, P.COL_CB_D + 1.2))
    for x, y in P.WR_SCREWS:
        w = w.cut(cyl(x, y, Z_BOT - 1, 10, T.M3_CLEAR_D))
        w = w.cut(cq.Workplane("XY").circle(T.M3_HEAD_D / 2).workplane(offset=T.M3_CSK_DEPTH)
                  .circle(T.M3_CLEAR_D / 2).loft().translate((x, y, Z_BOT - 0.01)))
    # palm pad recesses
    w = w.cut(palm_pad_zone(0.0))

    # --- left: USB fins + SD shelf -----------------------------------------------------
    fw, fh, fl_ = USB_FEMALE
    for xs in USB_PORT_X:
        fin = None
        for su in (-1, 1):
            ua, ub = sorted((su * (fw / 2 + 0.2), su * (fw / 2 + 0.2 + USB_CLAMP_T)))
            f = box(ua, ub, WR_WALL - 0.01, WR_WALL + SD_READER[1] + 1.0, FLOOR_TOP - 0.01, shelf_z0() + 0.01)
            fin = f if fin is None else fin.union(f)
        w = w.union(front(fin, -1, xs))
    sw = SD_READER[0] / 2 + 2.0
    w = w.union(front(box(-sw, sw, WR_WALL - 0.01, WR_WALL + SD_READER[1] + 1.0, shelf_z0(), shelf_z0() + SHELF_T),
                      -1, SD_SLOT_X))
    # --- right: e-ink block -------------------------------------------------------------
    mL, mH, mD = EINK_MODULE
    depth = EINK_FRONT_T + mD
    w = w.union(front(box(-EINK_BLOCK_L / 2, EINK_BLOCK_L / 2, 0.0, depth, FLOOR_TOP - 0.01, ROOF_Z + 0.01), 1, EINK_X))
    # --- centre: bq24074 cradle -----------------------------------------------------------
    bx0, bl, bw, bh, bso = BQ
    w = w.union(P.board_cradle(bx0, FRONT_Y + WR_WALL + 0.5, bl, bw, bso, floor=FLOOR_TOP)
                .intersect(inner.union(box(-200, 200, -200, 200, FLOOR_TOP - 1, FLOOR_TOP + 0.01))))

    # --- cuts -----------------------------------------------------------------------------
    zc = eink_zc()
    cut = box(-EINK_WINDOW[0] / 2, EINK_WINDOW[0] / 2, -1, EINK_FRONT_T + 0.01, zc - EINK_WINDOW[1] / 2, zc + EINK_WINDOW[1] / 2)
    cut = cut.union(box(-mL / 2 - 0.3, mL / 2 + 0.3, EINK_FRONT_T, depth + 1, zc - mH / 2 - 0.3, zc + mH / 2 + 0.3))
    for u in (-EINK_SCREW_U, EINK_SCREW_U):
        cut = cut.union(ycyl(u, depth - T.M3_INSERT_L, zc, T.M3_INSERT_L + 1, T.M3_INSERT_D))
    w = w.cut(front(cut, 1, EINK_X))
    x, d, body, z = BUTTON
    w = w.cut(front(ycyl(0, -1, P.Z0 + z, WR_WALL + 2, d), 1, x))
    zs = shelf_z0() + SHELF_T + SD_SLOT_DZ
    w = w.cut(front(box(-SD_CUT[0] / 2, SD_CUT[0] / 2, -1, WR_WALL + 1, zs - SD_CUT[1] / 2, zs + SD_CUT[1] / 2), -1, SD_SLOT_X))
    for xs in USB_PORT_X:
        w = w.cut(front(box(-USB_CUT[0] / 2, USB_CUT[0] / 2, -1, WR_WALL + 1, P.Z0 + USB_PORT_Z - USB_CUT[1] / 2,
                            P.Z0 + USB_PORT_Z + USB_CUT[1] / 2), -1, xs))
    zb = FLOOR_TOP + bso + 1.6 + 1.6
    w = w.cut(centre(box(bx0 + bl / 2 - USBC_CUT[0] / 2, bx0 + bl / 2 + USBC_CUT[0] / 2, -1, WR_WALL + 1,
                         zb - USBC_CUT[1] / 2, zb + USBC_CUT[1] / 2)))
    for x, y in WR_FEET:
        w = w.cut(cyl(x, y, Z_BOT - 1, T.FOOT_RECESS + 1, P.FOOT_RECESS_D))
    return w


def wrist_parts():
    w = wrist_full()
    left = w.intersect(box(-500, 0, -200, 200, -100, 100))
    right = w.intersect(box(0, 500, -200, 200, -100, 100))
    kl, kw, kh = SEAM_KEY
    y = SEAM_KEY_Y
    left = left.union(box(-kl - 4, 0.0, y - kw / 2 - 3, y + kw / 2 + 3, FLOOR_TOP - 0.01, FLOOR_TOP + kh + 2))
    left = left.union(box(-0.01, kl, y - kw / 2, y + kw / 2, FLOOR_TOP + 0.6, FLOOR_TOP + kh))
    right = right.union(box(0.0, kl + 4, y - kw / 2 - 3, y + kw / 2 + 3, FLOOR_TOP - 0.01, FLOOR_TOP + kh + 2))
    right = right.cut(box(-0.01, kl + T.TOL_KEY, y - kw / 2 - T.TOL_KEY, y + kw / 2 + T.TOL_KEY,
                          FLOOR_TOP + 0.6 - T.TOL_KEY, FLOOR_TOP + kh + T.TOL_KEY))
    return {"wrist_left": left, "wrist_right": right}


def palm_pad_zone(shrink):
    m = PAD_MARGIN + shrink
    z = (_offset_prism(WR_D - m, Z_TOP - PAD_RECESS, PAD_RECESS + 1)
         .cut(_offset_prism(m, Z_TOP - PAD_RECESS - 1, PAD_RECESS + 3))
         .intersect(_clip(Z_TOP - PAD_RECESS - 1, PAD_RECESS + 3, m)))
    z = z.cut(box(-PAD_CENTRE_GAP / 2 - shrink, PAD_CENTRE_GAP / 2 + shrink, -500, 500, -100, 100))
    return z.intersect(box(-500, 500, FRONT_Y - 10, Y_CLIP - m, Z_TOP - PAD_RECESS + (0.01 if shrink else 0), Z_TOP))


def palm_pads():
    """TPU inlays, flush with the top (PAD_CLR smaller than the recess all round)."""
    pads = palm_pad_zone(PAD_CLR)
    return pads.intersect(box(-500, 0, -500, 500, -100, 100)), pads.intersect(box(0, 500, -500, 500, -100, 100))


def eink_retainer_local():
    mL, mH, mD = EINK_MODULE
    depth = EINK_FRONT_T + mD
    zc = eink_zc()
    r = box(-EINK_BLOCK_L / 2 + 1, EINK_BLOCK_L / 2 - 1, depth + 0.05, depth + 2.05, zc - mH / 2 - 0.3, zc + mH / 2 + 0.3)
    r = r.cut(box(-EINK_WINDOW[0] / 2 - 1, EINK_WINDOW[0] / 2 + 1, depth - 1, depth + 3, zc - 9, zc + 9))
    for u in (-EINK_SCREW_U, EINK_SCREW_U):
        r = r.cut(ycyl(u, depth - 1, zc, 5, T.M3_CLEAR_D))
    return r


def eink_retainer():
    return front(eink_retainer_local(), 1, EINK_X)


# =============================================================================
# REFERENCE
# =============================================================================

def ref_components():
    ref = {}
    mL, mH, mD = EINK_MODULE
    zc = eink_zc()
    ref["eink"] = front(box(-mL / 2, mL / 2, EINK_FRONT_T, EINK_FRONT_T + mD, zc - mH / 2, zc + mH / 2), 1, EINK_X)
    x, d, (bd, bl), z = BUTTON
    ref["button"] = front(ycyl(0, WR_WALL + 0.3, P.Z0 + z, bl, bd), 1, x)
    rw, rl, rh = SD_READER
    ref["sd_reader"] = front(box(-rw / 2, rw / 2, WR_WALL + 0.3, WR_WALL + 0.3 + rl, shelf_z0() + SHELF_T + 0.05,
                                 shelf_z0() + SHELF_T + rh), -1, SD_SLOT_X)
    fw, fh, fl = USB_FEMALE
    usb = None
    for xs in USB_PORT_X:
        u = front(box(-fw / 2, fw / 2, WR_WALL + 0.1, WR_WALL + 0.1 + fl, P.Z0 + USB_PORT_Z - fh / 2,
                      P.Z0 + USB_PORT_Z + fh / 2), -1, xs)
        usb = u if usb is None else usb.union(u)
    ref["usb_ports"] = usb
    bx0, bl_, bw, bh, bso = BQ
    y0 = FRONT_Y + WR_WALL + 0.5
    ref["bq24074"] = box(bx0, bx0 + bl_, y0, y0 + bw, FLOOR_TOP + bso, FLOOR_TOP + bh)
    return ref
