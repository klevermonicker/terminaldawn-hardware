"""Build the Terminal Dawn orb: export STLs (print orientation), render previews, run fit checks.

    .venv/bin/python cad/orb/build.py
    .venv/bin/python cad/orb/build.py --no-render
    .venv/bin/python cad/orb/build.py --no-stl
"""
import argparse
import math
import os
import sys
import time

import cadquery as cq
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import params as P  # noqa: E402
import shell as S  # noqa: E402
import face as F  # noqa: E402
import chassis as CH  # noqa: E402
import cradle as CR  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
PREVIEW_DIR = os.path.join(HERE, "previews")
REPORT = os.path.join(HERE, "build_report.md")

QIDI = "QIDI Plus 3"
U1 = "Snapmaker U1"
CHECK_ROLLS = (0.0, 20.0, 40.0, 60.0, 80.0, P.TRAVEL_ROLL)

# palette: tangerine shell, cream cradle, black face, bright trim, amber keys
ORANGE, CREAM, BLACK, CHROME, SCREEN = "#c2562a", "#ece5d6", "#1d1d1d", "#cfccc4", "#13231c"
AMBER, SMOKE, GREY, BLUE = "#e0a030", "#3b3530", "#555555", "#6fa8dc"


# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------

def to_bed(shape):
    bb = shape.val().BoundingBox()
    return shape.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def rot(shape, axis, ang):
    return shape.rotate((0, 0, 0), axis, ang)


def vol(shape):
    try:
        return shape.val().Volume()
    except Exception:  # noqa: BLE001
        return 0.0


def inter_vol(a, b):
    try:
        bba, bbb = a.val().BoundingBox(), b.val().BoundingBox()
        if (bba.xmax < bbb.xmin or bbb.xmax < bba.xmin or bba.ymax < bbb.ymin or bbb.ymax < bba.ymin
                or bba.zmax < bbb.zmin or bbb.zmax < bba.zmin):
            return 0.0
        return abs(a.intersect(b).val().Volume())
    except Exception:  # noqa: BLE001
        return float("nan")


def comp(shapes):
    """Compound (not fused: touching pieces make OCC's fuse fail) - fine for intersection checks and rendering."""
    return cq.Workplane("XY").add(cq.Compound.makeCompound([x.val() for x in shapes]))


def size(shape):
    bb = shape.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen


def part(local, print_, printer, mat, qty, note, orb=True):
    return dict(local=local, print=print_, printer=printer, mat=mat, qty=qty, note=note, orb=orb)


def world(p, roll=0.0):
    return P.orb_to_world(p["local"], roll) if p["orb"] else p["local"]


# -----------------------------------------------------------------------------
# parts
# -----------------------------------------------------------------------------

def build_all():
    parts = {}
    xup = lambda s: to_bed(rot(s, (0, 1, 0), -90))          # noqa: E731  (x becomes up)
    face_down = lambda s: to_bed(rot(s, (1, 0, 0), 180))    # noqa: E731
    for k, v in S.pieces().items():
        if "cheek" in k:
            parts[k] = part(v, face_down(v), U1, "PETG tangerine", 1,
                            "standing on its face-plane edge (x horizontal): every surface within 45 deg; brim")
        else:
            parts[k] = part(v, xup(v), QIDI, "PETG tangerine", 1,
                            "standing on a cheek-seam face (x up): every surface within 45 deg; brim")
    for k, v in F.panel_pieces().items():
        parts[k] = part(v, face_down(v), U1, "PETG black (matte)", 1, "face down")
    parts["face_mask"] = part(F.mask(), face_down(F.mask()), U1, "PETG black (matte)", 1, "face down, pegs up")
    for k, v in F.ring_pieces().items():
        parts[k] = part(v, face_down(v), U1, "PLA silk silver", 1, "face down, leg up")
    d = F.door()
    parts["door"] = part(d, face_down(d), U1, "PETG black", 1, "face down; 2 mm steel pin hinge")
    pane = F.door_pane()
    parts["door_pane"] = part(pane, to_bed(pane), U1, "PETG translucent smoke", 1, "flat (or cut from 1.5 mm smoked acrylic)")
    cas = F.cassette()
    parts["cassette"] = part(cas, to_bed(rot(cas, (1, 0, 0), -90)), U1, "PETG cream + tangerine label", 1,
                             "standing on its bottom edge: slits open upward")
    er = F.eink_retainer()
    parts["eink_retainer"] = part(er, to_bed(er), U1, "PETG black", 1, "plate down")
    for k, v in CH.side_frames().items():
        sx = 1 if "right" in k else -1
        pr = to_bed(rot(v, (0, 1, 0), -90 * sx))
        parts[k] = part(v, pr, QIDI, "PETG-CF / ASA", 1, "standing on its inboard face (x0): bar, web, lugs and boss all start there")
    cr = CR.pieces()
    for k, v in cr.items():
        note = {"kb": "upright: open tray", "floor": "upright: open panel bay", "layer": "upright: open pockets",
                "saddle": "upright on its flat bottom, bowl up; 3 walls + 15% gyroid"}[k.split("_")[0]]
        parts["cradle_" + k] = part(v, to_bed(v), QIDI, "PETG cream (fuzzy skin)", 1, note, orb=False)
    for k, v in CR.cover_pieces().items():
        pr = to_bed(rot(v, (1, 0, 0), 180)) if "lid" in k else to_bed(v)
        parts[k] = part(v, pr, QIDI, "PETG cream", 1, "upside down (flat top on bed)" if "lid" in k else
                        "upright, solid infill", orb=False)
    dr = CR.drawer()
    parts["power_drawer"] = part(dr, to_bed(dr), QIDI, "PETG", 1, "upright: open tray", orb=False)
    for sx, nm in ((-1, "left"), (1, "right")):
        cd = CR.cable_drawer(sx)
        parts["cable_drawer_" + nm] = part(cd, to_bed(cd), QIDI, "PETG cream (fuzzy skin)", 1,
                                           "upright: open tray; 6x3 magnet in its front", orb=False)
        sl = CR.bank_seal(sx)
        parts["bank_seal_" + nm] = part(sl, to_bed(rot(sl, (1, 0, 0), -90)), U1, "TPU 95A", 1,
                                        "flat; or 2.5 mm O-ring cord joined into a loop", orb=False)
        h = CR.bank_hatch(sx)
        parts["bank_hatch_" + nm] = part(h, to_bed(rot(h, (1, 0, 0), -90)), U1, "PETG cream", 1,
                                         "outer face down; 2 x 6x3 magnets", orb=False)
    for sx, nm in ((-1, "left"), (1, "right")):
        cap = CR.hub_cap(sx)
        parts["hub_cap_" + nm] = part(cap, to_bed(rot(cap, (0, 1, 0), 90 * sx)), U1, "PLA silk silver", 1,
                                      "face down", orb=False)
        g = CR.speaker_grille(sx)
        gl = to_bed(rot(rot(g, (1, 0, 0), -(90 - P.FACE_TILT)), (1, 0, 0), 180))
        parts["grille_" + nm] = part(g, gl, U1, "PLA silk silver", 1, "face down", orb=False)
    kb = CR.keyboard()
    for k in ("deck_plate_left", "deck_plate_right"):
        parts[k] = part(kb[k], to_bed(rot(kb[k], (1, 0, 0), 180)), QIDI, "ASA / PETG black", 1,
                        "plate face down (v4 part, unchanged)", orb=False)
    for k in ("pad_bezel_body", "pad_bezel_diffuser"):
        parts[k] = part(kb[k], to_bed(rot(kb[k], (1, 0, 0), 180)), U1, "PETG (multi-material pair)", 1,
                        "top face down (v4 part)", orb=False)
    return parts


ORB_PART_KEYS = ("shell_", "face_", "ring_", "door", "cassette", "eink_retainer", "frame_")


def orb_local(parts):
    return {k: v["local"] for k, v in parts.items() if v["orb"]}


def orb_refs():
    r = {}
    r.update(CH.refs())
    r.update(F.refs())
    r["buttons"] = S.buttons_ref(-1).union(S.buttons_ref(1))
    r["sd_cards"] = F.sd_cards()
    sk = S.sockets_ref(plugged=True)
    r["sockets_front"], r["sockets_body"], r["socket_plugs"] = sk["front"], sk["body"], sk["plug"]
    return r


# -----------------------------------------------------------------------------
# checks
# -----------------------------------------------------------------------------

def run_checks(parts):
    lines, fails = [], 0

    def check(ok, msg):
        nonlocal fails
        lines.append(("PASS " if ok else "FAIL ") + msg)
        if not ok:
            fails += 1

    for k, p in parts.items():
        sx, sy, sz = size(p["print"])
        check(max(sx, sy, sz) <= P.ENVELOPE, f"{k} prints {sx:.0f} x {sy:.0f} x {sz:.0f} (<= {P.ENVELOPE:.0f})")
        try:
            check(p["local"].val().isValid(), f"{k} is a valid solid")
        except Exception:  # noqa: BLE001
            check(False, f"{k} is a valid solid")

    ol = orb_local(parts)
    ref = orb_refs()
    shell = comp([ol[k] for k in ol if k.startswith("shell_")])
    frames = comp([ol["frame_left"], ol["frame_right"]])
    panel = comp([ol[k] for k in ol if k.startswith("face_")])
    rings = comp([ol[k] for k in ol if k.startswith("ring_")])
    disp = ref["display"].union(ref["display_adapters"])
    pairs = [
        ("display + adapters", disp, "shell", shell), ("display + adapters", disp, "side frames", frames),
        ("display + adapters", disp, "face panel", panel), ("side frames", frames, "shell", shell),
        ("Pi 4", ref["pi4"], "side frames", frames), ("Pi 4", ref["pi4"], "shell", shell),
        ("Pi 4", ref["pi4"], "display + adapters", disp),
        ("cassette", ol["cassette"], "display", disp), ("cassette", ol["cassette"], "shell", shell),
        ("cassette", ol["cassette"], "door", ol["door"]), ("cassette", ol["cassette"], "face panel", panel),
        ("door", ol["door"], "face panel", panel), ("door", ol["door"], "shell", shell),
        ("faders", ref["faders"], "display + adapters", disp), ("faders", ref["faders"], "side frames", frames),
        ("faders", ref["faders"], "shell", shell), ("fader knobs", ref["fader_knobs"], "ring", rings),
        ("e-ink + retainer", ref["eink"].union(ol["eink_retainer"]), "display", disp),
        ("e-ink retainer", ol["eink_retainer"], "shell", shell),
        ("lamps", ref["lamps"], "display", disp), ("lamps", ref["lamps"], "ring", rings),
        ("buttons", ref["buttons"], "side frames", frames), ("buttons", ref["buttons"], "display", disp),
        ("buttons", ref["buttons"], "Pi 4", ref["pi4"]), ("buttons", ref["buttons"], "bushings", ref["bushings"]),
        ("ring", rings, "shell", shell), ("ring", rings, "face panel", panel),
        ("face mask", ol["face_mask"], "ring", rings),
        ("tubes", ref["tubes"], "shell", shell), ("tubes", ref["tubes"], "side frames", frames),
        ("bushings", ref["bushings"], "shell", shell),
        ("side sockets", ref["sockets_body"], "side frames", frames), ("side sockets", ref["sockets_body"], "shell", shell),
        ("side sockets", ref["sockets_body"], "buttons", ref["buttons"]),
        ("side sockets", ref["sockets_body"], "display + adapters", disp), ("side sockets", ref["sockets_body"], "Pi 4", ref["pi4"]),
    ]
    for an, a, bn, b in pairs:
        v = inter_vol(a, b)
        check(v < 1.0, f"orb: {an} vs {bn}: overlap {v:.1f} mm3")
    gl = math.hypot(P.T.LENS_W / 2, max(P.DISP_TOP, -P.DISP_BOT))
    lines.append(f"INFO glass corners reach {gl:.1f} mm from the face centre; face circle {2 * P.FACE_R:.0f}, "
                 f"orb {2 * P.R:.0f}, {2 * P.POLE_X:.0f} across the pole flats")

    # orb vs cradle through the roll
    cradle_parts = {k: world(v) for k, v in parts.items() if k.startswith("cradle_")}
    outer_list = ([ol[k] for k in ol if k.startswith(("shell_", "ring_", "face_"))]
                  + [ref["buttons"], ref["fader_knobs"], ref["lamps"], ref["sockets_front"]])
    outer_orb = comp(outer_list)
    worst = 0.0
    for r in CHECK_ROLLS:
        os_ = [P.orb_to_world(o, r) for o in outer_list]
        for k, c in cradle_parts.items():
            if "kb_" in k:
                continue
            v = sum(inter_vol(o, c) for o in os_)
            worst = max(worst, v)
            if v >= 1.0:
                check(False, f"roll {r:.0f}: orb vs {k}: overlap {v:.1f} mm3")
    check(worst < 1.0, f"orb clears the cradle at rolls {', '.join(f'{r:.0f}' for r in CHECK_ROLLS)} (worst {worst:.1f} mm3)")
    kref = CR.keyboard_refs()
    for k in [k for k in parts if k.startswith("cover_")]:
        v = sum(inter_vol(P.orb_to_world(o, P.TRAVEL_ROLL), parts[k]["local"]) for o in outer_list)
        check(v < 1.0, f"travel: orb vs {k}: overlap {v:.1f} mm3")
        check(inter_vol(kref["keycaps"], parts[k]["local"]) < 1.0, f"travel: keycaps vs {k}")
        for c in ("cradle_kb_left", "cradle_kb_right", "cradle_layer_left", "cradle_layer_right",
                  "cradle_saddle_left", "cradle_saddle_right"):
            v = inter_vol(parts[c]["local"], parts[k]["local"])
            if v >= 1.0:
                check(False, f"travel: {k} vs {c}: overlap {v:.1f} mm3")
    lz = P.KEYCAP_TOP + 4.0
    for sx, nm in ((-1, "left"), (1, "right")):
        v = inter_vol(CR.stand_panel(sx, lz), parts["cover_lid_" + nm]["local"])
        check(v < 1.0, f"panel stand: P105 sits in the {nm} lid's slot (overlap {v:.1f} mm3)")
        sp = CR.stand_panel(sx, lz).val()
        com_y = sp.Center().y
        check(-P.FRONT_LIP < com_y < P.Y_BASE0, f"panel stand: {nm} panel's centre of mass over the lid (y {com_y:.0f})")
    # cradle contents
    kb = comp([parts[k]["local"] for k in ("deck_plate_left", "deck_plate_right")])
    kbt = comp([parts["cradle_kb_left"]["local"], parts["cradle_kb_right"]["local"]])
    check(inter_vol(kb, kbt) < 1.0, f"keyboard plates vs tray: overlap {inter_vol(kb, kbt):.1f} mm3")
    layer = comp([parts["cradle_layer_left"]["local"], parts["cradle_layer_right"]["local"]])
    saddle = comp([parts["cradle_saddle_left"]["local"], parts["cradle_saddle_right"]["local"]])
    floor = comp([parts["cradle_floor_left"]["local"], parts["cradle_floor_right"]["local"]])
    dr = parts["power_drawer"]["local"]
    drf = CR.drawer_refs()
    for nm, a in (("power drawer", dr), ("cells + boards", drf["cells"].union(drf["power_boards"]))):
        for bn, b in (("drawer layer", layer), ("saddle", saddle), ("floor", floor)):
            v = inter_vol(a, b)
            check(v < 1.0, f"{nm} vs {bn}: overlap {v:.1f} mm3")
    panels = panels_stowed()
    for bn, b in (("floor", floor), ("drawer layer", layer)):
        v = inter_vol(panels, b)
        check(v < 1.0, f"P105 panels (stowed) vs {bn}: overlap {v:.1f} mm3")
    spk = CR.speaker_refs()
    v = inter_vol(spk, saddle)
    check(v < 1.0, f"2\" drivers vs saddle: overlap {v:.1f} mm3")
    v = sum(inter_vol(spk, P.orb_to_world(o)) for o in outer_list)
    check(v < 1.0, f"2\" drivers vs orb: overlap {v:.1f} mm3")
    for sx in (-1, 1):
        cav = P.orb_to_world(CR.speaker_cavity(sx))
        v = inter_vol(cav, CR.sph(P.R + P.CUP_CLR + 2.5))
        check(v < 1.0, f"{'left' if sx < 0 else 'right'} driver box keeps 2.5 mm of wall to the bowl (overlap {v:.1f} mm3)")
        bb = cav.val().BoundingBox()
        check(bb.zmin >= P.DRAWER_Z + 2.0, f"{'left' if sx < 0 else 'right'} driver box floor {bb.zmin - P.DRAWER_Z:.1f} mm above the saddle's underside")
    bowl_min = (P.ORB_C_Z - P.R - P.CUP_CLR) - P.DRAWER_Z
    check(bowl_min >= 3.0, f"bowl floor over the drawer layer: {bowl_min:.1f} mm")
    caps = comp([parts["hub_cap_left"]["local"], parts["hub_cap_right"]["local"]])
    check(inter_vol(caps, saddle) < 1.0, "hub caps sit in their recesses")
    tubes_w = P.orb_to_world(ref["tubes"])
    v = inter_vol(tubes_w, saddle)
    check(v < 1.0, f"tubes vs ear bores: overlap {v:.1f} mm3")
    # side cables: plugs clear the yoke when open; cradle sockets sit in their pocket, clear of the bowl
    v = inter_vol(P.orb_to_world(ref["socket_plugs"]), saddle)
    check(v < 1.0, f"orb side plugs (open) clear the yoke ears: overlap {v:.1f} mm3")
    crs = [CR.cr_socket_parts(sx, z, kind, plugged=True) for _, sx, z, kind in CR.CR_SOCKETS]
    v = sum(inter_vol(b, saddle) + inter_vol(pl, saddle) for _, b, pl in crs)
    check(v < 1.0, f"cradle side sockets + plugs vs saddle: overlap {v:.1f} mm3")
    for sx in (-1, 1):
        v = inter_vol(CR.cr_socket_pocket(sx), CR.sph(P.R + P.CUP_CLR + 2.5))
        check(v < 1.0, f"{'left' if sx < 0 else 'right'} socket pocket keeps 2.5 mm of wall to the bowl (overlap {v:.1f} mm3)")
        v = inter_vol(CR.cr_socket_pocket(sx), comp([P.orb_to_world(CR.speaker_cavity(sx))]))
        check(v < 1.0, f"{'left' if sx < 0 else 'right'} socket pocket clear of the driver box (overlap {v:.1f} mm3)")
    # media and cables
    mr = CR.media_refs()
    hatches = comp([parts["bank_hatch_left"]["local"], parts["bank_hatch_right"]["local"]])
    cdr = comp([parts["cable_drawer_left"]["local"], parts["cable_drawer_right"]["local"]])
    for an, a, bn, b in (("sticks", mr["sticks"], "saddle", saddle), ("sticks", mr["sticks"], "hatches", hatches),
                         ("hatches", hatches, "saddle", saddle), ("cable drawers", cdr, "drawer layer", layer),
                         ("cable drawers", cdr, "saddle", saddle), ("cable drawers", cdr, "floor", floor),
                         ("cable drawers", cdr, "power drawer", dr), ("coiled leads", mr["leads"], "cable drawers", cdr),
                         ("coiled leads", mr["leads"], "drawer layer", layer)):
        v = inter_vol(a, b)
        check(v < 1.0, f"{an} vs {bn}: overlap {v:.1f} mm3")
    seals = comp([parts["bank_seal_left"]["local"], parts["bank_seal_right"]["local"]])
    check(inter_vol(seals, hatches) < 1.0, f"hatch seals sit in their grooves (overlap {inter_vol(seals, hatches):.1f} mm3)")
    sq = inter_vol(seals, saddle)
    check(sq > 50.0, f"hatch seals squeezed {CR.SEAL['squeeze']:.1f} mm against the recess walls (contact {sq:.0f} mm3)")
    zc = (P.FLOOR_Z + 2.0 + P.DRAWER_Z) / 2
    zt = (P.FLOOR_Z + P.DRAWER_Z) / 2           # the thumb screws sit on the layer's mid-height
    for nm, x, z, d in (("panel jack", CR.CHARGE["xs"][0], zc, 8.0), ("panel jack", CR.CHARGE["xs"][1], zc, 8.0),
                        ("cut-off toggle", CR.MASTER["x"], zc, 5.0), ("thumb screw", -(P.DRAWER["x"] + 8.0), zt, 2.5),
                        ("thumb screw", P.DRAWER["x"] + 8.0, zt, 2.5)):
        v = inter_vol(dr, P.T.ycyl(x, P.Y_BACK - 3.5, z, 4.0, d))
        check(v < 0.5, f"drawer plate: {nm} hole at x {x:.0f} goes through (material {v:.1f} mm3)")
    tg = drf["master_toggle"]
    for bn, b in (("power drawer", dr), ("cells + boards", drf["cells"].union(drf["power_boards"])),
                  ("drawer layer", layer)):
        v = inter_vol(tg, b)
        check(v < 1.0, f"battery cut-off toggle vs {bn}: overlap {v:.1f} mm3")
    for sx in (-1, 1):
        v = inter_vol(CR.bank_slots(sx), CR.sph(P.R + P.CUP_CLR + 2.5))
        check(v < 1.0, f"{'left' if sx < 0 else 'right'} stick bank keeps 2.5 mm of wall to the bowl (overlap {v:.1f} mm3)")
    for sx in (-1, 1):
        nm = "left" if sx < 0 else "right"
        d = parts["cable_drawer_" + nm]["local"].translate((0, 120.0, 0))
        v = inter_vol(d, layer) + inter_vol(d, saddle) + inter_vol(d, floor)
        check(v < 1.0, f"{nm} cable drawer pulls straight out 120 mm (overlap {v:.1f} mm3)")

    # balance about the pivot
    lines += balance(ol, ref)
    whole = comp([world(p) for k, p in parts.items() if not k.startswith("cover_")])
    bb = whole.val().BoundingBox()
    lines.append(f"INFO overall (open) {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f} mm; screen centre "
                 f"{P.orb_point_world((0, 0, 0))[2]:.0f} mm above the underside")
    trav = comp([world(p, P.TRAVEL_ROLL) for k, p in parts.items()])
    bb = trav.val().BoundingBox()
    lines.append(f"INFO travel {bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f} mm")
    lines.append(f"INFO battery 12 x 18650 1S12P ~{12 * 3.6 * 3.45:.0f} Wh: ~{12 * 3.6 * 3.45 * 0.85 / 7:.0f} h at 7 W")
    return lines, fails


DENS = 1.27e-3                  # PETG g/mm3


def balance(ol, ref):
    """Mass and centre of mass of what rolls, and the torque it puts on the pivot open and in travel."""
    items = []
    for k, s in ol.items():
        fill = 0.75 if k.startswith("frame_") else 1.0
        items.append((vol(s) * DENS * fill, s.val().Center()))
    pts = {"display": (P.T.DISP_MASS, ref["display"]), "pi4 + heatsink": (110.0, ref["pi4"]),
           "cards": (24 * 0.4, ref["sd_cards"]), "buttons": (6 * 18.0, ref["buttons"]),
           "faders": (2 * 12.0, ref["faders"]), "bushings": (2 * 40.0, ref["bushings"])}
    for m, s in pts.values():
        items.append((m, s.val().Center()))
    m = sum(a for a, _ in items)
    cy = sum(a * c.y for a, c in items) / m
    cz = sum(a * c.z for a, c in items) / m
    out = [f"INFO orb mass ~{m / 1000:.2f} kg (shell, face and frames solid PETG; display {P.T.DISP_MASS:.0f} g)"]
    for r, nm in ((0.0, "open"), (P.TRAVEL_ROLL, "travel")):
        wx, wy, wz = P.orb_point_world((0.0, cy, cz), r)
        arm = wy - P.ORB_C_Y
        tq = m / 1000 * 9.81 * arm / 1000
        way = "forward (face down)" if arm < 0 else "back"
        out.append(f"INFO {nm}: centre of mass {abs(arm):.1f} mm {'in front of' if arm < 0 else 'behind'} the pivot, "
                   f"{wz - P.ORB_C_Z:+.1f} mm above it -> {abs(tq):.2f} N.m tipping it {way}")
    return out


def panels_stowed():
    w, l, t = P.P105
    y0 = P.Y_BACK - l - 1.0
    z0 = P.PANEL_BAY["z"][0]
    return P.T.union_all([P.T.box(-w - 1.5, -1.5, y0, y0 + l, z0, z0 + t), P.T.box(1.5, w + 1.5, y0, y0 + l, z0, z0 + t)])


# -----------------------------------------------------------------------------
# rendering
# -----------------------------------------------------------------------------

def tess(shape, tol=0.4):
    verts, tris = shape.val().tessellate(tol, 0.5)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v, np.array(tris)


def render(items, path, elev=28, azim=-60, title=None, size=(1600, 1000), zoom=1.15):
    """Offscreen VTK render (z-buffered). azim/elev follow the matplotlib convention."""
    import matplotlib.colors as mc
    import vtk

    ren = vtk.vtkRenderer()
    ren.SetBackground(0.96, 0.96, 0.95)
    for shape, color in items:
        try:
            v, t = tess(shape, 0.2)
        except Exception:  # noqa: BLE001
            continue
        if len(t) == 0:
            continue
        pts = vtk.vtkPoints()
        for p in v:
            pts.InsertNextPoint(*p)
        polys = vtk.vtkCellArray()
        for tri in t:
            polys.InsertNextCell(3, [int(i) for i in tri])
        pd = vtk.vtkPolyData()
        pd.SetPoints(pts)
        pd.SetPolys(polys)
        nrm = vtk.vtkPolyDataNormals()
        nrm.SetInputData(pd)
        nrm.SetFeatureAngle(35)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(nrm.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*mc.to_rgb(color))
        actor.GetProperty().SetSpecular(0.25)
        actor.GetProperty().SetSpecularPower(20)
        ren.AddActor(actor)
        fe = vtk.vtkFeatureEdges()
        fe.SetInputData(pd)
        fe.BoundaryEdgesOff()
        fe.ManifoldEdgesOff()
        fe.NonManifoldEdgesOff()
        fe.FeatureEdgesOn()
        fe.SetFeatureAngle(35)
        em = vtk.vtkPolyDataMapper()
        em.SetInputConnection(fe.GetOutputPort())
        em.ScalarVisibilityOff()
        ea = vtk.vtkActor()
        ea.SetMapper(em)
        ea.GetProperty().SetColor(0.08, 0.08, 0.08)
        ea.GetProperty().SetLineWidth(1.0)
        ren.AddActor(ea)
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(0, 0, 0)
    a, e = math.radians(azim), math.radians(elev)
    cam.SetPosition(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
    cam.SetViewUp(0, 0, 1) if abs(elev) < 89 else cam.SetViewUp(0, 1, 0)
    cam.ParallelProjectionOn()
    ren.ResetCamera()
    cam.Zoom(zoom)
    if title:
        txt = vtk.vtkTextActor()
        txt.SetInput(title)
        txt.GetTextProperty().SetFontSize(22)
        txt.GetTextProperty().SetColor(0.1, 0.1, 0.1)
        txt.SetDisplayPosition(20, size[1] - 40)
        ren.AddActor2D(txt)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.AddRenderer(ren)
    win.SetSize(*size)
    win.SetMultiSamples(8)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(path)
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()
    win.Finalize()


def section_plot(items, axis, at, path, title):
    """2D cross-section through a plane normal to X or Y, drawn to scale."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    fig, ax = plt.subplots(figsize=(13, 9), dpi=120)
    for shape, color in items:
        slab = (P.box(at - 0.01, at + 0.01, -1000, 1000, -1000, 1000) if axis == "x"
                else P.box(-1000, 1000, at - 0.01, at + 0.01, -1000, 1000))
        try:
            faces = shape.intersect(slab).faces("<X" if axis == "x" else "<Y").vals()
        except Exception:  # noqa: BLE001
            continue
        for f in faces:
            vs, ts = f.tessellate(0.05)
            uv = [(v.y, v.z) if axis == "x" else (v.x, v.z) for v in vs]
            for t in ts:
                ax.add_patch(Polygon([uv[i] for i in t], closed=True, facecolor=color, edgecolor=color, linewidth=0.2))
            for e in f.Edges():
                pp = [(p.y, p.z) if axis == "x" else (p.x, p.z) for p in e.positions([i / 12 for i in range(13)])]
                ax.plot([q[0] for q in pp], [q[1] for q in pp], color="black", linewidth=0.5)
    ax.axhline(0, color="#888888", linewidth=0.8)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.grid(True, which="both", linewidth=0.3)
    ax.minorticks_on()
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def scene(parts, roll=0.0, cover=False, explode=0.0):
    ref = orb_refs()
    col = {"shell_": ORANGE, "face_": BLACK, "ring_": CHROME, "door": BLACK, "door_pane": SMOKE, "cassette": CREAM,
           "eink_retainer": BLACK, "frame_": GREY, "cradle_": CREAM, "cover_": CREAM, "power_drawer": "#bfb6a3",
           "hub_cap_": CHROME, "grille_": CHROME, "deck_plate_": "#2b2b2b", "pad_bezel_body": "#2b2b2b",
           "pad_bezel_diffuser": AMBER, "cable_drawer_": CREAM, "bank_hatch_": CREAM, "bank_seal_": "#222222"}
    items = []
    for k, p in parts.items():
        if k.startswith("cover_") and not cover:
            continue
        c = next((v for pre, v in sorted(col.items(), key=lambda kv: -len(kv[0])) if k.startswith(pre)), GREY)
        s = p["local"]
        if p["orb"] and explode:
            s = s.translate(_explode_dir(k, explode))
        items.append((P.orb_to_world(s, roll) if p["orb"] else s, c))
    orb_ref = [(ref["display"], SCREEN), (ref["buttons"], CHROME), (ref["fader_knobs"], CHROME),
               (ref["lamps"], AMBER), (ref["eink"], "#9aa5a0"), (ref["ring_screws"], CHROME),
               (ref["sockets_front"], CHROME)]
    if explode:
        orb_ref += [(ref["pi4"], BLUE), (ref["display_adapters"], "#333333"), (ref["tubes"], "#999999")]
    for s, c in orb_ref:
        items.append((P.orb_to_world(s, roll), c))
    kr = CR.keyboard_refs()
    if not cover:
        items.append((kr["keycaps"], AMBER))
        items.append((kr["pad"], "#2b2b2b"))
    items.append((CR.speaker_refs(), "#222222"))
    for _, sx, z, kind in CR.CR_SOCKETS:
        items.append((CR.cr_socket_parts(sx, z, kind)[0], CHROME))
    if not cover and not roll and not explode:
        items.append((CR.side_cables(), "#222222"))
        items.append((P.orb_to_world(ref["socket_plugs"]), "#333333"))
        for _, sx, z, kind in CR.CR_SOCKETS:
            items.append((CR.cr_socket_parts(sx, z, kind, plugged=True)[2], "#333333"))
    return items


def rear_items(parts):
    return [(p["local"], CREAM if k.startswith(("cradle_", "cable_", "bank_h")) else "#bfb6a3" if k == "power_drawer"
             else CHROME if k.startswith(("hub_cap", "grille")) else "#222222")
            for k, p in parts.items() if not p["orb"] and not k.startswith(("cover_", "deck_", "pad_"))]


def _explode_dir(k, d):
    if k.startswith("shell_cheek_l"):
        return (-d, 0, 0)
    if k.startswith("shell_cheek_r"):
        return (d, 0, 0)
    if k.startswith("shell_crown"):
        return (0, d * 0.6, -d * 0.6)
    if k.startswith("shell_belly"):
        return (0, -d * 0.6, -d * 0.6)
    if k.startswith(("face_", "ring_", "door", "cassette", "eink")):
        return (0, 0, d * (1.6 if k.startswith("ring_") else 1.2 if k.startswith("face_mask") else 1.0))
    if k.startswith("frame_left"):
        return (-d * 0.3, 0, 0)
    if k.startswith("frame_right"):
        return (d * 0.3, 0, 0)
    return (0, 0, 0)


def render_all(parts):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    pv = lambda n: os.path.join(PREVIEW_DIR, n)     # noqa: E731
    s0 = scene(parts)
    render(s0, pv("orb_open_iso.png"), elev=20, azim=-58, title="Terminal Dawn orb - open")
    render(s0, pv("orb_open_front.png"), elev=6, azim=-90, title="Front")
    render(s0, pv("orb_open_side.png"), elev=0, azim=0, title="Side (right)")
    render(s0, pv("orb_open_rear.png"), elev=24, azim=125, title="Rear: vent belt, power drawer, panel bay, charge jacks")
    st = scene(parts, roll=P.TRAVEL_ROLL, cover=True)
    render(st, pv("orb_travel_iso.png"), elev=22, azim=-58, title="Travel: orb rolled face-down, cover on")
    sm = scene(parts, roll=P.TRAVEL_ROLL / 2)
    render(sm, pv("orb_rolling_side.png"), elev=0, azim=0, title=f"Mid-roll ({P.TRAVEL_ROLL / 2:.0f} deg)")
    render(scene(parts, explode=60.0), pv("orb_exploded.png"), elev=18, azim=-62,
           title="Orb exploded: cheeks, crown, belly, face pieces, mask, ring, frames")
    # close-ups
    ref = orb_refs()
    face_items = [(P.orb_to_world(p["local"]), c) for (k, p), c in
                  ((kp, ORANGE if kp[0].startswith("shell_") else BLACK if kp[0].startswith(("face_", "door", "eink"))
                    else CHROME if kp[0].startswith("ring_") else CREAM if kp[0].startswith("cassette") else GREY)
                   for kp in parts.items() if kp[1]["orb"])]
    face_items += [(P.orb_to_world(ref[k]), c) for k, c in (("display", SCREEN), ("fader_knobs", CHROME),
                                                              ("lamps", AMBER), ("eink", "#9aa5a0"),
                                                              ("ring_screws", CHROME), ("buttons", CHROME))]
    render(face_items, pv("orb_face_detail.png"), elev=8, azim=-90, title="Face: e-ink + lamps, faders, reel door",
           zoom=1.05)
    # door open: cassette tipped out
    hinge = (0, F.HINGE_Y, F.HINGE_Z)
    door_open = [(P.orb_to_world(parts[k]["local"].rotate(hinge, (1, F.HINGE_Y, F.HINGE_Z), 32.0)), c)
                 for k, c in (("door", BLACK), ("door_pane", SMOKE), ("cassette", CREAM))]
    door_open.append((P.orb_to_world(F.sd_cards().rotate(hinge, (1, F.HINGE_Y, F.HINGE_Z), 32.0)), BLUE))
    rest = [(P.orb_to_world(parts[k]["local"]), c) for k, c in
            (("face_bottom", BLACK), ("face_left", BLACK), ("face_right", BLACK), ("ring_bottom", CHROME),
             ("shell_belly", ORANGE), ("face_mask", BLACK))]
    render(rest + door_open + [(P.orb_to_world(ref["display"]), SCREEN)], pv("orb_reel_door_open.png"), elev=25,
           azim=-70, title="Reel door tipped open: lift the cassette out (24 microSD along its top)", zoom=1.2)
    # the switches: three buttons above each hub, and the battery cut-off in the power drawer's plate
    render(s0, pv("orb_ear_buttons.png"), elev=12, azim=-20, zoom=2.2,
           title="Right ear: three buttons above the hub (the left ear mirrors it)")
    drf = CR.drawer_refs()
    win = P.box(-140, 140, 250, 420, -5, 80)
    near = [(sh.intersect(win), c) for sh, c in rear_items(parts)
            if not any(k in str(c) for k in ())]
    render(near + [(drf["master_toggle"], CHROME)], pv("cradle_cutoff.png"), elev=18, azim=105, zoom=1.3, title="Power drawer plate: battery cut-off toggle between guard fins, panel jacks, pull")
    # the trackpad between the halves
    kr = CR.keyboard_refs()
    kb_items = [(parts[k]["local"], c) for k, c in (("cradle_kb_left", CREAM), ("cradle_kb_right", CREAM),
                ("deck_plate_left", "#2b2b2b"), ("deck_plate_right", "#2b2b2b"), ("pad_bezel_body", "#2b2b2b"),
                ("pad_bezel_diffuser", AMBER))] + [(kr["keycaps"], AMBER), (kr["pad"], "#3a3a3a")]
    render(kb_items, pv("keyboard_trackpad.png"), elev=55, azim=-90, zoom=1.1,
           title="Keyboard tray: Cirque 35 mm trackpad between the halves, in v4's lit iris bezel")
    # media and cables at the back: left hatch off, right cable drawer out
    mr = CR.media_refs()
    rear = []
    for k, p in parts.items():
        if k in ("bank_hatch_left",) or p["orb"]:
            continue
        if k.startswith(("cover_",)):
            continue
        s_ = p["local"]
        if k == "cable_drawer_right":
            s_ = s_.translate((0, 110.0, 0))
        c = (CREAM if k.startswith(("cradle_", "cable_", "bank_")) else "#bfb6a3" if k == "power_drawer" else
             CHROME if k.startswith(("hub_cap", "grille")) else "#2b2b2b")
        rear.append((s_, c))
    rear += [(mr["sticks"].intersect(P.box(-500, 0, -500, 900, -500, 500)), BLUE),
             (mr["leads"].intersect(P.box(0, 500, -500, 900, -500, 500)).translate((0, 110.0, 0)), "#222222"),
             (mr["leads"].intersect(P.box(-500, 0, -500, 900, -500, 500)), "#222222")]
    rear += [(P.orb_to_world(parts[k]["local"]), ORANGE) for k in parts if k.startswith("shell_")]
    render(rear, pv("cradle_media_cables.png"), elev=22, azim=118, zoom=1.25,
           title="Back: stick bank (hatch off, 6 sticks), cable drawer out (coiled solar lead)")
    sol = CR.solar_refs()
    render(s0 + [(sol["stands"], CREAM), (sol["panels"], "#1d3557"), (sol["leads"], "#222222")],
           pv("orb_solar_out.png"), elev=28, azim=125, zoom=1.0,
           title="Charging: each panel stands in a key-lid half at 45 deg, on a coiled lead to the power drawer")
    # sections
    shell_all = [(p["local"], c) for k, p in parts.items() if p["orb"]
                 for c in [ORANGE if k.startswith("shell_") else BLACK if k.startswith(("face_", "door", "eink"))
                           else CHROME if k.startswith("ring_") else CREAM if k == "cassette" else GREY]]
    sec_world = [(P.orb_to_world(s), c) for s, c in shell_all] + [
        (P.orb_to_world(ref["display"].union(ref["display_adapters"])), SCREEN), (P.orb_to_world(ref["pi4"]), BLUE),
        (P.orb_to_world(ref["tubes"]), "#999999"), (P.orb_to_world(ref["bushings"]), "#b08d57")]
    cr = [(p["local"], CREAM if not k.startswith("power") else "#bfb6a3") for k, p in parts.items()
          if k.startswith(("cradle_", "power_drawer", "deck_plate", "hub_cap", "grille"))]
    drf = CR.drawer_refs()
    extra = [(drf["cells"], "#2a9d8f"), (drf["power_boards"], BLUE), (panels_stowed(), "#1d3557"),
             (CR.speaker_refs(), "#222222"), (CR.keyboard_refs()["keycaps"], AMBER)]
    section_plot(sec_world + cr + extra, "x", 0.0, pv("section_x0.png"), "Section x = 0 (open)")
    section_plot(sec_world + cr + extra, "x", 125.0, pv("section_x125.png"), "Section x = 125: frame, fader, ear")
    section_plot(sec_world + cr + extra, "x", -P.SPK["x"], pv("section_speaker.png"), "Section through the left driver")
    section_plot(sec_world + cr + extra, "y", P.ORB_C_Y, pv("section_pivot.png"), "Section through the pivot axis")


# -----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-stl", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    parts = build_all()
    print(f"built {len(parts)} parts in {time.time() - t0:.0f}s")
    lines, fails = run_checks(parts)
    for ln in lines:
        print(ln)
    print(f"checks done in {time.time() - t0:.0f}s")
    if not a.no_render:
        render_all(parts)
        print(f"renders done in {time.time() - t0:.0f}s")
    if not a.no_stl:
        os.makedirs(STL_DIR, exist_ok=True)
        for f in os.listdir(STL_DIR):
            if f.endswith(".stl") and f[:-4] not in parts:
                os.remove(os.path.join(STL_DIR, f))
        for name, p in parts.items():
            cq.exporters.export(p["print"], os.path.join(STL_DIR, name + ".stl"), tolerance=0.05, angularTolerance=0.1)
    with open(REPORT, "w") as fh:
        fh.write("# Orb build report\n\n| part | qty | printer | material | print size (mm) | orientation |\n"
                 "|---|---|---|---|---|---|\n")
        for name, p in parts.items():
            sx, sy, sz = size(p["print"])
            fh.write(f"| {name} | {p['qty']} | {p['printer']} | {p['mat']} | {sx:.1f} x {sy:.1f} x {sz:.1f} | {p['note']} |\n")
        fh.write("\n## Fit checks\n\n```\n" + "\n".join(lines) + "\n```\n")
    print(f"{fails} check(s) failed; done in {time.time() - t0:.0f}s")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
