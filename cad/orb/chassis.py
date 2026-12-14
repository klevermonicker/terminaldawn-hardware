"""Terminal Dawn 'orb' - chassis (orb frame): the two side frames that carry everything.

Each side frame is a bar behind the display's side edge (screwed through the module's corner holes from behind) and a
web down to the hub boss on the pivot axis. The hub boss holds a 20 x 26 x 20 oilite bushing that turns on the yoke's
aluminium tube trunnion; the cheek's pole flat screws to the boss face (three M3s, hidden by the yoke). The right boss
carries an M6 spring plunger that clicks into two dimples in its tube: open and travel. The left tube is the cable
duct: USB, 5 V and the speaker pair run through it into the cradle.

Load path: display + Pi -> side frames -> bushings -> tubes -> yoke. The shell hangs on the cheeks, the face on the
shell rim.
"""
import math

import cadquery as cq

import params as P
from params import box, cyl, union_all, xcyl

BAR = (107.0, 122.0, -25.0, -31.0)      # x0, x1, z0, z1. Bar, web, lugs and boss all start at x0: the frame prints
                                        # standing on that face
CORNER_BOSS_D = 8.0
PI_STANDOFF = 11.5          # module's own Pi standoffs: clears the driver board and the slim HDMI plug. CONFIRM
PI_CENTRE = (0.0, -6.0)
PLUNGER_X = 118.5           # inboard of the bushing: the tube runs on past it


def display_holes():
    return [P.disp_xy(mx, my) for mx, my in P.T.DISP_HOLES]


def side_frame(sx=1):
    """Right frame (sx = +1); the left is its mirror (less the plunger)."""
    x0, x1, z0, z1 = BAR
    ys = [y for _, y in display_holes()]
    f = box(x0, x1, min(ys) - 5.0, max(ys) + 5.0, z1, z0).edges("|X").fillet(2.0)
    for x, y in display_holes():
        if x > 0:
            f = f.union(cyl(x, y, z0 - 0.01, P.DISP_BACK_Z - z0 + 0.01, CORNER_BOSS_D)
                        .union(box(x0, x, y - CORNER_BOSS_D / 2, y + CORNER_BOSS_D / 2, z0 - 0.01, P.DISP_BACK_Z)))
            f = f.cut(cyl(x, y, z1 - 1, z0 - z1 + 30, P.M25_CLEAR_D))
            f = f.cut(cyl(x, y, z1 - 1, 3.5, 5.2))           # head seat from behind
    hx0, hx1, hod = P.HUB_BOSS
    web = (cq.Workplane("YZ").polyline([(-48.0, z0 - 0.5), (48.0, z0 - 0.5), (hod / 2 - 2, -P.FACE_D),
                                        (0.0, -P.FACE_D - hod / 2 + 2), (-hod / 2 + 2, -P.FACE_D)]).close()
           .extrude(x1 - x0).translate((x0, 0, 0)))
    f = f.union(web)
    f = f.union(xcyl(x0, hx1, 0, -P.FACE_D, hod))
    bid, bod, bl = P.BUSHING
    f = f.cut(xcyl(hx1 - bl, hx1 + 1, 0, -P.FACE_D, bod + 0.1))        # bushing (press fit, ream to suit)
    f = f.cut(xcyl(x0 - 1, hx1, 0, -P.FACE_D, P.TUBE_OD + 0.6))        # tube runs on through
    for a in (90.0, 210.0, 330.0):
        r = math.radians(a)
        y, z = P.POLE_SCREW_R * math.cos(r), -P.FACE_D + P.POLE_SCREW_R * math.sin(r)
        f = f.cut(xcyl(hx1 - P.M3_INSERT_L - 1, hx1 + 1, y, z, P.M3_INSERT_D))
    # M6 spring plunger, radial from the top of the boss onto the tube
    if sx > 0:
        f = f.cut(P.along((PLUNGER_X, 0, -P.FACE_D), (0, 1, 0), hod / 2 + 2, 5.0))     # tap M6
    return f if sx > 0 else f.mirror("YZ")


def side_frames():
    return {"frame_left": side_frame(-1), "frame_right": side_frame(1)}


def tube(sx):
    """Trunnion tube (fixed in the yoke) in the orb frame at roll 0."""
    x0, x1 = sorted((sx * PLUNGER_X - sx * 4.0, sx * (P.YOKE_X + 16.0 + 0.5)))
    return xcyl(x0, x1, 0, -P.FACE_D, P.TUBE_OD).cut(xcyl(x0 - 1, x1 + 1, 0, -P.FACE_D, P.TUBE_ID))


def refs():
    ref = {}
    ref["display"] = box(-P.DISP_X, P.DISP_X, P.DISP_BOT, P.DISP_TOP, P.DISP_BACK_Z, -P.GLASS_Z)
    env = []
    for ax0, ax1, ay0, ay1, ad in P.T.ADAPTER_ENVS:
        x0, y0 = P.disp_xy(ax0, ay0)
        x1, y1 = P.disp_xy(ax1, ay1)
        env.append(box(x0, x1, y0, y1, P.DISP_BACK_Z - ad, P.DISP_BACK_Z))   # edge ports + plugs are on the board
    ref["display_adapters"] = union_all(env)
    px, py = PI_CENTRE
    zb = P.DISP_BACK_Z - PI_STANDOFF
    pi = box(px - P.T.PI_L / 2, px + P.T.PI_L / 2, py - P.T.PI_W / 2, py + P.T.PI_W / 2, zb - P.T.PI_T, zb)
    pi = pi.union(box(px + P.T.PI_L / 2 - 21, px + P.T.PI_L / 2 + 2, py - P.T.PI_W / 2 + 2, py + P.T.PI_W / 2 - 2,
                      zb - P.T.PI_T - 16.0, zb - P.T.PI_T))                       # USB / Ethernet stack
    pi = pi.union(box(px - 20, px + 20, py - 20, py + 20, zb - P.T.PI_T - 12.0, zb - P.T.PI_T))   # heatsink + fan
    ref["pi4"] = pi
    ref["tubes"] = union_all([tube(-1), tube(1)])
    bid, bod, bl = P.BUSHING
    hx1 = P.HUB_BOSS[1]
    ref["bushings"] = union_all(xcyl(*sorted((sx * (hx1 - bl), sx * hx1)), 0, -P.FACE_D, bod)
                                .cut(xcyl(-200, 200, 0, -P.FACE_D, bid)) for sx in (-1, 1))
    ref["plunger"] = P.along((PLUNGER_X, P.TUBE_OD / 2, -P.FACE_D), (0, 1, 0), 16.0, 6.0)
    return ref
