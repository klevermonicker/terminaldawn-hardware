"""Terminal Dawn 'orb' (space-age) - shared parameters, frames and helpers.

Two frames:
  world   x across (+ right), y away from you, z up; the cradle underside is z = 0, the deck front edge is y = 0.
  orb     the face's own frame: x across, y up the face, z out of the face; the face plane is z = 0 and the orb
          centre (the pivot) is at (0, 0, -FACE_D). The pivot axis is the orb's x axis through that centre.
Orb parts are modelled in the orb frame; orb_to_world() places them, rolled forward by `roll` degrees about the pivot
(0 = open, TRAVEL_ROLL = face-down for travel).

The keyboard (36 MX switches in the Cheapino layout, Cirque pad, RP2040-Zero) and the display / Pi data come from v4.
"""
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "v4")) if p not in sys.path[:2]]
import terminal_dawn as T  # noqa: E402,F401
from terminal_dawn import box, cyl, union_all  # noqa: E402,F401

ENVELOPE = T.ENVELOPE
FIT_CLR = T.FIT_CLR
M3_CLEAR_D, M3_INSERT_D, M3_INSERT_L = T.M3_CLEAR_D, T.M3_INSERT_D, T.M3_INSERT_L
M3_HEAD_D = T.M3_HEAD_D
M25_INSERT_D, M25_CLEAR_D = T.M25_INSERT_D, 2.9

# =============================================================================
# ORB
# =============================================================================

MASK = (226.0, 129.0, 14.0)  # 'CRT mask' window over the active area: w, h, corner radius
FACE_R = 145.0              # face circle (outer edge of the trim ring)
FACE_D = 50.0               # face plane is this far in front of the orb centre
R = math.hypot(FACE_R, FACE_D)  # 153.4
WALL = 3.0                  # shell wall
FACE_TILT = 12.0            # face leans back this much (open)
TRAVEL_ROLL = 90.0 + FACE_TILT
CHEEK_X = round(R * math.sin(math.radians(45.0)), 1)   # seam planes: every shell normal is within 45 deg of horizontal
                                                       # in its print pose, and the face splits on the same planes
POLE_X = 143.0              # the cheeks are flattened here: the yoke's pivot face sits 4 mm outside
POLE_R = math.sqrt(R * R - POLE_X * POLE_X)

# face stack (orb frame z): ring band 0..RING_T in front, panel -PANEL_T..0, glass front at -GLASS_Z
PANEL_T = 3.0
PANEL_R = 136.0             # panel outer edge (under the ring band)
BEZEL_W, BEZEL_H = 7.0, 2.5     # raised lip round the mask window
RING_T = 3.0
RING_IN = 133.0             # ring band inner edge (overlaps the panel 3 mm and clamps it)
RING_LEG = (136.4, 141.5)   # ring's rear leg (beside the panel edge, inside the shell rim)
RING_SCREW_R = 140.0       # bosses on the shell rim run up to the face plane; the ring's leg is notched round them
RING_SCREW_ANGLES = tuple(15.0 + 30.0 * k for k in range(12))   # 12 chrome button heads; clear of the glass corners
GLASS_Z = PANEL_T + 0.5     # felt strip between panel and glass

# display (v4 data): module centred on the mask (active area centre = mask centre)
DISP_TOP = T.AA_H / 2 + T.AA_TOP                       # module top edge above the mask centre
DISP_BOT = -(T.LENS_H - T.AA_TOP - T.AA_H / 2)        # module bottom edge
DISP_X = T.LENS_W / 2
DISP_BACK_Z = -GLASS_Z - T.DISP_T                      # back plate


def disp_xy(mx, my):
    """Module drawing coords (from its bottom-left, front view) -> orb frame x, y."""
    return mx - T.LENS_W / 2, DISP_BOT + my


# face features round the screen
EINK = dict(y=97.0, win=(50.0, 24.0), module=(65.0, 30.5, 1.2))    # Waveshare 2.13" raw panel. CONFIRM
LAMP_X, LAMP_D = 52.0, 8.2  # 5 mm amber LEDs in 8 mm chrome panel holders. CONFIRM holder
FADER_X = 127.0             # body clears the module edge (the edge plugs are further back)
FADER = dict(body=(9.0, 45.0, 7.0), travel=30.0, slot_w=3.0, knob=(8.0, 10.0, 9.0), tab=26.0)  # Bourns PTA30-class
DOOR = dict(x=52.0, y0=-125.0, y1=-78.0, r=10.0, clr=0.4, win=(74.0, 22.0), win_y=-100.0)
CASSETTE = (84.0, 38.0, 14.0)   # w, h, thickness; rides on the door's back
SD_CARD = (11.0, 15.0, 0.76)
SD_SLOTS, SD_PITCH = 24, 3.0

# cheek buttons (3 per side, above the hub, on the outer sphere): Adafruit rugged metal 16 mm latching on/off with an
# LED ring (482 green, 915 blue, 916 red, 917 white). Chrome bezel 1.5 mm proud, so nothing catches in travel.
BUTTON_RHO = 78.0           # distance from the pivot axis
BUTTON_PSI = (5.0, 30.0, 55.0)   # deg from 'up the face' round toward the back
BUTTON = dict(hole=16.3, face=20.0, land=26.0, bezel=(18.0, 1.5), body=(16.0, 29.7), pins=5.6,
              nut=(22.0, 3.0))  # M16x1, 19 AF nut (22 across corners); body + pins from the bezel's back face
# mini toggle, M6 bushing: the battery cut-off in the power drawer (cradle.py). CONFIRM
TOGGLE = dict(hole=6.4, land=15.0, body=(13.0, 8.0, 10.0), lever=(3.0, 10.0))

# shell joints
LIP_T, LIP_W = 2.5, 11.0    # cheek / belly lips that run under the neighbouring piece
JOINT_BOSS_D = 8.0
CHEEK_SCREW_PSI = (8.0, 48.0, 84.0, 96.0, 132.0, 172.0)   # round the cheek seam (from up toward the back)
BACK_SCREW_X = (-62.0, 0.0, 62.0)                        # crown / belly seam at the back
VENT = dict(n=9, w=10.0, l=44.0, pitch=17.0, rows=((14.0, 34.0), (-14.0, -34.0)))  # slots either side of the back seam

# pivot
TUBE_OD, TUBE_ID = 20.0, 16.0   # aluminium tube trunnions (purely mechanical: the cables run outside)
BUSHING = (20.0, 26.0, 20.0)    # oilite / igus 20 x 26 x 20 in the hub boss
# side sockets on the pole flats, above the yoke: the orb's three cables (coiled, unplugged and stowed for travel)
SIDE_R = 46.0               # from the pivot axis
SOCKETS = (("power", -1, -30.0, "gx12"), ("audio", -1, 6.0, "jack35"), ("usb", 1, -12.0, "gx12"))  # psi as BUTTON_PSI
SOCKET = {"gx12": dict(hole=12.2, flange=15.0, front=3.0, body=(13.0, 16.0), plug=(13.0, 38.0)),     # GX12 aviator
          "jack35": dict(hole=6.2, flange=10.0, front=2.0, body=(9.0, 12.0), plug=(7.0, 30.0))}      # 3.5 mm TRS
HUB_BOSS = (107.0, POLE_X - WALL, 52.0)   # x0, x1, OD (top clears the display's edge plugs)
POLE_SCREW_R = 20.0
DETENT_ANGLES = (0.0, TRAVEL_ROLL)  # dimples in the right tube for the M6 spring plunger in the hub boss
YOKE_GAP = 4.0
YOKE_X = POLE_X + YOKE_GAP  # yoke inner face

# =============================================================================
# CRADLE (world)
# =============================================================================

KEY_W = 2 * T.HALF_W
DECK_D = T.DECK_D
DECK_Z = 6.0                # the v4 deck shell stands on the tray floor here
PLATE_TOP = DECK_Z + T.PLATE_TOP_Z
KEYCAP_TOP = DECK_Z + T.KEYCAP_TOP_Z
PLINTH_Z = round(PLATE_TOP + 4.0, 1)    # tray lip 4 mm above the plate (v4's sunken keyboard)
FRONT_LIP = 12.0            # cradle front edge -> deck front
ORB_Y_GAP = 24.0            # deck back -> lowest point of the face
CUP_CLR = 4.0
CRADLE_X = YOKE_X + 16.0    # half width
CORNER_R = 40.0
BOWL_T = 16.0
ARM_TOP = 150.0             # the bowl rises to here
PED_TOP = 122.0             # the pedestal block (speakers in its front corners)
FLOOR_Z, DRAWER_Z, SADDLE_Z = 8.5, 36.0, 36.0   # floor layer (panel bay, open top), drawer layer, saddle
FLOOR_T = 3.0
EAR = dict(r=36.0, drop=60.0, fillet=6.0)
SPK = dict(x=133.0, y_face=-138.0, cut_d=46.0, flange_d=55.0, flange_t=3.0, depth=27.0, box_d=46.0)  # 2" driver
DRAWER = dict(x=100.0, len=172.0, clr=0.5)
PANEL_BAY = dict(x=139.5, z=(FLOOR_T, FLOOR_T + 5.5))   # two Voltaic P105 side by side, slide out the back
P105 = (137.0, 222.0, 4.0)

t_ = math.radians(FACE_TILT)
ORB_C_Y = DECK_D + ORB_Y_GAP + FACE_D * math.cos(t_) + FACE_R * math.sin(t_)
ORB_C_Z = DRAWER_Z + 3.5 + (R + CUP_CLR)    # bowl bottom 3.5 mm over the drawer layer
Y_BASE0 = DECK_D + 6.0      # keyboard pieces | base layers
Y_BACK = Y_BASE0 + 7.0 + P105[1] + 2.0      # panel bay runs to the back face
X_BOT = 0.0


def orb_to_world(shape, roll=0.0):
    s = (shape.rotate((0, 0, 0), (1, 0, 0), 90.0 - FACE_TILT)
         .translate((0, ORB_C_Y - FACE_D * math.cos(t_), ORB_C_Z + FACE_D * math.sin(t_))))
    return s.rotate((0, ORB_C_Y, ORB_C_Z), (1, ORB_C_Y, ORB_C_Z), roll) if roll else s


def orb_point_world(p, roll=0.0):
    a = math.radians(90.0 - FACE_TILT)
    x, y, z = p
    wy, wz = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    wy, wz = wy + ORB_C_Y - FACE_D * math.cos(t_), wz + ORB_C_Z + FACE_D * math.sin(t_)
    if roll:
        r = math.radians(roll)
        dy, dz = wy - ORB_C_Y, wz - ORB_C_Z
        wy, wz = ORB_C_Y + dy * math.cos(r) - dz * math.sin(r), ORB_C_Z + dy * math.sin(r) + dz * math.cos(r)
    return x, wy, wz


def face_plane_cut(offset=0.0, world=True):
    """Half-space in front of the face plane (moved back by `offset`)."""
    hs = box(-600, 600, -600, 600, -offset, 600)
    return orb_to_world(hs) if world else hs


# =============================================================================
# helpers
# =============================================================================

def sphere(r, c=(0, 0, -FACE_D)):
    """Sphere turned so its seam and poles sit away from the pivot axis and the seam planes (OCC is fragile there)."""
    return cq.Workplane("XY").sphere(r).rotate((0, 0, 0), (0.31, 0.77, 0.56), 41.0).translate(c)


def xcyl(x0, x1, y, z, d):
    """Cylinder along x from x0 to x1 (orb frame helpers use this for the pivot axis)."""
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))


def along(p, n, h, d, back=0.0):
    """Cylinder of diameter d from p - n*back along unit vector n for length h."""
    n = cq.Vector(*n).normalized()
    start = cq.Vector(*p) - n * back
    plane = cq.Plane(origin=start, xDir=_perp(n), normal=n)
    return cq.Workplane(plane).circle(d / 2).extrude(h)


def _perp(n):
    a = cq.Vector(1, 0, 0) if abs(n.x) < 0.9 else cq.Vector(0, 1, 0)
    return n.cross(a).normalized()


def socket_point(sx, psi):
    """Centre of a side socket on the pole flat (orb frame)."""
    a = math.radians(psi)
    return (sx * POLE_X, SIDE_R * math.cos(a), -FACE_D - SIDE_R * math.sin(a))


def socket_parts(sx, psi, kind, plugged=False):
    """Orb frame: (front flange + cap/nut outside, body inside[, plug + boot outside])."""
    k = SOCKET[kind]
    x, y, z = socket_point(sx, psi)
    a, b = sorted((x, x + sx * k["front"]))
    front = xcyl(a, b, y, z, k["flange"])
    a, b = sorted((x - sx * WALL, x - sx * (WALL + k["body"][1])))
    body = xcyl(a, b, y, z, k["body"][0])
    if not plugged:
        return front, body
    a, b = sorted((x + sx * k["front"], x + sx * (k["front"] + k["plug"][1])))
    return front, body, xcyl(a, b, y, z, k["plug"][0])


def on_sphere(x, rho, psi):
    """Point on the outer sphere at x across, `rho` from the pivot axis, `psi` deg from 'up the face' toward the back;
    returns (point, outward unit normal) in the orb frame."""
    p = math.radians(psi)
    y, z = rho * math.cos(p), -FACE_D - rho * math.sin(p)
    n = (x / R, y / R, (z + FACE_D) / R)
    return (x, y, z), n


def teardrop_x(x0, x1, y, z, d):
    """Horizontal hole along x with a 45 deg roof (prints without support when z is up)."""
    r = d / 2
    pts = [(y + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))) for a in range(135, 406, 15)]
    pts.append((y, z + r * math.sqrt(2)))
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))
