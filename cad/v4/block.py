"""Terminal Dawn (hand-wired slim layout) - rear block (CadQuery).

The block stands behind the console strip and carries everything that isn't the keyboard, the console or the screen:

    left bay   - 12 x 18650 standing upright in a 4 x 3 pocket grid (each in its own holder and pocket, pressed down by
                 its own TPU bumper under the left cover); the MPPT charger, BMS, 5 V boost and fuel gauge on rails on
                 the grid's front face
    middle bay - the media bay: a lift-out tray (12 USB sticks + 2 desiccant pockets; the microSDs live in the lid) on ledges, behind the sliding
                 door; the amp, USB hub and 12 V LED boost on the floor under it
    right bay  - the Pi 4 flat on the floor; the SD slot + 3 x USB-A in the front face (right of the bay) on a printed
                 port block; USB-C charging + 2 panel jacks in the right wall

Front face: one sliding door. Slid left it closes the media bay and leaves the ports open; slid right it opens the
bay and covers the ports (so nothing can be plugged in while you swap media). It runs in a groove along the console's
back edge and under a lip on the covers.

The screen lid's hinges sit on two square posts at the front corners (the covers are notched round them, so they lift
off without touching the lid). Two shell pieces split at SPLIT_X (left piece = left bay), two flat covers on top.

Same world frame as terminal_dawn.py: Y0 = console rear face, block underside (= panel base top) at Z = 0.
"""
import cadquery as cq

import deck as DK
import terminal_dawn as T
from terminal_dawn import box, cyl, union_all, xcyl, ycyl

# =============================================================================
# PARAMETERS
# =============================================================================

BLK_D = T.BLOCK_D
BAY_H = 36.0                # media bay opening height (3 rows of sticks)
COVER_T = 3.0
WALL = 3.0
FLOOR = 4.0
CORNER_CHAMFER = 6.0        # rear vertical corners
SPLIT_X = -46.0             # left piece = left bay
PART_L = (-48.5, -46.0)     # left piece's right wall
PART_ML = (-46.0, -44.0)    # right piece's left wall (middle bay side)
PART_R = (44.0, 46.5)       # middle / right bay partition
BOSS_D = 8.0
JOIN_SCREWS = ((T.BLOCK_Y0 + 16.0, 20.0), (T.BLOCK_Y0 + 34.0, 40.0))   # (Y, Z) M3 through the split walls

# --- cells: 12 x 18650 upright, 4 (X) x 3 (Y), each in a single-cell holder -------------------
CELL_D, CELL_L = 18.6, 65.2
HOLDER_L, HOLDER_W, HOLDER_H = 76.5, 20.7, 19.8   # length (vertical here), width, base + cell. CONFIRM your holders
HOLDER_CLR = 0.3
POCKET_WALL = 1.2
GRID_NX, GRID_NY = 4, 3
GRID_WALL_H = 60.0
FLOOR_CHANNEL = (8.0, 2.5)
BUMPER = (10.0, 12.0)
BUMPER_TONGUE = 1.2
BUMPER_SQUEEZE = 0.6
CELL_WH = 3.6 * 3.45

# --- boards (CONFIRM against the boards you buy) ---------------------------------------------
GRID_BOARDS = {             # rails on the cell grid's front face: x0, z0, length X, height Z, component height
    "mppt": (-140.0, 7.0, 50.0, 40.0, 16.0),
    "bms": (-84.0, 7.0, 20.0, 40.0, 6.0),
    "boost": (-110.0, 50.0, 45.0, 30.0, 14.0),     # PWR button -> its EN pin
    "fuel_gauge": (-140.0, 55.0, 25.4, 20.3, 9.0),
}
FLOOR_BOARDS = {            # floor cradles: x0, y0 (from Y0), length X, width Y, height incl. standoff, standoff
    "amp": (-40.0, 52.0, 40.0, 30.0, 14.0, 3.0),          # AUD button -> its shutdown pin
    "hub": (5.0, 24.0, 30.5, 20.3, 9.0, 4.0),
    "led_boost": (8.0, 62.0, 22.0, 17.0, 7.0, 2.0),       # 5 -> 12 V for the button LED rings
}
BACK_BOARDS = {             # rails on the right bay's back wall
    "bq24074": (58.0, 36.0, 33.0, 26.0, 9.0),
}

# --- media bay + tray -----------------------------------------------------------------------------
BAY_Z0 = round(T.CONSOLE_BACK_Z + 2.1)   # opening in the front wall, just above the console's back edge
BAY_Z1 = BAY_Z0 + BAY_H
TRAY_CLR = 0.4
TRAY_WALL, TRAY_FLOOR = 1.6, 1.6
LEDGE = (2.5, 3.0)
STICK_PITCH, STICKS_PER_ROW, STICK_ROWS = 20.5, 4, 3
STICK_PLUG = (12.0, 4.5, 12.0)
STICK_BODY = (20.0, 56.0, 9.5)
STICK_ROW_DZ = (6.0, 17.0, 28.0)    # socket centres above the tray floor
SOCKET_BLOCK_D = 14.0
SOCKET_CLR = 0.15
SD_CARD = (11.0, 15.0, 0.76)   # microSD (stored in the lid's rack)
DESICCANT_W = 30.0

# --- sliding door -----------------------------------------------------------------------------------
DOOR_W = 94.0
DOOR_T = 3.0
DOOR_GAP = 0.4              # door back -> block face
DOOR_TRAVEL = 92.0          # closed (bay shut, ports open) at X = 0; open at X = +DOOR_TRAVEL (clears the bay)
DOOR_GROOVE_D = 3.0         # groove depth in the console's back strip
DOOR_Z0 = T.CONSOLE_BACK_Z - DOOR_GROOVE_D + 0.3   # bottom tongue rides in the console's groove
DOOR_TONGUE = (2.4, 3.0)    # tongues: thickness (Y), height
MAGNET = (6.2, 2.2)         # 6 x 2 mm disc magnets: pocket dia, depth
LIP = (5.0, 2.5)            # covers' front lip over the door top: reach (Y), drop (Z)

# --- front ports (right of the bay, covered by the door when it's open) ---------------------------------
USB_XS = (61.0, 82.0, 103.0)        # 3 x USB-A extension-lead female ends, in a row
USB_Z = BAY_Z0 + 16.0
USB_CUT = (15.0, 7.5)
USB_FEMALE = (16.5, 9.0, 30.0)      # width, height, length inward. CONFIRM
PORT_BLOCK = (49.0, 112.9, USB_Z - 9.0, USB_Z + 13.0)   # x0, x1, z0, z1 (depth = USB_FEMALE length)
SD_X = 82.0
SD_READER = (28.0, 28.0, 5.0)       # USB SD reader: width (X), length inward (Y), height. CONFIRM
SD_CUT = (27.0, 3.6)
SD_SLOT_DZ = 3.0
STICK_OUT = 60.0                    # how far a plugged stick sticks out of the face (for clearance checks)

# --- right wall: USB-C charging + panel jacks ---------------------------------------------------------
USBC_PANEL = (87.4, 68.0, 12.0, 7.0, (14.0, 26.0))  # y (from Y0), z, cut w, cut h, body (w/h, length in). CONFIRM
PANEL_JACK_YZ = ((74.4, 44.0), (100.4, 44.0))       # y (from Y0), z
PANEL_JACK_D, PANEL_JACK_BODY = 8.2, (12.0, 16.0)

# --- lid hinges: gate towers at the front corners (outboard of the lid) ---------------------------------
HINGE_X = 120.5             # lid lug centre
HINGE_LUG_T = 10.0
CHEEK_R = 8.0               # lid-lug radius round the axis
WASHER_GAP = 2.0            # Belleville + PTFE stack between the lug and the tower
TOWER_X0 = HINGE_X + HINGE_LUG_T / 2 + WASHER_GAP     # tower inner face (just outside the 254 mm lid)
TOWER_D_BOT, TOWER_D_TOP = 24.0, 18.0                 # depth along Y: battered toward the top
TOWER_ABOVE_AXIS = 14.0
SADDLE_BASE_T = 5.0         # (kept for the axis height)
HINGE_AXIS_H = 15.0         # axis above the block top + 5: high enough for the lid to sweep over the covers
M6_HEAD = (10.5, 6.0)       # socket head: counterbore dia, depth

# --- Pi 4 -------------------------------------------------------------------------------------------
PI_REAR_CLR = 18.0
PI_END_CLR = 24.0
PI_STANDOFF_H = 5.0

VENT_W, VENT_PITCH = 2.5, 5.5
COVER_SPLIT = 30.0          # fixed front strip (door lip, post notches) | lift-off hatch behind it
HATCH_LAP = 6.0
DSI_SLOT_X = (92.0, 110.0)  # lid leads (HDMI ribbon, touch + power USB), right front of the right cover

# =============================================================================
# DERIVED
# =============================================================================

W = T.HALF_W
Y0 = T.BLOCK_Y0
BLK_TOP = BAY_Z1 + 0.5 + LIP[1] + COVER_T    # cover top
Y1 = Y0 + BLK_D
WALL_TOP = BLK_TOP - COVER_T
IX0, IX1 = -W + WALL, W - WALL
IY0, IY1 = Y0 + WALL, Y1 - WALL

POCKET_X = HOLDER_W + 2 * HOLDER_CLR
POCKET_Y = HOLDER_H + 2 * HOLDER_CLR
GRID_W = GRID_NX * POCKET_X + (GRID_NX + 1) * POCKET_WALL
GRID_DY = GRID_NY * POCKET_Y + (GRID_NY + 1) * POCKET_WALL
GRID_X0 = IX0 + ((PART_L[0] - IX0) - GRID_W) / 2
GRID_Y1 = IY1 - BOSS_D
GRID_Y0 = GRID_Y1 - GRID_DY
HOLDER_TOP = FLOOR + HOLDER_L
BUMPER_H = WALL_TOP - HOLDER_TOP + BUMPER_SQUEEZE

TRAY_X = PART_R[0] - TRAY_CLR
TRAY_Z0 = BAY_Z0 + TRAY_CLR
TRAY_Z1 = BAY_Z1 - TRAY_CLR
TRAY_Y1 = IY1 - BOSS_D - 1.0

PI_REAR_X = IX1 - PI_REAR_CLR
PI_Y_END = IY1 - PI_END_CLR
PI_Y0 = PI_Y_END - T.PI_L
PI_Z0 = FLOOR + PI_STANDOFF_H

AXIS_Y = IY0 + 8.0
TOWER_TOP = BLK_TOP + SADDLE_BASE_T + HINGE_AXIS_H + TOWER_ABOVE_AXIS
AXIS_Z = BLK_TOP + SADDLE_BASE_T + HINGE_AXIS_H
DSI_SLOT_Y = (IY0 + 2.0, IY0 + 9.0)


def pi_to_world(px, py):
    """Pi drawing coords (px along the long edge from the SD end, py up from the rear-port edge) -> world X, Y."""
    return PI_REAR_X - py, PI_Y0 + px


def cell_centres():
    out = []
    for i in range(GRID_NX):
        for j in range(GRID_NY):
            out.append((GRID_X0 + POCKET_WALL + POCKET_X / 2 + i * (POCKET_X + POCKET_WALL),
                        GRID_Y0 + POCKET_WALL + POCKET_Y / 2 + j * (POCKET_Y + POCKET_WALL)))
    return out


def cover_screws(piece):
    """Cover screws: full-height columns merged with the walls (the corner ones also take a panel-base screw below)."""
    fb, bb = IY0 + BOSS_D / 2 - 1.0, IY1 - BOSS_D / 2 + 1.0
    if piece == "left":
        return [(IX0 + BOSS_D / 2 - 1.0, fb), (IX0 + BOSS_D / 2 - 1.0, bb), (PART_L[0] - BOSS_D / 2 + 1.0, fb),
                (PART_L[0] - BOSS_D / 2 + 1.0, bb)]
    return [(IX1 - BOSS_D / 2 + 1.0, fb), (IX1 - BOSS_D / 2 + 1.0, bb), (-30.0, bb), (30.0, bb),
            (PART_R[1] + BOSS_D / 2 - 1.0, bb), (48.0, fb)]


def base_screws():
    """Panel base -> block: up into the corner columns and two floor bosses on the centre line."""
    corners = [cover_screws("left")[0], cover_screws("left")[1], cover_screws("right")[0], cover_screws("right")[1]]
    return corners + [(0.0, Y0 + 14.0), (0.0, TRAY_Y1 - 4.0)]


def door_x(state):
    return 0.0 if state == "closed" else DOOR_TRAVEL


# =============================================================================
# SHELL
# =============================================================================

def outer():
    b = box(-W, W, Y0, Y1, 0, WALL_TOP)
    b = b.edges("|Z and >Y").chamfer(CORNER_CHAMFER)
    return b.faces("<Z").edges().chamfer(1.2)


def shell_full():
    o = outer()
    sh = o.cut(box(IX0, IX1, IY0, IY1, FLOOR, WALL_TOP + 1))
    clip = box(IX0 - 0.01, IX1 + 0.01, IY0 - 0.01, IY1 + 0.01, 0, BLK_TOP)
    for a, b_ in (PART_L, PART_ML, PART_R):
        sh = sh.union(box(a, b_, IY0 - 0.01, IY1 + 0.01, FLOOR - 0.01, WALL_TOP))
    for piece in ("left", "right"):
        for x, y in cover_screws(piece):
            sh = sh.union(cyl(x, y, FLOOR - 0.01, WALL_TOP - FLOOR + 0.01, BOSS_D).intersect(clip))
            sh = sh.cut(cyl(x, y, WALL_TOP - T.M3_INSERT_L - 2.0, T.M3_INSERT_L + 2.1, T.M3_INSERT_D))
    sh = sh.union(cell_grid())
    sh = sh.union(tray_ledges())
    sh = sh.union(port_block())
    sh = sh.union(board_mounts())
    sh = sh.union(floor_bosses())
    sh = sh.union(join_bosses())
    return cuts(sh)


def cell_grid():
    g = box(GRID_X0, GRID_X0 + GRID_W, GRID_Y0, GRID_Y1, FLOOR - 0.01, FLOOR + GRID_WALL_H)
    for i in range(GRID_NX):
        for j in range(GRID_NY):
            x0 = GRID_X0 + POCKET_WALL + i * (POCKET_X + POCKET_WALL)
            y0 = GRID_Y0 + POCKET_WALL + j * (POCKET_Y + POCKET_WALL)
            g = g.cut(box(x0, x0 + POCKET_X, y0, y0 + POCKET_Y, FLOOR, FLOOR + GRID_WALL_H + 1))
    for j in range(GRID_NY):
        yc = GRID_Y0 + POCKET_WALL + POCKET_Y / 2 + j * (POCKET_Y + POCKET_WALL)
        g = g.cut(box(GRID_X0 - 1, GRID_X0 + GRID_W + 1, yc - 4.0, yc + 4.0, FLOOR + GRID_WALL_H - 8.0,
                      FLOOR + GRID_WALL_H + 1))
    return g


def tray_ledges():
    """Ledges on both middle-bay walls (45 deg chamfer underneath, so they print without support)."""
    out = []
    lw, lh = LEDGE
    z1 = BAY_Z0
    for xw, s in ((PART_ML[1], 1), (PART_R[0], -1)):
        prof = [(0.0, z1 - lh - lw), (0.0, z1), (s * lw, z1), (s * lw, z1 - lh)]
        out.append(cq.Workplane("XZ").polyline(prof).close().extrude(-(TRAY_Y1 - IY0))
                   .translate((xw, IY0, 0)))
    return union_all(out)


def port_block():
    """Printed block behind the front wall, right of the bay: three tunnels for the USB-A female ends, SD reader on top."""
    x0, x1, z0, z1 = PORT_BLOCK
    L = USB_FEMALE[2]
    b = box(x0, x1, IY0 - 0.01, IY0 + L, z0, z1)
    b = b.union(box(x0, x0 + 3.0, IY0 - 0.01, IY0 + L, FLOOR - 0.01, z0))       # left leg (clear of the Pi)
    wedge = (cq.Workplane("YZ").polyline([(IY0 - 0.01, z0 - L), (IY0 - 0.01, z0 + 0.01), (IY0 + L, z0 + 0.01)]).close()
             .extrude(x1 - x0).translate((x0, 0, 0)))                               # 45 deg underside, no support
    b = b.union(wedge)
    w, h = USB_FEMALE[0] + 0.4, USB_FEMALE[1] + 0.4
    for x in USB_XS:
        b = b.cut(box(x - w / 2, x + w / 2, IY0 - 1, IY0 + L + 1, USB_Z - h / 2, USB_Z + h / 2))
    return b


def board_mounts():
    out = []
    for name, (x0, z0, L, H, ch) in GRID_BOARDS.items():
        out.append(T.rails(x0, x0 + L, GRID_Y0, -1, z0, z0 + H + 2.0))
    for name, (x0, z0, L, H, ch) in BACK_BOARDS.items():
        out.append(T.rails(x0, x0 + L, IY1, -1, z0, z0 + H + 2.0))
    for name, (x0, y0, L, Wd, h, so) in FLOOR_BOARDS.items():
        out.append(T.floor_cradle(x0, Y0 + y0, L, Wd, FLOOR, so))
    for px, py in T.PI_HOLES:
        x, y = pi_to_world(px, py)
        out.append(cyl(x, y, FLOOR - 0.01, PI_STANDOFF_H + 0.01, 6.0))
    return union_all(out)


def floor_bosses():
    """Deck tongue screws + the panel base's centre-line screws (inserts from below)."""
    out = [cyl(x, Y0 + DK.UNDER_BLOCK / 2, FLOOR - 0.01, 6.0, BOSS_D) for x in DK.TONGUE_SCREWS_X]
    out += [cyl(x, y, FLOOR - 0.01, 6.0, BOSS_D) for x, y in base_screws()[4:]]
    return union_all(out)


def join_bosses():
    return union_all(box(PART_L[0] - 7.0, PART_L[0] + 0.01, y - BOSS_D / 2, y + BOSS_D / 2, FLOOR - 0.01, z + BOSS_D / 2)
                     for y, z in JOIN_SCREWS)


def cuts(sh):
    # floor: rebate for the deck floor tongue, its inserts, panel-base inserts, cell-row lead channels, vents
    sh = sh.cut(box(-W - 1, W + 1, Y0 - 1, Y0 + DK.UNDER_BLOCK + DK.FLOOR_CLR, -1, T.DECK_FLOOR_T + 0.05))
    for x in DK.TONGUE_SCREWS_X:
        sh = sh.cut(cyl(x, Y0 + DK.UNDER_BLOCK / 2, T.DECK_FLOOR_T, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    for x, y in base_screws():
        in_rebate = Y0 - 1 < y < Y0 + DK.UNDER_BLOCK + DK.FLOOR_CLR
        z0 = T.DECK_FLOOR_T if in_rebate else -0.01
        sh = sh.cut(cyl(x, y, z0, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    for px, py in T.PI_HOLES:
        x, y = pi_to_world(px, py)
        sh = sh.cut(cyl(x, y, PI_Z0 - T.M25_INSERT_L, T.M25_INSERT_L + 0.1, T.M25_INSERT_D))
    cw, cd = FLOOR_CHANNEL
    for j in range(GRID_NY):
        yc = GRID_Y0 + POCKET_WALL + POCKET_Y / 2 + j * (POCKET_Y + POCKET_WALL)
        sh = sh.cut(box(GRID_X0 + 0.5, GRID_X0 + GRID_W - 0.5, yc - cw / 2, yc + cw / 2, FLOOR - cd, FLOOR + 0.01))
    (ax, ay), (bx, by) = pi_to_world(T.PI_L - 8, T.PI_W - 8), pi_to_world(8, 8)
    px0, px1, py0, py1 = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
    x = px0
    while x + VENT_W <= px1:
        if all(abs(x - pi_to_world(a, b)[0]) > 5 for a, b in T.PI_HOLES):
            sh = sh.cut(box(x, x + VENT_W, py0 + 6, py1 - 6, -1, FLOOR + 0.5))
        x += VENT_PITCH
    # front wall: bay opening, ports, the console leads pass (hidden behind the console), door magnets
    sh = sh.cut(box(PART_ML[1], PART_R[0], Y0 - 1, IY0 + 1, BAY_Z0, BAY_Z1))
    for x in USB_XS:
        sh = sh.cut(box(x - USB_CUT[0] / 2, x + USB_CUT[0] / 2, Y0 - 1, IY0 + 1, USB_Z - USB_CUT[1] / 2,
                        USB_Z + USB_CUT[1] / 2))
    sd_z = PORT_BLOCK[3] + SD_SLOT_DZ
    sh = sh.cut(box(SD_X - SD_CUT[0] / 2, SD_X + SD_CUT[0] / 2, Y0 - 1, IY0 + 1, sd_z - SD_CUT[1] / 2, sd_z + SD_CUT[1] / 2))
    sh = sh.cut(box(-40.0, 40.0, Y0 - 1, IY0 + 1, FLOOR + 2.0, 38.0))
    for x, z in magnet_points_block():
        sh = sh.cut(ycyl(x, Y0 - 0.01, z, MAGNET[1] + 0.01, MAGNET[0]))
    # right wall: USB-C charge, panel jacks
    y, z, cw_, ch_, _ = USBC_PANEL
    sh = sh.cut(box(IX1 - 1, W + 1, Y0 + y - cw_ / 2, Y0 + y + cw_ / 2, z - ch_ / 2, z + ch_ / 2))
    for y, z in PANEL_JACK_YZ:
        sh = sh.cut(xcyl(IX1 - 1, Y0 + y, z, WALL + 2, PANEL_JACK_D))
    # split walls: join screws (heads in the middle bay, inserts in the left piece's bosses)
    for y, z in JOIN_SCREWS:
        sh = sh.cut(xcyl(PART_L[0] - 7.5, y, z, PART_ML[1] - PART_L[0] + 7.6, T.M3_CLEAR_D))
        sh = sh.cut(xcyl(PART_L[0] - 7.5, y, z, T.M3_INSERT_L + 0.5, T.M3_INSERT_D))
    # partition passes (low)
    sh = sh.cut(box(PART_R[0] - 1, PART_R[1] + 1, IY0 + 40.0, IY0 + 60.0, FLOOR + 1.0, FLOOR + 14.0))
    sh = sh.cut(box(PART_R[0] - 1, PART_R[1] + 1, IY1 - 30.0, IY1 - 10.0, FLOOR + 1.0, FLOOR + 14.0))
    sh = sh.cut(box(PART_L[0] - 1, PART_ML[1] + 1, IY0 + 12.0, IY0 + 28.0, FLOOR + 1.0, FLOOR + 14.0))
    return sh


def magnet_points_block():
    """Magnets in the block face that hold the door at both ends of its travel (door magnets sit opposite)."""
    zs = (DOOR_Z0 + 12.0, BAY_Z1 - 2.0)
    return [(x, z) for x in (-DOOR_W / 2 + 5.0, DOOR_TRAVEL + DOOR_W / 2 - 5.0) for z in zs]


def shell_parts():
    sh = shell_full()
    left = sh.intersect(box(-500, SPLIT_X, -10, 500, -10, 200))
    right = sh.intersect(box(SPLIT_X, 500, -10, 500, -10, 200))
    for y in (IY0 + 8.0, GRID_Y0 - 10.0):
        t = box(SPLIT_X - 8.0, SPLIT_X + 0.01, y - 4.0, y + 4.0, FLOOR - 1.5, FLOOR + 3.0)
        left = left.cut(box(SPLIT_X - 8.0 - T.TOL_KEY, SPLIT_X + 0.01, y - 4.0 - T.TOL_KEY, y + 4.0 + T.TOL_KEY,
                            FLOOR - 1.5, FLOOR + 3.0 + T.TOL_KEY))
        right = right.union(t)
    return {"block_left": left, "block_right": right}


# =============================================================================
# COVERS
# =============================================================================

def door_top_z():
    return BLK_TOP - LIP[1] - COVER_T + DOOR_TONGUE[1] - 0.5


ROOF_RIB = (12.0, 4.0, 2.0)  # pitch, width, height: dune-line ribs running front to back over the covers


def cover(piece, part="front"):
    """Covers with the ribbed roof: ribs only stand where the cover is solid underneath (they never bridge a slot or
    a vent), stop round every screw head and stay off the tower footprints."""
    c = _cover_raw(piece, part)
    pitch, rw, rh = ROOF_RIB
    ys = Y0 + COVER_SPLIT
    ry0, ry1 = (Y0 + 2.0, ys - HATCH_LAP - 1.0) if part == "front" else (ys + 1.0, Y1 - 2.0)   # off the lap step
    ribs = []
    x = -W + pitch / 2
    while x < W:
        ribs.append(box(x - rw / 2, x + rw / 2, ry0, ry1, BLK_TOP - 0.01, BLK_TOP + rh)
                    .edges("|Y and >Z").chamfer(0.8))
        x += pitch
    ribs = union_all(ribs)
    under = c.translate((0, 0, rh)).intersect(box(-500, 500, -500, 500, BLK_TOP, BLK_TOP + rh))
    ribs = ribs.intersect(under)
    full = [r for r in ribs.solids().vals() if r.BoundingBox().zlen > rh - 0.1]    # drop slivers over lower steps
    if not full:
        return c
    ribs = cq.Workplane("XY").newObject([cq.Compound.makeCompound(full)])
    for x_, y_ in cover_screws("left") + cover_screws("right"):
        ribs = ribs.cut(cyl(x_, y_, BLK_TOP - 1, rh + 2, 9.0))
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (TOWER_X0 - 1.0), sx * (W + 1)))
        ribs = ribs.cut(box(x0, x1, AXIS_Y - TOWER_D_BOT / 2 - 1.0, AXIS_Y + TOWER_D_BOT / 2 + 1.0, BLK_TOP - 1, BLK_TOP + rh + 1))
    return c.union(ribs) if ribs.solids().size() else c


def _cover_raw(piece, part="front"):
    """Covers: a fixed front strip (door lip, hinge-post notches) and a lift-off hatch behind it, per piece.

    The hatch's front lip rests on a step along the strip's back edge (half lap); with the lid closed it lifts
    straight off once its back screws are out."""
    x0, x1 = (-W, SPLIT_X - 0.15) if piece == "left" else (SPLIT_X + 0.15, W)
    ys = Y0 + COVER_SPLIT
    whole = box(x0, x1, Y0, Y1, WALL_TOP, BLK_TOP).intersect(
        box(-W, W, Y0, Y1, -1, 500).edges("|Z and >Y").chamfer(CORNER_CHAMFER))
    zm = WALL_TOP + COVER_T / 2
    step = box(-500, 500, ys - HATCH_LAP, ys + 0.25, zm, BLK_TOP + 0.01)     # hatch lip over the strip's step
    if part == "front":
        c = whole.intersect(box(-500, 500, Y0 - 50, ys, -500, 500))
        c = c.cut(box(-500, 500, ys - HATCH_LAP - 0.2, ys + 1, zm - 0.1, BLK_TOP + 1))
        lx0, lx1 = max(x0, -DOOR_W / 2 - 4.0), min(x1, DOOR_TRAVEL + DOOR_W / 2 + 4.0)
        if lx1 > lx0:
            r, d = LIP
            lipb = box(lx0, lx1, Y0 - r, Y0, WALL_TOP - d, BLK_TOP)
            c = c.union(lipb.edges("|X and <Y and >Z").chamfer(2.5))      # the closed lid rests just clear of it
            y1 = Y0 - DOOR_GAP
            c = c.cut(box(lx0 - 1, lx1 + 1, y1 - DOOR_TONGUE[0] - 0.3, y1 + 0.3, WALL_TOP - d - 1, door_top_z() + 0.3))
        for x, y in cover_screws(piece):
            if y < ys:
                c = T.csk(c, x, y, BLK_TOP)
        if piece == "right":
            c = c.cut(box(DSI_SLOT_X[0], DSI_SLOT_X[1], DSI_SLOT_Y[0], DSI_SLOT_Y[1], WALL_TOP - 1, BLK_TOP + 1))
        return c
    c = whole.intersect(box(-500, 500, ys + 0.2, Y1 + 50, -500, 500).union(step.translate((0, 0, 0))))
    c = c.cut(box(-500, 500, ys - HATCH_LAP - 1, ys - HATCH_LAP + 0.2, WALL_TOP - 1, BLK_TOP + 1))
    for x, y in cover_screws(piece):
        if y > ys:
            c = T.csk(c, x, y, BLK_TOP)
    if piece == "left":
        for cx, cy in cell_centres():
            bx, by = BUMPER
            c = c.cut(box(cx - bx / 2 - 0.1, cx + bx / 2 + 0.1, cy - by / 2 - 0.1, cy + by / 2 + 0.1,
                          WALL_TOP - 0.01, WALL_TOP + BUMPER_TONGUE))
        x = -136.0
        while x + VENT_W <= -60.0:
            c = c.cut(box(x, x + VENT_W, max(GRID_Y0 - 24.0, ys + 3.0), GRID_Y0 - 4.0, WALL_TOP - 1, BLK_TOP + 1))
            x += VENT_PITCH
    else:
        (ax, ay), (bx, by) = pi_to_world(T.PI_L - 6, T.PI_W - 6), pi_to_world(6, 6)
        x0_, x1_, y0_, y1_ = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
        x = x0_
        while x + VENT_W <= x1_:
            c = c.cut(box(x, x + VENT_W, max(y0_, ys + HATCH_LAP + 3.0), min(y1_, IY1 - BOSS_D - 3),
                          WALL_TOP - 1, BLK_TOP + 1))
            x += VENT_PITCH
    return c


def bumper():
    bx, by = BUMPER
    b = box(-bx / 2, bx / 2, -by / 2, by / 2, 0, BUMPER_H + BUMPER_TONGUE)
    return b.faces("<Z").edges().chamfer(0.8)


def bumpers_world():
    return union_all(bumper().translate((cx, cy, WALL_TOP - BUMPER_H)) for cx, cy in cell_centres())


# =============================================================================
# DOOR
# =============================================================================

def door(state="closed"):
    """Sliding door on the block face. Bottom tongue in the console's groove, top tongue under the covers' lip."""
    x = door_x(state)
    y1 = Y0 - DOOR_GAP
    y0 = y1 - DOOR_T
    tt, th = DOOR_TONGUE
    z1 = WALL_TOP - LIP[1] - 0.5
    d = box(x - DOOR_W / 2, x + DOOR_W / 2, y0, y1, DOOR_Z0 + th, z1).edges("|Y").chamfer(1.5)
    d = d.union(box(x - DOOR_W / 2 + 1, x + DOOR_W / 2 - 1, y1 - tt, y1, DOOR_Z0, DOOR_Z0 + th + 0.5))
    d = d.union(box(x - DOOR_W / 2 + 1, x + DOOR_W / 2 - 1, y1 - tt, y1, z1 - 0.5, door_top_z()))
    for sx in (-1, 1):              # finger grooves at both ends
        d = d.cut(box(x + sx * (DOOR_W / 2 - 9) - 2.5, x + sx * (DOOR_W / 2 - 9) + 2.5, y0 - 1, y0 + 1.2,
                      DOOR_Z0 + 12, z1 - 8))
    for mx, mz in magnet_points_door():
        d = d.cut(ycyl(x + mx, y1 - MAGNET[1], mz, MAGNET[1] + 0.01, MAGNET[0]))
    return d


def magnet_points_door():
    zs = (DOOR_Z0 + 12.0, BAY_Z1 - 2.0)
    return [(sx * (DOOR_W / 2 - 5.0), z) for sx in (-1, 1) for z in zs]


# =============================================================================
# MEDIA TRAY (lifts out through the bay opening)
# =============================================================================

def stick_x_centres():
    return [(k - (STICKS_PER_ROW - 1) / 2) * STICK_PITCH for k in range(STICKS_PER_ROW)]


def tray():
    x = TRAY_X
    z0, z1 = TRAY_Z0, TRAY_Z1
    y0 = Y0 + 0.3
    b = box(-x, x, y0, TRAY_Y1, z0, z1).cut(box(-x + TRAY_WALL, x - TRAY_WALL, y0 + TRAY_WALL, TRAY_Y1 - TRAY_WALL,
                                                 z0 + TRAY_FLOOR, z1 + 1))
    b = b.cut(box(-15, 15, y0 - 1, y0 + TRAY_WALL + 1, z1 - 8, z1 + 1))         # finger pull in the front wall
    fl = z0 + TRAY_FLOOR
    ry0 = y0 + TRAY_WALL
    for sx in (-1, 1):                  # desiccant pockets at both front corners, slotted toward the middle
        xo = sx * (x - TRAY_WALL)
        xi = xo - sx * DESICCANT_W
        a0, a1 = sorted((xi, xo))
        c0, c1 = (a0 + 1.2, a1 + 1.0) if sx > 0 else (a0 - 1.0, a1 - 1.2)     # open into the tray's side wall
        dp = box(a0, a1, ry0, ry0 + 32.0, fl - 0.01, fl + 16.0).cut(box(c0, c1, ry0 + 1.2, ry0 + 32.0 - 1.2, fl, fl + 17))
        for k in range(4):
            dp = dp.cut(box(xi - 1.5, xi + 1.5, ry0 + 5 + k * 6, ry0 + 7.5 + k * 6, fl + 3, fl + 13))
        b = b.union(dp)
    sb_y1 = TRAY_Y1 - TRAY_WALL
    sb_y0 = sb_y1 - SOCKET_BLOCK_D
    top = min(fl + STICK_ROW_DZ[-1] + STICK_BODY[2] / 2 + 1.5, z1)
    sb = box(-x + TRAY_WALL - 0.01, x - TRAY_WALL + 0.01, sb_y0, sb_y1 + 0.01, fl - 0.01, top)
    pw, pt, pl = STICK_PLUG
    for xc in stick_x_centres():
        for dz in STICK_ROW_DZ:
            zc = fl + dz
            sb = sb.cut(box(xc - pw / 2 - SOCKET_CLR, xc + pw / 2 + SOCKET_CLR, sb_y0 - 1, sb_y0 + pl,
                            zc - pt / 2 - SOCKET_CLR, zc + pt / 2 + SOCKET_CLR))
    return b.union(sb)


# =============================================================================
# GATE TOWERS (hinge cores; the flanks carry their outer faces)
# =============================================================================

def tower_profile():
    """YZ trapezoid of a tower, from the block top (the flank's part reaches down to the table)."""
    return [(AXIS_Y - TOWER_D_BOT / 2, BLK_TOP), (AXIS_Y + TOWER_D_BOT / 2, BLK_TOP),
            (AXIS_Y + TOWER_D_TOP / 2, TOWER_TOP), (AXIS_Y - TOWER_D_TOP / 2, TOWER_TOP)]


def tower_screw(sx):
    """The corner column's cover screw: a long M3 down through the tower core instead."""
    x, y = cover_screws("right")[0]
    return sx * x, y


def tower_core(sx):
    """Inner part of a gate tower: on the block top, from the lid's side out to the case side. The M6 hinge bolt
    runs through it (head in a counterbore in the leaning outer face); a long M3 goes down into the corner column."""
    import flank as F
    c = cq.Workplane("YZ").polyline(tower_profile()).close().extrude(W - TOWER_X0 + 0.01).translate((TOWER_X0, 0, 0))
    c = c.union(cq.Workplane("YZ").polyline(F.tower_outer()).close().extrude(F.T_BOT + 1).translate((W, 0, 0)))
    c = c.edges("|X and >Z").chamfer(2.0)
    c = F.lean_and_strata(c, z_from=F.top_z(AXIS_Y - TOWER_D_BOT / 2))
    c = c.cut(T.xcyl(TOWER_X0 - 1, AXIS_Y, AXIS_Z, 60, T.M6_CLEAR_D))
    hd, hdep = M6_HEAD
    xo = W + F.T_BOT - (AXIS_Z - F.Z0) * F.TAN_L          # the leaning outer face at the axis
    c = c.cut(T.xcyl(xo - hdep, AXIS_Y, AXIS_Z, 40, hd))
    x, y = tower_screw(1)
    c = c.cut(cyl(x, y, BLK_TOP - 1, 60, T.M3_CLEAR_D))
    c = c.cut(cyl(x, y, BLK_TOP + 8.0, 60, T.M3_HEAD_D + 0.6))      # deep counterbore: an M3 x 12 reaches the insert
    return c if sx > 0 else c.mirror("YZ")


def saddles_world():
    return union_all(tower_core(s) for s in (-1, 1))


# =============================================================================
# REFERENCE COMPONENTS
# =============================================================================

def ref_components():
    ref = {}
    hold, cells = [], []
    for cx, cy in cell_centres():
        hold.append(box(cx - HOLDER_W / 2, cx + HOLDER_W / 2, cy - HOLDER_H / 2, cy + HOLDER_H / 2, FLOOR, HOLDER_TOP))
        cells.append(cyl(cx, cy, FLOOR + (HOLDER_L - CELL_L) / 2, CELL_L, CELL_D))
    ref["holders"] = union_all(hold)
    ref["cells"] = union_all(cells)
    b = []
    for boards, yf in ((GRID_BOARDS, GRID_Y0), (BACK_BOARDS, IY1)):
        for name, (x0, z0, L, H, ch) in boards.items():
            r = box(x0, x0 + L, yf - 3.0 - 1.6, yf - 3.0, z0, z0 + H).union(
                box(x0 + 3.0, x0 + L - 3.0, yf - 3.0 - ch, yf - 3.0 - 1.6, z0, z0 + H))
            ref["board_" + name] = r
            b.append(r)
    for name, (x0, y0, L, Wd, h, so) in FLOOR_BOARDS.items():
        r = box(x0, x0 + L, Y0 + y0, Y0 + y0 + Wd, FLOOR + so, FLOOR + h)
        ref["board_" + name] = r
        b.append(r)
    ref["boards"] = union_all(b)
    x0, _ = pi_to_world(0, T.PI_W)
    pi = box(x0, x0 + T.PI_W, PI_Y0, PI_Y0 + T.PI_L, PI_Z0, PI_Z0 + T.PI_T)
    plugs = []
    for name, edge, pos, w, h, prot in T.PI_PORTS:
        z = PI_Z0 + T.PI_T
        if edge == "bottom":
            _, y = pi_to_world(pos, 0)
            pi = pi.union(box(PI_REAR_X - 8, PI_REAR_X + prot, y - w / 2, y + w / 2, z, z + h))
            if name in ("usbc", "audio"):
                plugs.append(box(PI_REAR_X + prot, IX1 - 0.5, y - 6.0, y + 6.0, z - 2.0, z + h + 6.0))
        else:
            x, _ = pi_to_world(0, pos)
            pi = pi.union(box(x - w / 2, x + w / 2, PI_Y_END - 20, PI_Y_END + prot, z, z + h))
            if name != "eth":
                plugs.append(box(x - 8.0, x + 8.0, PI_Y_END + prot, IY1 - 0.5, z, z + h + 3.0))
    gx, gy = pi_to_world(7.1, T.PI_W - 3.5)
    pi = pi.union(box(gx - 2.6, gx + 2.6, gy, gy + 51, PI_Z0 + T.PI_T, PI_Z0 + T.PI_T + T.PI_GPIO_H))
    ref["pi4"] = pi
    ref["pi_plugs"] = union_all(plugs)
    fl = TRAY_Z0 + TRAY_FLOOR
    sb_y0 = TRAY_Y1 - TRAY_WALL - SOCKET_BLOCK_D
    bw, bl, bt = STICK_BODY
    pw, pt, pl = STICK_PLUG
    st = []
    for xc in stick_x_centres():
        for dz in STICK_ROW_DZ:
            zc = fl + dz
            st.append(box(xc - bw / 2 + 0.25, xc + bw / 2 - 0.25, sb_y0 - bl, sb_y0 - 0.2, zc - bt / 2, zc + bt / 2)
                      .union(box(xc - pw / 2, xc + pw / 2, sb_y0 - 0.3, sb_y0 + pl - 0.5, zc - pt / 2, zc + pt / 2)))
    ref["sticks"] = union_all(st)
    usb = []
    w, h, L = USB_FEMALE
    for x in USB_XS:
        usb.append(box(x - w / 2, x + w / 2, IY0, IY0 + L, USB_Z - h / 2, USB_Z + h / 2))
        usb.append(box(x - 3.0, x + 3.0, IY0 + L, IY0 + L + 25.0, USB_Z - 2.5, USB_Z + 2.5))   # lead
    ref["usb_ports"] = union_all(usb)
    rw, rl, rh = SD_READER
    ref["sd_reader"] = box(SD_X - rw / 2, SD_X + rw / 2, IY0 + 0.5, IY0 + rl, PORT_BLOCK[3], PORT_BLOCK[3] + rh)
    ref["plugged"] = union_all([box(x - 10.0, x + 10.0, Y0 - STICK_OUT, Y0, USB_Z - 4.75, USB_Z + 4.75) for x in USB_XS]
                               + [box(SD_X - 12.0, SD_X + 12.0, Y0 - 14.0, Y0, PORT_BLOCK[3] + SD_SLOT_DZ - 1.1,
                                      PORT_BLOCK[3] + SD_SLOT_DZ + 1.1)])
    y, z, cw_, ch_, (bw_, bl_) = USBC_PANEL
    ref["usbc_panel"] = box(IX1 - bl_, IX1, Y0 + y - bw_ / 2, Y0 + y + bw_ / 2, z - bw_ / 2, z + bw_ / 2)
    ref["panel_jacks"] = union_all(xcyl(IX1 - PANEL_JACK_BODY[1], Y0 + y, z, PANEL_JACK_BODY[1], PANEL_JACK_BODY[0])
                                   for y, z in PANEL_JACK_YZ)
    return ref


def masses_g():
    cx = sum(c[0] for c in cell_centres()) / len(cell_centres())
    cy = sum(c[1] for c in cell_centres()) / len(cell_centres())
    return [
        (12 * 48 + 12 * 8, (cx, cy, FLOOR + HOLDER_L / 2)),
        (46, ((PI_REAR_X + PI_REAR_X - T.PI_W) / 2, (PI_Y0 + PI_Y_END) / 2, PI_Z0)),
        (120, (-95.0, GRID_Y0 - 12.0, 40.0)),
        (160, (0.0, Y0 + 55.0, TRAY_Z0 + 18.0)),
        (60, (0.0, Y0 + 40.0, 15.0)),
    ]
