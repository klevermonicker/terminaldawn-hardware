"""Build cad/freecad/TerminalDawn.FCStd: a FreeCAD assembly of every part plus the bought parts.

    .venv/bin/python cad/tools/export_freecad.py [--freecad /Applications/FreeCAD.app]

Two steps: this script (CadQuery) writes exact BREP geometry and a manifest to a temp folder, then runs FreeCAD on
cad/tools/freecad_assemble.py, which builds the document (nested Part containers, colours, a Params spreadsheet that
drives the moving parts) and saves it.

Moving parts are modelled in their own frame and placed on their real pivot:
    Lid        hinge axis at the block's front posts       Params.lid_tilt (15 open; 0..30; CLOSED_TILT shuts it)
    Door       slides along X                              Params.door_open (0 = bay shut .. DOOR_TRAVEL = bay open)
    Tailgate   axis above the panel slots                  Params.tailgate_angle (90 stowed; 30 / 45 / 60 out)
    Leaf B     fold line at the top of leaf A             Params.leaf_b_fold (180 folded for travel, 0 unfolded)
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
sys.path.insert(0, CAD)
import build  # noqa: E402
import terminal_dawn as T  # noqa: E402
import deck as DK  # noqa: E402
import block as B  # noqa: E402
import console as C  # noqa: E402
import base as BS  # noqa: E402
import lid as L  # noqa: E402

OUT = os.path.join(CAD, "freecad", "TerminalDawn.FCStd")
DARK, MID, ACCENT, GLOW, REF, PANEL = build.DARK, build.MID, build.ACCENT, build.GLOW, build.REF, build.PANEL
KEYCAP, METAL, PCB, CELL, SD = "#2b2b2b", "#c0c0c0", "#2d6a4f", "#4a7fb0", "#e9c46a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--freecad", default="/Applications/FreeCAD.app")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="td_freecad_")
    items = []

    def add(path, name, shape, colour, ref=False):
        """path: container path under the root; ref: a bought part (shown slightly transparent)."""
        f = os.path.join(tmp, f"{len(items):03d}_{name}.brep")
        solids = shape.solids().vals()
        cq.Compound.makeCompound(solids).exportBrep(f)
        items.append(dict(path=path, name=name, file=f, colour=colour, ref=ref))

    parts = build.build_all()
    w = {k: v["world"] for k, v in parts.items()}
    dref, bref, cref = DK.ref_components(), B.ref_components(), C.ref_components()

    # --- deck
    for k, c in (("deck_plate_left", DARK), ("deck_plate_right", DARK), ("deck_floor_left", MID),
                 ("deck_floor_right", MID), ("pad_bezel_body", DARK), ("pad_bezel_diffuser", GLOW)):
        add("Deck", k, w[k], c)
    for k, c in (("keycaps", KEYCAP), ("switch_tops", "#777777"), ("switch_bodies", "#555555"), ("pad", REF),
                 ("kb_mcu", PCB), ("wiring", "#8a6d3b")):
        add("Deck/Keyboard (bought)", k, dref[k], c, True)

    # --- console
    for k, c in (("console_left", MID), ("console_right", MID), ("speaker_clamp", DARK), ("eink_retainer", DARK)):
        add("Console", k, w[k], c)
    for k, c in (("drivers", "#1a1a1a"), ("eink", "#9aa5a0"), ("buttons", METAL), ("status_button", METAL),
                 ("eink_mcu", PCB)):
        add("Console/Bought", k, cref[k], c, True)

    # --- block (shell carries the tailgate hinge brackets)
    for k, c in (("block_left", MID), ("block_right", MID), ("cover_front_left", DARK), ("cover_front_right", DARK),
                 ("hatch_left", DARK), ("hatch_right", DARK), ("media_tray", ACCENT), ("cell_bumper", "#222222"),
                 ("hinge_saddle", ACCENT)):
        add("Block", k, w[k], c)
    add("Block/Door", "bay_door", B.door("closed"), ACCENT)
    for k in ("flank_left", "flank_right"):
        add("Flanks", k, w[k], MID)
    for k, c in (("holders", "#333333"), ("cells", CELL), ("boards", PCB), ("pi4", PCB), ("pi_plugs", "#444444"),
                 ("sticks", REF), ("usb_ports", METAL), ("sd_reader", "#444444"), ("usbc_panel", METAL),
                 ("panel_jacks", METAL)):
        add("Block/Bought", k, bref[k], c, True)

    # --- panel base + stowed panels
    for k in ("base_front_left", "base_front_right", "base_back_left", "base_back_right"):
        add("Base", k, w[k], DARK)
    add("Base", "foot", w["foot"], "#222222")
    add("Base/Solar panels (stowed)", "p105_panels", BS.panels_stowed(), PANEL, True)

    # --- tailgate (leaf frame: hinge axis at the origin, leaf along +Y)
    hy, hz = BS.LEAF_A_L + BS.LEAF_B_GAP / 2, -BS.LEAF_T / 2 - 0.3
    for side, nm in ((-1, "left"), (1, "right")):
        add("Tailgate", f"tailgate_a_{nm}", BS.leaf_a_local(side), ACCENT)
        add(f"Tailgate/LeafB_{nm}", f"tailgate_b_{nm}", BS.leaf_b_local(side).translate((0, -hy, -hz)), ACCENT)
        xa, xb = BS._half_x(side)
        xc, y0 = (xa + xb) / 2, BS.LEDGE_S + BS.LEDGE[1] + 0.3
        pn = T.box(xc - BS.PANEL_W / 2, xc + BS.PANEL_W / 2, y0, y0 + BS.PANEL_L, -BS.LEAF_T / 2 - BS.PANEL_T - 0.01,
                   -BS.LEAF_T / 2 - 0.01)
        add("Tailgate/Solar panel on the tailgate (hidden)", f"p105_on_tailgate_{nm}", pn, PANEL, True)

    # --- lid (lid frame shifted so the hinge axis is the origin)
    ay, az = L.AXIS_LOCAL
    sh = (0, -ay, -az)
    for nm, s_, c in (("lid_body", L.body(), DARK), ("lid_back", L.back_cover(), MID), ("visor", L.visor(), DARK),
                      ("display_clamp", L.display_clamps(), MID), ("sd_rack", L.rack(), GLOW),
                      ("sd_panel", L.access_panel(), MID), ("status_light", L.status_light(), GLOW)):
        add("Lid", nm, s_.translate(sh), c)
    lref = L.ref_components_local()
    for nm, c in (("display", "#111111"), ("display_adapter", PCB), ("microsd", SD)):
        add("Lid/Bought", nm, lref[nm].translate(sh), c, True)

    manifest = dict(
        out=OUT, items=items,
        params=dict(lid_tilt=T.SCREEN_TILT, door_open=0.0, tailgate_angle=90.0, leaf_b_fold=180.0),
        notes=dict(closed_tilt=round(L.CLOSED_TILT, 2), door_travel=B.DOOR_TRAVEL),
        pivots=dict(lid=[0.0, B.AXIS_Y, B.AXIS_Z], tailgate=[0.0, BS.AXIS_Y, BS.AXIS_Z], leaf_b=[0.0, hy, hz]),
    )
    mf = os.path.join(tmp, "manifest.json")
    with open(mf, "w") as f:
        json.dump(manifest, f, indent=1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if os.path.exists(OUT):
        os.remove(OUT)
    exe = os.path.join(a.freecad, "Contents", "MacOS", "FreeCAD")      # the GUI build: needed to store colours
    script = os.path.join(HERE, "freecad_assemble.py")
    env = dict(os.environ, TD_MANIFEST=mf)
    subprocess.run([exe, script], env=env, timeout=900, check=False)
    if not os.path.exists(OUT):
        sys.exit("FreeCAD did not write the file; see its report view")
    print(f"{os.path.relpath(OUT, CAD)}: {os.path.getsize(OUT) / 1e6:.1f} MB, {len(items)} objects")


if __name__ == "__main__":
    main()
