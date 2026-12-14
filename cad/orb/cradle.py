"""Terminal Dawn 'orb' - the cradle (world frame).

A rounded slab with the keyboard sunk in its front, a pedestal behind it and a bowl that hugs the orb's lower half
4 mm off, rising at the sides into two yoke ears that carry the pivot. The front of the pedestal and bowl is cut on
the face's own plane (3 mm behind it), so the open face and the speaker fronts read as one tilted surface.

Built as one solid, then split into pieces that fit 255 mm and print upright without support:

  kb_left / kb_right          z 0..PLINTH_Z, in front of Y_BASE0: the keyboard tray (v4 plate shells drop in and
                              screw up from below; the tray floor is the deck floor) and its front lip
  floor_left / floor_right    z 0..FLOOR_Z behind: the panel bay (two Voltaic P105 side by side, sliding out the back)
  layer_left / layer_right    z FLOOR_Z..DRAWER_Z: the power drawer pocket (open to the back), USB hub + amp pockets,
                              cable grooves. Its floor is the panel bay's lid
  saddle_left / saddle_right  z DRAWER_Z..: pedestal, bowl, ears (tube bores, hub-cap recesses, the left one's cable
                              slot), the two 2" drivers in teardrop boxes

The three back layers split at x = +50, -50 and 0 so every seam is bridged by the layer above or below; six M3s run
up from under the floor through the drawer layer into inserts in the saddle. The keyboard pieces screw to the drawer
layer from inside the tray (before the deck goes in).

Travel: the orb rolls face-down into the bowl and the cover (key lid + front fill, left and right) closes the tray
and the front opening, which makes the whole thing one rounded block.
"""
import math

import cadquery as cq

import params as P
from params import box, cyl, union_all

import deck as DK      # v4 keyboard

CX = P.CRADLE_X
OC = (0, P.ORB_C_Y, P.ORB_C_Z)
KB_SPLIT_X = 40.0
FLOOR_SPLIT_X = 50.0
LAYER_SPLIT_X = -50.0
STACK_SCREWS = ((-152.0, P.Y_BASE0 + 22.0), (152.0, P.Y_BASE0 + 22.0), (-152.0, 195.0), (152.0, 195.0),
                (-107.0, 270.0), (107.0, 270.0))      # clear of the cable drawers and the stick banks
KB_SCREWS_X = (-128.0, -60.0, 60.0, 128.0)
KB_SCREW_Z = 17.0
FEET = ((-135.0, 8.0), (135.0, 8.0), (-135.0, P.Y_BASE0 + 30.0), (135.0, P.Y_BASE0 + 30.0),
        (-130.0, P.Y_BACK - 22.0), (130.0, P.Y_BACK - 22.0))
HUB_POCKET = (100.0, 144.0, P.Y_BASE0 + 22.0, P.Y_BASE0 + 72.0)    # x0, x1, y0, y1 (right; amp is the mirror)
USB_A = dict(ys=(P.Y_BASE0 + 32.0, P.Y_BASE0 + 50.0), z=22.0, w=14.0, h=7.0)   # panel-mount USB-A couplers, right side
CHARGE = dict(xs=(74.0, 89.0), d=11.0)        # 5.5/2.1 panel jacks (P105 leads), in the drawer's back plate
DRAWER_FLANGE = 16.0
CAP = dict(d=46.0, t=4.0, recess=2.0, screw_r=16.0)
GRILLE_T = 2.0
MAG = dict(d=6.2, t=3.2)       # 6 x 3 mm disc magnets, glued in (mind the polarity: pairs attract)
# stick banks: two in the saddle's back face, either side of the bowl's low point. Sticks lie flat in 3 x 2 slots,
# plugged into dummy USB-A sockets; a magnetic hatch closes each bank
BANK = dict(xc=(68.3, 90.9, 113.5), slot=(20.8, 10.2), rows_z=(39.5, 57.1), body=48.0, plug=(12.3, 4.8, 12.0),
            recess=(54.5, 127.5, 37.5, 69.5), recess_d=6.0, recess_r=2.3, notch=(3.2, 14.0), mag_z=53.4, clr=0.3)
BANK_Y = P.Y_BACK - BANK["recess_d"]          # recess floor = slot mouths
# hatch seal: a printed TPU ring in a groove round the hatch's edge, squeezed against the recess walls
SEAL = dict(groove_y=(1.7, 4.3), groove_d=1.6, ring=(2.5, 2.5), squeeze=0.6)
MASTER = dict(x=-80.0, hole=6.4, fin=(2.0, 14.0, 18.0), fin_gap=16.0)   # battery cut-off toggle in the drawer's plate
STICK = (20.0, 9.5)                           # largest stick body: width, thickness (length <= 48 + plug)
# cable drawers: the back corners of the drawer layer pull out, each holding a coiled solar lead
CABLE = dict(x0=119.5, x1=159.0, y0=222.0, ysplit=320.0, clr=0.4, wall=2.0, front=4.5)
# cradle ends of the orb's cables: on the side faces right under the hub caps; the wires drop into the drawer layer
CR_SOCKETS = (("power", -1, 58.0, "gx12"), ("audio", -1, 88.0, "jack35"), ("usb", 1, 72.0, "gx12"))
CR_SOCKET_POCKET = dict(depth=25.0, w=20.0, wall=3.0)
LID_MAGS = ((153.0, 40.0), (153.0, 100.0))    # key lid <-> plinth top
FILL_MAGS = ((110.0, (P.Y_BASE0 + 125.9) / 2), (145.0, (P.Y_BASE0 + 125.9) / 2))   # front fill <-> its ledge


def sph(r):
    return cq.Workplane("XY").sphere(r).rotate((0, 0, 0), (0.31, 0.77, 0.56), 41.0).translate(OC)


def front_cut(offset=3.0):
    """Region in front of the face plane moved back by offset, above the plinth."""
    return P.face_plane_cut(offset).intersect(box(-500, 500, -500, 900, P.PLINTH_Z, 700))


def _ear_profile(sx, inset=0.0):
    r, drop = P.EAR["r"] - inset, P.EAR["drop"]
    x0, x1 = sorted((sx * P.YOKE_X, sx * (CX - inset)))
    e = (cq.Workplane("YZ").circle(r).extrude(x1 - x0).translate((x0, P.ORB_C_Y, P.ORB_C_Z))
         .union(box(x0, x1, P.ORB_C_Y - r, P.ORB_C_Y + r, P.ORB_C_Z - drop, P.ORB_C_Z)))
    try:
        e = e.faces(">X" if sx > 0 else "<X").edges().fillet(P.EAR["fillet"])
    except Exception:  # noqa: BLE001
        pass
    return e


def envelope(d=0.0):
    """Outer shape (inset by d): slab + pedestal + bowl (the ears are added separately)."""
    low = box(-CX + d, CX - d, -P.FRONT_LIP + d, P.Y_BACK - d, 0, P.PLINTH_Z - d)
    low = low.edges("|Z").fillet(P.CORNER_R - d).faces(">Z").edges().fillet(6.0 - min(d, 3.0))
    ped = box(-CX + d, CX - d, P.Y_BASE0, P.Y_BACK - d, 0, P.PED_TOP - d)
    ped = ped.edges("|Z and >Y").fillet(P.CORNER_R - d).edges("|Z and <Y").fillet(12.0)
    try:
        ped = ped.faces(">Z").edges().fillet(14.0)
    except Exception:  # noqa: BLE001
        pass
    bowl = sph(P.R + P.CUP_CLR + P.BOWL_T - d).intersect(box(-CX + d, CX - d, -500, P.Y_BACK - d, 0, P.ARM_TOP - d))
    return low.union(ped).union(bowl)


def solid():
    c = envelope()
    c = c.cut(sph(P.R + P.CUP_CLR))
    c = c.union(_ear_profile(-1)).union(_ear_profile(1))
    c = c.cut(front_cut())
    return c


# --- keyboard tray ------------------------------------------------------------------------------------------

def _kb_tray_cuts(c):
    clr = 0.4
    tray = DK.outline(P.DECK_Z, 200, -clr)
    c = c.cut(tray)
    c = c.union(DK.outline(P.DECK_Z - 0.01, DK.FT + 0.01, DK.WALL + DK.FLOOR_CLR))       # floor island inside the walls
    kx, ky = DK.KMCU_POS
    L, Wm, _ = P.T.KMCU
    c = c.union(P.T.floor_cradle(kx - Wm / 2, ky - L / 2, Wm, L, P.DECK_Z + DK.FT, P.T.KMCU_CRADLE_H))
    for x, y in DK.pillar_positions():
        if DK.is_screw_pillar(x, y):
            c = P.T.csk_down(c, x, y, 0.0, depth=P.DECK_Z + DK.FT + 1.0)
    # keyboard USB lead: through the tray's back wall into the drawer layer's groove
    x0, x1, z0, z1 = DK.REAR_PASS
    c = c.cut(box(x0, x1, P.DECK_D - 1, P.Y_BASE0 + 14.0, P.DECK_Z + z0, P.DECK_Z + z1))
    # finger scoops either side so the deck lifts out
    for sx in (-1, 1):
        c = c.cut(cyl(sx * (P.KEY_W / 2 - 40.0), -P.FRONT_LIP / 2 + 1.0, P.DECK_Z + 6.0, 40, 22.0))
    return c


# --- drawer layer -------------------------------------------------------------------------------------------

def drawer_pocket():
    d = P.DRAWER
    return box(-d["x"] - d["clr"], d["x"] + d["clr"], P.Y_BACK - d["len"] - d["clr"], P.Y_BACK + 1,
               P.FLOOR_Z + 2.0, P.DRAWER_Z + 0.01)


def _layer_cuts(c):
    z0, z1 = P.FLOOR_Z + 2.0, P.DRAWER_Z + 0.01
    c = c.cut(drawer_pocket())
    hx0, hx1, hy0, hy1 = HUB_POCKET
    for sx in (-1, 1):
        a, b = sorted((sx * hx0, sx * hx1))
        c = c.cut(box(a, b, hy0, hy1, z0, z1).edges("|Z").fillet(4))
    # grooves: keyboard lead -> hub; drawer front -> hub / amp; left ear -> amp + drawer
    gy = P.Y_BASE0 + 6.0
    c = c.cut(box(-12.0, hx0 + 1, gy, gy + 10.0, z0, z1))
    c = c.cut(box(-CX + 7.0, -hx0 + 1.0, P.ORB_C_Y - 6.0, P.ORB_C_Y + 6.0, z0, z1))   # left ear slot -> drawer
    c = c.cut(box(-130.0, -120.0, hy1 - 1.0, P.ORB_C_Y, z0, z1))                       # ... and -> amp
    c = c.cut(box(126.0, 148.0, hy1 - 1.0, P.ORB_C_Y + 6.0, z0, z1))                     # right socket -> hub
    # USB-A couplers (right side)
    for y in USB_A["ys"]:
        c = c.cut(box(hx1 - 1, CX + 1, y - USB_A["w"] / 2, y + USB_A["w"] / 2, USB_A["z"] - USB_A["h"] / 2,
                      USB_A["z"] + USB_A["h"] / 2))
    # recess for the drawer's back flange (its two thumb screws go in behind it)
    fx = P.DRAWER["x"] + DRAWER_FLANGE + 0.4
    c = c.cut(box(-fx, fx, P.Y_BACK - 3.4, P.Y_BACK + 1, z0, z1))
    # cable drawers: a pocket plus the whole corner behind ysplit (the corner is the drawer's front)
    k = CABLE
    for sx in (-1, 1):
        a, b = sorted((sx * k["x0"], sx * k["x1"]))
        ca, cb = sorted((sx * k["x0"], sx * (CX + 1)))
        c = c.cut(box(a, b, k["y0"], k["ysplit"] + 0.01, z0, z1).union(box(ca, cb, k["ysplit"], P.Y_BACK + 1, z0, z1)))
        c = c.cut(mag_y(sx * (k["x0"] + k["x1"]) / 2, k["y0"], (z0 + z1) / 2, -1))
    for x, y in FILL_MAGS:
        for sx in (-1, 1):
            c = c.cut(mag_z(sx * x, y, P.PLINTH_Z, -1))
    return c


def mag_y(x, y, z, sgn):
    """Magnet pocket in a face normal to Y at y, going sgn * Y into the material."""
    t = MAG["t"] + 0.01
    return P.T.ycyl(x, y - 0.01 if sgn > 0 else y - MAG["t"], z, t, MAG["d"])


def mag_z(x, y, z, sgn):
    """Magnet pocket in a face normal to Z at z, going sgn * Z into the material."""
    t = MAG["t"] + 0.01
    return cyl(x, y, z - 0.01 if sgn > 0 else z - MAG["t"], t, MAG["d"])


# --- saddle -------------------------------------------------------------------------------------------------

def speaker_frame(sx):
    """Orb-frame point of the driver centre on the cut plane (z = -3)."""
    return (sx * P.SPK["x"], P.SPK["y_face"], -3.0)


def speaker_cavity(sx):
    """Orb frame: grille recess, flange recess, then the sealed teardrop box behind (roof toward 'up the face')."""
    s = P.SPK
    x, y, z = speaker_frame(sx)
    zf = z - GRILLE_T                       # driver flange front
    zb = zf - s["flange_t"]                 # flange back
    r = s["box_d"] / 2
    prof = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(135, 406, 15)]
    prof.append((0.0, r * math.sqrt(2)))
    cav = cq.Workplane("XY").polyline(prof).close().extrude(s["depth"]).translate((x, y, zb - s["depth"]))
    cav = cav.union(cq.Workplane("XY").circle(s["flange_d"] / 2 + 0.3).extrude(s["flange_t"] + 0.01).translate((x, y, zb)))
    cav = cav.union(cq.Workplane("XY").circle(s["flange_d"] / 2 + 3.5).extrude(GRILLE_T + 1.0).translate((x, y, zf)))
    return cav


def _speaker_cuts(c):
    s = P.SPK
    for sx in (-1, 1):
        x, y, z = speaker_frame(sx)
        zb = z - GRILLE_T - s["flange_t"]
        holes = union_all(cq.Workplane("XY").circle(P.M3_INSERT_D / 2).extrude(P.M3_INSERT_L + 1)
                          .translate((x + 31.0 * math.cos(math.radians(a)), y + 31.0 * math.sin(math.radians(a)),
                                      zb - P.M3_INSERT_L - 1)) for a in (0, 180))
        c = c.cut(P.orb_to_world(speaker_cavity(sx).union(holes)))
        # wire hole from the box down to the drawer layer
        wx, wy, wz = P.orb_point_world((x, y, zb - s["depth"] + 4.0))
        c = c.cut(cyl(wx, wy, P.DRAWER_Z - 1, wz - P.DRAWER_Z + 1, 6.0))
    return c


def _ear_cuts(c):
    for sx in (-1, 1):
        a, b = sorted((sx * (P.YOKE_X - 1), sx * (CX + 1)))
        c = c.cut(P.xcyl(a, b, P.ORB_C_Y, P.ORB_C_Z, P.TUBE_OD + 0.2))
        ra, rb = sorted((sx * (CX - CAP["recess"]), sx * (CX + 1)))
        c = c.cut(P.xcyl(ra, rb, P.ORB_C_Y, P.ORB_C_Z, CAP["d"] + 0.6))
        for k in range(3):
            ang = math.radians(90 + 120 * k)
            yy, zz = P.ORB_C_Y + CAP["screw_r"] * math.cos(ang), P.ORB_C_Z + CAP["screw_r"] * math.sin(ang)
            ia, ib = sorted((sx * (CX - CAP["recess"] - P.M3_INSERT_L - 1), sx * (CX - CAP["recess"] + 0.01)))
            c = c.cut(P.xcyl(ia, ib, yy, zz, P.M3_INSERT_D))
        # tube clamp: M3 grub screw down from the ear top into the tube (insert from above)
        gx = sx * (P.YOKE_X + 8.0)
        c = c.cut(cyl(gx, P.ORB_C_Y, P.ORB_C_Z, P.EAR["r"] + 1, P.M3_INSERT_D))
    return c


# --- stick banks (saddle back face) ---------------------------------------------------------------------------

def bank_slots(sx):
    """Flat slots (3 columns x 2 rows) with a dummy USB-A socket at the end of each, and a finger notch down the
    mouth of each column so a stick can be pinched top and bottom."""
    b = BANK
    sw, sh = b["slot"]
    pw, pt, pl = b["plug"]
    z0r, z1r = b["recess"][2:]
    out = []
    for xc in b["xc"]:
        x = sx * xc
        for z0 in b["rows_z"]:
            zc = z0 + sh / 2
            out.append(box(x - sw / 2, x + sw / 2, BANK_Y - b["body"], BANK_Y + 0.01, z0, z0 + sh))
            out.append(box(x - pw / 2, x + pw / 2, BANK_Y - b["body"] - pl, BANK_Y - b["body"] + 0.01, zc - pt / 2, zc + pt / 2))
        out.append(box(x - 7.0, x + 7.0, BANK_Y - b["notch"][1], BANK_Y + 0.01, z0r, z1r))
    return union_all(out)


def bank_mag_xs():
    xc = BANK["xc"]
    return ((xc[0] + xc[1]) / 2, (xc[1] + xc[2]) / 2)


def cr_socket_parts(sx, z, kind, plugged=False):
    """World: (front flange outside, body inside[, plug outside]) of a cradle-side socket."""
    k = P.SOCKET[kind]
    w = CR_SOCKET_POCKET["wall"]
    a, b = sorted((sx * CX, sx * (CX + k["front"])))
    front = P.xcyl(a, b, P.ORB_C_Y, z, k["flange"])
    a, b = sorted((sx * (CX - w), sx * (CX - w - k["body"][1])))
    body = P.xcyl(a, b, P.ORB_C_Y, z, k["body"][0])
    if not plugged:
        return front, body
    a, b = sorted((sx * (CX + k["front"]), sx * (CX + k["front"] + k["plug"][1])))
    return front, body, P.xcyl(a, b, P.ORB_C_Y, z, k["plug"][0])


def cr_socket_pocket(sx):
    """Pocket behind a side's sockets, open to the saddle's underside (fit the sockets before stacking), 45 deg roof."""
    k = CR_SOCKET_POCKET
    zs = [z for _, s_, z, _ in CR_SOCKETS if s_ == sx]
    zt = max(zs) + 10.0
    y0, hw = P.ORB_C_Y, k["w"] / 2
    prof = [(y0 - hw, P.DRAWER_Z - 0.01), (y0 + hw, P.DRAWER_Z - 0.01), (y0 + hw, zt), (y0, zt + hw), (y0 - hw, zt)]
    a, b = sorted((sx * (CX - k["wall"]), sx * (CX - k["wall"] - k["depth"])))
    return cq.Workplane("YZ").polyline(prof).close().extrude(b - a).translate((a, 0, 0))


def _socket_cuts(c):
    for sx in (-1, 1):
        c = c.cut(cr_socket_pocket(sx))
    for _, sx, z, kind in CR_SOCKETS:
        a, b = sorted((sx * (CX - CR_SOCKET_POCKET["wall"] - 1), sx * (CX + 1)))
        c = c.cut(P.xcyl(a, b, P.ORB_C_Y, z, P.SOCKET[kind]["hole"]))
    return c


def _bank_cuts(c):
    b = BANK
    x0, x1, z0, z1 = b["recess"]
    for sx in (-1, 1):
        a, bb = sorted((sx * x0, sx * x1))
        c = c.cut(bank_rect(sx, 0.0, BANK_Y, P.Y_BACK + 1))
        c = c.cut(bank_slots(sx))
        for x in bank_mag_xs():
            c = c.cut(mag_y(sx * x, BANK_Y, b["mag_z"], -1))
        c = c.cut(P.T.ycyl(sx * b["xc"][1], BANK_Y - 0.01, z1, 10.0, 16.0))     # finger notch over the hatch
    return c


# --- assembly -----------------------------------------------------------------------------------------------

def full():
    c = solid()
    c = _kb_tray_cuts(c)
    c = _layer_cuts(c)
    c = _speaker_cuts(c)
    c = _ear_cuts(c)
    c = _bank_cuts(c)
    c = _socket_cuts(c)
    for x, y in LID_MAGS:                       # key lid magnets in the plinth top
        for sx in (-1, 1):
            c = c.cut(mag_z(sx * x, y, P.PLINTH_Z, -1))
    # panel bay (open at the back), with a centre rib between the panels
    bx = P.PANEL_BAY["x"]
    bz0, bz1 = P.PANEL_BAY["z"]
    y0 = P.Y_BACK - P.P105[1] - 2.0
    c = c.cut(box(-bx, bx, y0, P.Y_BACK + 1, bz0, P.FLOOR_Z + 0.01).cut(box(-1.0, 1.0, y0, P.Y_BACK - 4.0, 0, 50)))
    c = c.cut(box(-60, 60, P.Y_BACK - 6.0, P.Y_BACK + 1, bz0 - 1.5, bz0 + 0.01))      # finger notch to pull a panel
    # stack screws (from below) + feet
    for x, y in STACK_SCREWS:
        c = P.T.csk_down(c, x, y, 0.0, depth=P.DRAWER_Z + 1.0)
        c = c.cut(cyl(x, y, P.DRAWER_Z - 0.01, P.M3_INSERT_L + 1.0, P.M3_INSERT_D))
    for x, y in FEET:
        c = c.cut(cyl(x, y, -1, P.T.FOOT_RECESS + 1, P.T.FOOT_RECESS_D))
    # keyboard pieces -> drawer layer
    for x in KB_SCREWS_X:
        c = c.cut(cq.Workplane("XZ").circle(P.M3_INSERT_D / 2).extrude(-(P.M3_INSERT_L + 1.0))
                  .translate((x, P.Y_BASE0 - 0.01, KB_SCREW_Z)))
        c = c.cut(cq.Workplane("XZ").circle(P.M3_CLEAR_D / 2).extrude(-8.0).translate((x, P.DECK_D, KB_SCREW_Z)))
        c = c.cut(cq.Workplane("XZ").circle(P.M3_HEAD_D / 2 + 0.3).extrude(-2.5)
                  .translate((x, P.DECK_D + 0.3, KB_SCREW_Z)))
    # drawer thumb screws into the layer at the back
    for sx in (-1, 1):
        c = c.cut(cq.Workplane("XZ").circle(P.M3_INSERT_D / 2).extrude(P.M3_INSERT_L + 1.0)
                  .translate((sx * (P.DRAWER["x"] + 8.0), P.Y_BACK - 3.4 + 0.01, (P.FLOOR_Z + P.DRAWER_Z) / 2)))
    return c


def pieces():
    c = full()
    big = 900
    yb = P.Y_BASE0
    out = {
        "kb_left": c.intersect(box(-big, KB_SPLIT_X, -big, yb, -big, big)),
        "kb_right": c.intersect(box(KB_SPLIT_X, big, -big, yb, -big, big)),
        "floor_left": c.intersect(box(-big, FLOOR_SPLIT_X, yb, big, -big, P.FLOOR_Z)),
        "floor_right": c.intersect(box(FLOOR_SPLIT_X, big, yb, big, -big, P.FLOOR_Z)),
        "layer_left": c.intersect(box(-big, LAYER_SPLIT_X, yb, big, P.FLOOR_Z, P.DRAWER_Z)),
        "layer_right": c.intersect(box(LAYER_SPLIT_X, big, yb, big, P.FLOOR_Z, P.DRAWER_Z)),
        "saddle_left": c.intersect(box(-big, 0, yb, big, P.DRAWER_Z, big)),
        "saddle_right": c.intersect(box(0, big, yb, big, P.DRAWER_Z, big)),
    }
    return out


# --- loose parts --------------------------------------------------------------------------------------------

def drawer():
    """Power drawer: 12 x 18650 in single holders (2 rows of 6) + charger / boost boards either side; the back plate
    is flush with the cradle's back and carries the pull and two thumb screws."""
    d = P.DRAWER
    clr = 0.4
    x0, x1 = -d["x"] + clr, d["x"] - clr
    y0, y1 = P.Y_BACK - d["len"] + clr, P.Y_BACK - 3.0
    z0, z1 = P.FLOOR_Z + 2.0 + clr, P.DRAWER_Z - clr
    t = box(x0, x1, y0, y1, z0, z1).cut(box(x0 + 2, x1 - 2, y0 + 2, y1, z0 + 2, z1 + 1))
    t = t.union(box(x0, x1, y1 - 0.01, P.Y_BACK, z0, z1).edges("|Y").fillet(2.0))
    t = t.union(box(x0 - DRAWER_FLANGE, x1 + DRAWER_FLANGE, P.Y_BACK - 3.0, P.Y_BACK, z0, z1))   # flange over the thumb screws
    t = t.cut(box(-30, 30, P.Y_BACK - 2.0, P.Y_BACK + 1, z1 - 9.0, z1 + 1).edges("|Y").fillet(3))   # pull
    # battery cut-off: M6 toggle through the plate, between two guard fins so a knock can't flip it
    m = MASTER
    zc = (z0 + z1) / 2
    t = t.cut(P.T.ycyl(m["x"], P.Y_BACK - 4.0, zc, 6.0, m["hole"]))
    fw, fl, fh = m["fin"]
    for s_ in (-1, 1):
        fx = m["x"] + s_ * (m["fin_gap"] / 2 + fw / 2)
        t = t.union(box(fx - fw / 2, fx + fw / 2, P.Y_BACK - 0.01, P.Y_BACK + fl, zc - fh / 2, zc + fh / 2)
                    .edges("|Z and >Y").fillet(0.9))
    for sx in (-1, 1):
        t = t.cut(cq.Workplane("XZ").circle(P.M3_CLEAR_D / 2).extrude(5).translate((sx * (d["x"] + 8.0), P.Y_BACK + 1, (P.FLOOR_Z + P.DRAWER_Z) / 2)))
    for x in CHARGE["xs"]:
        t = t.cut(cq.Workplane("XZ").circle(CHARGE["d"] / 2).extrude(6).translate((x, P.Y_BACK + 1, (z0 + z1) / 2)))
    # holder grid
    hl, hw, hh = 76.5, 20.7, 19.8
    for i in range(6):
        cx = (i - 2.5) * (hw + 0.6)
        for j in range(2):
            cy = y0 + 4.0 + hl / 2 + j * (hl + 2.0)
            t = t.union(box(cx - hw / 2 - 1.0, cx - hw / 2 - 0.3, cy - hl / 2, cy + hl / 2, z0 + 1.99, z0 + 8))
    t = t.union(box(64.0, 66.0, y0 + 2, y1, z0 + 1.99, z1 - 4))
    t = t.union(box(-66.0, -64.0, y0 + 2, y1, z0 + 1.99, z1 - 4))
    return t


def drawer_refs():
    d = P.DRAWER
    y0 = P.Y_BACK - d["len"] + 0.4
    z0 = P.FLOOR_Z + 2.0 + 0.4 + 2.0
    hl, hw, hh = 76.5, 20.7, 19.8
    hold, cells = [], []
    for i in range(6):
        cx = (i - 2.5) * (hw + 0.6)
        for j in range(2):
            cy = y0 + 4.0 + hl / 2 + j * (hl + 2.0)
            hold.append(box(cx - hw / 2, cx + hw / 2, cy - hl / 2, cy + hl / 2, z0, z0 + 3.0))
            cells.append(cq.Workplane("XZ").circle(9.3).extrude(-65.2).translate((cx, cy - 32.6, z0 + 1.2 + 9.3)))
    boards = union_all([box(68.0, 96.0, y0 + 10, y0 + 60, z0, z0 + 12),      # bq24074 / MPPT charger
                        box(-96.0, -68.0, y0 + 10, y0 + 70, z0, z0 + 14),    # cut-off wiring + fuses (the boost is in the orb)
                        box(68.0, 96.0, y0 + 80, y0 + 110, z0, z0 + 8)])     # fuel gauge + RTC
    m = MASTER
    zc = (P.FLOOR_Z + 2.0 + 0.4 + P.DRAWER_Z - 0.4) / 2
    bw, bd, bh = P.TOGGLE["body"]
    sw = union_all([box(m["x"] - bw / 2, m["x"] + bw / 2, P.Y_BACK - 3.0 - bh, P.Y_BACK - 3.0, zc - bd / 2, zc + bd / 2),
                    P.T.ycyl(m["x"], P.Y_BACK, zc, 8.0, 6.0),
                    P.T.ycyl(m["x"], P.Y_BACK + 8.0, zc, 10.0, 3.0).rotate((m["x"], P.Y_BACK + 8.0, zc),
                                                                          (m["x"] + 1, P.Y_BACK + 8.0, zc), 20)])
    return {"holders": union_all(hold), "cells": union_all(cells), "power_boards": boards, "master_toggle": sw}


def hub_cap(sx):
    """Bright hub cap over the ear's tube bore."""
    d, t = CAP["d"], CAP["t"]
    x0 = sx * (CX - CAP["recess"])
    cap = cq.Workplane("YZ").circle(d / 2).extrude(t)
    cap = cap.faces(">X").edges().chamfer(1.0)
    for k in range(3):
        ang = math.radians(90 + 120 * k)
        cap = cap.cut(cq.Workplane("YZ").circle(P.M3_CLEAR_D / 2).extrude(t + 1)
                      .translate((-0.5, CAP["screw_r"] * math.cos(ang), CAP["screw_r"] * math.sin(ang))))
    cap = cap.cut(cq.Workplane("YZ").circle(3.0).extrude(1.0).translate((t - 0.8, 0, 0)))   # centre dimple
    cap = cap.translate((0, P.ORB_C_Y, P.ORB_C_Z))
    return cap.translate((x0, 0, 0)) if sx > 0 else cap.mirror("YZ").translate((x0, 0, 0))


def speaker_grille(sx):
    s = P.SPK
    r = s["flange_d"] / 2 + 3.2
    g = cq.Workplane("XY").circle(r).extrude(GRILLE_T)
    for k in range(-5, 6):
        g = g.cut(box(-r * 0.8, r * 0.8, k * 4.2 - 1.2, k * 4.2 + 1.2, -1, GRILLE_T + 1).intersect(
            cq.Workplane("XY").circle(s["cut_d"] / 2 - 1).extrude(GRILLE_T + 2).translate((0, 0, -1))))
    for a in (0, 180):
        g = g.cut(cyl(31.0 * math.cos(math.radians(a)), 31.0 * math.sin(math.radians(a)), -1, GRILLE_T + 2, P.M3_CLEAR_D))
    x, y, z = speaker_frame(sx)
    return P.orb_to_world(g.faces(">Z").edges().chamfer(0.5).translate((x, y, z - GRILLE_T)))


def speaker_refs():
    s = P.SPK
    out = []
    for sx in (-1, 1):
        x, y, z = speaker_frame(sx)
        zb = z - GRILLE_T - s["flange_t"]
        drv = (cq.Workplane("XY").circle(s["flange_d"] / 2).extrude(s["flange_t"]).translate((x, y, zb))
               .union(cq.Workplane("XY").circle(19.0).extrude(26.0).translate((x, y, zb - 26.0))))
        out.append(P.orb_to_world(drv))
    return union_all(out)


def bank_rect(sx, inset, y0, y1):
    """The recess outline (rounded corners), offset inward by inset, between y0 and y1."""
    x0, x1, z0, z1 = BANK["recess"]
    a, b = sorted((sx * (x0 + inset), sx * (x1 - inset)))
    return box(a, b, y0, y1, z0 + inset, z1 - inset).edges("|Y").fillet(max(BANK["recess_r"] - inset, 0.4))


def bank_hatch(sx):
    """Magnetic hatch over a stick bank: sits in the recess flush with the back face; a TPU ring in the groove
    round its edge seals against the recess walls."""
    b, k = BANK, SEAL
    c = b["clr"]
    h = bank_rect(sx, c, BANK_Y, P.Y_BACK).intersect(envelope())
    g0, g1 = (BANK_Y + v for v in k["groove_y"])
    h = h.cut(bank_rect(sx, -1.0, g0, g1).cut(bank_rect(sx, c + k["groove_d"], g0 - 1, g1 + 1)))
    for x in bank_mag_xs():
        h = h.cut(mag_y(sx * x, BANK_Y, b["mag_z"], 1))
    return h


def bank_seal(sx):
    """TPU ring for the hatch groove (printed, 95A; or 2.5 mm O-ring cord joined into a loop)."""
    b, k = BANK, SEAL
    c = b["clr"]
    w, t = k["ring"]
    g0 = BANK_Y + (k["groove_y"][0] + k["groove_y"][1]) / 2 - w / 2
    inner = c + k["groove_d"]
    outer = inner - t                       # c - squeeze
    return bank_rect(sx, outer, g0, g0 + w).cut(bank_rect(sx, inner, g0 - 1, g0 + w + 1))


def cable_drawer(sx):
    """Cable drawer: the back corner of the drawer layer, with a tray behind it; a magnet holds it shut."""
    k = CABLE
    c, w = k["clr"], k["wall"]
    z0, z1 = P.FLOOR_Z + 2.0 + c, P.DRAWER_Z - c
    a, b = sorted((sx * (k["x0"] + c), sx * (k["x1"] - c)))
    ca, cb = sorted((sx * (k["x0"] + c), sx * (CX + 1)))
    d = box(a, b, k["y0"] + c, k["ysplit"] + 1.0, z0, z1).union(
        envelope().intersect(box(ca, cb, k["ysplit"] + c, P.Y_BACK + 1, z0, z1)))
    ia, ib = sorted((sx * (k["x0"] + c + w), sx * (k["x1"] - c - w)))
    d = d.cut(envelope(c + w).intersect(box(ia, ib, k["y0"] + c + k["front"], P.Y_BACK, z0 + w, z1 + 1)))
    # finger scoop in the top of the corner
    px, py = sx * (P.CRADLE_X - P.CORNER_R + P.CORNER_R * math.sqrt(0.5)), P.Y_BACK - P.CORNER_R + P.CORNER_R * math.sqrt(0.5)
    d = d.cut(cyl(px, py, z1 - 9.0, 10.0, 20.0))
    d = d.cut(mag_y(sx * (k["x0"] + k["x1"]) / 2, k["y0"] + c, (P.FLOOR_Z + 2.0 + P.DRAWER_Z) / 2, 1))
    return d


def coil(p0, p1, od=16.0, wire=3.4, pitch=None, turns=None):
    """Coiled cable (helix) from p0 to p1."""
    v = cq.Vector(*p1) - cq.Vector(*p0)
    L = v.Length
    pitch = pitch or (L / turns if turns else wire * 1.15)
    r = od / 2 - wire / 2
    h = cq.Wire.makeHelix(pitch, L, r)
    s = cq.Workplane("XZ").center(r, 0).circle(wire / 2).sweep(cq.Workplane(obj=h), isFrenet=True)
    n = v.normalized()
    ax = cq.Vector(0, 0, 1).cross(n)
    if ax.Length > 1e-9:
        ang = math.degrees(math.acos(max(-1.0, min(1.0, n.z))))
        s = s.rotate((0, 0, 0), ax.toTuple(), ang)
    return s.translate(p0)


def media_refs():
    """Sticks in both banks, a coiled lead in each cable drawer, magnets."""
    b = BANK
    sw, sh = b["slot"]
    pw, pt, pl = b["plug"]
    bw, bt = STICK
    sticks = []
    for sx in (-1, 1):
        for xc in b["xc"]:
            for z0 in b["rows_z"]:
                zc = z0 + sh / 2
                y0 = BANK_Y - b["body"]
                sticks.append(box(sx * xc - bw / 2, sx * xc + bw / 2, y0, y0 + 44.0, zc - bt / 2, zc + bt / 2))
                sticks.append(box(sx * xc - 6.0, sx * xc + 6.0, y0 - 11.5, y0 + 0.01, zc - 2.25, zc + 2.25))
    k = CABLE
    z_floor = P.FLOOR_Z + 2.0 + k["clr"] + k["wall"]
    yf = k["y0"] + k["clr"] + k["front"]
    leads = []
    # (side, x offset from the drawer's inner wall, coil OD, plug d, plug length, y start): solar lead, then the orb's
    contents = {-1: ((6.6, 12.0, 9.0, 12.0, 1.0), (19.3, 12.0, 12.5, 14.0, 9.0), (29.3, 8.0, 6.5, 10.0, 1.0)),
                1: ((6.6, 12.0, 9.0, 12.0, 1.0), (19.3, 12.0, 12.5, 14.0, 9.0))}
    for sx, items in contents.items():
        xin = k["x0"] + k["clr"] + k["wall"]
        for dx, od, pd, pl, ys in items:
            x = sx * (xin + dx)
            zc = z_floor + 0.5 + max(od, pd) / 2
            y0 = yf + ys
            leads.append(P.T.ycyl(x, y0, zc, pl, pd))
            leads.append(coil((x, y0 + pl, zc), (x, y0 + pl + 62.0, zc), od=od, wire=od * 0.25))
            leads.append(P.T.ycyl(x, y0 + pl + 62.0, zc, pl, pd))
    return {"sticks": union_all(sticks), "leads": union_all(leads)}


def side_cables(roll=0.0):
    """In use: each orb socket's coiled cable dropping to its cradle socket (world)."""
    out = []
    for (nm, sx, psi, kind), (_, _, zc, _) in zip(P.SOCKETS, CR_SOCKETS):
        k = P.SOCKET[kind]
        x, y, z = P.orb_point_world(P.socket_point(sx, psi), roll)
        p0 = (x + sx * (k["front"] + k["plug"][1]), y, z)
        p1 = (sx * (CX + k["front"] + k["plug"][1]), P.ORB_C_Y, zc)
        out.append(P.xcyl(*sorted((p0[0], p0[0] + sx * 8.0)), y, z, k["plug"][0] * 0.7))      # boot
        out.append(P.xcyl(*sorted((p1[0], p1[0] + sx * 8.0)), p1[1], p1[2], k["plug"][0] * 0.7))
        a = (p0[0] + sx * 8.0, p0[1], p0[2])
        b = (p1[0] + sx * 8.0, p1[1], p1[2])
        mid = (sx * (CX + 62.0), (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 10.0)
        od = 12.0 if kind == "gx12" else 8.0
        out.append(coil(a, mid, od=od, wire=od * 0.25, turns=9))
        out.append(coil(mid, b, od=od, wire=od * 0.25, turns=9))
        for q in (mid,):
            out.append(cq.Workplane("XY").sphere(od / 2 * 0.6).translate(q))
    return union_all(out)


def solar_refs():
    """Deployment view: each P105 stands in a key-lid half on the ground behind, on a coiled lead to its jack."""
    lid_z1 = P.KEYCAP_TOP + 4.0
    cp = cover_pieces()
    y_at = P.Y_BACK + 260.0
    place = lambda s: s.translate((0, 0, -P.PLINTH_Z)).rotate((0, 0, 0), (0, 0, 1), 180).translate((0, y_at, 0))  # noqa: E731
    stands, panels, leads = [], [], []
    zj = (P.FLOOR_Z + 2.0 + P.DRAWER_Z) / 2
    for sx, nm, jx in ((-1, "left", CHARGE["xs"][0]), (1, "right", CHARGE["xs"][1])):
        stands.append(place(cp["cover_lid_" + nm]))
        panels.append(place(stand_panel(sx, lid_z1)))
        px = -sx * CX / 2                      # the 180 deg turn swaps sides
        p0 = (jx, P.Y_BACK + 14.0, zj)
        p1 = (px, y_at - 45.0, 22.0)            # under the panel, to its lead on the back
        leads.append(P.T.ycyl(jx, P.Y_BACK, zj, 14.0, 9.0))
        leads.append(coil(p0, p1, turns=16))
    return {"stands": union_all(stands), "panels": union_all(panels), "leads": union_all(leads)}


# --- travel cover -------------------------------------------------------------------------------------------

STAND = dict(y=3.0, ang=45.0, w=4.6, depth=10.0, band_y=5.0)


def stand_slot(lid_z1, grow=0.0):
    """The 45 deg panel slot in the key lid's top (as it sits on the cradle), running the full width."""
    k = STAND
    s = box(-CX - 1, CX + 1, -k["w"] / 2 - grow, k["w"] / 2 + grow, -k["depth"], 5.0)
    return s.rotate((0, 0, 0), (1, 0, 0), -k["ang"]).translate((0, k["y"], lid_z1))


def stand_panel(sx, lid_z1):
    """A P105 standing in a lid half's slot (lid frame)."""
    w, l, th = P.P105
    k = STAND
    pnl = box(-w / 2, w / 2, -th / 2, th / 2, 0, l).rotate((0, 0, 0), (1, 0, 0), -k["ang"])
    a = math.radians(k["ang"])
    d = k["depth"] - 0.5
    return pnl.translate((sx * CX / 2, k["y"] - d * math.sin(a), lid_z1 - d * math.cos(a)))


def cover_pieces():
    """Key lid (prints upside down) + front fill (prints upright, solid infill), each split left / right."""
    big = 900
    t = 3.0
    lid_z1 = P.KEYCAP_TOP + 4.0
    outer = box(-CX, CX, -P.FRONT_LIP, P.Y_BASE0, P.PLINTH_Z, lid_z1).edges("|Z and <Y").fillet(P.CORNER_R)
    outer = outer.faces(">Z").edges("not >Y").fillet(10.0)
    lid = outer.cut(box(-CX + t, CX - t, -P.FRONT_LIP + t, P.Y_BASE0 + 1, P.PLINTH_Z - 1, lid_z1 - t)
                    .edges("|Z and <Y").fillet(P.CORNER_R - t))
    # panel stand: a solid band in front of the keycaps carries a 45 deg slot; off the cradle, each lid half holds
    # one P105 by its short edge, leaning back over the lid
    lid = lid.union(outer.intersect(box(-big, big, -big, STAND["band_y"], -big, big)))
    lid = lid.cut(stand_slot(lid_z1))
    fill = envelope().union(_ear_profile(-1)).union(_ear_profile(1)).intersect(front_cut()).intersect(
        box(-big, big, P.Y_BASE0, big, -big, big))
    fill = fill.cut(sph(P.R + P.CUP_CLR + 1.0))
    for sx in (-1, 1):          # the cheek toggles sweep through here as the orb rolls
        a, b = sorted((sx * 112.0, sx * (P.YOKE_X - 0.5)))
        fill = fill.cut(P.xcyl(a, b, P.ORB_C_Y, P.ORB_C_Z, 2 * (P.R + 14.0)))
    # magnets: four in the key lid (in bosses down to the plinth), four in the fill's underside (onto its ledge)
    for x, y in LID_MAGS:
        for sx in (-1, 1):
            lid = lid.union(cyl(sx * x, y, P.PLINTH_Z, lid_z1 - t - P.PLINTH_Z + 0.5, 10.0)).cut(
                mag_z(sx * x, y, P.PLINTH_Z, 1))
    for x, y in FILL_MAGS:
        for sx in (-1, 1):
            fill = fill.cut(mag_z(sx * x, y, P.PLINTH_Z, 1))
    out = {}
    for nm, sel in (("left", box(-big, 0, -big, big, -big, big)), ("right", box(0, big, -big, big, -big, big))):
        out["cover_lid_" + nm] = lid.intersect(sel)
        out["cover_fill_" + nm] = fill.intersect(sel)
    return out


def keyboard():
    plates, _ = DK.shell_parts()
    body, diff = DK.bezel_parts()
    at = (0, P.T.PAD_Y, P.T.PLATE_TOP_Z + P.DECK_Z)
    out = {k: v.translate((0, 0, P.DECK_Z)) for k, v in plates.items()}
    out["pad_bezel_body"] = body.translate(at)
    out["pad_bezel_diffuser"] = diff.translate(at)
    return out


def keyboard_refs():
    r = DK.ref_components()
    return {k: v.translate((0, 0, P.DECK_Z)) for k, v in r.items()}


def feet():
    return union_all(P.T.foot().translate((x, y, -(P.T.FOOT_H - P.T.FOOT_RECESS))) for x, y in FEET)
