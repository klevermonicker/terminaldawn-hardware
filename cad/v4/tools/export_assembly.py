"""Export assembled Terminal Dawn models (world positions, not print orientation) for viewers like Tinkercad.

    .venv/bin/python cad/tools/export_assembly.py

Writes cad/assembly/:
    terminal_dawn_open.stl     everything in one mesh: lid at 15 deg, door shut, tailgate stowed
    terminal_dawn_closed.stl   lid folded shut for travel
    terminal_dawn_solar.stl    tailgate out at 45 deg with both panels on it
    groups/*.stl               the open assembly split into groups you can colour separately

Tinkercad re-centres every import on the workplane, so each group file carries two 0.5 mm marker cubes at the same
far corners: every group then has the same bounding box and lands in the right place. Delete or ignore the specks.
"""
import os
import sys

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

OUT = os.path.join(CAD, "assembly")
TOL, ANG = 0.1, 0.3      # coarse mesh: keeps each file small for web viewers


def export(shape, name):
    path = os.path.join(OUT, name)
    cq.exporters.export(shape, path, tolerance=TOL, angularTolerance=ANG)
    print(f"{os.path.relpath(path, CAD)}: {os.path.getsize(path) / 1e6:.1f} MB")


def compound(shapes):
    """No booleans: just gather the solids (fast, and touching parts stay separate)."""
    solids = [v for sh in shapes for v in sh.solids().vals()]
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(solids)])


def main():
    os.makedirs(os.path.join(OUT, "groups"), exist_ok=True)
    parts = build.build_all()
    w = {k: v["world"] for k, v in parts.items()}
    dref, bref, cref = DK.ref_components(), B.ref_components(), C.ref_components()
    lref = {k: L.lid_to_world(v) for k, v in L.ref_components_local().items()}
    u = compound

    lid_parts = ["lid_body", "lid_back", "visor", "display_clamp", "sd_rack", "sd_panel", "status_light"]
    tailgate = ["tailgate_a_left", "tailgate_a_right", "tailgate_b_left", "tailgate_b_right"]
    groups = {
        "deck": [w[k] for k in ("deck_plate_left", "deck_plate_right", "deck_floor_left", "deck_floor_right",
                                "pad_bezel_body")],
        "trackpad_ring": [w["pad_bezel_diffuser"], dref["pad"]],
        "keycaps": [dref["keycaps"], dref["switch_tops"]],
        "console": [w[k] for k in ("console_left", "console_right", "speaker_clamp", "eink_retainer")],
        "speakers_eink_buttons": [cref["drivers"], cref["eink"], cref["buttons"], cref["status_button"]],
        "block": [w[k] for k in ("block_left", "block_right", "cover_front_left", "cover_front_right", "hatch_left",
                                 "hatch_right", "media_tray", "cell_bumper")],
        "door": [w["bay_door"]],
        "flanks": [w["flank_left"], w["flank_right"]],
        "towers": [w["hinge_saddle"]],
        "lid": [w[k] for k in lid_parts],
        "screen": [lref["display"]],
        "base": [w[k] for k in ("base_front_left", "base_front_right", "base_back_left", "base_back_right", "foot")],
        "tailgate": [w[k] for k in tailgate],
        "solar_panels": [BS.panels_stowed()],
    }
    everything = [s for g in groups.values() for s in g]
    export(u(everything), "terminal_dawn_open.stl")

    bb = u(everything).val().BoundingBox()
    m = 0.5
    markers = u([T.box(bb.xmin - 2, bb.xmin - 2 + m, bb.ymin - 2, bb.ymin - 2 + m, bb.zmin - 2, bb.zmin - 2 + m),
                 T.box(bb.xmax + 2 - m, bb.xmax + 2, bb.ymax + 2 - m, bb.ymax + 2, bb.zmax + 2 - m, bb.zmax + 2)])
    for name, shapes in groups.items():
        export(u(shapes + [markers]), os.path.join("groups", f"{name}.stl"))

    not_lid = [s for g, shapes in groups.items() if g not in ("lid", "screen") for s in shapes]
    lid_closed = [L.lid_to_world(s, L.CLOSED_TILT) for s in (L.body(), L.back_cover(), L.visor(),
                                                              L.display_clamps(), L.rack(), L.access_panel())]
    lid_closed.append(L.lid_to_world(L.ref_components_local()["display"], L.CLOSED_TILT))
    export(u(not_lid + lid_closed), "terminal_dawn_closed.stl")

    no_tg = [s for g, shapes in groups.items() if g not in ("tailgate", "solar_panels") for s in shapes]
    export(u(no_tg + [BS.tailgate_world("deployed", 45.0), BS.panels_on_tailgate(45.0)]), "terminal_dawn_solar.stl")


if __name__ == "__main__":
    main()
