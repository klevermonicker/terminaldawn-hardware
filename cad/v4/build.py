"""Build Terminal Dawn (hand-wired slim layout): export STLs (print orientation), render previews, run fit checks.

    .venv/bin/python cad/build.py            # everything
    .venv/bin/python cad/build.py --test     # test print only (pad seat + bezel + switch cutouts)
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
import deck as DK  # noqa: E402
import block as B  # noqa: E402
import console as C  # noqa: E402
import base as BS  # noqa: E402
import lid as L  # noqa: E402
import flank as F  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
PREVIEW_DIR = os.path.join(HERE, "previews")
REPORT = os.path.join(HERE, "build_report.md")

QIDI = "QIDI Plus 3"
U1 = "Snapmaker U1"
TABLE_Z = T.TABLE_Z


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
    except Exception:  # noqa: BLE001
        return float("nan")


def size(shape):
    bb = shape.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen


def part(world, print_, printer, mat, qty, note):
    return dict(world=world, print=print_, printer=printer, mat=mat, qty=qty, note=note)


# -----------------------------------------------------------------------------
# parts
# -----------------------------------------------------------------------------

def build_test():
    plates, _ = DK.shell_parts()
    body, diff = DK.bezel_parts()
    coupon = DK.test_coupon(plates["deck_plate_right"])
    at = (0, T.PAD_Y, T.PLATE_TOP_Z)
    parts = {
        "test_pad_coupon": part(coupon, flip(coupon), U1, "PETG", 1,
                                "plate face down; pad seat, LED channel and 4 MX cutouts at full size"),
        "pad_bezel_body": part(body.translate(at), flip(body), U1, "PETG dark (multi-material with diffuser)", 1,
                               "top face down; channel keys up"),
        "pad_bezel_diffuser": part(diff.translate(at), flip(diff), U1, "PETG translucent (same job)", 1,
                                   "same orientation as the body"),
    }
    return parts, plates


def build_all():
    parts, plates = build_test()
    for k in ("deck_plate_left", "deck_plate_right"):
        parts[k] = part(plates[k], flip(plates[k]), QIDI, "ASA (or PETG)", 1,
                        "plate face down: cutouts, clip reliefs and pillars need no support")
    fl = DK.floor_parts()
    for k in fl:
        parts[k] = part(fl[k], to_bed(fl[k]), QIDI, "ASA/PETG", 1, "flat; half-lap at the seam")
    cs = C.shell_parts()
    inserts = F.block_inserts()
    cs = {k: v.cut(inserts) for k, v in cs.items()}
    slope_down = lambda s_: to_bed(s_.rotate((0, 0, 0), (1, 0, 0), 90.0 + T.CONSOLE_SLOPE))  # noqa: E731
    for k in cs:
        parts[k] = part(cs[k], slope_down(cs[k]), QIDI, "ASA (or PETG)", 1,
                        "slope face down: walls lean <= 35 deg, the grille and window need no support")
    parts["speaker_clamp"] = part(C.clamp_rings_world(), to_bed(C.clamp_ring_local()), QIDI, "PETG/ASA", 2, "flat")
    parts["eink_retainer"] = part(C.eink_retainer_world(), to_bed(C.eink_retainer_local()), QIDI, "PETG/ASA", 1, "flat")
    sh = B.shell_parts()
    hb = BS.hinge_brackets()
    for k in sh:
        side = (-500, B.SPLIT_X) if k == "block_left" else (B.SPLIT_X, 500)
        w_ = sh[k].union(hb.intersect(T.box(side[0], side[1], -500, 500, -500, 500))).cut(inserts)
        parts[k] = part(w_, to_bed(w_), QIDI, "ASA (or PETG)", 1,
                        "floor down, open top; tray ledges have 45 deg undersides; bay opening top bridges 88 mm")
    for piece in ("left", "right"):
        c = B.cover(piece, "front")
        parts["cover_front_" + piece] = part(c, flip(c), QIDI, "ASA", 1, "top face down (the door lip prints upward)")
        h = B.cover(piece, "hatch")
        parts["hatch_" + piece] = part(h, flip(h), QIDI, "ASA", 1, "top face down")
    tr = B.tray()
    parts["media_tray"] = part(tr, to_bed(tr), QIDI, "PETG (or ASA)", 1, "floor down; USB sockets bridge 12.3 mm")
    dr = B.door("closed")
    parts["bay_door"] = part(dr, to_bed(dr.rotate((0, 0, 0), (1, 0, 0), 90)), QIDI, "ASA", 1,
                             "outer face down; tongues up")
    parts["cell_bumper"] = part(B.bumpers_world(), to_bed(B.bumper()), U1, "TPU 95A", len(B.cell_centres()),
                                "flat; press into the left cover's slots")
    tc = B.tower_core(1)
    parts["hinge_saddle"] = part(B.saddles_world(), to_bed(tc.rotate((0, 0, 0), (0, 1, 0), -90)), QIDI,
                                 "ASA, 6 walls, 40% infill", 2, "inner face down (second copy mirrored)")
    for side, nm in ((1, "right"), (-1, "left")):
        f = F.flank(side)
        parts["flank_" + nm] = part(f, to_bed(f.rotate((0, 0, 0), (0, 1, 0), -90 * side)), QIDI, "ASA", 1,
                                    "inner face down; the strata and counterbores print upward")
    bp = BS.base_parts()
    for k in bp:
        parts[k] = part(bp[k], to_bed(bp[k]), QIDI, "PETG (or ASA)", 1, "floor down; half-lap at the Y split")
    for side, nm in ((-1, "left"), (1, "right")):
        a = BS.leaf_a_local(side)
        b = BS.leaf_b_local(side)
        parts[f"tailgate_a_{nm}"] = part(BS.stow(a), to_bed(a), QIDI, "PETG/ASA", 1, "flat, ledge + hubs up")
        parts[f"tailgate_b_{nm}"] = part(BS.stow(BS.leaf_b_local(side, folded=True)), to_bed(b), QIDI, "PETG/ASA", 1,
                                         "flat")
    lb = L.body()
    parts["lid_body"] = part(L.lid_to_world(lb), flip(lb), QIDI, "ASA", 1,
                             "front face down; window chamfer 40 deg; lugs print as plates from the bed")
    lc = L.back_cover()
    parts["lid_back"] = part(L.lid_to_world(lc), to_bed(lc), QIDI, "ASA", 1, "flat")
    vs = L.visor()
    parts["visor"] = part(L.lid_to_world(vs), to_bed(vs.rotate((0, 0, 0), (1, 0, 0), 90)), QIDI, "ASA", 1,
                          "flat; add a TPU strip along its edge (it lands on the deck)")
    parts["display_clamp"] = part(L.lid_to_world(L.display_clamps()), to_bed(L.display_clamp(1, 1)), QIDI, "PETG/ASA",
                                  4, "flat; a strip of 1 mm foam on the face that bears on the panel")
    sl_ = L.status_light()
    parts["status_light"] = part(L.lid_to_world(sl_), to_bed(sl_), U1, "PETG translucent amber", 1,
                                 "flange down; press into the slit from inside the lid")
    rk = L.rack()
    parts["sd_rack"] = part(L.lid_to_world(rk), to_bed(rk.rotate((0, 0, 0), (1, 0, 0), 180)), U1, "TPU 95A", 1,
                            "mouths up; snaps into the frame inside the lid")
    ap = L.access_panel()
    parts["sd_panel"] = part(L.lid_to_world(ap), to_bed(ap), QIDI, "ASA", 1,
                             "outer face down; 2 x 6x2 magnets (and 2 in the back cover's pads)")
    parts["sd_slit_coupon"] = part(L.slit_coupon().translate((-60, 0, 0)), to_bed(L.slit_coupon()), U1, "TPU 95A", 1,
                                   "print first: 1-4 dots = throat 0.35 / 0.45 / 0.55 / 0.65 mm")
    ft = T.foot()
    feet = [ft.translate((x, y, -T.BAY_H + T.FOOT_RECESS - T.FOOT_H)) for x, y in BS.FEET]
    parts["foot"] = part(T.union_all(feet), to_bed(ft), U1, "TPU 95A", len(feet), "flat; glue into the recesses")
    return parts


# -----------------------------------------------------------------------------
# checks
# -----------------------------------------------------------------------------

DECK_PARTS = ["deck_plate_left", "deck_plate_right", "deck_floor_left", "deck_floor_right", "pad_bezel_body",
              "pad_bezel_diffuser"]
CONSOLE_PARTS = ["console_left", "console_right", "speaker_clamp", "eink_retainer"]
BLOCK_PARTS = ["flank_left", "flank_right", "block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "media_tray", "bay_door", "cell_bumper",
               "hinge_saddle"]
BASE_PARTS = ["base_front_left", "base_front_right", "base_back_left", "base_back_right", "tailgate_a_left",
              "tailgate_a_right", "tailgate_b_left", "tailgate_b_right", "foot"]
LID_PARTS = ["lid_body", "lid_back", "visor", "display_clamp", "sd_rack", "sd_panel", "status_light"]
TOUCH_OK = {("cell_bumper", "hatch_left")}
SEGMENTED = {"pad_bezel_diffuser"}      # several separate pieces by design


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

    w = {k: v["world"] for k, v in parts.items()}
    dref = DK.ref_components()

    def clash(an, a, bn, b, tol=1.0):
        v = inter_vol(a, b)
        rec(v == v and v <= tol, f"clearance {an} vs {bn}: overlap {v:.2f} mm^3")

    plate_keys = [k for k in ("deck_plate_left", "deck_plate_right") if k in w] or ["test_pad_coupon"]
    for k in plate_keys:
        clash("pad module", dref["pad"], k, w[k])
        clash("pad_bezel_body", w["pad_bezel_body"], k, w[k])
    clash("pad module", dref["pad"], "pad_bezel_body", w["pad_bezel_body"])
    clash("pad module", dref["pad"], "pad_bezel_diffuser", w["pad_bezel_diffuser"])
    clash("keycaps", dref["keycaps"], "pad_bezel_body", w["pad_bezel_body"])
    seat_wall = T.DIFFUSER_R_IN - (T.PAD_R + T.PAD_CLR)
    rec(seat_wall >= 1.2, f"LED channel -> pad seat wall: {seat_wall:.2f} mm")
    lip, rim = T.DIFFUSER_R_IN - (T.PAD_R - T.BEZEL_OVERLAP), T.BEZEL_R - T.DIFFUSER_R_OUT
    rec(min(lip, rim) >= 1.2, f"bezel inner lip {lip:.2f} mm, outer rim {rim:.2f} mm")
    if test_only:
        for k in plate_keys:
            clash("switch bodies", dref["switch_bodies"], k, w[k])
        return lines, fails

    # --- every printed part is one piece per copy (catches slivers and parts that never joined up)
    for k, p in parts.items():
        if k in SEGMENTED:
            continue
        n = p["world"].solids().size()
        rec(n == p["qty"], f"{k}: {n} solid(s) for {p['qty']} cop{'y' if p['qty'] == 1 else 'ies'}")

    # --- every printed part against every other (assembled: lid at SCREEN_TILT, door closed, tailgate stowed)
    names = list(parts)
    names.remove("test_pad_coupon")
    names.remove("sd_slit_coupon")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (a, b) in TOUCH_OK or (b, a) in TOUCH_OK:
                continue
            v = inter_vol(w[a], w[b])
            if v > 0.01:
                rec(v == v and v <= 1.0, f"clearance {a} vs {b}: overlap {v:.2f} mm^3")
    lines.append(f"INFO all {len(names) * (len(names) - 1) // 2} part pairs checked; only touching pairs are listed")

    # --- keyboard internals
    deck_printed = ["deck_plate_left", "deck_plate_right", "deck_floor_left", "deck_floor_right"]
    for c in ("switch_bodies", "wiring", "kb_mcu", "pad"):
        for k in deck_printed:
            clash(c, dref[c], k, w[k])
    for k in deck_printed + ["console_left", "console_right"]:
        clash("kb_usb_lead", dref["kb_usb_lead"], k, w[k], tol=2.0)
    dmin = min(math.hypot(x, y - T.PAD_Y) for x, y, r in T.switches()) - 7.0 - T.PAD_R
    rec(dmin >= T.PAD_METAL_KEEPOUT, f"nearest switch body to the pad edge: {dmin:.1f} mm (keep-out {T.PAD_METAL_KEEPOUT})")
    dscrew = min(math.hypot(x, y - T.PAD_Y) for x, y in DK.pillar_positions() if DK.is_screw_pillar(x, y)) - T.PAD_R
    rec(dscrew >= T.PAD_METAL_KEEPOUT, f"nearest floor screw to the pad edge: {dscrew:.1f} mm")
    rec(T._gap_is_clear(T.DECK_SEAM_X), f"plate seam X={T.DECK_SEAM_X:.1f} runs in a column gap (no cutout crossed)")
    caps = dref["keycaps"]
    for k in CONSOLE_PARTS + BLOCK_PARTS + LID_PARTS:
        clash("keycaps (unpressed)", caps, k, w[k])

    # --- console contents
    cref = C.ref_components()
    for c in ("drivers", "eink", "buttons", "status_button", "eink_mcu"):
        for k in ("console_left", "console_right", "speaker_clamp", "eink_retainer", "deck_floor_left",
                  "deck_floor_right", "block_left", "block_right"):
            clash(c, cref[c], k, w[k])
    clash("drivers", cref["drivers"], "buttons", cref["buttons"])
    clash("eink_mcu", cref["eink_mcu"], "buttons", cref["buttons"])
    lines.append(f"INFO console: {T.CONSOLE_D:.0f} mm deep, {T.CONSOLE_SLOPE:.0f} deg slope, back edge {T.CONSOLE_BACK_Z:.1f} "
                 f"up; sealed box {C.box_volume_l() * 1000:.0f} cc per CE54N-4")

    # --- block contents
    bref = B.ref_components()
    shell = ["block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right"]
    for c in ("holders", "cells", "boards", "pi4", "pi_plugs", "sticks", "usb_ports", "sd_reader",
              "usbc_panel", "panel_jacks"):
        for k in shell + ["cell_bumper", "deck_floor_left", "deck_floor_right", "console_left", "console_right",
                          "bay_door"] + (["media_tray"] if c != "sticks" else []):
            if c == "holders" and k == "cell_bumper":
                continue
            clash(c, bref[c], k, w[k])
    clash("sticks", bref["sticks"], "media_tray", w["media_tray"], tol=5.0)
    for a, b in (("boards", "pi4"), ("boards", "pi_plugs"), ("boards", "usb_ports"), ("boards", "sd_reader"),
                 ("pi_plugs", "usb_ports"), ("pi4", "usb_ports"), ("pi4", "sd_reader"), ("boards", "holders"),
                 ("usbc_panel", "boards"), ("panel_jacks", "boards"), ("pi_plugs", "panel_jacks"),
                 ("pi_plugs", "usbc_panel")):
        clash(a, bref[a], b, bref[b])
    per = [inter_vol(w["cell_bumper"], T.box(cx - 15, cx + 15, cy - 15, cy + 15, 0, 200).intersect(bref["holders"]))
           for cx, cy in B.cell_centres()]
    rec(min(per) > 10.0, f"each holder pressed by its own bumper: {B.BUMPER_SQUEEZE:.1f} mm squeeze, min contact "
                         f"{min(per):.0f} mm^3 over {len(per)} holders")
    lat = (B.POCKET_X - B.HOLDER_W) / 2
    rec(lat <= 0.35, f"holder play in its pocket: {lat:.2f} mm per side; pocket walls {B.GRID_WALL_H:.0f} mm tall")

    # --- door: slides the whole way, and the two jobs (bay shut / ports covered)
    door_open = B.door("open")
    fixed = {k: w[k] for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "console_left",
                               "console_right", "hinge_saddle", "lid_body", "lid_back", "visor")}
    worst = 0.0
    for x in [i * B.DOOR_TRAVEL / 8 for i in range(9)]:
        d = B.door("closed").translate((x, 0, 0))
        for k, v in fixed.items():
            worst = max(worst, inter_vol(d, v))
    rec(worst <= 1.0, f"door slides its full {B.DOOR_TRAVEL:.0f} mm without touching the block, covers, console, "
                      f"saddles or lid: worst overlap {worst:.2f} mm^3")
    def covers(x0, x1, z0, z1, state):
        dx = B.door_x(state)
        return dx - B.DOOR_W / 2 <= x0 and dx + B.DOOR_W / 2 >= x1 and B.DOOR_Z0 + B.DOOR_TONGUE[1] <= z0 and \
            B.WALL_TOP - B.LIP[1] - 0.5 >= z1 - 0.5
    rec(covers(B.PART_ML[1], B.PART_R[0], B.BAY_Z0, B.BAY_Z1, "closed"),
        f"door closed spans the whole bay opening (X +/-{B.PART_R[0]:.0f}, Z {B.BAY_Z0:.0f}..{B.BAY_Z1:.0f})")
    clash("plugged sticks + SD card (door closed)", bref["plugged"], "bay_door", w["bay_door"])
    v = inter_vol(bref["plugged"], door_open)
    lines.append(f"INFO door open over plugged-in sticks: overlap {v:.0f} mm^3 -> the door can't open with media "
                 f"plugged in (by design: unplug, put it back, take another)")
    sd_z = B.PORT_BLOCK[3] + B.SD_SLOT_DZ
    rec(covers(min(B.USB_XS) - B.USB_CUT[0] / 2, max(B.USB_XS) + B.USB_CUT[0] / 2, B.USB_Z - B.USB_CUT[1] / 2,
               sd_z + B.SD_CUT[1] / 2, "open") and B.door_x("open") - B.DOOR_W / 2 >= B.PART_R[0] - 0.5,
        "door open covers all 3 USB-A openings and the SD slot, and clears the bay opening")
    for k in ("cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "console_left", "console_right"):
        clash("door open", door_open, k, w[k])
    clash("plugged sticks", bref["plugged"], "console", w["console_left"].union(w["console_right"]))
    clash("plugged sticks", bref["plugged"], "keycaps", caps)

    # --- media tray out through the bay (door open)
    moving = w["media_tray"].union(bref["sticks"])
    for dy in (20.0, 50.0, 80.0, 110.0):
        m = moving.translate((0, -dy, 0))
        for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "console_left", "console_right",
                  "hinge_saddle", "lid_body", "visor"):
            clash(f"tray pulled out {dy:.0f} mm", m, k, w[k], tol=0.5)
        clash(f"tray pulled out {dy:.0f} mm", m, "bay_door (open)", door_open, tol=0.5)

    # --- lid internals (local frame): display, driver board, cards, rack
    lref_l = L.ref_components_local()
    lid_local = {"lid_body": L.body(), "lid_back": L.back_cover(), "visor": L.visor(), "display_clamp": L.display_clamps(),
                 "sd_rack": L.rack(), "sd_panel": L.access_panel()}
    for c in ("display", "display_adapter", "microsd"):
        for k, v in lid_local.items():
            if (c, k) == ("microsd", "sd_rack"):
                continue
            clash(c, lref_l[c], k, v)
    pinch = L.RACK_ROWS * L.RACK_COLS * L.CARD_W * L.PINCH_L * (L.CARD_T - L.PINCH_W) * 1.05
    clash("microsd (cards pinched by the throats)", lref_l["microsd"], "sd_rack", lid_local["sd_rack"], tol=pinch)
    clash("display", lref_l["display"], "display_adapter", lref_l["display_adapter"])
    v = inter_vol(L.microsd_cards(L.CARD_STOP + 0.3), lid_local["sd_panel"])
    rec(v > 1.0, f"a card backing out {L.CARD_STOP + 0.3:.1f} mm hits the access panel ({v:.0f} mm^3): panel holds them in")
    held = (L.MOUTH_Z - L.PINCH_AT - L.PINCH_L) - (L.TAIL_Z - L.CARD_L)
    lines.append(f"INFO each card is pinched by its throat until pulled {held:.1f} mm of its {L.CARD_L - L.CARD_TAIL:.0f} mm "
                 f"insertion")
    v = inter_vol(L.rack(), L.rack_frame())
    rec(v <= 1.0, f"rack snaps into its frame (overlap {v:.2f} mm^3)")
    lines.append(f"INFO lid: {L.LID_W:.0f} x {L.LID_H:.0f} x {L.LID_D:.0f}; {T.LENS_W:.0f} x {T.LENS_H:.0f} glass, "
                 f"{T.AA_W:.0f} x {T.AA_H:.0f} active; bezels L {L.HX + L.LENS_X0 + T.AA_LEFT:.1f} / "
                 f"R {L.HX - (L.LENS_X0 + T.AA_LEFT + T.AA_W):.1f}, "
                 f"top border {L.TOP_BORDER:.1f}; rack {L.RACK_W:.1f} x {L.RACK_H:.1f}, panel "
                 f"{2 * L.WINDOW[0]:.0f} x {2 * L.WINDOW[1]:.0f}")
    gap = (L.DISP_BACK_Z - max(e[4] for e in T.ADAPTER_ENVS)) - L.Z_IN_BACK
    rec(gap >= 2.0, f"driver board + standoffs -> back cover: {gap:.1f} mm")

    # --- lid: tilt range, closing sweep, closed position
    lb, lc, lv = L.body(), L.back_cover(), L.visor()
    lid_all = lb.union(lc).union(lv)
    obst = {k: w[k] for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "console_left",
                              "console_right", "bay_door", "deck_plate_left", "deck_plate_right", "pad_bezel_body")}
    obst["saddle cheeks"] = w["hinge_saddle"].cut(T.union_all([T.xcyl(s * B.HINGE_X - 15, B.AXIS_Y, B.AXIS_Z, 30, 2 * B.CHEEK_R - 2.0)
                                                                 for s in (-1, 1)]))
    obst["keycaps"] = caps
    ok_t = []
    for tilt in (0, 5, 10, 15, 20, 25, 30):
        scr = L.lid_to_world(lid_all, tilt)
        bad = [k for k, v in obst.items() if inter_vol(scr, v) > 1.0]
        if not bad:
            ok_t.append(tilt)
        else:
            lines.append(f"INFO tilt {tilt} deg blocked by {', '.join(bad)}")
    rec(T.SCREEN_TILT in ok_t and len(ok_t) >= 5, f"lid clears everything open at {ok_t} deg")
    sweep_bad = []
    n = 12
    for i in range(n + 1):
        tilt = 0 + (L.CLOSED_TILT - 0) * i / n
        scr = L.lid_to_world(lid_all, tilt)
        for k, v in obst.items():
            if inter_vol(scr, v) > 1.0:
                sweep_bad.append(f"{tilt:.0f} deg: {k}")
    rec(not sweep_bad, f"lid folds from 0 to closed ({L.CLOSED_TILT:.0f} deg) without hitting anything"
                       + ("" if not sweep_bad else ": " + "; ".join(sweep_bad[:6])))
    closed = L.lid_to_world(lid_all, L.CLOSED_TILT)
    v = inter_vol(closed, bref["plugged"])
    lines.append(f"INFO closing the lid over plugged-in sticks: overlap {v:.0f} mm^3 -> unplug before closing")
    cap_gap = None
    for dz in (0.5, 1, 2, 3, 4, 6, 8, 12):
        if inter_vol(closed, T.keycap_envelope(clr=0.0, z_top=T.KEYCAP_TOP_Z + dz)) > 0.01:
            cap_gap = dz
            break
    rec(cap_gap is None or cap_gap > 2.0, f"closed lid clears the keycap tops by "
                                         f"{'>12' if cap_gap is None else f'<{cap_gap:.0f}'} mm")
    tip = L.lid_point_world(0, L.LID_H, L.VISOR_L, L.CLOSED_TILT)
    rec(-T.DECK_RIM_T < tip[1] < 0.0 and tip[2] - L.LAND_Z < 1.0,
        f"closed brow lands on the base's front lip: Y {tip[1]:.1f} (lip {-T.DECK_RIM_T:.0f}..0), "
        f"{tip[2] - L.LAND_Z:.1f} mm above it")
    for k in ("hatch_left", "hatch_right"):
        c = w[k]
        for dz in (10.0, 30.0, 60.0):
            for o, sh in (("closed lid", closed), ("saddles", w["hinge_saddle"]), ("bay_door", w["bay_door"]),
                          ("tailgate stowed", T.union_all([w[q] for q in ("tailgate_a_left", "tailgate_a_right",
                                                                         "tailgate_b_left", "tailgate_b_right")]))):
                clash(f"{k} lifted {dz:.0f} mm (lid closed)", c.translate((0, 0, dz)), o, sh, tol=0.5)
    # --- panels: stowed, slide out under the deployed tailgate, rest on it
    pst = BS.panels_stowed()
    for k in ("base_front_left", "base_front_right", "base_back_left", "base_back_right", "block_left", "block_right",
              "deck_floor_left", "deck_floor_right", "console_left", "console_right"):
        clash("panels stowed", pst, k, w[k])
    tg45 = BS.tailgate_world("deployed", 45.0)
    for dy in (60.0, 120.0, 180.0, 240.0):
        p = pst.translate((0, dy, BS.DETENT[1] + 0.1))         # riding over the detent ridge
        for k, v in (("base", T.union_all([w[k] for k in BASE_PARTS[:4]])), ("block",
                     w["block_left"].union(w["block_right"])), ("tailgate deployed 45", tg45)):
            clash(f"panels slid out {dy:.0f} mm", p, k, v, tol=0.5)
    rec(inter_vol(pst.translate((0, 3.0, 0)), w["base_back_left"].union(w["base_back_right"])) > 1.0,
        "stowed panels are held by the detent ridges (a 3 mm slide meets them)")
    stowed_tg = BS.tailgate_world("stowed")
    for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "base_back_left", "base_back_right"):
        clash("tailgate stowed", stowed_tg, k, w[k])
    for ang in BS.DEPLOY_ANGLES:
        tg = BS.tailgate_world("deployed", ang)
        pn = BS.panels_on_tailgate(ang)
        for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "base_back_left", "base_back_right",
                  "lid_body", "lid_back"):
            clash(f"tailgate at {ang:.0f} deg", tg, k, w[k])
            clash(f"panels on the tailgate at {ang:.0f} deg", pn, k, w[k])
        clash(f"panels on the tailgate at {ang:.0f} deg", pn, "tailgate", tg)
        bb = tg.union(pn).val().BoundingBox()
        rec(bb.zmin > TABLE_Z, f"tailgate + panels at {ang:.0f} deg stay above the table (lowest {bb.zmin - TABLE_Z:.1f} mm), "
                               f"reach {bb.ymax - T.TOTAL_D:.0f} mm behind the case")
    # sweep from stowed to 30 deg
    worst = 0.0
    for ang in (90, 80, 70, 60, 50, 40, 30):
        tg = BS.tailgate_world("deployed", ang) if ang < 90 else stowed_tg
        for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right", "base_back_left", "base_back_right"):
            worst = max(worst, inter_vol(tg, w[k]))
    rec(worst <= 1.0, f"tailgate swings from stowed to 30 deg without touching the block or base: worst {worst:.2f} mm^3")

    # --- stability (rough masses): open at 0-30 deg, tailgate stowed / deployed with the panels on it
    feet_y = [y for _, y in BS.FEET]
    fy0, fy1 = min(feet_y), max(feet_y)
    rho = 1.07e-3 * 0.55

    def cg_of(tilt, tg_ang=None):
        items = []
        for k in DECK_PARTS + CONSOLE_PARTS + BLOCK_PARTS + BASE_PARTS[:4]:
            c = w[k].val().Center()
            items.append((vol(w[k]) * rho, (c.x, c.y, c.z)))
        tg = BS.tailgate_world("stowed") if tg_ang is None else BS.tailgate_world("deployed", tg_ang)
        c = tg.val().Center()
        items.append((vol(tg) * rho, (c.x, c.y, c.z)))
        pn = BS.panels_stowed() if tg_ang is None else BS.panels_on_tailgate(tg_ang)
        c = pn.val().Center()
        items.append((376.0, (c.x, c.y, c.z)))
        items.append((36 * 8.0, (0.0, T.DECK_D / 2, T.PLATE_TOP_Z + 4)))
        items.append((2 * 60.0, (0.0, (C.CY0 + C.CY1) / 2, 20.0)))           # 2 x CE54N-4
        items += list(B.masses_g())
        for sh in (lb, lc, lv):
            s_ = L.lid_to_world(sh, tilt)
            c = s_.val().Center()
            items.append((vol(s_) * rho, (c.x, c.y, c.z)))
        for m, p in L.masses():
            q = L.lid_point_world(*p, tilt)
            items.append((m, q))
        M = sum(m for m, _ in items)
        return M, tuple(sum(m * p[i] for m, p in items) / M for i in range(3))
    worst = None
    for tilt, tga in ((0, None), (15, None), (30, None), (15, 45.0)):
        M, cg = cg_of(tilt, tga)
        margin = min(cg[1] - fy0, fy1 - cg[1])
        worst = margin if worst is None else min(worst, margin)
        lines.append(f"INFO lid {tilt:2d} deg, tailgate {'stowed' if tga is None else f'out at {tga:.0f} deg + panels'}: "
                     f"~{M / 1000:.2f} kg, centre of mass Y {cg[1]:.0f}, {cg[2] - TABLE_Z:.0f} above the table; "
                     f"feet Y {fy0:.0f}..{fy1:.0f}")
    rec(worst > 40.0, f"centre of mass stays >= 40 mm inside the feet in every case: worst margin {worst:.0f} mm")
    M, cg = cg_of(T.SCREEN_TILT)
    top = L.lid_point_world(0, L.LID_H, 0)
    f = M * 9.81e-3 * (fy1 - cg[1]) / (top[2] - TABLE_Z)
    lines.append(f"INFO a {f:.1f} N backward push on the lid's top edge would tip the case (was ~4 N with the tall lid)")

    # --- sight lines: drivers -> ears, eye -> e-ink window
    ear_z = TABLE_Z + 400.0
    blockers = {k: w[k] for k in ("lid_body", "visor", "block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left", "hatch_right",
                                  "bay_door", "hinge_saddle")}
    blockers["keycaps"] = caps
    for sx in (-1, 1):
        (cx, cy, cz), nrm = C.driver_axis_world(sx)
        for ex in (-75.0, 75.0):
            ear = (ex, -450.0, ear_z)
            start = cq.Vector(cx + 2 * nrm[0], cy + 2 * nrm[1], cz + 2 * nrm[2])
            d = cq.Vector(*ear) - start
            ray = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.5, d.Length, start, d.normalized()))
            hit = [k for k, v in blockers.items() if inter_vol(ray, v) > 0.01]
            dn = d.normalized()
            ang = math.degrees(math.acos(max(-1, min(1, dn.x * nrm[0] + dn.y * nrm[1] + dn.z * nrm[2]))))
            rec(not hit, f"{'left' if sx < 0 else 'right'} driver -> {'left' if ex < 0 else 'right'} ear "
                         f"{'clear' if not hit else 'blocked by ' + ', '.join(hit)} ({ang:.0f} deg off axis)")
    eye = cq.Vector(0.0, -450.0, TABLE_Z + 450.0)
    ew, eh = C.EINK_WINDOW
    for px, ps in ((-ew / 2 + 2, C.EINK_S - eh / 2 + 2), (ew / 2 - 2, C.EINK_S - eh / 2 + 2),
                   (0.0, C.EINK_S + eh / 2 - 2)):
        tgt = cq.Vector(*C.slope_pt(px, ps, 0.5))
        d = tgt - eye
        ray = cq.Workplane("XY").add(cq.Solid.makeCylinder(1.0, d.Length, eye, d.normalized()))
        hit = [k for k, v in (("keycaps", caps), ("pad bezel", w["pad_bezel_body"]), ("lid", w["lid_body"]),
                              ("visor", w["visor"])) if inter_vol(ray, v) > 0.01]
        rec(not hit, f"seated eye -> e-ink window point ({px:.0f}, {ps:.0f}) "
                     f"{'clear' if not hit else 'blocked by ' + ', '.join(hit)}")

    # --- fasteners: inserts land in solid material
    blk = w["block_left"].union(w["block_right"])

    def ring(x, y, z0):
        return T.cyl(x, y, z0, T.M3_INSERT_L, T.M3_INSERT_D + 3.0).cut(T.cyl(x, y, z0 - 1, 20, T.M3_INSERT_D))
    for x in DK.TONGUE_SCREWS_X:
        r = ring(x, B.Y0 + DK.UNDER_BLOCK / 2, T.DECK_FLOOR_T + 0.1)
        frac = inter_vol(r, blk) / vol(r)
        rec(frac > 0.9, f"deck tongue screw x={x:.0f}: insert wall in the block {frac * 100:.0f}% solid")
    for x, y in B.base_screws():
        in_rebate = B.Y0 - 1 < y < B.Y0 + DK.UNDER_BLOCK + DK.FLOOR_CLR
        r = ring(x, y, (T.DECK_FLOOR_T if in_rebate else 0.0) + 0.1)
        frac = inter_vol(r, blk) / vol(r)
        rec(frac > 0.75, f"panel-base screw ({x:.0f},{y:.0f}): insert wall in the block {frac * 100:.0f}% solid")
    cons = w["console_left"].union(w["console_right"])
    for x, y in DK.CONSOLE_SCREWS:
        r = ring(x, y, T.DECK_FLOOR_T + 0.3)
        frac = inter_vol(r, cons) / vol(r)
        rec(frac > 0.75, f"console screw ({x:.0f},{y:.0f}): insert wall in a console boss {frac * 100:.0f}% solid")
    for sx in (-1, 1):
        x, y = B.tower_screw(sx)
        r = ring(x, y, B.WALL_TOP - T.M3_INSERT_L - 2.0)
        frac = inter_vol(r, blk) / vol(r)
        rec(frac > 0.9, f"tower screw ({x:.1f}, {y:.1f}): insert in the corner column {frac * 100:.0f}% solid")
    case = blk.union(w["console_left"]).union(w["console_right"])
    for sx in (-1, 1):
        for y, z in F.screw_points():
            x0 = F.W - T.M3_INSERT_L - 1.0
            r = T.xcyl(x0, y, z, T.M3_INSERT_L, T.M3_INSERT_D + 3.0).cut(T.xcyl(x0 - 1, y, z, 20, T.M3_INSERT_D))
            r = r if sx > 0 else r.mirror("YZ")
            frac = inter_vol(r, case) / vol(r)
            rec(frac > 0.85, f"flank screw ({sx * F.W:.0f}, {y:.0f}, {z:.0f}): insert {frac * 100:.0f}% in solid wall/boss")

    # --- summary
    allbb = T.union_all([w[k] for k in DECK_PARTS + CONSOLE_PARTS + BLOCK_PARTS + BASE_PARTS + LID_PARTS]).val().BoundingBox()
    lines.append(f"INFO footprint {allbb.xlen:.0f} x {allbb.ylen:.0f} mm (tailgate stowed); tallest point "
                 f"{allbb.zmax - TABLE_Z:.0f} mm above the table (lid at {T.SCREEN_TILT:.0f} deg)")
    cbb = T.union_all([w[k] for k in DECK_PARTS + CONSOLE_PARTS + BLOCK_PARTS + BASE_PARTS]
                      + [closed]).val().BoundingBox()
    lines.append(f"INFO closed for travel: {cbb.xlen:.0f} x {cbb.ylen:.0f} x {cbb.zmax - TABLE_Z:.0f} mm (incl. feet)")
    lines.append(f"INFO deck surface {T.PLATE_TOP_Z - TABLE_Z:.1f} mm above the table, keycap tops ~"
                 f"{T.KEYCAP_TOP_Z - TABLE_Z:.1f}; block top {B.BLK_TOP - TABLE_Z:.0f}")
    sc = L.lid_point_world(0, L.LENS_Y0 + T.LENS_H / 2, 0)
    lines.append(f"INFO screen centre {sc[2] - TABLE_Z:.0f} mm above the table; lid {L.LID_W:.0f} x {L.LID_H:.0f} x "
                 f"{L.LID_D:.0f}, closes at {L.CLOSED_TILT:.0f} deg")
    nc = len(B.cell_centres())
    wh = nc * B.CELL_WH
    lines.append(f"INFO battery: {nc} x 18650 1S{nc}P ~ {wh:.0f} Wh; ~{wh * 0.85 / 5:.0f} h at 5 W, ~{wh * 0.85 / 7:.0f} h at 7 W")
    lines.append(f"INFO media: {B.STICKS_PER_ROW * B.STICK_ROWS} USB sticks (body up to {B.STICK_BODY[0]:.0f} x "
                 f"{B.STICK_BODY[1]:.0f} x {B.STICK_BODY[2]}) + 2 desiccant pockets in the tray; "
                 f"{L.RACK_ROWS * L.RACK_COLS} microSD in the lid")
    return lines, fails


# -----------------------------------------------------------------------------
# rendering
# -----------------------------------------------------------------------------

def tess(shape, tol=0.4):
    verts, tris = shape.val().tessellate(tol, 0.5)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v, np.array(tris)


def render(items, path, elev=28, azim=-60, title=None, size=(1600, 1000)):
    """Offscreen VTK render (z-buffered). azim/elev follow the matplotlib convention."""
    import matplotlib.colors as mc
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
        actor.GetProperty().SetColor(*mc.to_rgb(color))
        actor.GetProperty().SetSpecular(0.15)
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
    """2D cross-section through a plane normal to X or Y, drawn to scale."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    fig, ax = plt.subplots(figsize=(13, 7), dpi=120)
    for shape, color in items:
        slab = (T.box(at - 0.01, at + 0.01, -1000, 1000, -1000, 1000) if axis == "x"
                else T.box(-1000, 1000, at - 0.01, at + 0.01, -1000, 1000))
        try:
            faces = shape.intersect(slab).faces("<X" if axis == "x" else "<Y").vals()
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
    ax.axhline(TABLE_Z, color="#888888", linewidth=0.8)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.grid(True, which="both", linewidth=0.3)
    ax.minorticks_on()
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# Dune palette: sand body, umber deck + lid, bronze hardware, one amber accent. The form carries the look; these
# are what the parts print in (fuzzy-skin the sand parts for a sandblasted finish).
DARK, MID, ACCENT, GLOW, REF = "#4a3f35", "#b8a07a", "#7a5c3c", "#d98f2e", "#6fa8dc"
PANEL = "#1d3557"


def render_all(parts, test_only):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    w = {k: v["world"] for k, v in parts.items()}
    dref = DK.ref_components()
    render([(w["test_pad_coupon"], MID), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
            (dref["pad"], REF)], os.path.join(PREVIEW_DIR, "test_print_assembled.png"), elev=35, azim=-65,
           title="Test print: pad seat + iris bezel + 4 MX cutouts (pad module in blue)")
    section_plot([(w["test_pad_coupon"], MID), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
                  (dref["pad"], REF)], "x", 0.0, os.path.join(PREVIEW_DIR, "test_print_section_x0.png"),
                 "Section X=0 (Y right, Z up): pad seat, cavity, LED channel")
    if test_only:
        return
    bref = B.ref_components()
    cref = C.ref_components()
    lref = {k: L.lid_to_world(v) for k, v in L.ref_components_local().items()}
    body = [(w["flank_left"], MID), (w["flank_right"], MID),
            (w["deck_plate_left"], DARK), (w["deck_plate_right"], DARK), (w["deck_floor_left"], MID),
            (w["deck_floor_right"], MID), (w["pad_bezel_body"], DARK), (w["pad_bezel_diffuser"], GLOW),
            (w["console_left"], MID), (w["console_right"], MID), (w["block_left"], MID), (w["block_right"], MID),
            (w["cover_front_left"], DARK), (w["cover_front_right"], DARK), (w["hatch_left"], DARK),
            (w["hatch_right"], DARK), (w["hinge_saddle"], ACCENT),
            (w["base_front_left"], DARK), (w["base_front_right"], DARK), (w["base_back_left"], DARK),
            (w["base_back_right"], DARK), (w["foot"], "#222222"),
            (dref["switch_tops"], "#777777"), (dref["keycaps"], "#2b2b2b"), (cref["buttons"], "#c0c0c0"),
            (cref["eink"], "#9aa5a0"), (cref["drivers"], "#1a1a1a")]
    lid = [(w["lid_body"], DARK), (w["lid_back"], MID), (w["visor"], DARK), (lref["display"], "#111111"),
           (w["sd_panel"], MID), (w["status_light"], GLOW)]
    door_closed = [(w["bay_door"], ACCENT)]
    tg_stowed = [(w[k], ACCENT) for k in ("tailgate_a_left", "tailgate_a_right", "tailgate_b_left", "tailgate_b_right")]
    open_items = body + lid + door_closed + tg_stowed
    render(open_items, os.path.join(PREVIEW_DIR, "assembly_iso.png"), elev=24, azim=-62,
           title="Terminal Dawn - console strip, sliding door, front-hinged lid")
    render(open_items, os.path.join(PREVIEW_DIR, "assembly_front.png"), elev=14, azim=-90,
           title="Front: 2\" drivers + AUD / e-ink / PWR on the console; door closed = bay shut, ports open")
    render(open_items, os.path.join(PREVIEW_DIR, "assembly_hero.png"), elev=10, azim=-38,
           title="Terminal Dawn v4 - Dune, pushed")
    render(open_items, os.path.join(PREVIEW_DIR, "assembly_rear.png"), elev=28, azim=125,
           title="Rear: slatted lid back, tailgate stowed")
    render(open_items, os.path.join(PREVIEW_DIR, "assembly_side.png"), elev=0, azim=0,
           title="Right side: USB-C charge + panel jacks; lid at 15 deg; tailgate stowed")
    door_open = [(B.door("open"), ACCENT)]
    tray_out = [(x.translate((0, -95, 0)), c) for x, c in ((w["media_tray"], ACCENT), (bref["sticks"], REF))]
    render(body + lid + door_open + tg_stowed + tray_out, os.path.join(PREVIEW_DIR, "bay_open.png"), elev=28, azim=-55,
           title="Door slid right: bay open, ports covered; media tray lifted out")
    closed = [(L.lid_to_world(s_, L.CLOSED_TILT), c) for s_, c in ((L.body(), DARK), (L.back_cover(), MID),
                                                                   (L.visor(), DARK), (L.access_panel(), MID))]
    render(body + door_closed + tg_stowed + closed, os.path.join(PREVIEW_DIR, "closed_travel.png"), elev=25, azim=-60,
           title="Closed for travel: the lid folds into a wedge over the console and keys")
    render(body + door_closed + tg_stowed + closed, os.path.join(PREVIEW_DIR, "closed_side.png"), elev=0, azim=0,
           title="Closed, side view")
    lid_cards = [(L.lid_to_world(s_), c) for s_, c in (
        (L.body(), DARK), (L.back_cover(), MID), (L.visor(), DARK), (L.rack(), GLOW), (L.microsd_cards(), "#e9c46a"),
        (L.ref_components_local()["display"], "#111111"), (L.access_panel().translate((0, -8.0, 30.0)), ACCENT))]
    render(body + door_closed + tg_stowed + lid_cards, os.path.join(PREVIEW_DIR, "lid_cards.png"), elev=12,
           azim=-75, title="Card panel off the top bezel: 32 microSD in the TPU rack")
    tg = BS.tailgate_world("deployed", 45.0)
    pn = BS.panels_on_tailgate(45.0)
    render(body + lid + door_closed + [(tg, ACCENT), (pn, PANEL)], os.path.join(PREVIEW_DIR, "solar_deployed.png"),
           elev=25, azim=-140, title="Charging: tailgate pinned at 45 deg, both panels on it (30 / 60 deg also)")
    render(body + lid + door_closed + [(tg, ACCENT), (pn, PANEL)], os.path.join(PREVIEW_DIR, "solar_side.png"),
           elev=0, azim=0, title="Charging, side view")
    inside = [(w["block_left"], MID), (w["block_right"], MID), (w["media_tray"], ACCENT), (bref["holders"], "#2a9d8f"),
              (bref["boards"], "#d9a400"), (bref["pi4"], REF), (bref["pi_plugs"], "#999999"), (bref["sticks"], REF),
              (bref["usb_ports"], "#555555"), (bref["sd_reader"], "#2a9d8f"), (bref["usbc_panel"], "#555555"),
              (bref["panel_jacks"], "#999999"), (w["console_left"], DARK), (w["console_right"], DARK),
              (w["deck_plate_left"], DARK), (w["deck_plate_right"], DARK), (w["bay_door"], ACCENT)]
    render(inside, os.path.join(PREVIEW_DIR, "block_inside_top.png"), elev=90, azim=-90,
           title="Covers off: cells + power boards | media bay | Pi + ports")
    render(inside, os.path.join(PREVIEW_DIR, "block_inside_iso.png"), elev=45, azim=-60, title="Block internals")
    con = [(w["console_left"], MID), (w["console_right"], MID), (cref["drivers"], "#1a1a1a"), (cref["eink"], "#9aa5a0"),
           (cref["buttons"], "#c0c0c0"), (cref["eink_mcu"], "#d9a400"), (w["speaker_clamp"], ACCENT),
           (w["eink_retainer"], ACCENT), (cref["status_button"], "#c0c0c0")]
    render(con, os.path.join(PREVIEW_DIR, "console_underside.png"), elev=-55, azim=-70,
           title="Console from below: CE54N-4 clamps, e-ink retainer, buttons")
    for xs, nm, ttl in ((0.0, "section_x0.png", "Section X=0: pad, console (e-ink), bay + tray, lid"),
                        (C.SPK_X, f"section_x{C.SPK_X:.0f}.png", "Section through the right driver: sealed box, "
                                                                 "aim at 55 deg, Pi bay"),
                        (B.cell_centres()[0][0], "section_cells.png", "Section through the cells, upright under their bumpers")):
        section_plot([(w["deck_plate_left"], DARK), (w["deck_plate_right"], DARK), (w["deck_floor_left"], MID),
                      (w["deck_floor_right"], MID), (w["console_left"], MID), (w["console_right"], MID),
                      (w["block_left"], MID), (w["block_right"], MID), (w["cover_front_left"], DARK),
                      (w["cover_front_right"], DARK), (w["hatch_left"], DARK), (w["hatch_right"], DARK),
                      (w["media_tray"], ACCENT), (w["bay_door"], ACCENT), (w["cell_bumper"], "#222222"),
                      (w["base_front_left"], DARK), (w["base_front_right"], DARK), (w["base_back_left"], DARK),
                      (w["base_back_right"], DARK), (BS.panels_stowed(), PANEL), (w["lid_body"], DARK),
                      (w["lid_back"], MID), (w["visor"], DARK), (lref["display"], "#111111"),
                      (closed[0][0], "#999999"), (dref["keycaps"], "#bbbbbb"), (cref["drivers"], "#1a1a1a"),
                      (cref["eink"], "#9aa5a0"), (bref["holders"], "#2a9d8f"), (bref["sticks"], REF),
                      (bref["pi4"], REF), (w["hinge_saddle"], ACCENT)] + tg_stowed,
                     "x", xs, os.path.join(PREVIEW_DIR, nm), ttl + " (closed lid outline in grey)")


# -----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    parts = build_test()[0] if a.test else build_all()
    print(f"built {len(parts)} parts in {time.time() - t0:.0f}s")
    lines, fails = run_checks(parts, a.test)
    for ln in lines:
        print(ln)
    print(f"checks done in {time.time() - t0:.0f}s")
    if not a.no_render:
        render_all(parts, a.test)
    os.makedirs(STL_DIR, exist_ok=True)
    if not a.test:
        for f in os.listdir(STL_DIR):
            if f.endswith(".stl") and f[:-4] not in parts:
                os.remove(os.path.join(STL_DIR, f))
    for name, p in parts.items():
        cq.exporters.export(p["print"], os.path.join(STL_DIR, name + ".stl"), tolerance=0.02, angularTolerance=0.1)
    with open(REPORT if not a.test else REPORT.replace(".md", "_test.md"), "w") as fh:
        fh.write("# Build report\n\n| part | qty | printer | material | print size (mm) | orientation |\n"
                 "|---|---|---|---|---|---|\n")
        for name, p in parts.items():
            sx, sy, sz = size(p["print"])
            fh.write(f"| {name} | {p['qty']} | {p['printer']} | {p['mat']} | {sx:.1f} x {sy:.1f} x {sz:.1f} | {p['note']} |\n")
        fh.write("\n## Fit checks\n\n```\n" + "\n".join(lines) + "\n```\n")
    print(f"{fails} check(s) failed; done in {time.time() - t0:.0f}s")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
