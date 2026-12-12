"""Terminal Dawn - Raspberry Pi 4 terminal case (CadQuery).

Units: mm.  World frame for the deck/spine: X = right, Y = away from the user,
Z = up, deck front edge at Y = 0, underside at Z = 0.

Every dimension is a named variable in the PARAMETERS block below.  Values
marked CONFIRMED were read from the source named next to them; values marked
CONFIRM are assumptions that must be checked against the real part before a
final print (see cad/README.md for the list).
"""
import json
import math
import os

import cadquery as cq

# =============================================================================
# PARAMETERS
# =============================================================================

# --- Printers / process ------------------------------------------------------
ENVELOPE = 255.0            # max part size on any axis (Snapmaker U1 is the limit)
NOZZLE = 0.4
FIT_CLR = 0.3               # general sliding clearance per side
PRESS_CLR = 0.1             # press-fit clearance per side
TOL_KEY = 0.2               # tongue-and-groove clearance per side

# --- Fasteners ---------------------------------------------------------------
M2_INSERT_D = 3.2           # M2 heat-set insert hole
M2_INSERT_L = 3.5
M25_INSERT_D = 3.6          # M2.5 heat-set insert hole
M25_INSERT_L = 4.0
M3_INSERT_D = 4.2           # M3 heat-set insert hole (short inserts, 4 mm)
M3_INSERT_L = 4.5
M3_CLEAR_D = 3.4
M3_HEAD_D = 6.2             # countersink / counterbore head diameter
M3_CSK_DEPTH = 1.8
M4_CLEAR_D = 4.4            # hinge bolt

# --- Cheapino v2 keyboard (github.com/tompi/cheapino @ e4bc9a9) --------------
KB_DATA = os.path.join(os.path.dirname(__file__), "data", "cheapino_v2_pcb.json")
KB_PITCH = 19.0             # CONFIRMED from KiCad switch footprints (69.012 -> 88.011 ...)
KB_PCB_T = 1.6              # CONFIRMED case/modules.scad pcb_thickness
KB_PLATE_H = 5.0            # PCB top -> MX plate level (CONFIRMED case scad: "5.0mm from pcb to switch inset")
KB_UNDER_CLR = 3.5          # standoff: PCB underside -> pocket floor (hotswap 1.85 + switch pins 1.2 + margin)
KB_FLOOR = 6.0              # deck floor under the keyboard pocket
KB_POCKET_CLR = 0.6         # pocket outline offset around the PCB edge
KB_BOSS_D = 5.0             # PCB standoff boss (M2 holes, 2.2 mm in the PCB)
KB_JACK_HALF_W = 9.0        # RJ45 jack half-width along Y (+ plug latch margin)
KB_JACK_H = 13.5            # RJ45 jack height above PCB top (CONFIRM jack part)
KB_PLUG_LEN = 24.0          # RJ45 plug + slim boot protruding from the jack face (CONFIRM cable)
KB_MCU_TRENCH_W = 14.0      # USB-C plug/cable channel from the RP2040-Zero to the spine
CENTER_GAP = 50.0           # gap between the two thumb-cluster tips (pad + bezel + margin)

# --- Pointer: Cirque TM035035-2024-002 --------------------------------------
PAD_D = 35.0                # module diameter (Cirque TM035035 spec: 35.00 +/-0.25)
PAD_PCB_OVL_T = 1.15        # PCB + overlay thickness (Cirque spec)
PAD_TOTAL_T = 5.17          # PCB + overlay + components (Cirque drawing 02-001070-00)
PAD_COMPONENT_D = 24.0      # component area diameter (Cirque spec)
PAD_FFC_ANGLE = -90.0       # J1 FFC connector direction (deg, 0 = +X). CONFIRM on your module
PAD_FFC_NOTCH_W = 14.0      # gap in the seat ring for the J1 connector
PAD_CLR = 0.25              # radial clearance around the module
PAD_SEAT_W = 1.5            # ledge the PCB rests on
PAD_WIRE_DEPTH = 3.0        # extra cavity depth under components for solder joints / wires
PAD_Y_OFFSET = 0.0          # pad centre relative to the thumb-tip line (+ = toward the screen)
PAD_METAL_KEEPOUT = 8.0     # no inserts/screws closer than this to the pad edge
BEZEL_OVERLAP = 1.0         # bezel lip over the overlay edge (sensing area is 33 mm)
BEZEL_OD = 46.0
BEZEL_H = 2.4               # height above the deck surface
BEZEL_CHAMFER = 1.6
BEZEL_SPOKES = 12           # iris segments in the diffuser ring
BEZEL_SPOKE_W = 1.2
DIFFUSER_R_IN = 19.0        # translucent iris ring (radial extent); >=1.2 mm wall to the pad seat
DIFFUSER_R_OUT = 21.5
LED_CH_DEPTH = 4.0          # LED channel under the diffuser (2020 LEDs / side-emitting strip)
BEZEL_KEY_ARC = 7.0         # 3 printed keys drop into the LED channel (no metal near the sensor)
BEZEL_KEY_L = 2.0           # key depth into the channel
BEZEL_KEY_ANGLES = (15.0, 135.0, 255.0)   # under spokes, between LEDs

# --- Click buttons (MX switches, printed caps) ------------------------------
BTN_PITCH = 20.0            # centre spacing of the two buttons
BTN_GAP_TO_BEZEL = 3.0      # bezel OD edge -> cap edge
MX_CUTOUT = 14.0            # MX plate cutout
MX_PLATE_T = 1.5            # MX plate thickness (clips need 1.5)
MX_BELOW_PLATE = 8.3        # switch body + pins below the plate top
MX_UNDER_W = 14.0           # straight cavity under the plate (no overhanging plate ring)
MX_CLIP_RELIEF = (6.0, 0.8, 2.5)   # clip relief under the plate: width (X), extra depth per side (Y), height
MX_STEM_TOP = 11.6          # plate top -> stem top (unpressed)
MX_TRAVEL = 4.0
BTN_CAP_W = 18.2            # square cap (must clear the 14.6 mm top housing)
BTN_CAP_ROOF = 1.6
BTN_CAP_SKIRT = 6.0         # roof top -> skirt bottom
BTN_CAP_CHAMFER = 1.5
MX_STEM_CROSS_L = 4.1       # cross socket (+0.05 fit)
MX_STEM_CROSS_W = 1.35
MX_STEM_BOSS_D = 5.6
DECK_FRONT_MARGIN = 7.0     # cap front edge -> deck front edge

# --- Deck ---------------------------------------------------------------------
DECK_H = KB_FLOOR + KB_UNDER_CLR + KB_PCB_T + KB_PLATE_H   # deck surface = MX plate level
DECK_SIDE_MARGIN = 10.0     # keyboard outline -> deck side edge
DECK_KB_MARGIN = 8.0        # hull margin around the keyboard outlines
DECK_REAR_MARGIN = 6.0      # keyboard top edge -> spine front face
DECK_CHAMFER = 3.0          # top edge chamfer
SEAM_X = 68.3               # deck split lines at X = +/-SEAM_X (between PCB bosses)
KEY_L = 12.0                # tongue length across the seam
KEY_W = 8.0                 # tongue width along Y
KEY_H = 3.0                 # tongue height (printed from the bed)
KEY_Y = (20.0, 70.0, 100.0) # tongue stations along each deck seam
SPLICE_L = 32.0             # underside splice bars across each deck seam
SPLICE_W = 10.0
SPLICE_T = 3.0
SPLICE_HOLE_DX = (6.0, 12.5)  # screw offsets from the seam
RJ_WELL_FLOOR = 5.0         # half-to-half cable well floor height
WIRE_TUNNEL_W = 8.0         # pad/button wires -> spine
WIRE_TUNNEL_Z = (5.0, 11.0)
FOOT_D = 14.0               # TPU feet (now on the power base underside, see power_base.py)
FOOT_H = 5.0
FOOT_RECESS = 1.0
FEET_ON_DECK = False        # True only if the deck is used without the power base
# power base -> deck fastening: M3 inserts in the deck underside (front), spine inserts (rear)
BASE_FRONT_COLUMNS = ((-24.0, 9.5), (24.0, 9.5))
POWER_CHASE = None          # (x, y, dia) deck hole to the base; unused: leads now run through the audio bar

# --- Rear spine (Pi 4 + hub + pointer MCU) ----------------------------------
SPINE_FLOOR_T = 4.0         # deck floor under the spine
SPINE_WALL = 2.5
SPINE_ROOF = 2.5
SPINE_D = 66.0              # depth (Y)
SPINE_FRONT_CHAMFER = 8.0
SPINE_REAR_CHAMFER = 3.0
SPINE_CORNER_CHAMFER = 4.0
SPINE_BOSS_D = 8.0
SPINE_BOSS_H = 4.6          # low bosses fit under the Pi PCB
SPINE_BOSS_X = (6.0, 60.0, 110.0, 160.0)
SPINE_VENT_W = 2.5          # slatted vents
SPINE_VENT_PITCH = 5.5
LIGHT_SLOT_Z = 1.0          # above the deck surface, on the spine front face
LIGHT_SLOT_H = 3.0
LIGHT_SLOT_X = (12.0, 70.0) # |X| range per side
LIGHT_SLOT_SEG = 14.0       # segment length (ribs keep bridges short)
LIGHT_SLOT_RIB = 1.5
SPINE_SEAM_RIB = 8.0        # internal ribs at the X = 0 spine seam

# --- Raspberry Pi 4 (official mechanical drawing) ---------------------------
PI_L, PI_W, PI_T = 85.0, 56.0, 1.4      # CONFIRMED
PI_HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))  # CONFIRMED 58 x 49
PI_STANDOFF_H = 5.0
PI_STANDOFF_D = 6.0
PI_PORT_GAP = 0.5           # jack face -> wall inner face
PI_REAR_GAP = 3.0           # PCB edge -> rear wall inner face (audio jack protrudes 2.7)
# ports: (name, edge, position along edge, width, height above PCB top, protrusion)  CONFIRMED drawing
PI_PORTS = (
    ("usbc", "bottom", 11.2, 9.0, 3.2, 1.2),
    ("hdmi0", "bottom", 26.0, 6.5, 3.0, 1.0),
    ("hdmi1", "bottom", 39.5, 6.5, 3.0, 1.0),
    ("audio", "bottom", 54.0, 6.0, 6.0, 2.7),
    ("usb2", "right", 9.0, 13.2, 16.0, 3.0),
    ("usb3", "right", 27.0, 13.2, 16.0, 3.0),
    ("eth", "right", 45.75, 15.6, 13.5, 3.0),
)
# cutout sizes (fit the plug overmould, not just the jack)
PI_CUT = {"usbc": (12.0, 7.5), "hdmi0": (11.5, 7.5), "hdmi1": (11.5, 7.5),
          "audio": (8.0, 8.0), "usb2": (15.0, 17.0), "usb3": (15.0, 17.0), "eth": (17.0, 15.0)}
PI_GPIO_H = 8.5             # header height (front edge, CONFIRMED drawing Z=8.5)

# --- USB hub: Adafruit CH334F (#5997), EAGLE board file -----------------------
HUB_L, HUB_W = 30.48, 20.32                                     # CONFIRMED
HUB_HOLES = ((2.54, 2.54), (17.78, 2.54), (2.54, 27.94), (17.78, 27.94))  # CONFIRMED (W, L)
HUB_STANDOFF_H = 4.0
HUB_X0, HUB_Y_MID = -76.0, 160.0   # placement (board long axis along X, USB-C upstream at +X)

# --- Pointer MCU (RP2040-Zero, CONFIRM if using a different RP2040 board) --
PMCU_L, PMCU_W, PMCU_T = 23.5, 18.0, 1.0
PMCU_CRADLE_H = 3.0
PMCU_X_MID, PMCU_Y_MID = -110.0, 160.0

# --- Self-contained spine: no external Pi ports --------------------------------
# The Pi sits mid-spine so the plugs on its USB/Ethernet end fit inside the case. Its rear edge
# (USB-C power, HDMI, audio) opens into the audio bar through REAR_PORT_OPENING; the cables from
# the USB end leave through CABLE_PASS_X into the bar. User USB ports live on the power base front.
PI_X0_SET = -40.0                # Pi PCB left edge (world X)
PI_END_CLR = 40.0                # free space past the USB/Ethernet end for plugs + cable bends
REAR_PORT_MARGIN = 3.0
CABLE_PASS_X = (48.0, 72.0)      # rear-wall pass for the USB cables (inside the audio bar's middle bay)

# --- Display: official Raspberry Pi 7" Touch Display (v1, 800x480) ----------
# CONFIRMED from drawing RP-008246-DS-1 (LMD-D/5624/KIT-LC-V3)
LENS_W, LENS_H = 192.96, 110.76
AA_W, AA_H = 154.08, 85.92
AA_LEFT, AA_TOP = 19.44, 11.41            # active-area offset inside the lens
DISP_T = 5.96                             # lens + LCD module stack
FRAME_W, FRAME_H = 164.9, 100.6
DISP_M3 = ((34.22, 23.53), (160.42, 23.53), (34.22, 89.18), (160.42, 89.18))  # front view, from lens bottom-left
ADAPTER_ENV = (40.0, 154.0, 27.0, 100.0, 10.0)   # driver board envelope behind the frame: x0,x1,y0,y1 (lens coords), depth. CONFIRM
LENS_CLR = 0.3
WINDOW_MARGIN = 0.8
# housing
HOUSING_SIDE = 9.0
HOUSING_TOP = 9.0
HOUSING_BOTTOM = 20.0       # carries the label plate
HOUSING_FRONT_T = 2.0
HOUSING_WALL = 3.0
HOUSING_REAR_CLR = 14.0     # frame back -> back cover (adapter board + flex fold)
HOUSING_CHAMFER = 3.0
HOUSING_CORNER = 4.0
HOUSING_BOSS_D = 8.0
COVER_T = 2.5
COVER_VENT_W = 2.5
COVER_VENT_PITCH = 5.5
DSI_SLOT = (28.0, 4.0)
LABEL_W, LABEL_H, LABEL_DEPTH = 80.0, 11.0, 1.2
LABEL_TEXT = "TERMINAL DAWN"
LABEL_TEXT_SIZE = 6.0
LABEL_TEXT_T = 0.6
# hinge (friction hinge, M4 bolt + nyloc)
SCREEN_TILT = 15.0          # degrees back from vertical
HINGE_X = 60.0              # +/- lug positions
HINGE_LUG_T = 6.0
HINGE_LUG_Y = 10.0          # axis height above the housing bottom edge
HINGE_LUG_L = 14.0          # lug length behind the back cover
HINGE_LUG_W = 16.0
HINGE_AXIS_DROP = 9.0       # axis distance behind the back cover
HINGE_AXIS_Z = 10.0         # axis height above the spine roof
HINGE_AXIS_DY = 40.0        # axis Y behind the spine front face
SADDLE_BASE = (34.0, 26.0, 4.0)
SADDLE_CHEEK_T = 5.0
SADDLE_SCREW_DX = 11.0

# --- Missile switch pods on the spine roof, beside the screen ------------------
# Lighted 20 A toggle + flip cover (user's part): 12 mm hole, bushing 16, body 25.5 x 15.7 x 17,
# tabs 9.6, cover plate 40 x 17, cover 43 long, 27.4 tall closed / 43.7 open.
MSW_HOLE_D = 12.0
MSW_BUSHING = (11.3, 16.0)
MSW_BODY = (15.7, 25.5, 17.0)           # across, along the lever swing, depth
MSW_TABS_AND_SPADES = 22.0              # tabs 9.6 + crimped 6.3 mm spades
MSW_BODY_GAP = 2.0                      # panel underside -> body top (spare bushing)
MSW_COVER = (17.0, 43.0, 43.7)          # cover envelope when open: across, along, height
POD_X = 153.0                           # |X| of the pod centres (right = power, left = audio), outboard
POD_W = 26.0
POD_Y = (147.0, 198.0)
POD_H = (14.0, 34.0)                    # front / rear height above the spine roof
POD_WALL = 2.5
POD_HOLE_DS = -8.0                      # switch hole offset along the face from its centre (- = toward you)
POD_BOSS_D = 7.5
POD_LABELS = ("AUD", "PWR")             # left, right
POD_LABEL_SIZE, POD_LABEL_T = 6.0, 0.6

# =============================================================================
# DERIVED GEOMETRY
# =============================================================================

with open(KB_DATA) as fh:
    _kb = json.load(fh)
KB_OUTLINE_K = _kb["outline"]
KB_FP = _kb["footprints"]
_tip = max(KB_OUTLINE_K, key=lambda p: p[0])      # thumb-cluster tip (inner-most point)
KB_TIP_X, KB_TIP_Y = _tip

PAD_R = PAD_D / 2
BEZEL_R = BEZEL_OD / 2
BTN_Y = DECK_FRONT_MARGIN + BTN_CAP_W / 2
PAD_Y = BTN_Y + BTN_CAP_W / 2 + BTN_GAP_TO_BEZEL + BEZEL_R
TIP_LINE_Y = PAD_Y - PAD_Y_OFFSET
PCB_BOTTOM_Z = KB_FLOOR + KB_UNDER_CLR
PCB_TOP_Z = PCB_BOTTOM_Z + KB_PCB_T


def kb_to_deck(x, y, side):
    """KiCad coordinates -> deck coordinates. side = -1 (left half) or +1 (right, mirrored)."""
    X = (x - KB_TIP_X) - CENTER_GAP / 2
    Y = TIP_LINE_Y + (KB_TIP_Y - y)
    return (-X if side > 0 else X), Y


def kb_outline(side):
    pts = [kb_to_deck(x, y, side) for x, y in KB_OUTLINE_K]
    if side > 0:
        pts.reverse()
    return pts


def kb_fp(sub, side):
    return [kb_to_deck(f["x"], f["y"], side) for f in KB_FP if sub in f["name"]]


_all_kb = kb_outline(-1) + kb_outline(1)
KB_X_MAX = max(abs(p[0]) for p in _all_kb)
KB_Y_MAX = max(p[1] for p in _all_kb)
KB_INNER_X = min(abs(x) for x, y in kb_outline(-1) if y > TIP_LINE_Y + 10)   # inner edge above the thumbs
DECK_HALF_W = KB_X_MAX + DECK_SIDE_MARGIN
SPINE_Y0 = KB_Y_MAX + DECK_REAR_MARGIN
SPINE_Y1 = SPINE_Y0 + SPINE_D
SPINE_TOP_Z = SPINE_FLOOR_T + PI_STANDOFF_H + PI_T + 16.0 + 3.0 + SPINE_ROOF

# Pi placement: USB/Ethernet end faces the right wall, HDMI/power edge faces the rear wall.
PI_X0 = PI_X0_SET
PI_Y_REAR = SPINE_Y1 - SPINE_WALL - PI_REAR_GAP
PI_Z0 = SPINE_FLOOR_T + PI_STANDOFF_H


def pi_to_deck(px, py):
    return PI_X0 + px, PI_Y_REAR - py


# seam ribs sit above the tallest Pi parts under them (GPIO header at the front, ports at the rear)
SEAM_RIB_Z0 = PI_Z0 + PI_T + PI_GPIO_H + 2.0


def rear_openings():
    """(x0, x1, z0, z1) openings in the spine rear wall into the audio bar."""
    rear = [(pi_to_deck(pos, 0)[0], PI_CUT[n][0], h) for n, e, pos, w, h, prot in PI_PORTS if e == "bottom"]
    x0 = min(x - cw / 2 for x, cw, h in rear) - REAR_PORT_MARGIN
    x1 = max(x + cw / 2 for x, cw, h in rear) + REAR_PORT_MARGIN
    zt = PI_Z0 + PI_T + max(PI_CUT[n][1] for n, e, *_ in PI_PORTS if e == "bottom") + 1.0
    return [(x0, x1, PI_Z0 - 1.0, zt),
            (CABLE_PASS_X[0], CABLE_PASS_X[1], PI_Z0, SPINE_TOP_Z - SPINE_ROOF - 2.0)]


# RJ45 bay (between the halves, at the jacks)
_jacks = [y for x, y in kb_fp("RJ45", -1)]
RJ_Y0 = min(_jacks) - KB_JACK_HALF_W
RJ_Y1 = max(_jacks) + KB_JACK_HALF_W
_mcu = kb_fp("RP2040", -1)[0]
KB_MCU_X = abs(_mcu[0])


# =============================================================================
# HELPERS
# =============================================================================

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def prism(pts, z0, h):
    return cq.Workplane("XY").polyline(pts).close().extrude(h).translate((0, 0, z0))


def convex_hull(points):
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in points))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return simplify(lower[:-1] + upper[:-1])


def simplify(poly, min_len=4.0, min_turn_deg=4.0):
    """Drop short edges and near-collinear vertices so chamfers succeed."""
    changed = True
    while changed and len(poly) > 3:
        changed = False
        for i in range(len(poly)):
            a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
            v1 = (b[0] - a[0], b[1] - a[1])
            v2 = (c[0] - b[0], c[1] - b[1])
            l1 = math.hypot(*v1)
            ang = abs(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])))
            if l1 < min_len or ang < min_turn_deg:
                poly.pop(i)
                changed = True
                break
    return poly


def octagon_pts(x, y, r):
    return [(x + r * math.cos(math.radians(22.5 + 45 * k)), y + r * math.sin(math.radians(22.5 + 45 * k)))
            for k in range(8)]


def chamfered_box(x0, x1, y0, y1, z0, z1, c_vert=0.0, c_top=0.0):
    b = box(x0, x1, y0, y1, z0, z1)
    if c_vert:
        b = b.edges("|Z").chamfer(c_vert)
    if c_top:
        b = b.faces(">Z").edges().chamfer(c_top)
    return b


# =============================================================================
# DECK PLANFORM
# =============================================================================

def deck_planform():
    pts = []
    for side in (-1, 1):
        for x, y in kb_outline(side):
            pts += octagon_pts(x, y, DECK_KB_MARGIN)
    fx = BTN_PITCH / 2 + BTN_CAP_W / 2 + DECK_FRONT_MARGIN
    pts += [(-fx, 0.0), (fx, 0.0)]
    pts += [(-DECK_HALF_W, SPINE_Y0), (DECK_HALF_W, SPINE_Y0),
            (-DECK_HALF_W, SPINE_Y1), (DECK_HALF_W, SPINE_Y1)]
    pts += [(-x, y) for x, y in pts]      # keep the planform exactly symmetric
    hull = convex_hull(pts)
    # clamp the hull to the deck width (octagon points may poke past the side margin)
    return [(max(-DECK_HALF_W, min(DECK_HALF_W, x)), max(0.0, y)) for x, y in hull]


DECK_PLANFORM = deck_planform()


def planform_front_y(x):
    """Lowest Y of the planform at a given X (front edge)."""
    best = None
    n = len(DECK_PLANFORM)
    for i in range(n):
        (x1, y1), (x2, y2) = DECK_PLANFORM[i], DECK_PLANFORM[(i + 1) % n]
        if min(x1, x2) <= x <= max(x1, x2) and x1 != x2:
            y = y1 + (y2 - y1) * (x - x1) / (x2 - x1)
            best = y if best is None else min(best, y)
    return best


# =============================================================================
# DECK (platform: keyboard pockets, pointer, cable well, spine floor)
# =============================================================================

def spine_boss_positions():
    out = []
    for s in (-1, 1):
        for bx in SPINE_BOSS_X:
            for by in (SPINE_Y0 + SPINE_WALL + SPINE_BOSS_D / 2 - 1.0,
                       SPINE_Y1 - SPINE_WALL - SPINE_BOSS_D / 2 + 1.0):
                out.append((s * bx, by))
    return out


def splice_stations():
    """(Y) stations for the underside splice bars on each seam: front band + rear band."""
    xs = [SEAM_X - SPLICE_L / 2, SEAM_X + SPLICE_L / 2]
    y_front = max(planform_front_y(x) for x in xs) + SPLICE_W / 2 + 4.0
    pocket_top_at_seam = max(y for x, y in kb_outline(-1) if abs(abs(x) - SEAM_X) < 25)
    y_rear = (pocket_top_at_seam + KB_POCKET_CLR + SPINE_Y0) / 2
    return y_front, y_rear


def hood_leg_positions():
    xs = KB_INNER_X - 7.0
    return [(sx * xs, y) for sx in (-1, 1) for y in (RJ_Y0 - 5.0, RJ_Y1 + 5.0)]


def foot_positions():
    out = []
    for xs in (-1, 1):
        x_out = xs * (DECK_HALF_W - 14.0)
        out.append((x_out, SPINE_Y1 - 14.0))
        x_mid = xs * (DECK_HALF_W - 30.0)
        out.append((x_mid, planform_front_y(x_mid) + 16.0))
    out.append((0.0, 14.0))
    out.append((0.0, SPINE_Y1 - 14.0))
    return out


def insert_positions_metal():
    """All metal fasteners/inserts in the deck (for the pad keep-out check)."""
    pts = [(x, y) for x, y in hood_leg_positions()]
    yf, yr = splice_stations()
    for s in (-1, 1):
        for dx in SPLICE_HOLE_DX:
            for sgn in (-1, 1):
                pts += [(s * SEAM_X + sgn * dx, yf), (s * SEAM_X + sgn * dx, yr)]
    return pts


def deck_full():
    band = prism(DECK_PLANFORM, 0, DECK_H)
    band = band.cut(box(-500, 500, SPINE_Y0, 500, -1, DECK_H + 1))
    try:
        band = band.faces(">Z").edges().chamfer(DECK_CHAMFER)
    except Exception:
        band = band.faces(">Z").edges().chamfer(DECK_CHAMFER / 2)
    floor = prism(DECK_PLANFORM, 0, SPINE_FLOOR_T).intersect(box(-500, 500, SPINE_Y0 - 0.01, 500, -1, 50))
    deck = band.union(floor)

    # --- keyboard pockets + PCB bosses
    for side in (-1, 1):
        pocket = (cq.Workplane("XY").polyline(kb_outline(side)).close()
                  .offset2D(KB_POCKET_CLR, "intersection").extrude(DECK_H).translate((0, 0, KB_FLOOR)))
        deck = deck.cut(pocket)
        for x, y in kb_fp("MountingHole", side):
            deck = deck.union(cyl(x, y, KB_FLOOR - 0.01, KB_UNDER_CLR + 0.01, KB_BOSS_D))
            deck = deck.cut(cyl(x, y, PCB_BOTTOM_Z - M2_INSERT_L, M2_INSERT_L + 0.1, M2_INSERT_D))
        # USB-C lead from the RP2040-Zero (whichever half is the master) to the spine
        mx = side * KB_MCU_X
        deck = deck.cut(box(mx - KB_MCU_TRENCH_W / 2, mx + KB_MCU_TRENCH_W / 2,
                            KB_Y_MAX - 12.0, SPINE_Y0 + 1, PCB_TOP_Z, DECK_H + 1))

    # --- RJ45 bay + half-to-half cable well (covered by the hood part)
    deck = deck.cut(box(-KB_INNER_X - 1, KB_INNER_X + 1, RJ_Y0, RJ_Y1, RJ_WELL_FLOOR, DECK_H + 1))
    for x, y in hood_leg_positions():
        deck = deck.cut(cyl(x, y, DECK_H - M3_INSERT_L, M3_INSERT_L + 0.1, M3_INSERT_D))

    # --- trackpad: seat, component cavity, LED channel, bezel pegs
    seat_z = DECK_H - PAD_PCB_OVL_T
    cav_z = seat_z - (PAD_TOTAL_T - PAD_PCB_OVL_T) - PAD_WIRE_DEPTH
    deck = deck.cut(cyl(0, PAD_Y, seat_z, PAD_PCB_OVL_T + 1, PAD_D + 2 * PAD_CLR))
    deck = deck.cut(cyl(0, PAD_Y, cav_z, seat_z - cav_z + 0.01, PAD_D - 2 * PAD_SEAT_W))
    notch = (box(0, PAD_R + PAD_CLR, -PAD_FFC_NOTCH_W / 2, PAD_FFC_NOTCH_W / 2, cav_z, seat_z + 0.01)
             .rotate((0, 0, 0), (0, 0, 1), PAD_FFC_ANGLE).translate((0, PAD_Y, 0)))
    deck = deck.cut(notch)
    led = (cq.Workplane("XY").circle(DIFFUSER_R_OUT).circle(DIFFUSER_R_IN).extrude(LED_CH_DEPTH + 1)
           .translate((0, PAD_Y, DECK_H - LED_CH_DEPTH)))
    deck = deck.cut(led)
    deck = deck.cut(box(-1.5, 1.5, PAD_Y + PAD_R - 2, PAD_Y + DIFFUSER_R_IN + 0.5,
                        DECK_H - LED_CH_DEPTH, DECK_H))          # LED wire drop into the cavity

    # --- click buttons (MX plate cutouts + under-plate cavity) and wire path to the pad cavity
    plate_z = DECK_H - MX_PLATE_T
    for sx in (-1, 1):
        bx = sx * BTN_PITCH / 2
        deck = deck.cut(box(bx - MX_CUTOUT / 2, bx + MX_CUTOUT / 2, BTN_Y - MX_CUTOUT / 2, BTN_Y + MX_CUTOUT / 2,
                            plate_z - 0.01, DECK_H + 1))
        deck = deck.cut(box(bx - MX_UNDER_W / 2, bx + MX_UNDER_W / 2, BTN_Y - MX_UNDER_W / 2, BTN_Y + MX_UNDER_W / 2,
                            plate_z - MX_BELOW_PLATE - 2.0, plate_z))
        rw, rd, rh = MX_CLIP_RELIEF
        deck = deck.cut(box(bx - rw / 2, bx + rw / 2, BTN_Y - MX_UNDER_W / 2 - rd, BTN_Y + MX_UNDER_W / 2 + rd,
                            plate_z - rh, plate_z))
    deck = deck.cut(box(-BTN_PITCH / 2, BTN_PITCH / 2, BTN_Y - 3, PAD_Y, cav_z, cav_z + 5))
    # wires: pad cavity -> cable well -> spine (tunnel under the surface)
    deck = deck.cut(box(-WIRE_TUNNEL_W / 2, WIRE_TUNNEL_W / 2, PAD_Y, RJ_Y0 + 1, cav_z, cav_z + 5))
    deck = deck.cut(box(-WIRE_TUNNEL_W / 2, WIRE_TUNNEL_W / 2, RJ_Y1 - 1, SPINE_Y0 + 1,
                        WIRE_TUNNEL_Z[0], WIRE_TUNNEL_Z[1]))

    # --- spine floor: Pi standoffs, hub standoffs, pointer MCU cradle, intake vents, cover screws
    for px, py in PI_HOLES:
        x, y = pi_to_deck(px, py)
        deck = deck.union(cyl(x, y, SPINE_FLOOR_T - 0.01, PI_STANDOFF_H + 0.01, PI_STANDOFF_D))
        deck = deck.cut(cyl(x, y, PI_Z0 - M25_INSERT_L, M25_INSERT_L + 0.1, M25_INSERT_D))
    for hw, hl in HUB_HOLES:
        x, y = HUB_X0 + hl, HUB_Y_MID - HUB_W / 2 + hw
        deck = deck.union(cyl(x, y, SPINE_FLOOR_T - 0.01, HUB_STANDOFF_H + 0.01, 5.5))
        deck = deck.cut(cyl(x, y, SPINE_FLOOR_T + HUB_STANDOFF_H - M2_INSERT_L, M2_INSERT_L + 0.1, M2_INSERT_D))
    cx0, cx1 = PMCU_X_MID - PMCU_L / 2 - FIT_CLR, PMCU_X_MID + PMCU_L / 2 + FIT_CLR
    cy0, cy1 = PMCU_Y_MID - PMCU_W / 2 - FIT_CLR, PMCU_Y_MID + PMCU_W / 2 + FIT_CLR
    cradle = box(cx0 - 1.6, cx1 + 1.6, cy0 - 1.6, cy1 + 1.6, SPINE_FLOOR_T - 0.01, SPINE_FLOOR_T + PMCU_CRADLE_H)
    cradle = cradle.cut(box(cx0, cx1, cy0, cy1, SPINE_FLOOR_T, 50))
    cradle = cradle.cut(box(cx1 - 1, cx1 + 3, PMCU_Y_MID - 5, PMCU_Y_MID + 5, SPINE_FLOOR_T, 50))  # USB-C end open
    deck = deck.union(cradle)
    vx0, vx1 = pi_to_deck(8, 0)[0], pi_to_deck(PI_L - 8, 0)[0]
    x = vx0
    while x + SPINE_VENT_W <= vx1:
        if all(abs(x - pi_to_deck(px, 0)[0]) > 5 for px, _ in PI_HOLES):
            deck = deck.cut(box(x, x + SPINE_VENT_W, PI_Y_REAR - PI_W + 8, PI_Y_REAR - 8, -1, SPINE_FLOOR_T + 1))
        x += SPINE_VENT_PITCH
    for x, y in spine_boss_positions():
        deck = deck.cut(cyl(x, y, -1, SPINE_FLOOR_T + 2, M3_CLEAR_D))
        deck = deck.cut(cq.Workplane("XY").circle(M3_HEAD_D / 2).workplane(offset=M3_CSK_DEPTH)
                        .circle(M3_CLEAR_D / 2).loft().translate((x, y, 0)))

    # --- underside: TPU foot recesses, splice-bar recesses + inserts
    if FEET_ON_DECK:
        for x, y in foot_positions():
            deck = deck.cut(cyl(x, y, -1, FOOT_RECESS + 1, FOOT_D + 2 * FIT_CLR))
    for x, y in BASE_FRONT_COLUMNS:
        deck = deck.cut(cyl(x, y, -1, M3_INSERT_L + 1, M3_INSERT_D))
    if POWER_CHASE:
        cx, cy, cd = POWER_CHASE
        deck = deck.cut(cyl(cx, cy, -1, SPINE_FLOOR_T + 2, cd))
    yf, yr = splice_stations()
    for s in (-1, 1):
        for y in (yf, yr):
            deck = deck.cut(box(s * SEAM_X - SPLICE_L / 2 - FIT_CLR, s * SEAM_X + SPLICE_L / 2 + FIT_CLR,
                                y - SPLICE_W / 2 - FIT_CLR, y + SPLICE_W / 2 + FIT_CLR, -1, SPLICE_T + 0.2))
            for dx in SPLICE_HOLE_DX:
                for sgn in (-1, 1):
                    deck = deck.cut(cyl(s * SEAM_X + sgn * dx, y, SPLICE_T, M3_INSERT_L + 0.2, M3_INSERT_D))
    return deck


def _keys(s):
    out = None
    for y in KEY_Y:
        k = box(s * SEAM_X - KEY_L / 2, s * SEAM_X + KEY_L / 2, y - KEY_W / 2, y + KEY_W / 2, 0, KEY_H)
        out = k if out is None else out.union(k)
    return out


def _grooves(s):
    out = None
    for y in KEY_Y:
        k = box(s * SEAM_X - KEY_L / 2 - TOL_KEY, s * SEAM_X + KEY_L / 2 + TOL_KEY,
                y - KEY_W / 2 - TOL_KEY, y + KEY_W / 2 + TOL_KEY, -1, KEY_H + TOL_KEY)
        out = k if out is None else out.union(k)
    return out


def deck_parts():
    full = deck_full()
    center = full.intersect(box(-SEAM_X, SEAM_X, -10, 400, -10, 100))
    left = full.intersect(box(-500, -SEAM_X, -10, 400, -10, 100))
    right = full.intersect(box(SEAM_X, 500, -10, 400, -10, 100))
    for s in (-1, 1):
        keys = _keys(s).intersect(full_floor_solid())
        center = center.union(keys.intersect(box(-500, 500, -10, 400, -10, 100)))
    left = left.cut(_grooves(-1))
    right = right.cut(_grooves(1))
    return {"deck_left": left, "deck_center": center, "deck_right": right}


def full_floor_solid():
    return prism(DECK_PLANFORM, 0, KB_FLOOR)


# =============================================================================
# SPINE COVER (two halves, split at X = 0)
# =============================================================================

def spine_full():
    z0, z1 = SPINE_FLOOR_T, SPINE_TOP_Z
    outer = chamfered_box(-DECK_HALF_W, DECK_HALF_W, SPINE_Y0, SPINE_Y1, z0, z1, c_vert=SPINE_CORNER_CHAMFER)
    outer = outer.faces(">Z").edges(">Y").chamfer(SPINE_REAR_CHAMFER)
    outer = outer.faces(">Z").edges("<Y").chamfer(SPINE_FRONT_CHAMFER)
    # inner cavity follows the front chamfer so the wall stays SPINE_WALL thick
    inner = box(-DECK_HALF_W + SPINE_WALL, DECK_HALF_W - SPINE_WALL, SPINE_Y0 + SPINE_WALL, SPINE_Y1 - SPINE_WALL,
                z0 - 1, z1 - SPINE_ROOF)
    inner = inner.faces(">Z").edges("<Y").chamfer(SPINE_FRONT_CHAMFER - SPINE_WALL * 0.4)
    sp = outer.cut(inner)
    # bosses (low; fit under the Pi PCB)
    for x, y in spine_boss_positions():
        b = cyl(x, y, z0, SPINE_BOSS_H, SPINE_BOSS_D)
        y_wall = SPINE_Y0 if y < (SPINE_Y0 + SPINE_Y1) / 2 else SPINE_Y1
        b = b.union(box(x - SPINE_BOSS_D / 2, x + SPINE_BOSS_D / 2, min(y, y_wall), max(y, y_wall), z0, z0 + SPINE_BOSS_H))
        sp = sp.union(b.intersect(outer))
        sp = sp.cut(cyl(x, y, z0 - 0.1, M3_INSERT_L + 0.1, M3_INSERT_D))
    # internal seam ribs at X = 0 (carry the tongue)
    for y0, y1 in ((SPINE_Y0 + SPINE_WALL - 0.01, SPINE_Y0 + SPINE_WALL + 6),
                   (SPINE_Y1 - SPINE_WALL - 6, SPINE_Y1 - SPINE_WALL + 0.01)):
        sp = sp.union(box(-SPINE_SEAM_RIB / 2, SPINE_SEAM_RIB / 2, y0, y1, SEAM_RIB_Z0, z1 - 0.5).intersect(outer))

    # rear-wall openings into the audio bar: Pi rear-edge ports + USB cable pass
    for x0, x1, za, zb in rear_openings():
        sp = sp.cut(box(x0, x1, SPINE_Y1 - SPINE_WALL - 2, SPINE_Y1 + 1, za, zb))
    # slatted vents over the Pi
    x0, x1 = pi_to_deck(6, 0)[0], pi_to_deck(PI_L - 4, 0)[0]
    x = x0
    while x + SPINE_VENT_W <= x1:
        if abs(x - HINGE_X) > 22:
            sp = sp.cut(box(x, x + SPINE_VENT_W, SPINE_Y0 + SPINE_FRONT_CHAMFER + 6, SPINE_Y1 - SPINE_REAR_CHAMFER - 6,
                            SPINE_TOP_Z - SPINE_ROOF - 1, SPINE_TOP_Z + 1))
        x += SPINE_VENT_PITCH
    # segmented light slots on the front face
    zc = DECK_H + LIGHT_SLOT_Z + LIGHT_SLOT_H / 2
    for s in (-1, 1):
        x = LIGHT_SLOT_X[0]
        while x + LIGHT_SLOT_SEG <= LIGHT_SLOT_X[1] + 0.01:
            xa, xb = sorted((s * x, s * (x + LIGHT_SLOT_SEG)))
            sp = sp.cut(box(xa, xb, SPINE_Y0 - 1, SPINE_Y0 + SPINE_WALL + 1, zc - LIGHT_SLOT_H / 2, zc + LIGHT_SLOT_H / 2))
            x += LIGHT_SLOT_SEG + LIGHT_SLOT_RIB
    # entries: pad/button wire tunnel, keyboard USB leads, DSI ribbon from the screen
    sp = sp.cut(box(-WIRE_TUNNEL_W / 2, WIRE_TUNNEL_W / 2, SPINE_Y0 - 1, SPINE_Y0 + SPINE_WALL + 1,
                    z0 - 1, WIRE_TUNNEL_Z[1]))
    for s in (-1, 1):
        mx = s * KB_MCU_X
        sp = sp.cut(box(mx - KB_MCU_TRENCH_W / 2, mx + KB_MCU_TRENCH_W / 2, SPINE_Y0 - 1, SPINE_Y0 + SPINE_WALL + 1,
                        PCB_TOP_Z, DECK_H + 6.0))
    sp = sp.cut(box(-DSI_SLOT[0] / 2, DSI_SLOT[0] / 2, hinge_axis_world()[0] + 12, hinge_axis_world()[0] + 12 + DSI_SLOT[1] + 2,
                    SPINE_TOP_Z - SPINE_ROOF - 1, SPINE_TOP_Z + 1))
    # switch pods: roof openings for the switch bodies + screws up into the pod bosses
    for side in (-1, 1):
        hole = box(side * POD_X - POD_W / 2 + POD_WALL, side * POD_X + POD_W / 2 - POD_WALL,
                   POD_Y[0] + POD_WALL, POD_Y[1] - POD_WALL, SPINE_TOP_Z - SPINE_ROOF - 1, SPINE_TOP_Z + 1)
        for x, y in pod_boss_points(side):      # keep roof under the pod bosses for the screws
            hole = hole.cut(box(x - POD_BOSS_D / 2 - 0.5, x + POD_BOSS_D / 2 + 0.5, y - POD_BOSS_D / 2 - 0.5,
                                y + POD_BOSS_D / 2 + 0.5, 0, 100))
        sp = sp.cut(hole)
        for x, y in pod_boss_points(side):
            sp = sp.cut(cyl(x, y, SPINE_TOP_Z - SPINE_ROOF - 1, SPINE_ROOF + 2, M3_CLEAR_D))
    # hinge saddle screw holes
    for sx in (-1, 1):
        for d in (-1, 1):
            sp = sp.cut(cyl(sx * HINGE_X + d * SADDLE_SCREW_DX, hinge_axis_world()[0], SPINE_TOP_Z - SPINE_ROOF - 1,
                            SPINE_ROOF + 2, M3_CLEAR_D))
    return sp


def pod_slope():
    return math.atan2(POD_H[1] - POD_H[0], POD_Y[1] - POD_Y[0])


def pod_face_point(side):
    """Centre of the switch hole on the pod face (world) and the face tilt (rad)."""
    th = pod_slope()
    yc = (POD_Y[0] + POD_Y[1]) / 2 + POD_HOLE_DS * math.cos(th)
    zc = SPINE_TOP_Z + (POD_H[0] + POD_H[1]) / 2 + POD_HOLE_DS * math.sin(th)
    return (side * POD_X, yc, zc), th


def _on_pod_face(shape, side):
    (x, y, z), th = pod_face_point(side)
    return shape.rotate((0, 0, 0), (1, 0, 0), math.degrees(th)).translate((x, y, z))


def pod_boss_points(side):
    i = POD_WALL + POD_BOSS_D / 2 - 0.5
    return [(side * POD_X, POD_Y[0] + i), (side * POD_X, POD_Y[1] - i)]


def switch_pod(side):
    y0, y1 = POD_Y
    hf, hr = POD_H
    prof = [(y0, 0.0), (y1, 0.0), (y1, hr), (y0, hf)]
    outer = (cq.Workplane("YZ").polyline(prof).close().extrude(POD_W)
             .translate((side * POD_X - POD_W / 2, 0, SPINE_TOP_Z)))
    outer = outer.edges("|X").chamfer(1.5)
    w = POD_WALL
    th = pod_slope()
    inner_prof = [(y0 + w, -1.0), (y1 - w, -1.0), (y1 - w, hr - w / math.cos(th)), (y0 + w, hf - w / math.cos(th))]
    inner = (cq.Workplane("YZ").polyline(inner_prof).close().extrude(POD_W - 2 * w)
             .translate((side * POD_X - POD_W / 2 + w, 0, SPINE_TOP_Z)))
    pod = outer.cut(inner)
    for x, y in pod_boss_points(side):
        pod = pod.union(cyl(x, y, SPINE_TOP_Z, 8.0, POD_BOSS_D).intersect(outer))
        pod = pod.cut(cyl(x, y, SPINE_TOP_Z - 0.1, M3_INSERT_L + 0.1, M3_INSERT_D))
    pod = pod.cut(_on_pod_face(cyl(0, 0, -10, 20, MSW_HOLE_D), side))
    # anti-rotation notch for the cover plate tab
    pod = pod.cut(_on_pod_face(box(-1.5, 1.5, MSW_HOLE_D / 2 - 0.5, MSW_HOLE_D / 2 + 2.5, -10, 10), side))
    label = POD_LABELS[0] if side < 0 else POD_LABELS[1]
    txt = (cq.Workplane("XZ").text(label, POD_LABEL_SIZE, -POD_LABEL_T - 0.01, kind="bold", halign="center",
                                   valign="center").translate((side * POD_X, y0 + POD_LABEL_T, SPINE_TOP_Z + hf / 2)))
    return pod.cut(txt)


def missile_switch_refs(side):
    """Switch body (below the face) and the open-cover envelope (above), world frame."""
    bw, bl, bd = MSW_BODY
    t = POD_WALL / math.cos(pod_slope())
    top = -t - MSW_BODY_GAP
    body = cyl(0, 0, top, MSW_BUSHING[1], MSW_BUSHING[0]).union(
        box(-bw / 2, bw / 2, -bl / 2, bl / 2, top - bd, top)).union(
        box(-bw / 2, bw / 2, -bl / 2, bl / 2, top - bd - MSW_TABS_AND_SPADES, top - bd))
    cw, cl, ch = MSW_COVER
    cover = box(-cw / 2, cw / 2, -cl / 2, cl / 2, 0.5, ch)
    return _on_pod_face(body, side), _on_pod_face(cover, side)


def spine_parts():
    sp = spine_full()
    left = sp.intersect(box(-500, 0, -10, 400, -10, 100))
    right = sp.intersect(box(0, 500, -10, 400, -10, 100))
    # tongue on the left half's seam ribs, groove in the right half
    zt0, zt1 = SEAM_RIB_Z0 + 1.5, SPINE_TOP_Z - SPINE_ROOF - 2
    for y0, y1 in ((SPINE_Y0 + SPINE_WALL + 1.5, SPINE_Y0 + SPINE_WALL + 4.5),
                   (SPINE_Y1 - SPINE_WALL - 4.5, SPINE_Y1 - SPINE_WALL - 1.5)):
        left = left.union(box(-0.01, 3.0, y0, y1, zt0, zt1))
        right = right.cut(box(-0.01, 3.0 + TOL_KEY, y0 - TOL_KEY, y1 + TOL_KEY, zt0 - TOL_KEY, zt1 + TOL_KEY))
    return {"spine_left": left, "spine_right": right}


# =============================================================================
# SMALL DECK PARTS
# =============================================================================

def bezel_parts():
    """Iris bezel: opaque body + translucent diffuser (same frame, for U1 multi-material)."""
    r_in = PAD_R - BEZEL_OVERLAP
    ring = cq.Workplane("XY").circle(BEZEL_R).circle(r_in).extrude(BEZEL_H)
    # outer top chamfer via a cone cut
    cone = (cq.Workplane("XY").circle(BEZEL_R + 5).extrude(BEZEL_H + 1)
            .cut(cq.Workplane("XY").circle(BEZEL_R).workplane(offset=BEZEL_H - BEZEL_CHAMFER)
                 .circle(BEZEL_R).workplane(offset=BEZEL_CHAMFER).circle(BEZEL_R - BEZEL_CHAMFER).loft()
                 .union(cq.Workplane("XY").circle(BEZEL_R).extrude(BEZEL_H - BEZEL_CHAMFER))))
    ring = ring.cut(cone)
    diff = cq.Workplane("XY").circle(DIFFUSER_R_OUT).circle(DIFFUSER_R_IN).extrude(BEZEL_H)
    for k in range(BEZEL_SPOKES):
        spoke = box(DIFFUSER_R_IN - 1, DIFFUSER_R_OUT + 1, -BEZEL_SPOKE_W / 2, BEZEL_SPOKE_W / 2, -1, BEZEL_H + 1) \
            .rotate((0, 0, 0), (0, 0, 1), 360.0 / BEZEL_SPOKES * k + 15)
        diff = diff.cut(spoke)
    diff = diff.intersect(ring)
    body = ring.cut(diff)
    key_w = DIFFUSER_R_OUT - DIFFUSER_R_IN - 2 * PRESS_CLR
    r_mid = (DIFFUSER_R_IN + DIFFUSER_R_OUT) / 2
    for ang in BEZEL_KEY_ANGLES:
        key = box(r_mid - key_w, r_mid + key_w, -BEZEL_KEY_ARC / 2, BEZEL_KEY_ARC / 2, -BEZEL_KEY_L, 0.01)
        key = key.intersect(cq.Workplane("XY").circle(DIFFUSER_R_OUT - PRESS_CLR).circle(DIFFUSER_R_IN + PRESS_CLR)
                            .extrude(BEZEL_KEY_L + 1).translate((0, 0, -BEZEL_KEY_L - 0.5)))
        body = body.union(key.rotate((0, 0, 0), (0, 0, 1), ang))
    return body, diff


def button_cap():
    """MX-stem click button cap, modelled roof-down at Z = 0 (print orientation)."""
    w = BTN_CAP_W
    cap = box(-w / 2, w / 2, -w / 2, w / 2, 0, BTN_CAP_SKIRT)
    cap = cap.faces("<Z").edges().chamfer(BTN_CAP_CHAMFER)
    cap = cap.cut(box(-w / 2 + 1.5, w / 2 - 1.5, -w / 2 + 1.5, w / 2 - 1.5, BTN_CAP_ROOF, BTN_CAP_SKIRT + 1))
    stem_len = BTN_CAP_SKIRT - BTN_CAP_ROOF - 0.6
    cap = cap.union(cyl(0, 0, BTN_CAP_ROOF - 0.01, stem_len, MX_STEM_BOSS_D))
    cross = box(-MX_STEM_CROSS_L / 2, MX_STEM_CROSS_L / 2, -MX_STEM_CROSS_W / 2, MX_STEM_CROSS_W / 2, 0, 10) \
        .union(box(-MX_STEM_CROSS_W / 2, MX_STEM_CROSS_W / 2, -MX_STEM_CROSS_L / 2, MX_STEM_CROSS_L / 2, 0, 10))
    cap = cap.cut(cross.translate((0, 0, BTN_CAP_ROOF + 0.6)))
    return cap


def rj45_hood():
    """Armoured bridge over the half-to-half cable bay (world coordinates)."""
    x = KB_INNER_X - 2.0
    z0 = PCB_TOP_Z + KB_JACK_H + 1.0
    plate = chamfered_box(-x, x, RJ_Y0 - 9.0, RJ_Y1 + 9.0, z0, z0 + 2.5, c_vert=4.0)
    plate = plate.faces(">Z").edges().chamfer(1.2)
    for lx, ly in hood_leg_positions():
        leg = box(lx - 5, lx + 5, ly - 4, ly + 4, DECK_H, z0 + 0.01)
        plate = plate.union(leg)
        plate = plate.cut(cyl(lx, ly, DECK_H - 1, 50, M3_CLEAR_D))
        plate = plate.cut(cyl(lx, ly, z0 + 2.5 - 1.2, 5, M3_HEAD_D))
    for k in range(-3, 4):      # slats
        plate = plate.cut(box(k * 8 - 1.5, k * 8 + 1.5, RJ_Y0 - 2, RJ_Y1 + 2, z0 + 1.0, z0 + 5))
    return plate


def splice_bar():
    b = chamfered_box(-SPLICE_L / 2, SPLICE_L / 2, -SPLICE_W / 2, SPLICE_W / 2, 0, SPLICE_T, c_vert=1.0)
    for dx in SPLICE_HOLE_DX:
        for s in (-1, 1):
            b = b.cut(cyl(s * dx, 0, -1, SPLICE_T + 2, M3_CLEAR_D))
            b = b.cut(cq.Workplane("XY").circle(M3_HEAD_D / 2).workplane(offset=M3_CSK_DEPTH)
                      .circle(M3_CLEAR_D / 2).loft().translate((s * dx, 0, 0)))
    return b


def foot():
    f = cq.Workplane("XY").polygon(8, FOOT_D / math.cos(math.radians(22.5))).extrude(FOOT_H)
    return f.faces("<Z").edges().chamfer(1.0)


def light_diffuser():
    """Segmented insert for one light slot (translucent PETG, U1)."""
    x = LIGHT_SLOT_X[0]
    out = None
    while x + LIGHT_SLOT_SEG <= LIGHT_SLOT_X[1] + 0.01:
        seg = box(x + FIT_CLR / 2, x + LIGHT_SLOT_SEG - FIT_CLR / 2, 0, SPINE_WALL, FIT_CLR / 2, LIGHT_SLOT_H - FIT_CLR / 2)
        out = seg if out is None else out.union(seg)
        x += LIGHT_SLOT_SEG + LIGHT_SLOT_RIB
    flange = box(LIGHT_SLOT_X[0] - 2, x - LIGHT_SLOT_RIB + 2, SPINE_WALL, SPINE_WALL + 1.2, -1, LIGHT_SLOT_H + 1)
    return out.union(flange)


def hinge_saddle():
    bx, by, bt = SADDLE_BASE
    gap = HINGE_LUG_T + 2 * FIT_CLR
    base = chamfered_box(-bx / 2, bx / 2, -by / 2, by / 2, 0, bt, c_vert=3.0)
    for s in (-1, 1):
        x0 = s * gap / 2
        x1 = s * (gap / 2 + SADDLE_CHEEK_T)
        cheek = (cq.Workplane("YZ").moveTo(-by / 2 + 4, 0).lineTo(by / 2 - 4, 0).lineTo(5.5, HINGE_AXIS_Z)
                 .threePointArc((0, HINGE_AXIS_Z + 5.5), (-5.5, HINGE_AXIS_Z)).close()
                 .extrude(SADDLE_CHEEK_T).translate((min(x0, x1), 0, 0)))
        base = base.union(cheek)
    base = base.cut(cq.Workplane("YZ").circle(M4_CLEAR_D / 2).extrude(100).translate((-50, 0, HINGE_AXIS_Z)))
    for d in (-1, 1):
        base = base.cut(cyl(d * SADDLE_SCREW_DX, 0, -0.01, M3_INSERT_L, M3_INSERT_D))
    return base


# =============================================================================
# SCREEN HOUSING (local frame: x across, y up from the bottom edge,
#                 z toward the viewer, front face at z = 0)
# =============================================================================

HOUSING_BODY_D = HOUSING_FRONT_T + DISP_T + HOUSING_REAR_CLR
HOUSING_W = LENS_W + 2 * LENS_CLR + 2 * HOUSING_SIDE
HOUSING_H = LENS_H + 2 * LENS_CLR + HOUSING_BOTTOM + HOUSING_TOP
LENS_X0 = -(LENS_W + 2 * LENS_CLR) / 2 + LENS_CLR      # lens left edge (front view)
LENS_Y0 = HOUSING_BOTTOM + LENS_CLR                      # lens bottom edge


def housing_corner_bosses():
    i = HOUSING_WALL + HOUSING_BOSS_D / 2
    return [(sx * (HOUSING_W / 2 - i), y) for sx in (-1, 1) for y in (i, HOUSING_H - i)]


def housing_body():
    W, H, D = HOUSING_W, HOUSING_H, HOUSING_BODY_D
    b = box(-W / 2, W / 2, 0, H, -D, 0).edges("|Z").chamfer(HOUSING_CORNER)
    b = b.faces(">Z").edges().chamfer(HOUSING_CHAMFER)
    lens_pocket = box(LENS_X0 - LENS_CLR, LENS_X0 + LENS_W + LENS_CLR, LENS_Y0 - LENS_CLR, LENS_Y0 + LENS_H + LENS_CLR,
                      -D - 1, -HOUSING_FRONT_T)
    rear = box(-W / 2 + HOUSING_WALL, W / 2 - HOUSING_WALL, HOUSING_WALL, H - HOUSING_WALL,
               -D - 1, -(HOUSING_FRONT_T + DISP_T))
    b = b.cut(lens_pocket).cut(rear)
    # window: active area + margin, 45 deg chamfer toward the viewer
    wx0 = LENS_X0 + AA_LEFT - WINDOW_MARGIN
    wy1 = LENS_Y0 + LENS_H - AA_TOP + WINDOW_MARGIN
    ww, wh = AA_W + 2 * WINDOW_MARGIN, AA_H + 2 * WINDOW_MARGIN
    win = (cq.Workplane("XY", origin=(wx0 + ww / 2, wy1 - wh / 2, -HOUSING_FRONT_T - 0.01)).rect(ww, wh)
           .extrude(HOUSING_FRONT_T + 0.02, taper=-44))
    b = b.cut(win)
    # corner bosses for the back cover (M3 inserts)
    for x, y in housing_corner_bosses():
        boss = cyl(x, y, -D, D - (HOUSING_FRONT_T + DISP_T) + 0.01, HOUSING_BOSS_D)
        b = b.union(boss.intersect(box(-W / 2, W / 2, 0, H, -D, 0)))
        b = b.cut(cyl(x, y, -D - 0.01, M3_INSERT_L + 0.5, M3_INSERT_D))
    # label plate recess (front face, bottom strip)
    b = b.cut(box(-LABEL_W / 2 - FIT_CLR, LABEL_W / 2 + FIT_CLR, HOUSING_BOTTOM / 2 - LABEL_H / 2 - FIT_CLR,
                  HOUSING_BOTTOM / 2 + LABEL_H / 2 + FIT_CLR, -LABEL_DEPTH, 1))
    return b


def display_m3_local():
    return [(LENS_X0 + x, LENS_Y0 + y) for x, y in DISP_M3]


def housing_cover():
    W, H, D = HOUSING_W, HOUSING_H, HOUSING_BODY_D
    z0, z1 = -D - COVER_T, -D
    c = box(-W / 2, W / 2, 0, H, z0, z1).edges("|Z").chamfer(HOUSING_CORNER)
    c = c.faces("<Z").edges().chamfer(1.5)
    for x, y in housing_corner_bosses():
        c = c.cut(cyl(x, y, z0 - 1, COVER_T + 2, M3_CLEAR_D))
        c = c.cut(cyl(x, y, z0 - 1, 1 + 1.2, M3_HEAD_D))
    # screws through printed spacers into the display frame M3 holes (clamp the display against the lip)
    for x, y in display_m3_local():
        c = c.cut(cyl(x, y, z0 - 1, 50, M3_CLEAR_D))
        c = c.cut(cyl(x, y, z0 - 1, 1 + 1.2, M3_HEAD_D))
    # slatted vents (upper half)
    y = H * 0.55
    while y + COVER_VENT_W < H - 16:
        c = c.cut(box(-W / 2 + 30, W / 2 - 30, y, y + COVER_VENT_W, z0 - 1, z1 + 1))
        y += COVER_VENT_PITCH
    # DSI ribbon + display power exit (bottom, between the hinge lugs)
    c = c.cut(box(-DSI_SLOT[0] / 2, DSI_SLOT[0] / 2, 4.0, 4.0 + DSI_SLOT[1], z0 - 1, z1 + 1))
    # hinge lugs
    for sx in (-1, 1):
        lug = (cq.Workplane("YZ").moveTo(HINGE_LUG_Y - HINGE_LUG_W / 2, z0 + 0.01)
               .lineTo(HINGE_LUG_Y + HINGE_LUG_W / 2, z0 + 0.01)
               .lineTo(HINGE_LUG_Y + 6.0, z0 - HINGE_AXIS_DROP)
               .threePointArc((HINGE_LUG_Y, z0 - HINGE_AXIS_DROP - 6.0), (HINGE_LUG_Y - 6.0, z0 - HINGE_AXIS_DROP))
               .close().extrude(HINGE_LUG_T).translate((sx * HINGE_X - HINGE_LUG_T / 2, 0, 0)))
        lug = lug.cut(cq.Workplane("YZ").circle(M4_CLEAR_D / 2).extrude(HINGE_LUG_T + 2)
                      .translate((sx * HINGE_X - HINGE_LUG_T / 2 - 1, HINGE_LUG_Y, z0 - HINGE_AXIS_DROP)))
        c = c.union(lug)
    return c


DISP_SPACER_L = HOUSING_BODY_D - HOUSING_FRONT_T - DISP_T - 0.2
DISP_SPACER_D = 7.0


def display_spacer():
    return cq.Workplane("XY").circle(DISP_SPACER_D / 2).circle(M3_CLEAR_D / 2).extrude(DISP_SPACER_L)


def label_plate():
    base = chamfered_box(-LABEL_W / 2, LABEL_W / 2, -LABEL_H / 2, LABEL_H / 2, 0, LABEL_DEPTH, c_vert=1.0)
    text = (cq.Workplane("XY").text(LABEL_TEXT, LABEL_TEXT_SIZE, LABEL_TEXT_T, kind="bold",
                                    halign="center", valign="center")
            .translate((0, 0, LABEL_DEPTH)))
    return base, text


def hinge_axis_world():
    """(Y, Z) of the hinge axis in deck coordinates."""
    return SPINE_Y0 + HINGE_AXIS_DY, SPINE_TOP_Z + SADDLE_BASE[2] + HINGE_AXIS_Z


def housing_to_world(shape):
    """Place a housing-local shape in the deck frame at SCREEN_TILT."""
    a = 90.0 - SCREEN_TILT
    ar = math.radians(a)
    ly, lz = HINGE_LUG_Y, -HOUSING_BODY_D - COVER_T - HINGE_AXIS_DROP
    ry = ly * math.cos(ar) - lz * math.sin(ar)
    rz = ly * math.sin(ar) + lz * math.cos(ar)
    Yh, Zh = hinge_axis_world()
    return shape.rotate((0, 0, 0), (1, 0, 0), a).translate((0, Yh - ry, Zh - rz))


# =============================================================================
# TEST PRINT: pad recess + bezel seat + button cutouts
# =============================================================================

TEST_X = 31.0               # half width of the coupon
TEST_Y = (0.0, PAD_Y + BEZEL_R + 4.0)


def test_coupon(deck_center):
    return deck_center.intersect(box(-TEST_X, TEST_X, TEST_Y[0] - 1, TEST_Y[1], -1, DECK_H + 1))


# =============================================================================
# REFERENCE (non-printed) COMPONENTS, for fit checks and previews
# =============================================================================

def ref_components():
    ref = {}
    for side, nm in ((-1, "kb_left"), (1, "kb_right")):
        pcb = prism(kb_outline(side), PCB_BOTTOM_Z, KB_PCB_T)
        ref[nm + "_pcb"] = pcb
        sw = None
        for x, y in kb_fp("Kailh", side):
            s = box(x - 7, x + 7, y - 7, y + 7, PCB_TOP_Z, DECK_H)  # switch body below plate level
            sw = s if sw is None else sw.union(s)
        ref[nm + "_switches"] = sw
    seat_z = DECK_H - PAD_PCB_OVL_T
    ref["pad"] = cyl(0, PAD_Y, seat_z, PAD_PCB_OVL_T, PAD_D).union(
        cyl(0, PAD_Y, seat_z - (PAD_TOTAL_T - PAD_PCB_OVL_T), PAD_TOTAL_T - PAD_PCB_OVL_T, PAD_COMPONENT_D))
    btn = None
    for sx in (-1, 1):
        bx = sx * BTN_PITCH / 2
        b = box(bx - 6.9, bx + 6.9, BTN_Y - 6.9, BTN_Y + 6.9, DECK_H - MX_PLATE_T - 5.0, DECK_H - MX_PLATE_T)
        btn = b if btn is None else btn.union(b)
    ref["mx_buttons_below_plate"] = btn
    x0, y0 = pi_to_deck(0, PI_W)
    pi = box(x0, x0 + PI_L, y0, y0 + PI_W, PI_Z0, PI_Z0 + PI_T)
    for name, edge, pos, w, h, prot in PI_PORTS:
        if edge == "right":
            _, y = pi_to_deck(0, pos)
            pi = pi.union(box(PI_X0 + PI_L - 20, PI_X0 + PI_L + prot, y - w / 2, y + w / 2, PI_Z0 + PI_T, PI_Z0 + PI_T + h))
        else:
            x, _ = pi_to_deck(pos, 0)
            pi = pi.union(box(x - w / 2, x + w / 2, PI_Y_REAR - 8, PI_Y_REAR + prot, PI_Z0 + PI_T, PI_Z0 + PI_T + h))
    gx0, gy = pi_to_deck(7.1, PI_W - 3.5)
    pi = pi.union(box(gx0, gx0 + 51, gy - 2.6, gy + 2.6, PI_Z0 + PI_T, PI_Z0 + PI_T + PI_GPIO_H))
    ref["pi4"] = pi
    ref["hub"] = box(HUB_X0, HUB_X0 + HUB_L, HUB_Y_MID - HUB_W / 2, HUB_Y_MID + HUB_W / 2,
                     SPINE_FLOOR_T + HUB_STANDOFF_H, SPINE_FLOOR_T + HUB_STANDOFF_H + 4.8)
    ref["pointer_mcu"] = box(PMCU_X_MID - PMCU_L / 2, PMCU_X_MID + PMCU_L / 2, PMCU_Y_MID - PMCU_W / 2,
                             PMCU_Y_MID + PMCU_W / 2, SPINE_FLOOR_T, SPINE_FLOOR_T + 3.5)
    lens = box(LENS_X0, LENS_X0 + LENS_W, LENS_Y0, LENS_Y0 + LENS_H, -HOUSING_FRONT_T - DISP_T, -HOUSING_FRONT_T)
    ax0, ax1, ay0, ay1, ad = ADAPTER_ENV
    adapter = box(LENS_X0 + ax0, LENS_X0 + ax1, LENS_Y0 + ay0, LENS_Y0 + ay1,
                  -HOUSING_FRONT_T - DISP_T - ad, -HOUSING_FRONT_T - DISP_T)
    ref["display_local"] = lens
    ref["display_adapter_local"] = adapter
    return ref
