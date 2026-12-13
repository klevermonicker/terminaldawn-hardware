"""Terminal Dawn (hand-wired slim layout) - shared parameters, keyboard layout and helpers (CadQuery).

The case is three blocks:

    deck   - a thin hand-wired keyboard: 36 MX switches clipped into a printed plate, the Cirque pad between the
             halves, the keyboard RP2040 underneath. Nothing else sits under the keys.
    block  - the rear block behind the deck: 12 upright 18650s + the power boards (left), the media drawer
             (centre, pulls toward you over the keys) and the Pi 4 (right). Side I/O on the right wall.
    lid    - the 10.1" HDMI screen (and a microSD rack above it), on two friction hinges at the block's front corners.

World frame: X = right, Y = away from the user, Z = up. Deck front edge at Y = 0, case underside at Z = 0
(the TPU feet stand FOOT_H - FOOT_RECESS below it).

Every dimension is a named variable in a PARAMETERS block. CONFIRMED values were read from the source named next
to them; CONFIRM values are assumptions to check against the real part (see cad/README.md).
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
FIT_CLR = 0.3               # general sliding clearance per side
PRESS_CLR = 0.1
TOL_KEY = 0.2               # tongue-and-groove clearance per side

# --- Fasteners ---------------------------------------------------------------
M2_INSERT_D, M2_INSERT_L = 3.2, 3.5
M25_INSERT_D, M25_INSERT_L = 3.6, 4.0
M3_INSERT_D, M3_INSERT_L = 4.2, 4.5
M3_CLEAR_D = 3.4
M3_HEAD_D = 6.2
M3_CSK_DEPTH = 1.8
M6_CLEAR_D = 6.4            # lid hinge bolt
FOOT_D, FOOT_H, FOOT_RECESS = 14.0, 5.0, 1.0

# --- Keyboard: Cheapino v2 geometry (github.com/tompi/cheapino @ e4bc9a9), hand-wired --------------
KB_DATA = os.path.join(os.path.dirname(__file__), "data", "cheapino_v2_pcb.json")
KEY_PITCH = 19.0            # CONFIRMED from the KiCad switch footprints (69.012 -> 88.011 ...)
KEYCAP = 18.2               # keycap footprint (1u MX caps are 18.0-18.4)
KEYCAP_CLR = 0.4            # cap edge -> anything around it
KB_GAP = 8.0                # between the two thumb-tip keycap corners (halves straight, no splay)
KB_SIDE_MARGIN = 7.0        # outer keycap edge -> deck side
KB_FRONT_MARGIN = 6.0       # front keycap edge -> deck front edge
DECK_RIM_T, DECK_RIM_H = 3.0, 4.0   # the panel base's lip round the deck front + sides: the keys sit sunk in it
KB_REAR_MARGIN = 5.0        # rear keycap edge -> block front face

# --- MX switches in a printed plate ---------------------------------------------
MX_CUTOUT = 14.0
MX_CLIP_T = 1.5             # the clips need a 1.5 mm plate at the cutout edge
PLATE_T = 3.0               # plate thickness elsewhere (stiffer); relieved to 1.5 under the clips
MX_CLIP_RELIEF = (6.0, 0.8)     # clip relief under the plate: width (along the clip edge), extra depth per side
MX_BELOW = 8.3              # switch body + pins below the plate top. CONFIRMED (MX datasheet 5.0 + 3.3)
WIRING_CLR = 3.5            # diodes on the pins + row/column wire under the switches
MX_STEM_TOP = 11.6          # plate top -> stem top (unpressed)
MX_TRAVEL = 4.0
KEYCAP_TOP = 18.0           # plate top -> keycap top (OEM/Cherry profile row 1-3 ~ 17-19). CONFIRM on your caps
KEYCAP_BOTTOM = 6.0         # plate top -> keycap skirt bottom (unpressed)

# --- Deck shell -----------------------------------------------------------------
DECK_FLOOR_T = 2.5
DECK_WALL = 2.5
DECK_CHAMFER = 4.0          # top edge
DECK_SEAM_X = None          # set below: a column gap of the left half (no cutout crossed)
FLOOR_SEAM_X = None         # mirrored: floor plates are split on the other side, so they bridge the plate seam

# --- Pointer: Cirque TM035035-2024-002 (on the keyboard RP2040's I2C bus) ---------------------
PAD_D = 35.0                # CONFIRMED Cirque spec 35.00 +/-0.25
PAD_PCB_OVL_T = 1.15
PAD_TOTAL_T = 5.17          # CONFIRMED drawing 02-001070-00
PAD_COMPONENT_D = 24.0
PAD_FFC_ANGLE = 90.0        # J1 FFC connector direction (deg, 0 = +X): toward the MCU behind it. CONFIRM
PAD_FFC_NOTCH_W = 14.0
PAD_CLR = 0.25
PAD_SEAT_W = 1.5
PAD_WIRE_DEPTH = 3.0
PAD_METAL_KEEPOUT = 8.0
BEZEL_OVERLAP = 1.0
BEZEL_OD = 46.0
BEZEL_H = 2.4
BEZEL_CHAMFER = 1.6
BEZEL_SPOKES = 12
BEZEL_SPOKE_W = 1.2
DIFFUSER_R_IN, DIFFUSER_R_OUT = 19.0, 21.5
LED_CH_DEPTH = 4.0
BEZEL_KEY_ARC, BEZEL_KEY_L = 7.0, 2.0
BEZEL_KEY_ANGLES = (15.0, 135.0, 255.0)
PAD_BOSS_R = 26.0           # solid boss under the plate that carries the pad seat + LED channel

# --- Keyboard MCU: RP2040-Zero (QMK; matrix + Cirque on I2C) -----------------------------------
KMCU = (23.5, 18.0, 1.0)    # L x W x PCB T. CONFIRMED Waveshare RP2040-Zero
KMCU_H = 4.5                # incl. USB-C receptacle
KMCU_CRADLE_H = 3.0

# --- Display: 10.1inch HDMI Display-H, 1024x600 IPS, HDMI video + USB touch, built-in speakers ---------------------
# From the maker's drawing (user supplied): module 236.00 x 145.57, active 222.72 x 125.28, depth 10.0 (panel + back
# plate) / 14.0 / 16.7 (board) / 20.2 (speakers). Corner holes 225.99 x 135.57 apart (5.0 in from each edge); Pi
# standoffs 58 x 49 on the back. HDMI, touch micro-USB, power micro-USB and earphone on one short edge (the right,
# seen from the front); the thick bezel is along the bottom.
LENS_W, LENS_H = 236.0, 145.57
AA_W, AA_H = 222.72, 125.28
AA_LEFT = (LENS_W - AA_W) / 2
AA_TOP = 5.5                # CONFIRM: active area sits high (thick bezel along the bottom, scaled off the drawing)
DISP_T = 10.0
DISP_MASS = 650.0           # g. CONFIRM (not on the drawing)
DISP_HOLES = ((5.0, 5.0), (231.0, 5.0), (5.0, 140.57), (231.0, 140.57))    # from the module's bottom-left, front view
DISP_HOLE_CLEAR_D = 2.9     # M2.5. CONFIRM thread
EDGE_PLUG_L = 6.0           # slim flat-ribbon micro-USB adapters (touch, power) in the right-edge ports. CONFIRM
# behind the back plate (x0, x1, y0, y1 from the module's bottom-left in front view, depth behind the plate);
# scaled off the back drawing (mirrored). CONFIRM
ADAPTER_ENVS = ((176.0, 216.5, 103.5, 131.5, 10.7),     # speaker
                (19.5, 60.0, 103.5, 131.5, 10.7),       # speaker
                (56.0, 186.0, 11.0, 84.0, 7.2),         # driver board
                (100.0, 122.0, 83.5, 112.0, 11.0),      # centre HDMI plug (slim / FPC adapter)
                (222.0, 236.0, 20.0, 84.0, 7.0),        # edge ports
                (0.0, 13.0, 46.0, 63.0, 6.5),           # backlight / volume knob
                (236.0, 236.0 + EDGE_PLUG_L, 20.0, 84.0, 10.0))   # plugs in the edge ports
LENS_CLR = 0.3
WINDOW_MARGIN = 1.5       # the active-area position is scaled off a drawing: show a little black bezel

# --- Raspberry Pi 4 (official mechanical drawing) ---------------------------
PI_L, PI_W, PI_T = 85.0, 56.0, 1.4      # CONFIRMED
PI_HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))  # CONFIRMED 58 x 49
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
PI_GPIO_H = 8.5

# --- Overall ----------------------------------------------------------------------
SCREEN_TILT = 15.0          # degrees back from vertical (friction hinges hold 0 .. ~30)

# =============================================================================
# HELPERS
# =============================================================================


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0))


def ycyl(x, y0, z, length, d):
    """Cylinder along +Y."""
    return cyl(0, 0, 0, length, d).rotate((0, 0, 0), (1, 0, 0), -90).translate((x, y0, z))


def xcyl(x0, y, z, length, d):
    """Cylinder along +X."""
    return cyl(0, 0, 0, length, d).rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, y, z))


def prism(pts, z0, h):
    return cq.Workplane("XY").polyline(pts).close().extrude(h).translate((0, 0, z0))


def chamfered_box(x0, x1, y0, y1, z0, z1, c_vert=0.0, c_top=0.0):
    b = box(x0, x1, y0, y1, z0, z1)
    if c_vert:
        b = b.edges("|Z").chamfer(c_vert)
    if c_top:
        b = b.faces(">Z").edges().chamfer(c_top)
    return b


def union_all(shapes):
    out = None
    for s in shapes:
        out = s if out is None else out.union(s)
    return out


def rot_rect(x, y, w, h, ang, z0, z1):
    """w x h rectangle centred at (x, y), rotated by ang (deg, CCW), extruded z0..z1."""
    r = cq.Workplane("XY").rect(w, h).extrude(z1 - z0)
    return r.rotate((0, 0, 0), (0, 0, 1), ang).translate((x, y, z0))


def csk(shape, x, y, z_top, depth=10.0):
    """M3 countersunk clearance hole from the top face at z_top."""
    shape = shape.cut(cyl(x, y, z_top - depth, depth + 1, M3_CLEAR_D))
    return shape.cut(cq.Workplane("XY").circle(M3_CLEAR_D / 2).workplane(offset=M3_CSK_DEPTH)
                     .circle(M3_HEAD_D / 2).loft().translate((x, y, z_top - M3_CSK_DEPTH + 0.01)))


def csk_down(shape, x, y, z_bot, depth=10.0):
    """M3 countersunk clearance hole from the bottom face at z_bot."""
    shape = shape.cut(cyl(x, y, z_bot - 1, depth + 1, M3_CLEAR_D))
    return shape.cut(cq.Workplane("XY").circle(M3_HEAD_D / 2).workplane(offset=M3_CSK_DEPTH)
                     .circle(M3_CLEAR_D / 2).loft().translate((x, y, z_bot - 0.01)))


def rails(x0, x1, y_face, normal, z0, z1, t=1.6, standoff=3.0, slot=1.9, arm=2.5, board_t=1.6):
    """Two vertical slotted rails on a wall face so a board slides down between them (no screws, no rattle).

    The wall face is the plane Y = y_face; normal = +1/-1 is the direction into the bay. The board spans
    X = x0..x1 and its back face sits `standoff` off the wall. Rails stop at z1, a floor stop sits at z0."""
    out = []
    for xe, sx in ((x0, -1), (x1, 1)):
        xa, xb = sorted((xe - sx * arm, xe + sx * (t + 0.3)))
        ya, yb = sorted((y_face, y_face + normal * (standoff + board_t + slot + t)))
        r = box(xa, xb, ya, yb, z0 - 2.0, z1)
        sa, sb = sorted((y_face + normal * standoff - normal * 0.15, y_face + normal * (standoff + board_t + 0.15)))
        r = r.cut(box(min(xe - sx * arm - sx, xe + sx * 1.0), max(xe - sx * arm - sx, xe + sx * 1.0), sa, sb, z0, z1 + 1))
        out.append(r)
    return union_all(out)


def rails_x(y0, y1, x_face, normal, z0, z1, t=1.6, standoff=3.0, slot=1.9, arm=2.5, board_t=1.6):
    """rails() on a wall face X = x_face (board spans Y = y0..y1)."""
    out = []
    for ye, sy in ((y0, -1), (y1, 1)):
        ya, yb = sorted((ye - sy * arm, ye + sy * (t + 0.3)))
        xa, xb = sorted((x_face, x_face + normal * (standoff + board_t + slot + t)))
        r = box(xa, xb, ya, yb, z0 - 2.0, z1)
        sa, sb = sorted((x_face + normal * standoff - normal * 0.15, x_face + normal * (standoff + board_t + 0.15)))
        r = r.cut(box(sa, sb, min(ye - sy * arm - sy, ye + sy * 1.0), max(ye - sy * arm - sy, ye + sy * 1.0), z0, z1 + 1))
        out.append(r)
    return union_all(out)


def floor_cradle(x0, y0, L, W, z_floor, standoff, t=1.6, arm=6.0, lip=3.0):
    """Corner Ls + standoff pads for a board lying on a floor (secure with foam tape / a tie)."""
    out, g = [], 0.4
    for cx, sx in ((x0 - g, -1), (x0 + L + g, 1)):
        for cy, sy in ((y0 - g, -1), (y0 + W + g, 1)):
            a = box(min(cx, cx + sx * t), max(cx, cx + sx * t), min(cy - sy * arm, cy + sy * t),
                    max(cy - sy * arm, cy + sy * t), z_floor - 0.01, z_floor + standoff + lip)
            b = box(min(cx - sx * arm, cx + sx * t), max(cx - sx * arm, cx + sx * t),
                    min(cy, cy + sy * t), max(cy, cy + sy * t), z_floor - 0.01, z_floor + standoff + lip)
            pad = box(min(cx, cx - sx * 4), max(cx, cx - sx * 4), min(cy, cy - sy * 4), max(cy, cy - sy * 4),
                      z_floor - 0.01, z_floor + standoff)
            out += [a, b, pad]
    return union_all(out)


def foot():
    f = cq.Workplane("XY").polygon(8, FOOT_D / math.cos(math.radians(22.5))).extrude(FOOT_H)
    return f.faces("<Z").edges().chamfer(1.0)


FOOT_RECESS_D = FOOT_D / math.cos(math.radians(22.5)) + 2 * FIT_CLR


# =============================================================================
# KEYBOARD LAYOUT (Cheapino switch positions, two straight halves, no PCB)
# =============================================================================

with open(KB_DATA) as fh:
    _kb = json.load(fh)
_SW_K = [(f["x"], f["y"], f["rot"]) for f in _kb["footprints"] if "Kailh" in f["name"]]


def _cap_corners_k(x, y, r, h=KEYCAP / 2):
    """Keycap corners in KiCad coordinates (y down; KiCad rot -10 tilts the key's x axis toward +y)."""
    a = math.radians(-r)
    return [(x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
            for dx, dy in ((-h, -h), (h, -h), (h, h), (-h, h))]


_ALLC = [p for s in _SW_K for p in _cap_corners_k(*s)]
KB_TIP_X = max(p[0] for p in _ALLC)          # inner-most keycap corner (thumb tip)
KB_FRONT_K = max(p[1] for p in _ALLC)        # front-most keycap corner (KiCad y grows toward the user)
KB_BACK_K = min(p[1] for p in _ALLC)
KB_OUTER_K = min(p[0] for p in _ALLC)


def k2d(x, y, side):
    """KiCad -> deck coordinates. side = -1 (left half) or +1 (right half, mirrored)."""
    X = (x - KB_TIP_X) - KB_GAP / 2
    Y = KB_FRONT_MARGIN + (KB_FRONT_K - y)
    return (-X if side > 0 else X), Y


def switches(side=None):
    """[(x, y, rot_deg)] of every switch centre in deck coordinates."""
    out = []
    for s in ((-1, 1) if side is None else (side,)):
        for x, y, r in _SW_K:
            X, Y = k2d(x, y, s)
            out.append((X, Y, r if s < 0 else -r))
    return out


HALF_W = (KB_TIP_X - KB_OUTER_K) + KB_GAP / 2 + KB_SIDE_MARGIN   # deck / block half width
DECK_D = KB_FRONT_MARGIN + (KB_FRONT_K - KB_BACK_K) + KB_REAR_MARGIN

# --- overall plan (Y): deck | console strip | rear block; the panel base runs under all three --------
CONSOLE_D = 69.0            # sloped console strip between the keys and the block (2" drivers, e-ink, buttons)
BLOCK_D = 120.0
BLOCK_Y0 = DECK_D + CONSOLE_D
TOTAL_D = BLOCK_Y0 + BLOCK_D
BAY_H = 8.0                 # panel base under everything: Z = -BAY_H .. 0
PANEL_SLOT_L = 228.0        # 222 mm panels + the detent ridge at the mouth
PANEL_SLOT_Y0 = TOTAL_D - PANEL_SLOT_L      # slots open at the back
TABLE_Z = -(BAY_H + FOOT_H - FOOT_RECESS)

# --- console strip profile (shared with the block: the door's bottom tongue runs in its back edge) ------------
CONSOLE_SLOPE = 35.0        # deg from horizontal; the 2" drivers face along its normal (55 deg up, toward you)
CONSOLE_BACK_FLAT = 6.0     # flat strip along the back edge (door groove)
CONSOLE_FRONT_Z = None      # set below: flush with the deck surface
CONSOLE_BACK_Z = None
KB_INNER_COL_X = min(abs(k2d(x + KEYCAP / 2, y, -1)[0]) for x, y, r in _SW_K if r == 0 and y < 112)


def _column_gaps():
    """X positions (left half, deck coords) midway between adjacent straight columns."""
    xs = sorted({round(x, 3) for x, y, r in _SW_K if r == 0})
    return [k2d((a + b) / 2, 0, -1)[0] for a, b in zip(xs, xs[1:])]


def _gap_is_clear(xg, half=MX_CUTOUT / 2 + 1.5):
    for x, y, r in switches():
        c = rot_rect(x, y, MX_CUTOUT, MX_CUTOUT, r, 0, 1).val().BoundingBox()
        if c.xmin - 1.5 < xg < c.xmax + 1.5:
            return False
    return True


# plate seam: the column gap nearest the centre whose line crosses no switch cutout and leaves both pieces in
# the envelope
DECK_SEAM_X = max(g for g in _column_gaps() if _gap_is_clear(g) and HALF_W - g <= ENVELOPE)
FLOOR_SEAM_X = -DECK_SEAM_X

# heights (Z = case underside)
PLATE_TOP_Z = DECK_FLOOR_T + MX_BELOW + WIRING_CLR          # deck surface = plate top
PLATE_Z0 = PLATE_TOP_Z - PLATE_T
CONSOLE_FRONT_Z = PLATE_TOP_Z
CONSOLE_BACK_Z = CONSOLE_FRONT_Z + (CONSOLE_D - CONSOLE_BACK_FLAT) * math.tan(math.radians(CONSOLE_SLOPE))
KEYCAP_TOP_Z = PLATE_TOP_Z + KEYCAP_TOP


def keycap_envelope(clr=KEYCAP_CLR, z_top=KEYCAP_TOP_Z):
    """All keycaps (unpressed) as one solid, for clearance checks."""
    return union_all(rot_rect(x, y, KEYCAP + 2 * clr, KEYCAP + 2 * clr, r, PLATE_TOP_Z + KEYCAP_BOTTOM - 1.0, z_top)
                     for x, y, r in switches())


def pad_position():
    """Pad centre (X = 0): as far forward as the bezel can go while clearing every keycap by KEYCAP_CLR + 1."""
    caps = [rot_rect(x, y, KEYCAP, KEYCAP, r, 0, 1) for x, y, r in switches()]
    y = DECK_D - KB_REAR_MARGIN - BEZEL_OD / 2
    best = None
    while y > BEZEL_OD / 2:
        ring = cyl(0, y, 0, 1, BEZEL_OD + 2 * (KEYCAP_CLR + 1.0))
        if all(ring.intersect(c).val().Volume() < 1e-6 for c in caps):
            best = y
        elif best is not None:
            break
        y -= 1.0
    return best


PAD_Y = pad_position()
PAD_R = PAD_D / 2
BEZEL_R = BEZEL_OD / 2
