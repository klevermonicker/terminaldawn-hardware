"""Build Terminal Dawn: export STLs (print orientation), render previews, run fit checks.

    .venv/bin/python cad/build.py            # everything
    .venv/bin/python cad/build.py --test     # test print only (pad recess, bezel, buttons)
    .venv/bin/python cad/build.py --no-render
"""
import argparse
import math
import os
import sys
import time

import cadquery as cq
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import terminal_dawn as T  # noqa: E402
import power_base as P  # noqa: E402
import audio_bar as A  # noqa: E402
import wrist_rest as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
PREVIEW_DIR = os.path.join(HERE, "previews")
REPORT = os.path.join(HERE, "build_report.md")

QIDI = "QIDI Plus 3"
U1 = "Snapmaker U1"


# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------

def to_bed(shape):
    bb = shape.val().BoundingBox()
    return shape.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def flip(shape):
    return to_bed(shape.rotate((0, 0, 0), (1, 0, 0), 180))


def vol(shape):
    try:
        return shape.val().Volume()
    except Exception:
        return 0.0


def inter_vol(a, b):
    try:
        bba, bbb = a.val().BoundingBox(), b.val().BoundingBox()
        if (bba.xmax < bbb.xmin or bbb.xmax < bba.xmin or bba.ymax < bbb.ymin or bbb.ymax < bba.ymin
                or bba.zmax < bbb.zmin or bbb.zmax < bba.zmin):
            return 0.0
        return abs(a.intersect(b).val().Volume())
    except Exception as e:  # noqa: BLE001
        return float("nan")


def size(shape):
    bb = shape.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen


# -----------------------------------------------------------------------------
# parts
# -----------------------------------------------------------------------------

def build_test():
    deck = T.deck_parts()["deck_center"]
    body, diff = T.bezel_parts()
    cap = T.button_cap()
    coupon = T.test_coupon(deck)
    parts = {
        "test_pad_coupon": dict(world=coupon, print=to_bed(coupon), printer=U1, mat="PETG", qty=1,
                                note="bottom down; no supports"),
        "pad_bezel_body": dict(world=body.translate((0, T.PAD_Y, T.DECK_H)), print=flip(body), printer=U1,
                               mat="PETG dark (multi-material with diffuser)", qty=1, note="top face down; channel keys up"),
        "pad_bezel_diffuser": dict(world=diff.translate((0, T.PAD_Y, T.DECK_H)), print=flip(diff), printer=U1,
                                   mat="PETG translucent (same job as body)", qty=1, note="same orientation as body"),
    }
    cap_z = T.DECK_H + T.MX_STEM_TOP + T.BTN_CAP_ROOF + 0.6
    capw = None
    for sx in (-1, 1):
        c = cap.rotate((0, 0, 0), (1, 0, 0), 180).translate((sx * T.BTN_PITCH / 2, T.BTN_Y, cap_z))
        capw = c if capw is None else capw.union(c)
    parts["button_cap"] = dict(world=capw, print=to_bed(cap), printer=U1, mat="PETG or TPU 95A", qty=2,
                               note="roof down; no supports")
    return parts, deck


def build_all():
    parts, deck_center = build_test()
    deck = T.deck_parts()
    for k in ("deck_left", "deck_center", "deck_right"):
        parts[k] = dict(world=deck[k], print=to_bed(deck[k]), printer=QIDI, mat="ASA (or PETG)", qty=1,
                        note="bottom down; tunnels/recesses bridge (<=10 mm)")
    sp = T.spine_parts()
    for k in ("spine_left", "spine_right"):
        parts[k] = dict(world=sp[k], print=flip(sp[k]), printer=QIDI, mat="ASA", qty=1,
                        note="roof down; port/slot tops bridge (<=17 mm); light slot ribs keep bridges <=14 mm")
    hood = T.rj45_hood()
    parts["rj45_hood"] = dict(world=hood, print=flip(hood), printer=QIDI, mat="ASA", qty=1, note="top down")
    bar = T.splice_bar()
    yf, yr = T.splice_stations()
    bars = None
    for s in (-1, 1):
        for y in (yf, yr):
            b = bar.translate((s * T.SEAM_X, y, 0))
            bars = b if bars is None else bars.union(b)
    parts["splice_bar"] = dict(world=bars, print=to_bed(bar), printer=QIDI, mat="ASA/PETG", qty=4, note="flat")
    ld = T.light_diffuser()
    zc = T.DECK_H + T.LIGHT_SLOT_Z
    ldw = ld.translate((0, T.SPINE_Y0, zc)).union(ld.mirror("YZ").translate((0, T.SPINE_Y0, zc)))
    parts["light_diffuser"] = dict(world=ldw, print=to_bed(ld.rotate((0, 0, 0), (1, 0, 0), -90)), printer=U1,
                                   mat="PETG translucent", qty=2, note="flange down (2nd copy mirrored in slicer)")
    sad = T.hinge_saddle()
    Yh, _ = T.hinge_axis_world()
    sadw = None
    for sx in (-1, 1):
        s_ = sad.translate((sx * T.HINGE_X, Yh, T.SPINE_TOP_Z))
        sadw = s_ if sadw is None else sadw.union(s_)
    parts["hinge_saddle"] = dict(world=sadw, print=to_bed(sad), printer=QIDI, mat="ASA", qty=2,
                                 note="base down; M4 hole is a small horizontal overhang")
    hb = T.housing_body()
    parts["screen_housing"] = dict(world=T.housing_to_world(hb), print=flip(hb), printer=QIDI, mat="ASA", qty=1,
                                   note="face down; window chamfer 45 deg, label recess bridges 11 mm")
    hc = T.housing_cover()
    parts["screen_back_cover"] = dict(world=T.housing_to_world(hc), print=to_bed(hc.rotate((0, 0, 0), (1, 0, 0), 180)),
                                      printer=QIDI, mat="ASA", qty=1, note="inner face down; lugs up")
    spc = T.display_spacer()
    spw = None
    for x, y in T.display_m3_local():
        s_ = spc.translate((x, y, -T.HOUSING_BODY_D))
        spw = s_ if spw is None else spw.union(s_)
    parts["display_spacer"] = dict(world=T.housing_to_world(spw), print=to_bed(spc), printer=QIDI, mat="ASA/PETG",
                                   qty=4, note="upright")
    lb, lt = T.label_plate()
    lpos = (0, T.HOUSING_BOTTOM / 2, -T.LABEL_DEPTH)
    parts["label_plate_base"] = dict(world=T.housing_to_world(lb.translate(lpos)), print=to_bed(lb), printer=U1,
                                     mat="PLA/PETG dark", qty=1, note="multi-material with text")
    parts["label_plate_text"] = dict(world=T.housing_to_world(lt.translate(lpos)), print=lt.translate((0, 0, 0)),
                                     printer=U1, mat="PLA/PETG light (same job)", qty=1,
                                     note="load with label_plate_base, keep coordinates")
    # keep the text registered to the base on the bed
    bb = lb.val().BoundingBox()
    parts["label_plate_text"]["print"] = lt.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
    build_power_base(parts)
    return parts


def build_power_base(parts):
    base = P.base_parts()
    for k in ("base_left", "base_right"):
        parts[k] = dict(world=base[k], print=to_bed(base[k]), printer=QIDI, mat="ASA (or PETG)", qty=1,
                        note="floor down; jack/USB-C/vent tops bridge <=12 mm; e-ink slot open at the top")
    cc, sf = P.cell_ceiling(), P.sleeve_floor()
    parts["cell_ceiling"] = dict(world=cc, print=to_bed(cc), printer=QIDI, mat="PETG/ASA", qty=1,
                                 note="flat, bumper slots down (bridge 6 mm)")
    parts["sleeve_floor"] = dict(world=sf, print=to_bed(sf), printer=QIDI, mat="PETG/ASA", qty=1,
                                 note="flat, lips up, bumper slots down (bridge 6 mm)")
    bt = P.battery_tray()
    parts["battery_tray"] = dict(world=bt, print=to_bed(bt), printer=QIDI, mat="PETG (or ASA)", qty=1,
                                 note="plate down; pocket walls + pillars straight up")
    mc = P.media_cassette()
    parts["media_cassette"] = dict(world=mc, print=to_bed(mc), printer=QIDI, mat="PETG (or ASA)", qty=1,
                                   note="plate down; USB sockets bridge 12.3 mm")
    mg = P.media_gasket()
    parts["media_gasket"] = dict(world=mg, print=to_bed(mg), printer=U1, mat="TPU 95A (85A better)", qty=1,
                                 note="flat; press into the cassette rim groove")
    bm = P.cell_bumper()
    bw = None
    for cx, cy in P.cell_centres():
        b = bm.translate((cx, cy, P.CEIL_Z0 - P.BUMPER_H))
        bw = b if bw is None else bw.union(b)
    parts["cell_bumper"] = dict(world=bw, print=to_bed(bm), printer=U1, mat="TPU 95A", qty=len(P.cell_centres()),
                                note="flat; press into the plate slots (a drop of CA if loose)")
    sp = P.sleeve_plug()
    parts["sleeve_plug"] = dict(world=sp, print=to_bed(sp), printer=U1, mat="TPU 95A", qty=1,
                                note="as modelled; friction fit in the sleeve mouth")
    wr = W.wrist_parts()
    for k in ("wrist_left", "wrist_right"):
        parts[k] = dict(world=wr[k], print=to_bed(wr[k]), printer=QIDI, mat="ASA (or PETG)", qty=1,
                        note="floor down; open back; roof bridges between ribs <= 25 mm")
    pl, pr = W.palm_pads()
    parts["palm_pad"] = dict(world=pl.union(pr), print=to_bed(pr), printer=U1, mat="TPU 95A (85A softer)", qty=2,
                             note="flat; mirror the 2nd copy; press/glue into the recess")
    er = W.eink_retainer()
    parts["eink_retainer"] = dict(world=er, print=to_bed(W.eink_retainer_local().rotate((0, 0, 0), (1, 0, 0), 90)),
                                  printer=QIDI, mat="PETG/ASA", qty=1, note="flat")
    ft, ftt = T.foot(), P.foot_tall()
    feet = tall = None
    for x, y in P.PLATE_FEET:
        f = ft.translate((x, y, P.Z0 - P.TRAY_PLATE_T + T.FOOT_RECESS - T.FOOT_H))
        feet = f if feet is None else feet.union(f)
    for x, y in W.WR_FEET:
        feet = feet.union(ft.translate((x, y, W.Z_BOT + T.FOOT_RECESS - T.FOOT_H)))
    for x, y in P.FLOOR_FEET:
        f = ftt.translate((x, y, P.Z0 + T.FOOT_RECESS - T.FOOT_H - P.TRAY_PLATE_T))
        tall = f if tall is None else tall.union(f)
    for x, y in A.BAR_FEET:
        tall = tall.union(ftt.translate((x, y, P.Z0 + T.FOOT_RECESS - T.FOOT_H - P.TRAY_PLATE_T)))
    pods = T.switch_pod(-1).union(T.switch_pod(1))
    parts["switch_pod"] = dict(world=pods, print=to_bed(T.switch_pod(1)), printer=QIDI, mat="ASA", qty=2,
                               note="base down; one engraved AUD, one PWR (export both sides from switch_pod(side))")
    bar = A.bar_parts()
    for k in ("bar_left", "bar_right"):
        parts[k] = dict(world=bar[k], print=to_bed(bar[k]), printer=QIDI, mat="ASA (or PETG)", qty=1,
                        note="floor down; open top; front-wall openings bridge <=60 mm (see README)")
    bl, br = A.speaker_baffle(-1), A.speaker_baffle(1)
    parts["speaker_baffle"] = dict(world=bl.union(br), print=to_bed(br.rotate((0, 0, 0), (0, 1, 0), -A.SPK_TILT)),
                                   printer=QIDI, mat="ASA/PETG", qty=2,
                                   note="flat; mirror the 2nd copy in the slicer (chamfered corner)")
    mc_ = A.middle_cover()
    parts["bar_cover"] = dict(world=mc_, print=to_bed(mc_), printer=QIDI, mat="ASA/PETG", qty=1, note="flat")
    parts["foot"] = dict(world=feet, print=to_bed(ft), printer=U1, mat="TPU 95A", qty=len(P.PLATE_FEET) + len(W.WR_FEET),
                         note="flat; glue into the tray/cassette plate recesses")
    parts["foot_tall"] = dict(world=tall, print=to_bed(ftt), printer=U1, mat="TPU 95A",
                              qty=len(P.FLOOR_FEET) + len(A.BAR_FEET), note="flat; glue into the base / bar floor recesses")


# -----------------------------------------------------------------------------
# checks
# -----------------------------------------------------------------------------

def run_checks(parts, test_only):
    lines, fails = [], 0

    def rec(ok, msg):
        nonlocal fails
        fails += (not ok)
        lines.append(("PASS " if ok else "FAIL ") + msg)

    beds = {QIDI: (280, 280, 270), U1: (270, 270, 270)}
    for name, p in parts.items():
        sx, sy, sz = size(p["print"])
        lim = min(T.ENVELOPE, *beds[p["printer"]])
        rec(max(sx, sy, sz) <= lim, f"envelope {name}: {sx:.1f} x {sy:.1f} x {sz:.1f} (limit {lim})")

    ref = T.ref_components()
    world = {k: v["world"] for k, v in parts.items()}
    deck_keys = [k for k in ("deck_left", "deck_center", "deck_right") if k in world] or ["test_pad_coupon"]

    def clash(a_name, a, b_name, b, tol=1.0):
        v = inter_vol(a, b)
        rec(v == v and v <= tol, f"clearance {a_name} vs {b_name}: overlap {v:.2f} mm^3")

    # pad / buttons
    for dk in deck_keys:
        clash("pad module", ref["pad"], dk, world[dk])
        clash("MX buttons", ref["mx_buttons_below_plate"], dk, world[dk])
    clash("pad module", ref["pad"], "pad_bezel_body", world["pad_bezel_body"])
    clash("pad module", ref["pad"], "pad_bezel_diffuser", world["pad_bezel_diffuser"])
    for dk in deck_keys:
        clash("pad_bezel_body", world["pad_bezel_body"], dk, world[dk])
        clash("button_cap", world["button_cap"], dk, world[dk])
    # pressed button
    pressed = world["button_cap"].translate((0, 0, -T.MX_TRAVEL))
    for dk in deck_keys:
        clash("button_cap pressed", pressed, dk, world[dk])

    # bezel wall to the keyboard pockets
    dmin = min(math.hypot(x, y - T.PAD_Y) for s in (-1, 1) for x, y in T.kb_outline(s)) - T.KB_POCKET_CLR
    wall = dmin - T.BEZEL_R
    rec(wall >= 1.0, f"bezel OD edge -> keyboard pocket (surface land at the thumb tip): {wall:.2f} mm "
                     f"(pad centre -> PCB edge {dmin + T.KB_POCKET_CLR:.2f})")
    led_wall = dmin - T.DIFFUSER_R_OUT
    rec(led_wall >= 1.5, f"LED channel -> keyboard pocket wall: {led_wall:.2f} mm")
    seat_wall = T.DIFFUSER_R_IN - (T.PAD_R + T.PAD_CLR)
    rec(seat_wall >= 1.2, f"LED channel -> pad seat wall: {seat_wall:.2f} mm")
    lip = T.DIFFUSER_R_IN - (T.PAD_R - T.BEZEL_OVERLAP)
    rim = T.BEZEL_R - T.DIFFUSER_R_OUT
    rec(min(lip, rim) >= 1.2, f"bezel inner lip {lip:.2f} mm, outer rim {rim:.2f} mm")
    if test_only:
        return lines, fails

    # metal keep-out around the pad
    mins = min(math.hypot(x, y - T.PAD_Y) for x, y in T.insert_positions_metal()) - T.PAD_R
    rec(mins >= T.PAD_METAL_KEEPOUT, f"nearest metal fastener to pad edge: {mins:.1f} mm (keep-out {T.PAD_METAL_KEEPOUT})")
    dsw = math.hypot(T.BTN_PITCH / 2, T.PAD_Y - T.BTN_Y) - T.PAD_R - 7
    lines.append(f"INFO MX switch body edge -> pad edge: {dsw:.1f} mm (switch leaves are metal; keep wiring twisted)")

    # seam vs PCB bosses
    dseam = min(abs(abs(x) - T.SEAM_X) for s in (-1, 1) for x, y in T.kb_fp("MountingHole", s)) - T.KB_BOSS_D / 2
    rec(dseam >= 1.0, f"deck seam -> nearest PCB boss edge: {dseam:.2f} mm")
    dtr = abs(T.SEAM_X - T.KB_MCU_X) - T.KB_MCU_TRENCH_W / 2
    rec(dtr >= 1.0, f"deck seam -> keyboard USB trench: {dtr:.2f} mm")

    # keyboards
    for side in ("kb_left", "kb_right"):
        for dk in deck_keys:
            clash(side + " PCB", ref[side + "_pcb"], dk, world[dk])
            clash(side + " switches", ref[side + "_switches"], dk, world[dk])
        clash(side + " PCB", ref[side + "_pcb"], "rj45_hood", world["rj45_hood"])
    # splice inserts must not break into the keyboard pockets
    for s in (-1, 1):
        pocket = (cq.Workplane("XY").polyline(T.kb_outline(s)).close().offset2D(T.KB_POCKET_CLR, "intersection")
                  .extrude(T.DECK_H).translate((0, 0, T.KB_FLOOR)))
        yf, yr = T.splice_stations()
        for y in (yf, yr):
            for dx in T.SPLICE_HOLE_DX:
                for sg in (-1, 1):
                    h = T.cyl(s * T.SEAM_X + sg * dx, y, T.SPLICE_T, T.M3_INSERT_L + 0.2 + 1.0, T.M3_INSERT_D + 2.0)
                    v = inter_vol(h, pocket)
                    rec(v < 0.5, f"splice insert ({s * T.SEAM_X + sg * dx:.0f},{y:.0f}) keeps >=1 mm under pocket: overlap {v:.2f}")

    # spine contents
    for comp in ("pi4", "hub", "pointer_mcu"):
        for k in ("deck_left", "deck_center", "deck_right", "spine_left", "spine_right", "light_diffuser"):
            clash(comp, ref[comp], k, world[k])
    # Pi plugs stay inside: USB/Ethernet end -> free space in the spine; rear edge -> into the audio bar
    inside = ["spine_left", "spine_right", "deck_left", "deck_center", "deck_right"] + \
             [k for k in ("bar_left", "bar_right") if k in world]
    for name, edge, pos, w, h, prot in T.PI_PORTS:
        zc = T.PI_Z0 + T.PI_T + h / 2
        cw, ch = T.PI_CUT[name]
        if edge == "right":
            _, y = T.pi_to_deck(0, pos)
            x0 = T.PI_X0 + T.PI_L + prot
            plug = T.box(x0, x0 + T.PI_END_CLR, y - cw / 2, y + cw / 2, zc - ch / 2, zc + ch / 2)
            others = [ref["hub"], ref["pointer_mcu"]]
        else:
            x, _ = T.pi_to_deck(pos, 0)
            plug = T.box(x - cw / 2, x + cw / 2, T.PI_Y_REAR + prot, T.SPINE_Y1 + 30, zc - ch / 2, zc + ch / 2)
            others = []
        for k in inside:
            clash(f"Pi {name} plug + cable space", plug, k, world[k], tol=0.5)
        for o in others:
            clash(f"Pi {name} plug + cable space", plug, "hub/pointer MCU", o, tol=0.5)
    # stacking
    for a in ("spine_left", "spine_right"):
        for b in ("deck_left", "deck_center", "deck_right"):
            clash(a, world[a], b, world[b])
    clash("spine_left", world["spine_left"], "spine_right", world["spine_right"])
    clash("rj45_hood", world["rj45_hood"], "deck_center", world["deck_center"])
    clash("light_diffuser", world["light_diffuser"], "spine", world["spine_left"].union(world["spine_right"]))
    # screen
    disp = T.housing_to_world(ref["display_local"])
    adapter = T.housing_to_world(ref["display_adapter_local"])
    clash("display", disp, "screen_housing", world["screen_housing"])
    clash("display", disp, "screen_back_cover", world["screen_back_cover"])
    clash("display adapter envelope", adapter, "screen_back_cover", world["screen_back_cover"])
    clash("display adapter envelope", adapter, "screen_housing", world["screen_housing"])
    clash("display adapter envelope", adapter, "display_spacer", world["display_spacer"])
    for a in ("screen_housing", "screen_back_cover"):
        for b in ("spine_left", "spine_right", "hinge_saddle", "deck_center", "rj45_hood"):
            clash(a, world[a], b, world[b])
    clash("hinge_saddle", world["hinge_saddle"], "spine", world["spine_left"].union(world["spine_right"]))

    base_checks(parts, world, rec, clash, lines)

    # summary numbers
    lines.append(f"INFO deck overall: {2 * T.DECK_HALF_W:.1f} (W) x {T.SPINE_Y1:.1f} (D); "
                 f"keyboard surface {T.DECK_H:.1f} high, spine top {T.SPINE_TOP_Z:.1f}")
    lines.append(f"INFO one-piece deck would be {2 * T.DECK_HALF_W:.1f} mm wide > {T.ENVELOPE} envelope -> split at X = +/-{T.SEAM_X}")
    lines.append(f"INFO screen housing {T.HOUSING_W:.1f} x {T.HOUSING_H:.1f} x {T.HOUSING_BODY_D + T.COVER_T:.1f}, tilt {T.SCREEN_TILT} deg")
    return lines, fails


def base_checks(parts, world, rec, clash, lines):
    pref = P.ref_components()
    tref = T.ref_components()
    shell = ["base_left", "base_right", "cell_ceiling", "sleeve_floor", "battery_tray", "media_cassette",
             "sleeve_plug", "eink_retainer"]
    # stacking: power base vs deck / spine, and part vs part
    for a in shell + ["media_gasket", "cell_bumper", "foot", "foot_tall"]:
        for b in ("deck_left", "deck_center", "deck_right", "spine_left", "spine_right", "splice_bar"):
            clash(a, world[a], b, world[b])
    for i, a in enumerate(shell):
        for b in shell[i + 1:]:
            clash(a, world[a], b, world[b])
    for a in ("cell_bumper", "media_gasket"):
        for b in ("base_left", "base_right", "battery_tray", "media_cassette"):
            clash(a, world[a], b, world[b])
    for a, plate in (("foot", ("battery_tray", "media_cassette")), ("foot_tall", ("base_left", "base_right"))):
        for b in plate:
            clash(a, world[a], b, world[b])
    # contents vs every printed part
    contents = ["cells", "holder_floors", "panels", "boards", "jacks", "sticks", "microsd"]
    for c in contents:
        for b in shell + (["cell_bumper"] if c != "cells" else []) + ["media_gasket"]:
            clash(c, pref[c], b, world[b])
    for c in ("panels", "boards"):
        for b in ("deck_left", "deck_center", "deck_right"):
            clash(c, pref[c], b, world[b])
    # wrist rest + front I/O
    wref = W.ref_components()
    wr = ["wrist_left", "wrist_right", "palm_pad", "eink_retainer"]
    for i, a in enumerate(wr):
        for b in wr[i + 1:]:
            clash(a, world[a], b, world[b])
        for b in ("deck_left", "deck_center", "deck_right", "base_left", "base_right", "battery_tray", "media_cassette",
                  "button_cap", "pad_bezel_body", "foot", "foot_tall", "cell_ceiling", "sleeve_floor"):
            clash(a, world[a], b, world[b])
    for c in ("eink", "button", "sd_reader", "usb_ports", "bq24074"):
        for b in wr + ["base_left", "base_right"]:
            clash(c, wref[c], b, world[b])
    for x, y in P.WR_SCREWS:
        ins = T.cyl(x, y, P.Z0, T.M3_INSERT_L + 1, T.M3_INSERT_D + 2.0)
        base = world["base_left"].union(world["base_right"])
        frac = inter_vol(ins, base) / vol(ins)
        rec(frac > 0.6, f"wrist flange screw ({x:.0f},{y:.0f}) lands in a base boss: {frac * 100:.0f}% material around the insert")
    lines.append(f"INFO wrist rest: {W.WR_D:.0f} mm deep, top {W.Z_TOP - (P.Z0 - 6.5):.1f} mm above the table "
                 f"({W.WR_RISE:.0f} mm above the deck surface); overall depth now {A.Y1 - W.FRONT_Y:.0f} mm")

    # preloads: bumpers on the cells, gasket on the plate
    sq = P.CELL_TOP_Z - (P.CEIL_Z0 - P.BUMPER_H)
    ov = inter_vol(world["cell_bumper"], pref["cells"])
    rec(sq > 0.2 and ov > 1.0, f"cell bumpers preload every cell: {sq:.2f} mm squeeze, contact volume {ov:.0f} mm^3 "
                               f"(12 bumpers x {P.BUMPER_W:.0f} mm wide)")
    per = [inter_vol(world["cell_bumper"], P.xcyl(cx - P.CELL_L / 2, cy, P.CELL_AXIS_Z, P.CELL_L, P.CELL_D))
           for cx, cy in P.cell_centres()]
    rec(min(per) > 1.0, f"each cell has its own bumper: min contact {min(per):.1f} mm^3 over {len(per)} cells")
    gs = P.CAS_TOP_Z - P.GASKET_GROOVE + P.GASKET_GROOVE + P.GASKET_PROUD - P.CEIL_Z0
    gv = inter_vol(world["media_gasket"], world["sleeve_floor"])
    rec(gs > 0.2 and gv > 1.0, f"media gasket compressed against the sleeve floor: {gs:.2f} mm, contact {gv:.0f} mm^3")
    lat = P.POCKET_W / 2 - P.HOLDER_W / 2
    rec(lat <= 0.35, f"holder lateral play in its pocket: {lat:.2f} mm per side; pocket walls {P.ROW_TOP_Z - P.Z0:.1f} mm tall "
                     f"(cell axis at {P.CELL_AXIS_Z - P.Z0:.1f})")
    rec(P.ROW_TOP_Z > P.CELL_AXIS_Z + 3.0, f"row walls rise {P.ROW_TOP_Z - P.CELL_AXIS_Z:.1f} mm above the cell axis "
                                          f"(cells cannot hop rows)")
    # removal paths
    pan = pref["panels"]
    path = None
    for dx in (60, 120, 180, 240):
        q = pan.translate((dx, 0, 0))
        path = q if path is None else path.union(q)
    for b in ("base_left", "base_right", "sleeve_floor", "cell_ceiling", "deck_left", "deck_center", "deck_right"):
        clash("panels slide-out path", path, b, world[b])
    for tray, cont in (("battery_tray", ("cells", "holder_floors")), ("media_cassette", ("sticks", "microsd"))):
        moving = world[tray]
        for c in cont:
            moving = moving.union(pref[c])
        for dz in (-3.0, -12.0, -25.0):
            for b in ("base_left", "base_right"):
                clash(f"{tray} drop-out ({dz:+.0f} mm)", moving.translate((0, 0, dz)), b, world[b], tol=0.5)
    # fasteners into the deck: inserts must sit in solid material
    deck = world["deck_left"].union(world["deck_center"]).union(world["deck_right"])
    for x, y in T.BASE_FRONT_COLUMNS:
        ring = T.cyl(x, y, 0, T.M3_INSERT_L + 1.0, T.M3_INSERT_D + 3.0).cut(T.cyl(x, y, -1, 20, T.M3_INSERT_D))
        frac = inter_vol(ring, deck) / max(vol(ring), 1e-6)
        rec(frac > 0.97, f"deck insert for base column ({x:.0f},{y:.0f}) in solid deck: {frac * 100:.0f}% wall")
    sb = {(round(x, 1), round(y, 1)) for x, y in T.spine_boss_positions()}
    rec(all((round(x, 1), round(y, 1)) in sb for x, y in P.REAR_COLUMNS),
        f"rear base columns line up with the {len(P.REAR_COLUMNS)} rear spine inserts (long M3 clamps base+deck+spine)")
    # audio bar
    aref = A.ref_components()
    bar = ["bar_left", "bar_right", "speaker_baffle", "bar_cover"]
    for i, a in enumerate(bar):
        for b in bar[i + 1:]:
            clash(a, world[a], b, world[b])
        for b in ("deck_left", "deck_center", "deck_right", "spine_left", "spine_right", "base_left", "base_right",
                  "battery_tray", "media_cassette", "hinge_saddle", "screen_housing", "screen_back_cover", "foot_tall"):
            clash(a, world[a], b, world[b])
        for c in ("drivers", "amp"):
            clash(c, aref[c], a, world[a])
    for c in ("drivers", "amp"):
        clash(c, aref[c], "Pi plug zone", tref["pi4"])
    # missile switch pods
    for side in (-1, 1):
        body, cover = T.missile_switch_refs(side)
        nm = "AUD" if side < 0 else "PWR"
        for b in ("spine_left", "spine_right", "switch_pod", "deck_left", "deck_center", "deck_right", "hinge_saddle"):
            clash(f"{nm} missile switch body", body, b, world[b])
        for o in ("pi4", "hub", "pointer_mcu"):
            clash(f"{nm} missile switch body", body, o, tref[o])
        for b in ("bar_left", "bar_right", "speaker_baffle", "bar_cover", "screen_housing", "screen_back_cover", "hinge_saddle"):
            clash(f"{nm} switch cover (open)", cover, b, world[b])
    for b in ("spine_left", "spine_right", "hinge_saddle", "screen_housing", "screen_back_cover", "bar_left", "bar_right"):
        clash("switch_pod", world["switch_pod"], b, world[b])
    # speakers -> listener line of sight (seated, ears ~400 mm above the table, ~450 mm in front of the case)
    ear_z = P.Z0 - (T.FOOT_H - T.FOOT_RECESS + P.TRAY_PLATE_T) + 400.0
    front_y = W.FRONT_Y
    blockers = {k: world[k] for k in ("screen_housing", "screen_back_cover", "switch_pod", "spine_left", "spine_right",
                                      "hinge_saddle")}
    for side in (-1, 1):
        (cx, cy, cz), n = A.driver_axis(side)
        for ex in (-75.0, 75.0):
            ear = (ex, front_y - 450.0, ear_z)
            start = cq.Vector(cx + 2 * n[0], cy, cz + 2 * n[2])
            d = cq.Vector(*ear) - start
            ray = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.5, d.Length, start, d.normalized()))
            hit = [k for k, v in blockers.items() if inter_vol(ray, v) > 0.01]
            msg = (f"{'left' if side < 0 else 'right'} driver -> {'left' if ex < 0 else 'right'} ear line of sight "
                   f"{'clear' if not hit else 'blocked by ' + ', '.join(hit)}")
            if (ex < 0) == (side < 0):
                rec(not hit, msg)                      # same-side ear: must be clear
            else:
                lines.append("INFO " + msg + " (cross path; reaches the far ear by diffraction)")
    # screen tilt range vs the bar and the spine
    hb, hc = T.housing_body(), T.housing_cover()
    obstacles = world["bar_left"].union(world["bar_right"]).union(world["speaker_baffle"]).union(world["bar_cover"]) \
        .union(world["switch_pod"])
    ok_tilts = []
    keep = T.SCREEN_TILT
    for tilt in (5, 10, 15, 20, 25, 30, 35, 40):
        T.SCREEN_TILT = tilt
        scr = T.housing_to_world(hb).union(T.housing_to_world(hc))
        if inter_vol(scr, obstacles) <= 1.0 and inter_vol(scr, world["spine_left"].union(world["spine_right"])) <= 1.0:
            ok_tilts.append(tilt)
    T.SCREEN_TILT = keep
    rec(keep in ok_tilts, f"screen clears the audio bar at the modelled {keep} deg; clear tilts: {ok_tilts}")
    lines.append(f"INFO audio bar: {2 * A.X_HALF:.0f} x {A.BAR_D:.0f} x {A.Z_TOP - A.Z_BOT:.1f}; sealed box "
                 f"{A.box_volume_l():.2f} L per 3\" driver, toed out {A.SPK_TILT:.0f} deg")
    # e-ink sight line: the window must be in front of the active area
    lines.append(f"INFO power base: {P.BASE_H:.1f} mm tall; deck surface now {P.BASE_H + T.DECK_H:.1f} mm above the table "
                 f"(+{T.FOOT_H - T.FOOT_RECESS:.0f} mm feet); spine top {P.BASE_H + T.SPINE_TOP_Z:.1f}")
    n = len(P.cell_centres())
    wh = n * P.CELL_WH
    lines.append(f"INFO battery: {n} x 18650 1S{n}P ~ {wh:.0f} Wh; ~{wh * 0.85 / 5:.0f} h at 5 W, ~{wh * 0.85 / 7:.0f} h at 7 W; "
                 f"cells ~{n * 48 / 1000:.2f} kg")
    lines.append(f"INFO sleeve: {P.PANEL_N} x P105 ({P.PANEL_L:.0f} x {P.PANEL_W:.0f} x {P.PANEL_T}); "
                 f"slot {P.PANEL_L + 1:.0f} x {P.SLEEVE_Y1 - P.SLEEVE_Y0:.1f} x {-P.SLEEVE_Z0:.1f}")
    lines.append(f"INFO media: {P.STICKS_PER_ROW * P.STICK_ROWS} USB sticks (body up to {P.STICK_BODY[0]:.0f} x "
                 f"{P.STICK_BODY[1]:.0f} x {P.STICK_BODY[2]}), {P.SD_COLS * P.SD_PER_COL} microSD, desiccant pocket")
    lines.append("INFO the Pi floor vents now open into the panel sleeve and its rear edge into the audio bar; "
                 "the spine roof vents carry the airflow (fit a Pi 4 heatsink)")


# -----------------------------------------------------------------------------
# rendering (matplotlib, no OpenGL needed)
# -----------------------------------------------------------------------------

def tess(shape, tol=0.4):
    verts, tris = shape.val().tessellate(tol, 0.5)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v, np.array(tris)


def render(items, path, elev=28, azim=-60, title=None, size=(1600, 1000)):
    """Offscreen VTK render (z-buffered). azim/elev follow the matplotlib convention."""
    import vtk

    ren = vtk.vtkRenderer()
    ren.SetBackground(0.96, 0.96, 0.95)
    for shape, color in items:
        v, t = tess(shape, 0.15)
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
        import matplotlib.colors as mc
        actor.GetProperty().SetColor(*mc.to_rgb(color))
        actor.GetProperty().SetSpecular(0.15)
        ren.AddActor(actor)
        # crease edges for the angular look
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
    cam.Zoom(1.15)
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
    """2D cross-section through a plane normal to X or Y, drawn to scale with a 1 mm grid."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    fig, ax = plt.subplots(figsize=(13, 5), dpi=120)
    for shape, color in items:
        if axis == "x":
            slab = T.box(at - 0.01, at + 0.01, -1000, 1000, -1000, 1000)
        else:
            slab = T.box(-1000, 1000, at - 0.01, at + 0.01, -1000, 1000)
        try:
            cut = shape.intersect(slab)
            faces = cut.faces("<X" if axis == "x" else "<Y").vals()
        except Exception:
            continue
        for f in faces:
            vs, ts = f.tessellate(0.05)
            uv = [(v.y, v.z) if axis == "x" else (v.x, v.z) for v in vs]
            for t in ts:
                ax.add_patch(Polygon([uv[i] for i in t], closed=True, facecolor=color, edgecolor=color, linewidth=0.2))
            for e in f.Edges():
                pp = [(p.y, p.z) if axis == "x" else (p.x, p.z) for p in e.positions([i / 12 for i in range(13)])]
                ax.plot([q[0] for q in pp], [q[1] for q in pp], color="black", linewidth=0.5)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.grid(True, which="both", linewidth=0.3)
    ax.minorticks_on()
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


DARK, MID, ACCENT, GLOW, REF = "#3a3d42", "#55595f", "#b8432f", "#ffb347", "#6fa8dc"


def render_all(parts, test_only):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    ref = T.ref_components()
    w = {k: v["world"] for k, v in parts.items()}
    test_items = [(w["test_pad_coupon"], MID), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
                  (w["button_cap"], ACCENT), (ref["pad"], REF)]
    render(test_items, os.path.join(PREVIEW_DIR, "test_print_assembled.png"), elev=35, azim=-65,
           title="Test print: pad recess + iris bezel + MX click buttons (pad module in blue)")
    section_plot([(w["test_pad_coupon"], MID), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
                  (ref["pad"], REF), (w["button_cap"], ACCENT)], "x", 0.0,
                 os.path.join(PREVIEW_DIR, "test_print_section_x0.png"),
                 "Section X=0 (Y right, Z up): pad seat, cavity, LED channel, wire path to buttons")
    section_plot([(w["test_pad_coupon"], MID), (w["button_cap"], ACCENT), (ref["mx_buttons_below_plate"], "#999999")],
                 "y", T.BTN_Y, os.path.join(PREVIEW_DIR, "test_print_section_buttons.png"),
                 "Section through the buttons (X right, Z up): MX plate 1.5 mm, under-plate cavity")
    if test_only:
        return
    base_items = [(w["bar_left"], DARK), (w["bar_right"], MID), (w["speaker_baffle"], MID), (w["bar_cover"], DARK),
                  (w["switch_pod"], DARK),
                  (w["base_left"], MID), (w["base_right"], DARK), (w["sleeve_plug"], "#222222"),
                  (w["foot"], "#222222"), (w["foot_tall"], "#222222"), (w["battery_tray"], ACCENT),
                  (w["media_cassette"], ACCENT), (w["eink_retainer"], MID),
                  (w["wrist_left"], MID), (w["wrist_right"], DARK), (w["palm_pad"], "#222222")]
    items = base_items + [(w["deck_left"], DARK), (w["deck_center"], MID), (w["deck_right"], DARK),
             (w["spine_left"], MID), (w["spine_right"], DARK), (w["light_diffuser"], GLOW),
             (w["rj45_hood"], DARK), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
             (w["button_cap"], ACCENT), (w["hinge_saddle"], ACCENT),
             (w["screen_housing"], DARK), (w["screen_back_cover"], MID), (w["label_plate_base"], MID),
             (w["label_plate_text"], GLOW),
             (ref["kb_left_pcb"], "#2f5d3a"), (ref["kb_right_pcb"], "#2f5d3a"),
             (ref["kb_left_switches"], "#777777"), (ref["kb_right_switches"], "#777777"),
             (T.housing_to_world(ref["display_local"]), "#111111")]
    render(items, os.path.join(PREVIEW_DIR, "assembly_iso.png"), elev=24, azim=-62, title="Terminal Dawn - assembly")
    render(items, os.path.join(PREVIEW_DIR, "assembly_rear.png"), elev=20, azim=125, title="Rear: Pi ports, vents, hinge")
    render(items, os.path.join(PREVIEW_DIR, "assembly_side.png"), elev=0, azim=0, title="Right side (screen tilt, port wall)")
    pref = P.ref_components()
    out = pref["panels"].translate((235, 0, 0))
    render(items + [(out, "#1d3557")], os.path.join(PREVIEW_DIR, "assembly_solar.png"), elev=30, azim=-35,
           title="Panels slid out of the sleeve (stay plugged into the side jacks)")
    inside = [(w["base_left"], MID), (w["base_right"], DARK), (w["battery_tray"], ACCENT), (w["media_cassette"], ACCENT),
              (w["media_gasket"], "#222222"), (w["eink_retainer"], MID), (pref["cells"], "#2a9d8f"),
              (pref["boards"], "#d9a400"), (pref["sticks"], REF), (pref["microsd"], "#e9c46a"),
              (pref["jacks"], "#999999")]
    render(inside, os.path.join(PREVIEW_DIR, "base_inside_top.png"), elev=90, azim=-90,
           title="Power base, plates off: 12 cells (left), media cassette (right), charger/boost/BMS row (rear)")
    render(inside, os.path.join(PREVIEW_DIR, "base_inside_iso.png"), elev=45, azim=-60, title="Power base internals")
    aref = A.ref_components()
    tref = T.ref_components()
    rear = [(w["bar_left"], DARK), (w["bar_right"], MID), (aref["drivers"], "#222222"), (aref["amp"], "#d9a400"),
            (w["spine_left"], MID), (w["spine_right"], DARK), (tref["pi4"], REF), (tref["hub"], "#d9a400"),
            (tref["pointer_mcu"], "#d9a400"), (w["deck_left"], DARK), (w["deck_center"], MID), (w["deck_right"], DARK),
            (w["base_left"], MID), (w["base_right"], DARK)]
    render(rear, os.path.join(PREVIEW_DIR, "bar_inside_iso.png"), elev=50, azim=-110,
           title="Audio bar open: sealed 3\" boxes at the ends, amp + Pi rear ports in the middle bay")
    wref = W.ref_components()
    front = [(w["wrist_left"], MID), (w["wrist_right"], DARK), (w["palm_pad"], "#222222"), (w["base_left"], MID),
             (w["base_right"], DARK), (w["deck_left"], DARK), (w["deck_center"], MID), (w["deck_right"], DARK),
             (w["pad_bezel_body"], DARK), (w["button_cap"], ACCENT), (wref["eink"], "#9aa5a0"),
             (wref["usb_ports"], "#555555"), (wref["sd_reader"], "#2a9d8f"), (wref["bq24074"], "#d9a400")]
    render(front, os.path.join(PREVIEW_DIR, "front_panel.png"), elev=12, azim=-90,
           title="Front: SD over 3 x USB (left) | USB-C charge | status button + e-ink (right)")
    plates = inside + [(w["cell_ceiling"], "#8d99ae"), (w["sleeve_floor"], "#8d99ae"), (w["cell_bumper"], "#222222"),
                       (pref["panels"], "#1d3557")]
    render(plates, os.path.join(PREVIEW_DIR, "base_plates_iso.png"), elev=40, azim=-60,
           title="Power base: plates + panels in the sleeve")
    under = [(w["base_left"], MID), (w["base_right"], DARK), (w["battery_tray"], ACCENT), (w["media_cassette"], ACCENT),
             (w["foot"], "#222222"), (w["foot_tall"], "#222222")]
    render(under, os.path.join(PREVIEW_DIR, "base_underside.png"), elev=-60, azim=-60,
           title="Underside: battery tray (left) and media cassette (right) drop out")
    cx = P.cell_centres()[-1][0]
    section_plot([(w["base_left"], MID), (w["battery_tray"], ACCENT), (w["sleeve_floor"], "#8d99ae"),
                  (w["cell_bumper"], "#222222"), (pref["cells"], "#2a9d8f"), (pref["panels"], "#1d3557"),
                  (w["deck_center"], DARK), (w["deck_left"], DARK)], "x", cx,
                 os.path.join(PREVIEW_DIR, "base_section_cells.png"),
                 f"Section X={cx:.0f} (Y right, Z up): tray row walls, TPU bumpers on every cell, panels in the sleeve")
    cy = P.cell_centres()[2][1]
    section_plot([(w["base_left"], MID), (w["base_right"], DARK), (w["battery_tray"], ACCENT), (w["cell_ceiling"], "#8d99ae"),
                  (w["sleeve_floor"], "#8d99ae"), (w["cell_bumper"], "#222222"), (pref["cells"], "#2a9d8f"),
                  (pref["panels"], "#1d3557"), (w["media_cassette"], ACCENT), (pref["sticks"], REF)], "y", cy,
                 os.path.join(PREVIEW_DIR, "base_section_row.png"),
                 f"Section Y={cy:.0f} (X right, Z up): two cells per row, bus-gap pillars, sleeve, cassette")
    deck_items = [(w["deck_left"], DARK), (w["deck_center"], MID), (w["deck_right"], DARK),
                  (ref["pi4"], REF), (ref["hub"], "#d9a400"), (ref["pointer_mcu"], "#d9a400"),
                  (ref["kb_left_pcb"], "#2f5d3a"), (ref["kb_right_pcb"], "#2f5d3a"), (ref["pad"], REF)]
    render(deck_items, os.path.join(PREVIEW_DIR, "deck_top.png"), elev=90, azim=-90, title="Deck (3 pieces) - top view")
    render(deck_items, os.path.join(PREVIEW_DIR, "deck_iso.png"), elev=40, azim=-55, title="Deck + electronics (spine removed)")
    under = [(w["deck_left"], DARK), (w["deck_center"], MID), (w["deck_right"], DARK), (w["splice_bar"], ACCENT)]
    render(under, os.path.join(PREVIEW_DIR, "deck_underside.png"), elev=-60, azim=-60,
           title="Deck underside: splice bars, base inserts")


# -----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    parts = build_test()[0] if a.test else build_all()
    print(f"built {len(parts)} parts in {time.time() - t0:.0f}s")
    os.makedirs(STL_DIR, exist_ok=True)
    lines, fails = run_checks(parts, a.test)
    for ln in lines:
        print(ln)
    if not a.no_render:
        render_all(parts, a.test)
    for name, p in parts.items():
        cq.exporters.export(p["print"], os.path.join(STL_DIR, name + ".stl"), tolerance=0.02, angularTolerance=0.1)
    with open(REPORT if not a.test else REPORT.replace(".md", "_test.md"), "w") as fh:
        fh.write("# Build report\n\n| part | qty | printer | material | print size (mm) | orientation |\n|---|---|---|---|---|---|\n")
        for name, p in parts.items():
            sx, sy, sz = size(p["print"])
            fh.write(f"| {name} | {p['qty']} | {p['printer']} | {p['mat']} | {sx:.1f} x {sy:.1f} x {sz:.1f} | {p['note']} |\n")
        fh.write("\n## Fit checks\n\n```\n" + "\n".join(lines) + "\n```\n")
    print(f"{fails} check(s) failed; done in {time.time() - t0:.0f}s")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
