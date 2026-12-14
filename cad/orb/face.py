"""Terminal Dawn 'orb' - the face (orb frame).

The face is a 3 mm black panel with the 'CRT mask' window and a raised 7 mm lip round it, under a 12 mm bright trim
ring. Round the screen, in the space the circle leaves:
  above    the e-ink readout (2.13" panel behind a 50 x 24 window) between two amber lamps
  below    the reel window: a door hinged at its foot. The cassette rides on its back; tip the door forward and lift
           the cassette out. The cassette holds 24 microSD cards edge-up along its top and shows two reel hubs
           through the smoked window
  sides    a 30 mm fader in each side strip (volume left, brightness right)

The panel and the ring are split on the shell's own seam planes (x = +/-CHEEK_X): the seam runs straight from each
screen corner through the ring and round the ear. Panel pieces print face down; the ring segments print face down.
The 12 ring screws (chrome button heads) go into the shell rim bosses and clamp the panel's outer edge.
"""
import math

import cadquery as cq

import params as P
from params import box, cyl, union_all

MW, MH, MR = P.MASK


def rrect(w, h, r, z0, z1, cx=0.0, cy=0.0):
    return box(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, z0, z1).edges("|Z").fillet(r)


def disc(r, z0, z1):
    return cq.Workplane("XY").circle(r).extrude(z1 - z0).translate((0, 0, z0))


def annulus(r0, r1, z0, z1):
    return cq.Workplane("XY").circle(r1).circle(r0).extrude(z1 - z0).translate((0, 0, z0))


def ring_screw_xy():
    return [(P.RING_SCREW_R * math.cos(math.radians(a)), P.RING_SCREW_R * math.sin(math.radians(a)))
            for a in P.RING_SCREW_ANGLES]


def door_outline(z0, z1, grow=0.0):
    d = P.DOOR
    w, h = 2 * (d["x"] + grow), d["y1"] - d["y0"] + 2 * grow
    return rrect(w, h, d["r"] + grow, z0, z1, 0, (d["y0"] + d["y1"]) / 2)


def fader_slot(sx, z0, z1):
    f = P.FADER
    L = f["travel"] + f["slot_w"]
    return rrect(f["slot_w"], L, f["slot_w"] / 2 - 0.01, z0, z1, sx * P.FADER_X, 0)


HINGE_Y = P.DOOR["y0"] + 3.0
HINGE_Z = -P.PANEL_T - 3.0
PIN_D = 2.1                 # 2 mm steel pin (or a length of 1.75 filament)
CAS_Y0 = P.DOOR["y0"] + 6.0     # cassette foot: above the knuckle
MAG_X, MAG_Y = P.DOOR["x"] - 4.0, -89.0


def panel_full():
    t = P.PANEL_T
    p = disc(P.PANEL_R, -t, 0)
    p = p.cut(rrect(MW, MH, MR, -t - 1, 1))
    for x, y in mask_pegs():
        p = p.cut(cyl(x, y, -t - 1, t + 2, MASK_PEG_D + 0.3))
    # e-ink window (chamfered), lamps, fader slots, door opening
    ew, eh = P.EINK["win"]
    p = p.cut(rrect(ew, eh, 2.0, -t - 1, 1, 0, P.EINK["y"]))
    p = p.cut(rrect(ew + 2, eh + 2, 2.5, -0.8, 1, 0, P.EINK["y"]))
    for sx in (-1, 1):
        p = p.cut(cyl(sx * P.LAMP_X, P.EINK["y"], -t - 1, t + 2, P.LAMP_D))
        p = p.cut(fader_slot(sx, -t - 1, 1))
        for sy in (-1, 1):      # the pot's tab screws (M2 from the front)
            p = p.cut(cyl(sx * P.FADER_X, sy * P.FADER["tab"], -t - 1, t + 2, 2.2))
    p = p.cut(door_outline(-t - 1, 1, P.DOOR["clr"]))
    # back: e-ink retainer bosses, door hinge lugs
    for sx in (-1, 1):
        p = p.union(cyl(sx * 40.0, P.EINK["y"], -t - 6.0, 6.0 + 0.01, 7.0))
        p = p.cut(cyl(sx * 40.0, P.EINK["y"], -t - 6.5, 5.0, P.M25_INSERT_D))
        x0, x1 = sorted((sx * 24.0, sx * 33.0))
        p = p.union(box(x0, x1, P.DOOR["y0"] - 4.0, P.DOOR["y0"] + 6.0, HINGE_Z - 3.0, -t - 0.2))
        p = p.union(box(x0, x1, P.DOOR["y0"] - 4.0, P.DOOR["y0"] - P.DOOR["clr"] - 0.2, -t - 0.21, -t + 0.01))
    p = p.cut(P.xcyl(-40, 40, HINGE_Y, HINGE_Z, PIN_D))
    # door stops + catches: a tab behind each side edge of the door, a 6 x 2 magnet facing the door's own
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 45.0, sx * 60.0))
        p = p.union(box(x0, x1, MAG_Y - 5.0, MAG_Y + 5.0, -t - 3.0, -t - 0.2).union(
            box(x0 + (8.0 if sx > 0 else 0), x1 - (0 if sx > 0 else 8.0), MAG_Y - 5.0, MAG_Y + 5.0, -t - 0.21, -t + 0.01)))
        p = p.cut(cyl(sx * MAG_X, MAG_Y, -t - 2.2, 2.3, 6.2))
    return p


MASK_PEG_D = 3.0


def mask_pegs():
    hx, hy = MW / 2 + P.BEZEL_W / 2, MH / 2 + P.BEZEL_W / 2
    return [(sx * x, sy * hy) for sx in (-1, 1) for sy in (-1, 1) for x in (40.0, 92.0)] + \
        [(sx * hx, sy * 40.0) for sx in (-1, 1) for sy in (-1, 1)]


def mask():
    """The raised 7 mm lip round the window, as its own frame: it sits on the panel's face, bridges the panel seams
    and pegs (glued) into it. Prints face down."""
    m = rrect(MW + 2 * P.BEZEL_W, MH + 2 * P.BEZEL_W, MR + P.BEZEL_W, 0, P.BEZEL_H)
    m = m.faces(">Z").edges().chamfer(0.8)
    m = m.cut(rrect(MW, MH, MR, -1, P.BEZEL_H + 1))
    for x, y in mask_pegs():
        m = m.union(cyl(x, y, -P.PANEL_T + 0.4, P.PANEL_T - 0.4 + 0.01, MASK_PEG_D))
    return m


def panel_pieces():
    p = panel_full()
    big = 300
    c = P.CHEEK_X
    return {
        "face_top": p.intersect(box(-c, c, 0, big, -50, 50)),
        "face_bottom": p.intersect(box(-c, c, -big, 0, -50, 50)),
        "face_left": p.intersect(box(-big, -c, -big, big, -50, 50)),
        "face_right": p.intersect(box(c, big, -big, big, -50, 50)),
    }


def ring_full():
    r = annulus(P.RING_IN, P.FACE_R, 0, P.RING_T)
    r = r.faces(">Z").edges().chamfer(1.2)
    leg = annulus(P.RING_LEG[0], P.RING_LEG[1], -P.PANEL_T, 0.01)
    leg = leg.intersect(P.sphere(P.R - P.WALL - 0.4)).intersect(
        box(-P.POLE_X + P.WALL + 0.4, P.POLE_X - P.WALL - 0.4, -200, 200, -10, 10))     # inside the shell and flats
    r = r.union(leg)
    r = r.intersect(box(-P.POLE_X, P.POLE_X, -200, 200, -10, 10))
    for x, y in ring_screw_xy():
        r = r.cut(cyl(x, y, -P.PANEL_T - 1, P.PANEL_T + 1.01, 7.8))        # leg notch round the rim boss
        r = r.cut(cyl(x, y, -1, P.RING_T + 2, P.M3_CLEAR_D))
        r = r.cut(cyl(x, y, P.RING_T - 1.2, 2, P.M3_HEAD_D + 0.6))          # shallow seat for the button head
    return r


def ring_pieces():
    r = ring_full()
    big = 300
    c = P.CHEEK_X
    return {
        "ring_top": r.intersect(box(-c, c, 0, big, -50, 50)),
        "ring_bottom": r.intersect(box(-c, c, -big, 0, -50, 50)),
        "ring_left": r.intersect(box(-big, -c, -big, big, -50, 50)),
        "ring_right": r.intersect(box(c, big, -big, big, -50, 50)),
    }


def door():
    """Door (closed position): flush plate with the smoked window, centre knuckle, cassette ledge on the back."""
    t = P.PANEL_T
    d = door_outline(-t, 0)
    ww, wh = P.DOOR["win"]
    wy = P.DOOR["win_y"]
    d = d.cut(rrect(ww, wh, 4.0, -t - 1, 1, 0, wy))
    d = d.cut(rrect(ww + 6, wh + 6, 6.0, -t - 1, -t + 1.6, 0, wy))      # pane pocket (1.5 mm smoked PETG / acrylic)
    d = d.faces(">Z").edges().chamfer(0.6)
    cw, ch, ct = P.CASSETTE
    # knuckle
    d = d.union(box(-23.5, 23.5, P.DOOR["y0"] + 0.4, P.DOOR["y0"] + 6.0, HINGE_Z - 2.6, -t + 0.01)
                .faces("<Z").edges("|X").fillet(2.4))
    d = d.cut(P.xcyl(-30, 30, HINGE_Y, HINGE_Z, PIN_D))
    # ledge the cassette stands on + two side guides
    for a, b in ((-23.5, 23.5), (-cw / 2, -33.5), (33.5, cw / 2)):        # clear of the panel's hinge lugs
        d = d.union(box(a, b, P.DOOR["y0"] + 2.0, CAS_Y0, -t - ct - 0.6, -t + 0.01))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (cw / 2 + 0.4), sx * (cw / 2 + 2.4)))
        d = d.union(box(x0, x1, CAS_Y0 - 3.0, CAS_Y0 + 20.0, -t - 6.0, -t + 0.01))
        d = d.cut(cyl(sx * MAG_X, MAG_Y, -t - 0.01, 2.2, 6.2))     # magnet: meets the panel tab's
    return d


def door_pane():
    ww, wh = P.DOOR["win"]
    return rrect(ww + 5.4, wh + 5.4, 5.7, -P.PANEL_T, -P.PANEL_T + 1.5, 0, P.DOOR["win_y"])


def cassette():
    """Media cassette (closed position, standing on the door's ledge): two reel hubs show through the window, 24
    microSD cards stand edge-up in click slits along its top."""
    cw, ch, ct = P.CASSETTE
    y0 = CAS_Y0
    z1 = -P.PANEL_T - 0.3
    c = box(-cw / 2, cw / 2, y0, y0 + ch, z1 - ct, z1).edges("|Z").fillet(3.0).edges("|X").fillet(1.0)
    # reel hubs + label recess on the front face
    wy = P.DOOR["win_y"]
    for sx in (-1, 1):
        hub = annulus(4.0, 9.5, z1 - 1.2, z1 + 0.01).translate((sx * 21.0, wy, 0))
        c = c.cut(hub)
        for k in range(6):
            sp = box(-0.8, 0.8, 4.0, 9.5, z1 - 1.21, z1 + 0.02).rotate((0, 0, 0), (0, 0, 1), 60 * k + 30)
            c = c.union(sp.translate((sx * 21.0, wy, 0)))
    c = c.cut(box(-cw / 2 + 6, cw / 2 - 6, y0 + ch - 9.5, y0 + ch - 3.5, z1 - 0.6, z1 + 0.1))   # label strip
    # SD slits: 24 along the top, card standing 15 tall, 11 wide across the cassette's thickness
    sw, sl, st = P.SD_CARD
    for k in range(P.SD_SLOTS):
        x = (k - (P.SD_SLOTS - 1) / 2) * P.SD_PITCH
        c = c.cut(box(x - (st + 0.2) / 2, x + (st + 0.2) / 2, y0 + ch - sl + 3.0, y0 + ch + 1,
                      z1 - ct / 2 - (sw + 0.3) / 2, z1 - ct / 2 + (sw + 0.3) / 2))
    return c


def sd_cards():
    cw, ch, ct = P.CASSETTE
    y0 = CAS_Y0
    z1 = -P.PANEL_T - 0.3
    sw, sl, st = P.SD_CARD
    return union_all(box((k - (P.SD_SLOTS - 1) / 2) * P.SD_PITCH - st / 2, (k - (P.SD_SLOTS - 1) / 2) * P.SD_PITCH + st / 2,
                         y0 + ch - sl + 3.0, y0 + ch + 3.0, z1 - ct / 2 - sw / 2, z1 - ct / 2 + sw / 2)
                     for k in range(P.SD_SLOTS))


def eink_retainer():
    mw, mh, mt = P.EINK["module"]
    y = P.EINK["y"]
    z0 = -P.PANEL_T - mt - 0.2
    r = box(-46, 46, y - mh / 2 - 3, y + mh / 2 + 3, z0 - 2.0, z0).edges("|Z").fillet(3)
    r = r.union(box(-mw / 2 - 2.5, mw / 2 + 2.5, y - mh / 2 - 2.5, y + mh / 2 + 2.5, z0 - 0.01, -P.PANEL_T)
                .cut(box(-mw / 2 - 0.3, mw / 2 + 0.3, y - mh / 2 - 0.3, y + mh / 2 + 0.3, z0 - 1, 0)))
    r = r.cut(box(-6, 6, y - mh / 2 - 4, y - mh / 2 + 1, z0 - 3, 0))       # FPC exit
    for sx in (-1, 1):
        r = r.cut(cyl(sx * 40.0, y, z0 - 3, 4, P.M25_CLEAR_D + 0.2))
    return r.cut(cyl(-40.0, y, -P.PANEL_T - 6.0, 6.0, 7.4)).cut(cyl(40.0, y, -P.PANEL_T - 6.0, 6.0, 7.4))


def refs():
    ref = {}
    mw, mh, mt = P.EINK["module"]
    ref["eink"] = box(-mw / 2, mw / 2, P.EINK["y"] - mh / 2, P.EINK["y"] + mh / 2, -P.PANEL_T - mt, -P.PANEL_T)
    ref["lamps"] = union_all(cyl(sx * P.LAMP_X, P.EINK["y"], -P.PANEL_T - 14, 17.5, 8.0).union(
        cyl(sx * P.LAMP_X, P.EINK["y"], 0, 3.5, 10.0)) for sx in (-1, 1))
    bw, bl, bh = P.FADER["body"]
    kw, kl, kh = P.FADER["knob"]
    faders, knobs = [], []
    for sx, pos in ((-1, 0.35), (1, -0.2)):
        x = sx * P.FADER_X
        faders.append(box(x - bw / 2, x + bw / 2, -bl / 2, bl / 2, -P.PANEL_T - bh, -P.PANEL_T))
        ky = pos * P.FADER["travel"]
        knobs.append(box(x - kw / 2, x + kw / 2, ky - kl / 2, ky + kl / 2, 0.6, kh).edges("|Y").fillet(2.5)
                     .union(box(x - 0.8, x + 0.8, ky - 1, ky + 1, -P.PANEL_T - 1, 0.7)))
    ref["faders"] = union_all(faders)
    ref["fader_knobs"] = union_all(knobs)
    ref["ring_screws"] = union_all(cyl(x, y, P.RING_T - 1.2, 2.9, P.M3_HEAD_D) for x, y in ring_screw_xy())
    return ref
