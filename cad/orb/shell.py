"""Terminal Dawn 'orb' - the orb's shell (orb frame).

A 3 mm sphere cut flat by the face plane, flattened at the poles where the yoke's pivots enter, and sectioned on the
planes x = +/-CHEEK_X into four pieces that each fit the 255 mm envelope and print without support:

  crown, belly   the centre band above / below the orb's own y = 0 plane (the face's horizontal centre line, through
                 the pivot axis). Printed standing on a cheek-seam face (x up): every surface is within 45 deg of
                 vertical.
  cheek_l/_r     the two 'ears': each carries the pole flat (screwed to the chassis hub boss, hidden by the yoke) and
                 three buttons. Printed standing on the face-plane edge (x horizontal).

Joints: each cheek has a lip running 11 mm under the crown and belly edges, and the belly has one under the crown's
back edge; button-head M3s go through the outer piece into inserts in lip bosses (a rivet line round each ear, and
three in the vent belt at the back). The shell rim carries 12 bosses for the trim ring's screws, which clamp the face
panel. The back carries two rows of vent slots either side of the crown/belly seam.
"""
import math

import cadquery as cq

import params as P
from params import box, union_all, sphere, xcyl, along, on_sphere

C = (0, 0, -P.FACE_D)


def _outer():
    return sphere(P.R)


def _band(r0, r1):
    return sphere(r1).cut(sphere(r0))


def base_shell():
    """Solid minus void (more robust in OCC than cutting flats off a band): the outer body is the sphere clipped at the
    pole flats and the face plane; the void is the inner sphere clipped 3 mm inside the flats, open through the face."""
    body = sphere(P.R).intersect(box(-P.POLE_X, P.POLE_X, -400, 400, -400, 0))
    void = sphere(P.R - P.WALL).intersect(box(-P.POLE_X + P.WALL, P.POLE_X - P.WALL, -400, 400, -400, 50))
    s = body.cut(void)
    # rim bosses for the ring screws (face plane back 14 mm, webbed to the wall)
    bosses = []
    for a in P.RING_SCREW_ANGLES:
        r = math.radians(a)
        b = cq.Workplane("XY").circle(3.5).extrude(14.0).translate((P.RING_SCREW_R, 0, -14.0))
        b = b.union(box(P.RING_SCREW_R, P.RING_SCREW_R + 12, -2.5, 2.5, -14.0, 0))
        bosses.append(b.rotate((0, 0, 0), (0, 0, 1), a))
    s = s.union(union_all(bosses).intersect(_outer()).cut(P.face_plane_cut(world=False)))
    for a in P.RING_SCREW_ANGLES:
        r = math.radians(a)
        s = s.cut(cq.Workplane("XY").circle(P.M3_INSERT_D / 2).extrude(P.M3_INSERT_L + 1.5)
                  .translate((P.RING_SCREW_R * math.cos(r), P.RING_SCREW_R * math.sin(r), -P.M3_INSERT_L - 1.5)))
    return s


def _lip_band():
    return _band(P.R - P.WALL - P.LIP_T, P.R - P.WALL + 0.01).cut(P.face_plane_cut(5.0, world=False))


def cheek_screws(sx):
    """(point, normal, belongs_to) of the cheek-seam screws, on the crown / belly side of the seam."""
    x = sx * (P.CHEEK_X - P.LIP_W / 2)
    rho = math.sqrt(P.R ** 2 - x ** 2)
    out = []
    for psi in P.CHEEK_SCREW_PSI:
        p, n = on_sphere(x, rho, psi)
        out.append((p, n, "crown" if psi < 90 else "belly"))
    return out


def back_screws():
    y = P.LIP_W / 2
    out = []
    for x in P.BACK_SCREW_X:
        z = -P.FACE_D - math.sqrt(P.R ** 2 - x * x - y * y)
        out.append(((x, y, z), (x / P.R, y / P.R, (z + P.FACE_D) / P.R)))
    return out


def _screw_boss(p, n):
    """Boss on the inside of a lip under (p, n) with an M3 insert, plus the clearance hole through the outer piece."""
    boss = along(p, [-c for c in n], 8.0, P.JOINT_BOSS_D, back=-P.WALL + 0.01)
    ins = along(p, [-c for c in n], P.M3_INSERT_L + 1.0, P.M3_INSERT_D, back=-P.WALL)
    clr = along(p, [-c for c in n], P.WALL + 0.5, P.M3_CLEAR_D, back=0.5)
    return boss, ins, clr


def button_points(sx):
    x = sx * math.sqrt(P.R ** 2 - P.BUTTON_RHO ** 2)
    return [on_sphere(x, P.BUTTON_RHO, psi) for psi in P.BUTTON_PSI]


def vent_slots():
    v = P.VENT
    out = []
    for y0, y1 in v["rows"]:
        for k in range(v["n"]):
            x = (k - (v["n"] - 1) / 2) * v["pitch"]
            out.append(box(x - 3.0, x + 3.0, min(y0, y1), max(y0, y1), -400, -P.FACE_D - 40)
                       .edges("|Z").fillet(2.9))
    return union_all(out)


def pieces():
    s = base_shell()
    big = 400
    crown = s.intersect(box(-P.CHEEK_X, P.CHEEK_X, 0, big, -big, big))
    belly = s.intersect(box(-P.CHEEK_X, P.CHEEK_X, -big, 0, -big, big))
    cheeks = {}
    for sx, nm in ((-1, "cheek_l"), (1, "cheek_r")):
        x0, x1 = sorted((sx * P.CHEEK_X, sx * big))
        ck = s.intersect(box(x0, x1, -big, big, -big, big))
        lx0, lx1 = sorted((sx * (P.CHEEK_X - P.LIP_W), sx * P.CHEEK_X + sx * 0.01))
        ck = ck.union(_lip_band().intersect(box(lx0, lx1, -big, big, -big, big)))
        for p, n, owner in cheek_screws(sx):
            boss, ins, clr = _screw_boss(p, n)
            ck = ck.union(boss.intersect(sphere(P.R - P.WALL + 0.01))).cut(ins)
            if owner == "crown":
                crown = crown.cut(clr)
            else:
                belly = belly.cut(clr)
        # pole flat: tube hole + screws into the chassis hub boss
        ck = ck.cut(xcyl(-big, big, 0, -P.FACE_D, P.TUBE_OD + 2.0).intersect(box(x0, x1, -big, big, -big, big)))
        for a in (90.0, 210.0, 330.0):
            r = math.radians(a)
            y, z = P.POLE_SCREW_R * math.cos(r), -P.FACE_D + P.POLE_SCREW_R * math.sin(r)
            ck = ck.cut(xcyl(min(x0, x1), max(x0, x1), y, z, P.M3_CLEAR_D).intersect(box(x0, x1, -big, big, -big, big)))
            hx = sx * P.POLE_X
            cb0, cb1 = sorted((hx, hx - sx * 1.6))
            ck = ck.cut(xcyl(cb0 - 0.01, cb1 + 0.01, y, z, P.M3_HEAD_D + 0.4))      # shallow seat for a flat head
        # side sockets (power + audio left, USB right) through the pole flat
        for _, ssx, psi, kind in P.SOCKETS:
            if ssx == sx:
                _, y, z = P.socket_point(sx, psi)
                a, b = sorted((sx * (P.POLE_X - P.WALL - 1), sx * (P.POLE_X + 1)))
                ck = ck.cut(xcyl(a, b, y, z, P.SOCKET[kind]["hole"]))
        # buttons: flat land inside (for the nut), spot face outside (for the bezel), M16 hole
        for p, n in button_points(sx):
            land = along(p, [-c for c in n], P.WALL + 1.5, P.BUTTON["land"], back=-0.6)
            ck = ck.union(land.intersect(sphere(P.R)))
            ck = ck.cut(along(p, n, 6.0, P.BUTTON["face"], back=0.6))
            ck = ck.cut(along(p, n, 20.0, P.BUTTON["hole"], back=12.0))
        cheeks[nm] = ck
    # back seam: belly lip under the crown + screws
    lip = _lip_band().intersect(box(-P.CHEEK_X + P.LIP_W + 0.5, P.CHEEK_X - P.LIP_W - 0.5, -0.01, P.LIP_W, -big, -P.FACE_D))
    belly = belly.union(lip)
    for p, n in back_screws():
        boss, ins, clr = _screw_boss(p, n)
        belly = belly.union(boss.intersect(sphere(P.R - P.WALL + 0.01))).cut(ins)
        crown = crown.cut(clr)
    vents = vent_slots()
    crown, belly = crown.cut(vents), belly.cut(vents)
    out = {"shell_crown": crown, "shell_belly": belly}
    out.update({"shell_" + k: v for k, v in cheeks.items()})
    return out


def sockets_ref(plugged=False):
    """Side sockets: {"front": flanges outside, "body": bodies inside[, "plug": plugs]} (orb frame)."""
    out = {}
    for _, sx, psi, kind in P.SOCKETS:
        for k, v in zip(("front", "body", "plug"), P.socket_parts(sx, psi, kind, plugged)):
            out[k] = v if k not in out else out[k].union(v)
    return out


def buttons_ref(sx):
    """Push buttons: chrome bezel on the spot face outside; body, pins and nut inside."""
    parts = []
    b = P.BUTTON
    for p, n in button_points(sx):
        inn = [-c for c in n]
        parts.append(along(p, n, b["bezel"][1], b["bezel"][0], back=0.6))                  # bezel
        parts.append(along(p, inn, b["body"][1] + b["pins"], b["body"][0], back=-0.6))      # body + pins
        parts.append(along(p, inn, b["nut"][1], b["nut"][0], back=-(0.6 + P.WALL + 1.5)))  # nut on the land
    return union_all(parts)
