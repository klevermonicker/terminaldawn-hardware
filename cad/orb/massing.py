"""Terminal Dawn 'orb' direction - massing study (big shapes only, to agree proportions before detailing).

    .venv/bin/python cad/orb/massing.py

Orb in a sculpted cradle: the 10.1" screen, reel (media) window and e-ink on the orb's flat face; faders, toggles and
lamps on its flanks; split Cheapino in the cradle's tray with the 2" drivers in the cradle's shoulders. For travel the
orb rolls forward on a hidden pivot until its face points down into the cradle, and a cover snaps over the tray.
Reuses the v4 keyboard layout and renderer.
"""
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "v4"))
import terminal_dawn as T  # noqa: E402
import build as V4  # noqa: E402
from terminal_dawn import box  # noqa: E402

PREVIEWS = os.path.join(HERE, "previews")

# --- proportions -----------------------------------------------------------------------------------------
MASK = (226.0, 129.0, 14.0)  # 'CRT mask' window round the active area: w, h, corner radius
FACE_R = 145.0              # face circle: the mask + a 10 mm border + the trim ring (the glass corners tuck behind)
FACE_D = 50.0               # face plane: this far in front of the orb centre
R = math.sqrt(FACE_R ** 2 + FACE_D ** 2)    # orb radius
FACE_TILT = 12.0            # face leans back (normal points up by this much)
ORB_Y_GAP = 24.0            # deck back edge -> lowest point of the face
ORB_C_Z = 193.0             # orb centre height above the cradle underside
CRADLE_W = 2 * R + 26.0
PLINTH_Z = 34.0             # the cradle's low front: the keyboard tray is cut into it
ARM_TOP = 150.0             # the cup's arms and back rise to here
CUP_CLR = 4.0
TRAVEL_ROLL = 90.0 + FACE_TILT

KEY_W = 2 * T.HALF_W
DECK_D = T.DECK_D
TRAY_Z = 12.0               # deck sits in the tray this high
t = math.radians(FACE_TILT)
ORB_C_Y = DECK_D + ORB_Y_GAP + FACE_D * math.cos(t) + FACE_R * math.sin(t)


def face_frame(shape):
    """Face-local (x across, y up the face, z out of it) -> world (orb open)."""
    return (shape.rotate((0, 0, 0), (1, 0, 0), 90 - FACE_TILT)
            .translate((0, ORB_C_Y - FACE_D * math.cos(t), ORB_C_Z + FACE_D * math.sin(t))))


def orb_parts():
    sph = cq.Workplane("XY").sphere(R).translate((0, ORB_C_Y, ORB_C_Z))
    cut = face_frame(box(-400, 400, -400, 400, 0, 400))
    shell = sph.cut(cut)
    # face: black panel inset 4 mm, screen + reel window + e-ink, a bright trim ring round the edge
    ring = face_frame(cq.Workplane("XY").circle(FACE_R + 1).circle(FACE_R - 9).extrude(4.0))
    panel = face_frame(cq.Workplane("XY").circle(FACE_R - 9).extrude(1.5))
    mw, mh, mr = MASK
    win = box(-mw / 2, mw / 2, -mh / 2, mh / 2, -5, 10).edges("|Z").fillet(mr)
    screen = face_frame(box(-mw / 2, mw / 2, -mh / 2, mh / 2, 0.2, 0.6).edges("|Z").fillet(mr))
    bezel = face_frame(box(-mw / 2 - 7, mw / 2 + 7, -mh / 2 - 7, mh / 2 + 7, 1.5, 5.0).edges("|Z").fillet(mr + 7)
                       .cut(win))
    panel = face_frame(cq.Workplane("XY").circle(FACE_R - 9).extrude(1.5)).cut(face_frame(win))
    # round the screen, in the space the circle leaves: reels below, e-ink + lamps above, faders either side
    yb = -mh / 2 - 7 - 30.0
    reel = face_frame(box(-55, 55, yb - 18, yb + 18, 1.5, 2.2).edges("|Z").fillet(6))
    reels = face_frame(cq.Workplane("XY").pushPoints([(-27, yb), (27, yb)]).circle(14).extrude(1.0).translate((0, 0, 2.2)))
    yt = mh / 2 + 7 + 26.0
    eink = face_frame(box(-32, 32, yt - 9, yt + 9, 1.5, 2.4))
    lamps = face_frame(cq.Workplane("XY").pushPoints([(-50, yt), (50, yt)]).circle(5).extrude(4.0))
    fx = mw / 2 + 7 + 7.5
    faders = face_frame(T.union_all([box(sx * fx - 3, sx * fx + 3, -35, 35, 1.5, 2.2) for sx in (-1, 1)]
                                    + [box(sx * fx - 5, sx * fx + 5, -4 + 12 * sx, 4 + 12 * sx, 1.5, 9) for sx in (-1, 1)]))
    # flank controls: two vertical fader slots + three toggles per side, on the sphere, 80-95 deg round from the face (past its 69 deg rim)
    ctrl = []
    for sx in (-1, 1):
        for az, h, kind in ((88.0, -20.0, "toggles"),):
            a = math.radians(az)
            hz = h
            r_ = math.sqrt(R * R - hz * hz)
            px, py = sx * r_ * math.sin(a), -r_ * math.cos(a)
            if kind == "fader":
                piece = box(-4, 4, -2, 6, -32, 32)
            else:
                piece = T.union_all([cq.Workplane("XY").circle(4.5).extrude(9).rotate((0, 0, 0), (0, 1, 0), 90)
                                     .translate((-2, 0, dz)) for dz in (-14, 0, 14)])
            # local +x = outward normal (horizontal), then turn to the azimuth
            piece = piece.rotate((0, 0, 0), (0, 0, 1), 0) if kind != "fader" else piece
            ang = math.degrees(math.atan2(py, px))
            ctrl.append(piece.rotate((0, 0, 0), (0, 0, 1), ang).translate((px, ORB_C_Y + py, ORB_C_Z + hz)))
    return dict(shell=shell, ring=ring, panel=panel, bezel=bezel, screen=screen, ctrl=T.union_all(ctrl), reel=reel,
                reels=reels, eink=eink, lamps=lamps, faders=faders)


def cradle():
    """Low plinth with the keyboard tray, plus a cup whose arms wrap the orb's lower half at the sides and back. The
    face stays clear; the 2" drivers sit in the arms' front faces either side of the orb, facing you."""
    w = CRADLE_W / 2
    y0, y1 = -14.0, ORB_C_Y + R * 0.72
    plinth = box(-w, w, y0, y1, 0, PLINTH_Z).edges("|Z").fillet(40.0).faces(">Z").edges().fillet(10.0)
    ya = ORB_C_Y - R * 0.72
    cup = box(-w, w, ya, y1, 0, ARM_TOP).edges("|Z").fillet(60.0)
    try:
        cup = cup.faces(">Z").edges().fillet(18.0)
    except Exception:  # noqa: BLE001
        pass
    c = plinth.union(cup)
    c = c.cut(cq.Workplane("XY").sphere(R + CUP_CLR).translate((0, ORB_C_Y, ORB_C_Z)))
    c = c.cut(face_frame(box(-400, 400, -400, 400, -3.0, 400)).intersect(box(-500, 500, -500, 900, PLINTH_Z, 600)))
    tray = box(-KEY_W / 2 - 2, KEY_W / 2 + 2, -2, DECK_D + 2, TRAY_Z, 200).edges("|Z").fillet(14)
    c = c.cut(tray)
    spk = []
    zs = (PLINTH_Z + ARM_TOP) / 2 - 10
    for sx in (-1, 1):
        spk.append(cq.Workplane("XZ").circle(27).extrude(-6).translate((sx * (w - 32), ya - 1, zs)))
    return c, T.union_all(spk)


def deck():
    d = box(-KEY_W / 2, KEY_W / 2, 0, DECK_D, 0, T.PLATE_TOP_Z).edges("|Z").fillet(12).translate((0, 0, TRAY_Z - 4))
    caps = T.keycap_envelope(clr=0.0).translate((0, 0, TRAY_Z - 4))
    return d, caps


def tray_cover():
    return (box(-KEY_W / 2 - 6, KEY_W / 2 + 6, -18, DECK_D + 10, TRAY_Z + 8, T.KEYCAP_TOP_Z + TRAY_Z + 4)
            .edges("|Z").fillet(18).faces(">Z").edges().fillet(8))


def roll(shape):
    return shape.rotate((0, ORB_C_Y, ORB_C_Z), (1, ORB_C_Y, ORB_C_Z), TRAVEL_ROLL)


def main():
    os.makedirs(PREVIEWS, exist_ok=True)
    o = orb_parts()
    c, spk = cradle()
    d, caps = deck()
    ORANGE, WHITE, BLACK, CHROME, SCREEN = "#b4532c", "#e9e3d6", "#1c1c1c", "#c9c6bd", "#13231c"
    orb_items = [(o["shell"], ORANGE), (o["ring"], CHROME), (o["panel"], BLACK), (o["bezel"], BLACK),
                 (o["screen"], SCREEN), (o["ctrl"], CHROME), (o["reel"], "#2a2a2a"), (o["reels"], "#8c2f24"),
                 (o["eink"], "#9aa5a0"), (o["lamps"], "#e0a030"), (o["faders"], CHROME)]
    base = [(c, WHITE), (spk, "#3a3a3a"), (d, "#2b2b2b"), (caps, "#d9a441")]
    V4.render(base + orb_items, os.path.join(PREVIEWS, "massing_open_iso.png"), elev=18, azim=-55,
              title="Orb massing - open")
    V4.render(base + orb_items, os.path.join(PREVIEWS, "massing_open_front.png"), elev=8, azim=-90,
              title="Orb massing - front")
    V4.render(base + orb_items, os.path.join(PREVIEWS, "massing_open_side.png"), elev=0, azim=0,
              title="Orb massing - side")
    travel = base + [(roll(s), col) for s, col in orb_items] + [(tray_cover(), WHITE)]
    V4.render(travel, os.path.join(PREVIEWS, "massing_travel_iso.png"), elev=22, azim=-55,
              title="Orb massing - travel (orb rolled face-down, tray cover on)")
    bb = T.union_all([c, o["shell"]]).val().BoundingBox()
    print(f"orb {2 * R:.0f} dia, face circle {2 * FACE_R:.0f}; overall {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}; "
          f"screen centre ~{ORB_C_Z + FACE_D * math.sin(t):.0f} above the underside")
    gl = math.hypot(T.LENS_W / 2, T.LENS_H / 2)
    sec = math.sqrt(R * R - (FACE_D - 8.0) ** 2) - 3.0
    print(f"glass corners {gl:.1f} from centre; room 8 mm behind the face {sec:.1f} (inside a 3 mm shell)")


if __name__ == "__main__":
    main()
