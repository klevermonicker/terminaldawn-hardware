# Terminal Dawn case v4: Dune, pushed (CadQuery)

v3 (`cad/v3/`) pushed further: the Dune language now sets the architecture, not just the skin. It still reads in
plain grey. Everything inside is where it was and still checked: keys, pad, console speakers, sliding door, media
tray, cells, Pi, 10.1" clamshell lid with the bezel microSD rack, panel base and solar tailgate.

- **Gate towers** (`block.tower_core`, `flank.tower_outer`): the hinge posts and saddles are gone. A tower rises at
  each front corner of the block, sitting on the flank's slope and the block top and carrying the flank's leaning
  face and strata up past the block. The lid's lugs turn on outboard M6 bolts through the towers (heads sunk in the
  leaning faces, 2 mm Belleville + PTFE stack between lug and tower). Each tower core screws down into the block's
  corner column with a long M3, in place of that column's cover screw.
- **Ribbed roof:** dune-line ribs run front to back over the cover strips and hatches. They only stand where the
  cover is solid, stop round every screw head and stay off the tower footprints; the hatches still lift straight off.
- **Sunken keyboard + stepped plinth:** the panel base grows a 4 mm lip round the deck's front and sides, so the keys
  sit in a recess; the closed lid's brow lands on its front edge. The flanks step out 4 mm at the foot.
- **One light:** an 80 x 2.5 mm amber status slit under the screen, set 0.8 mm back (translucent insert, LED behind).
- From v3: flanks with strata, deep-set ports, the slit-window lid with its brow, cut-in letter-spaced name, strata on
  the tailgate, the sand / umber / bronze palette.
- **Size:** 321 x 314 mm footprint, closed 321 x 333 x 149, about 3.9 kg.
- **Not done yet (from the brief):** the closed lid doesn't yet continue the flank lines into one monolith; walls other
  than the flanks and towers don't lean; the console isn't terraced; no carved handholds.

A parametric Raspberry Pi 4 terminal, front to back:

- **Deck:** a thin hand-wired keyboard. 36 MX switches clip into a printed plate in the Cheapino's layout (two straight
  halves). The Cirque pad sits between them, and one RP2040-Zero underneath runs both.
- **Console strip:** a 35° dashboard holding:
  - two Dayton CE54N-4 2" drivers in sealed boxes at the ends, aimed at your ears
  - the e-ink status display in the middle, with the status button below it
  - the recessed AUD / PWR buttons either side of the e-ink
- **Rear block:**
  - 12 upright 18650s (about 150 Wh) with the power boards (left)
  - the media bay with a lift-out tray: 12 USB sticks and two desiccant pockets (middle)
  - the Pi 4 (right)
  - the SD slot and 3 × USB-A in its front face
  - one sliding door: slid left it shuts the bay and leaves the ports open, slid right it opens the bay and covers the
    ports
- **Lid:** the 10.1" HDMI screen, plus a rack of 32 microSD cards behind a magnetic panel in the bezel above it. It's hinged at
  the block's front corners and tilts 0–30° when open. Closed, it folds forward into a wedge over the console and the
  keys, and its visor lands on the deck's front edge.
- **Panel base:** an 8 mm tray under everything, holding both Voltaic P105 panels side by side. They slide out of the
  back.
- **Tailgate:** two barn-door halves that close the back for travel. To charge, they swing back and pin at 30°, 45° or
  60° with a panel on each.

```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python cadquery numpy matplotlib vtk
.venv/bin/python cad/v4/build.py --test      # test print only (pad seat + bezel + 4 MX cutouts)
.venv/bin/python cad/v4/tools/export_assembly.py   # assembled STLs for viewing (cad/v4/assembly/, see the script)
.venv/bin/python cad/v4/tools/export_freecad.py    # cad/v4/freecad/TerminalDawn.FCStd: the assembly in FreeCAD (needs FreeCAD 1.x)
.venv/bin/python cad/v4/build.py             # everything: STLs, previews, fit checks
```

| File | What it holds |
|---|---|
| `terminal_dawn.py` | Shared parameters: overall plan, keyboard layout (from `data/cheapino_v2_pcb.json`), console profile, helpers. |
| `deck.py` | The plate shell, floor plates (they run on under the console and the block) and pad bezel. |
| `console.py` | The console shell, speaker clamps and e-ink retainer. |
| `block.py` | The rear block: shell, cover strips and hatches, cell grid, media tray, sliding door, hinge posts and saddles. |
| `base.py` | The panel base and tailgate leaves, plus the tailgate hinge brackets (moulded onto the block's back). |
| `lid.py` | The lid: body, back cover, visor, display clamps. |
| `build.py` | Exports one STL per part in print orientation, renders `previews/`, runs the fit checks and writes `build_report.md`. The build fails if any check fails. |

Every dimension is a named variable in each file's PARAMETERS block.

![assembly](previews/assembly_iso.png)

## Size

| | `cadquery-case` | previous `handwired-slim` | **now** |
|---|---|---|---|
| Footprint | 335 × 366 | 289 × 228 (+lid overhang) | **289 × 311** (tailgate stowed) |
| Closed for travel | — (no clamshell) | — | **289 × 326 × 146** |
| Keycap tops above the table | ~72 | ~36 | **~44** |
| Screen centre above the table | ~150 | 260 | **235** |
| Top of the lid (15°) | — | 328 | 348 |
| Mass (rough) | — | ~3.0 kg | ~3.7 kg |
| Backward push to tip it over | — | ~4 N | **~9.1 N** |

The console strip and the panel base cost depth and 8 mm of key height. What they buy:
- speakers aimed at you
- a dashboard for the e-ink and buttons
- a clamshell that covers the keys
- panels stored at the very bottom
- a lid half the weight, standing over the block, so the case is twice as hard to tip

## Deck

| Decision | Why |
|---|---|
| **Hand-wired, printed plate** | 3 mm plate, relieved to 1.5 mm under each switch's clips. Below it sit 8.3 mm for the switch body and pins, 3.5 mm for diodes and wire, and a 2.5 mm floor. 27 pillars hold the plate up; 16 of them take floor screws. |
| **Pad** | Placed as far forward as it can go while keeping 1.4 mm clear of every keycap. That puts it between the inner columns, just above the thumbs, on a solid boss that carries the seat and the LED channel. |
| **One controller** | The RP2040-Zero runs QMK: the key matrix plus `cirque_pinnacle_i2c` on GP2 / GP3. Its USB-C lead runs through the console into the block's hub. |
| **Split for printing** | The plate shell splits at X = −81, in a column gap. The floor plates split at the mirror line and run on under the console and 18 mm under the block, where 5 screws hold the deck to the block. |

## Console strip

| Decision | Why |
|---|---|
| **35° slope, 69 mm deep** | The CE54N-4 is 32 mm deep. At 35°, 69 mm is the shallowest console where its motor clears both the floor and the back wall (the build scans for this). The driver axis points 55° up, and the ears are 25–28° off it (checked, with clear lines to both ears). |
| **Sealed boxes** | About 136 cc each (the walls at X ±66–70 close them). Each driver sits in a locating pocket under the slope, held by a printed clamp ring on two M2 inserts; the driver's own hole pattern isn't published. Seal the lead holes with hot glue. |
| **E-ink and buttons** | The e-ink sits in a window in the slope, read almost face-on from a seated position, with the status button just below it. AUD and PWR sit either side in 20 mm recesses, so their heads are 2 mm below the surface. That stops them being pressed by accident, and the lid can close over them. |
| **Printing** | The console prints slope-face down. The walls lean at most 35°, and the grille and window need no support. It's split through the left box wall and screws down onto the deck's floor plates. |

## Rear block

![inside](previews/block_inside_top.png)

| Decision | Why |
|---|---|
| **Cells** | 12 × 18650, upright in a 4 × 3 pocket grid with 0.3 mm play. Each holder is pressed by its own TPU bumper (0.6 mm, checked per holder). To swap cells: **close the lid**, take out the left hatch's two back screws and lift it off. |
| **Power boards** | MPPT, BMS, 5 V boost and fuel gauge slide into rails on the grid's front face. |
| **Media bay** | A lift-out tray: 12 sticks in 3 rows of 4 (any body up to 20 × 56 × 9.5) and a desiccant pocket at each front corner (the microSDs moved to the lid). It sits on 45° ledges and slides out over the console (checked to 110 mm). Pull the whole tray to carry the library away. |
| **Sliding door** | It runs in a groove along the console's back edge and under a lip on the cover strip, with 6 × 2 mm magnets at both ends of its 92 mm travel. **Slid left:** the bay is shut and the ports are open. **Slid right:** the bay is open and the ports are covered, so you can't open the bay with a stick still plugged in (checked). Dustproof, not watertight. |
| **Ports** | SD on top and 3 × USB-A below, in the face right of the bay, on a printed port block with a 45° underside. USB-C charging and the two panel jacks are on the right wall. |
| **Pi 4** | Flat on the floor, rear-edge plugs toward the right wall (right-angle USB-C and audio). The front hinge posts are corbels, so the Pi and its plugs run underneath them. |
| **Covers** | Fixed front strips (door lip, hinge-post notches, lid-lead slot) plus lift-off hatches, whose front lips rest on a step in the strips. |

## Lid

| Decision | Why |
|---|---|
| **10.1" HDMI Display-H** | 1024 × 600 IPS, HDMI video, USB touch, 236 × 145.6 module (222.7 × 125.3 active), 20.2 mm deep with its own speakers (unused: the CE54N-4s do the audio). The lid is 254 × 198 × 30 mm (254 is the print limit) and its weight sits over the block, never behind it. |
| **Panel centred** | Its HDMI, touch and power sockets are on its right edge, with 6.5 mm to the lid wall. Video comes in through the HDMI socket on the panel's back (slim flat-ribbon HDMI kit); touch and power use slim flat-ribbon right-angle micro-USB adapters (6 mm or less) in the edge sockets, so nothing needs soldering and everything still unplugs. |
| **Display retention** | The glass sits in a pocket behind the front skin. Four corner clamps each screw into a lid boss (M3) and into the panel's own corner hole (M2.5), with a strip of 1 mm foam where they bear. |
| **microSD rack** | 32 cards (8 rows × 4) behind a flush 80 × 27 mm magnetic panel in the top bezel (left half; the label moved to the right half). The TPU block snaps into a frame on the inside of the back cover, slits facing forward. Cards go in flat, contacts first, 11 mm deep; each slit is 0.9 mm wide with a 0.5 mm throat 3 mm in, so the card pushes past the throat and is pinched there (it's a pinch, not a latching click: microSDs have no feature to latch onto). The 4 mm tails stand 1 mm short of the panel, held by two 6 × 2 magnets, so nothing can back out while it's on (checked). Closed for travel, the bezel faces down onto the keys, so the panel is covered too. Print `sd_slit_coupon` first to pick the throat. |
| **Front hinges** | 22 × 18 mm corner posts carry printed saddles (5 mm base and two 4.5 mm cheeks, each saddle held down by two countersunk M3s). A 10 mm lug on the lid runs between the cheeks on an M6 bolt with friction washers; cheeks and lug are R8 round the axis. The axis sits 15 mm above the saddle base, so the lid sweeps over the covers. Open, it clears everything from 0° to 30°; it closes at −112° (both checked). |
| **Closed** | A wedge over the console and keys. It clears the keycap tops by 4–6 mm, and its visor lands on the deck's 6 mm front margin (add a TPU strip). **Unplug sticks before closing:** the lid comes down where they stick out. The outer pinky keycaps stand about 11 mm past the 254 mm lid, so they're shielded from above but not from the side. |
| **Visor** | It doubles as a glare hood when the lid is open. |

## Solar

![solar](previews/solar_deployed.png)

| Decision | Why |
|---|---|
| **Panel base** | Two side-by-side slots, 8 mm tall. A 0.8 mm ridge at each mouth holds a stowed panel in; push and it rides over. The front pieces are clamped by the deck's front floor screws, and the back pieces screw up into the block. |
| **Tailgate** | Two halves, one per panel, each of two leaves. **Stowed:** leaf A stands against the block's back and leaf B folds over it (about 15 mm behind the block). **Deployed:** leaf A swings back on M3 hinge pins and locks at 30°, 45° or 60° with a pin through a bracket hole and a hub on the leaf. The 30° and 60° holes are on the inner bracket, 45° and stowed on the outer. Leaf B unfolds to continue it, and the panel rests on the ledge. |
| **Panel slide-out** | The hinge sits above the slots, so the panels slide straight out underneath the deployed tailgate (checked) and lay onto it. Deployed, it reaches 128–212 mm behind the case depending on angle. The panels face behind the case, so sit with the sun roughly behind the screen, or put the panels anywhere on their leads. |
| **Wiring** | Panel leads go to the jacks on the right wall. Fit a Schottky diode (SS34 or similar) in series with each jack before they join, so a shaded panel can't take current from the sunny one. |

## Wiring

```
2 x P105 ── 2 jacks (right wall) ── 1 Schottky each ── 1S MPPT ─┐
USB-C (right wall) ── bq24074 ──────────────────────────────────┤
                                                                ├── BMS (1S, >= 10 A) ── 12 cells in parallel (fused)
5 V 3 A+ boost (EN <- PWR button) ──────────────────────────────┘
   └─ 5 V ── Pi 4 USB-C ; hub ; amp (shutdown <- AUD button) ── 2 x CE54N-4 ; 5 -> 12 V boost (button LED rings)
Pi USB ── CH334F hub ── keyboard RP2040 (matrix + Cirque on I2C), SD reader, e-ink MCU
Pi USB x 3 ── extension leads ── 3 x USB-A (block face)
Pi micro-HDMI ── slim FPC HDMI kit ── right cover strip slot ── lid bottom ── display HDMI
Pi USB (via hub) ── touch micro-USB ; 5 V ── display power micro-USB
```

## CONFIRM before the final print

1. **CE54N-4 basket and magnet** (`SPK_BASKET`, `SPK_MAGNET_D` 26 mm). Only the frame, cut-out and 32 mm depth are
   published. If the motor is wider, `SPK_S` and `CONSOLE_D` have to change (the driver checks will tell you).
2. **Keycaps:** `KEYCAP_TOP` (18 above the plate) sets the closed-lid clearance (4–6 mm now).
3. **Cirque wiring and J1 side** (`PAD_FFC_ANGLE`).
4. **18650 holders standing upright:** 20.7 × 19.8 × 76.5 assumed.
5. **Board sizes:** `GRID_BOARDS`, `FLOOR_BOARDS`, `BACK_BOARDS`. Rails grip a 1.6 mm PCB edge, so keep parts ≥ 3 mm from those edges.
6. **E-ink module:** 65 × 30.2 × 4.5, and its window.
7. **Display:** `ADAPTER_ENVS` (speakers, board, knob, ports, scaled off the drawing), `AA_TOP` (active area 5.5 mm from the top edge, scaled), the corner-hole thread (M2.5 assumed), `DISP_MASS` (650 g assumed), which HDMI socket is the input, and `EDGE_PLUG_L` (6 mm: the slim micro-USB adapters must fit).
8. **Pi plugs:** right-angle USB-C and 3.5 mm on the right (18 mm), short or right-angle USB at the back (24 mm), and the slim HDMI ribbon.
9. **USB extension female ends** (16.5 × 9 × 30), **SD reader** (28 × 28 × 5), **panel-mount USB-C** (14 × 26).
10. **P105 thickness and lead exit:** 4.0 mm. Check the junction box fits the 5.6 mm slot.
11. **Hinge friction:** the lid weighs about 1 kg now. Tune the Belleville washers to hold 0–30° and to stay shut for travel (or add a latch).
12. **microSD throat:** print `sd_slit_coupon` (1–4 dots = 0.35 / 0.45 / 0.55 / 0.65 mm) and set `PINCH_W` to the one that holds a card without a fight.

## Printing

No part needs supports. `build_report.md` lists every part with its print size and orientation.

| Printer | Parts |
|---|---|
| QIDI Plus 3, ASA | deck_plate_left / right, console_left / right (slope down), block_left / right, cover_front_left / right, hatch_left / right, bay_door, lid_body (face down), lid_back, visor, hinge_saddle ×2 (6 walls) |
| QIDI Plus 3, PETG or ASA | deck_floor_left / right, base_front / back × left / right, tailgate_a / b × left / right, media_tray, speaker_clamp ×2, eink_retainer, display_clamp ×4, sd_panel |
| Snapmaker U1 | **Test print** (PETG): test_pad_coupon + pad_bezel_body + pad_bezel_diffuser |
| Snapmaker U1, TPU 95A | sd_slit_coupon (print first), sd_rack (mouths up), cell_bumper ×12, foot ×7, plus a strip on the visor edge |

Bridges to expect:
- The front wall over the bay opening (88 mm; slow the bridge, or add a slicer support blocker under it).
- The USB tunnels (17 mm) and the tray's USB sockets (12 mm).
- The floor vents (2.5 mm).

## Hardware (per complete build)

| Item | Qty | Where |
|---|---|---|
| MX switches + 1N4148 diodes + 1u keycaps | 36 each | deck |
| RP2040-Zero | 1 | deck (keyboard + Cirque) |
| Dayton CE54N-4 2" driver | 2 | console |
| M2 heat-set insert + M2 × 6 | 6 | speaker clamps (4), e-ink retainer (2) |
| M3 heat-set insert (Ø4.2 × 4) | ~45 | deck pillars, console bosses, block columns, posts, base screws, lid |
| M3 countersunk / button head, 6–16 mm | ~55 | per the inserts; the deck-front and base screws are 12–14 mm long |
| M3 × 20 rod or screw + nut | 4 | tailgate hinge pins |
| M3 pin (or M3 × 16 screw) | 2 | tailgate lock pins |
| M6 × 35 + nyloc + Belleville washers (+ PTFE/brass washers on the lug faces) | 2 | lid hinges |
| 6 × 2 mm disc magnets | 12 | door + block face (8), card panel + bezel pads (4) |
| M2.5 × 6 | 4 | display corner holes |
| 10.1" HDMI Display-H (1024 × 600, USB touch) | 1 | lid |
| M2.5 heat-set insert + M2.5 × 5 | 4 | Pi 4 |
| Nilight 12 mm 12 V latching LED button | 2 | console (AUD, PWR) |
| 5 → 12 V mini boost | 1 | button LED rings |
| 7 mm momentary button | 1 | status |
| 2.13" e-paper + XIAO-size MCU + low-Iq LDO | 1 | console |
| 18650 cells, matched + single holders + 5 A fuses | 12 | left bay |
| 1S BMS, 1S MPPT, 5 V 3 A boost, LC709203F, bq24074 | 1 each | block |
| CH334F hub, 5 V class-D amp | 1 each | block |
| Voltaic P105 panel (have 1) + panel jack + SS34 diode | 2 each | base / right wall |
| USB A-to-A-female extension leads (~30 cm), USB SD reader, panel USB-C | 3 / 1 / 1 | block face, right wall |
| Slim FPC HDMI kit (micro-HDMI to HDMI, ~300 mm), 2 × slim flat-ribbon right-angle micro-USB adapters (≤ 6 mm) + leads, right-angle USB-C + 3.5 mm leads | 1 each | Pi, display |
| Silica gel sachet | 2 | media tray |
