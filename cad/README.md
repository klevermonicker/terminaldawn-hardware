# Terminal Dawn case (CadQuery)

A parametric Raspberry Pi 4 terminal: an original 7" Pi display in a tilting housing, a split Cheapino v2
keyboard, a Cirque circle trackpad with an iris bezel between the halves, and a rear spine holding
the Pi 4, the USB hub and the pointer MCU. Under the deck, a **power base** holds 12 × 18650 cells
(about 150 Wh), a sleeve for two solar panels, a sealed media cassette, the charging electronics and an
e-ink status display. Behind it all, an **audio bar** carries two 3" speakers in sealed boxes. The case is
fully self-contained: no Pi port is exposed. User I/O is on the front panel.

```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python cadquery numpy matplotlib
.venv/bin/python cad/build.py --test      # test print only (pad recess, bezel, buttons)
.venv/bin/python cad/build.py             # everything: STLs, previews, fit checks
```

- `terminal_dawn.py`: deck, spine, screen. Every dimension is a named variable in the PARAMETERS block at the top.
- `power_base.py`: the power base, with its own PARAMETERS block (cells, panels, media, board bays, front panel).
- `audio_bar.py`: the rear audio bar (drivers, sealed boxes, amp bay), with its own PARAMETERS block.
- `build.py`: exports one STL per part in print orientation (`stl/`), renders `previews/`, runs the fit checks
  and writes `build_report.md`, which has the part table, print sizes and check results. The build fails
  if any check fails.
- `data/cheapino_v2_pcb.json`: the board outline and footprint positions, taken from the real KiCad PCB
  (`tools/kicad_to_json.py`, tompi/cheapino @ e4bc9a9).

![assembly](previews/assembly_iso.png)

## Layout decisions

| Decision | Why |
|---|---|
| **The deck is split into 3 pieces** (left wing, center, right wing) at X = ±68.3 | Two 132.5 mm Cheapino halves plus a 50 mm gap and 10 mm borders give a 335 mm deck, which is over the 255 mm envelope. The seams run through the keyboard pockets, where the PCBs hide them, and fall between PCB bosses. They are joined by 3 tongue-and-groove keys plus 2 underside splice bars (M3) per seam. The spine halves split at X = 0, so they bridge the deck seams. |
| **The Pi 4 lives mid-spine, fully enclosed** | Nothing on the Pi is exposed. It sits at X −40..45 so its USB/Ethernet end has 40 mm of free spine for plugs and cable bends (`PI_END_CLR`, checked). Its rear edge (USB-C power, HDMI, audio) opens through the spine rear wall into the audio bar's middle bay, where the 5 V lead and the amp's audio lead plug in. The hub and the pointer MCU sit in the left half of the spine. The DSI ribbon runs from the display through slots in the back cover and spine roof. |
| **Pad at the thumb-tip line, buttons in front** | CENTER_GAP = 50 is measured between the thumb-cluster tips. The pad centre sits on that line (`PAD_Y_OFFSET`), and the two MX click buttons sit in front of it. Change `PAD_Y_OFFSET` / `CENTER_GAP` to move things around. |
| **Half-to-half RJ45 bay** | The Cheapino's RJ45 jacks face the centre gap. A cable well between the halves takes the plugs and the cable loop. A slatted armour hood (`rj45_hood`) covers it, with exposed M3 heads. |
| **USB** | Pi USB2 port → CH334F hub (keyboard, pointer MCU, e-ink MCU, 1 spare). The Pi's other three ports run on short USB extension leads to the **three USB-A ports on the wrist rest's left face**, so library sticks plug in at the front, at full speed on the USB3 pair. The leads leave the spine through `CABLE_PASS_X` into the audio bar, drop into the base above the cell ceiling, run forward, and pass through the base front into the wrist rest. Printed fins hold each female end. |
| **Friction hinge** | The screen housing has two lugs on the back cover. Saddles on the spine roof take an M4 bolt + nyloc each. `SCREEN_TILT` sets the modelled angle (15°). |

## Power base

![inside](previews/base_inside_top.png)

| Decision | Why |
|---|---|
| **12 × 18650, 1S12P, in single-cell holders on a drop-out tray** | About 150 Wh: roughly 25 h at 5 W, 18 h at 7 W. Loose cells are swappable, salvageable and chargeable in any 18650 charger. The tray (left half of the underside) unscrews (8 × M3) and drops out with all 12 cells on it. |
| **Cells can't knock around** | Each holder sits in its own pocket (0.3 mm play). Walls 16.8 mm tall run between the rows, reaching 6.3 mm above the cell axis, so a cell can't hop rows. Every cell has its own TPU bumper pressing down with 0.5 mm of preload (`cell_bumper` ×12, pressed into the plate above). Pillars on the tray carry the plates, so the bumper preload doesn't bow them. See `previews/base_section_cells.png`. |
| **Two P105 panels slide out of the right side** | The sleeve (223 × 138.5 × 9.5) runs right under the deck. A TPU plug closes the mouth, and has two notches so the panel leads can stay plugged into the **two panel jacks on the right wall** (wired in parallel to the MPPT charger). Pull the panels out and set them in the sun on their 50 cm leads while you keep typing. See `previews/assembly_solar.png`. |
| **Media cassette** (right half of the underside) | 10 USB sticks in printed dummy USB-A sockets (2 rows of 5; any body up to 20 × 60 × 9.5), 24 microSD in a slotted rack, and a desiccant pocket. It's an open-top box whose TPU gasket seals against the sleeve floor when screwed in (6 × M3). Unscrew it to carry the whole library away. |
| **Electronics bays** | Rear row: 5 V boost, 1S BMS, fuel gauge, MPPT charger, panel jacks (with floor vents under the boost and the MPPT). Front right: the e-ink MCU. (The bq24074 lives in the wrist rest, behind its USB-C port.) Board bays use corner cradles (secure the boards with foam tape or a cable tie), because the generic boards' holes aren't known. |
| **Front** | The base front is internal now. The wrist rest bolts against it and carries the I/O (see Wrist rest). The base has two wire passes into the rest (`FRONT_PASS`) and four floor inserts for the rest's flange (`WR_SCREWS`). |
| **Fastening** | 8 rear columns bolt base + deck + spine together through the existing rear spine inserts (long M3 from below). 4 front columns go into new M3 inserts in the deck underside. The base halves split at X = 0 (the deck splits at ±68.3), and a keyed joint plus both plates bridge the seam. |
| **Height** | The base adds 34.3 mm. The keyboard surface is now about 50 mm off the table (with feet), so plan on a wrist rest. |
| **Wiring between modules** | Every lead runs through the audio bar's middle bay. The base rear wall has a low pass (boost 5 V, e-ink MCU USB, power-switch leads) and a high pass above the cell ceiling (the USB extension leads). The spine rear wall has the Pi port opening and the cable pass. |

## Audio bar

![bar](previews/bar_inside_iso.png)

| Decision | Why |
|---|---|
| **Full-width bar behind the spine and the base** | 335 × 92 × 76 mm, from the table to 10 mm above the spine top. Two halves split at X = 0 with keyed floors, 4 × M3 into inserts in the base rear wall, plus TPU feet. |
| **3" drivers toed out 22°** | The box tops are bevelled down toward the bar ends, and each driver hangs under a slatted baffle on its bevel (`SPK_TILT`), pointing up and outward past the screen edge. That still works if you go to a 10" screen. Each sits in a sealed 0.37 L box (hot-glue the lead grommet in the partition). The build casts a line from each driver to a seated listener's ears: the same-side ear is clear for both drivers, and the cross paths go behind the screen (sound bends around it). The screen clears the bar at every tilt from 5° to 40°. |
| **Missile switches in pods** | Your lighted 20 A toggles with flip covers sit in sloped pods at the outer ends of the spine roof: PWR on the right, AUD on the left, with engraved labels. The bodies (about 45 mm with spades) drop through the pod into the empty spine ends. Each pod screws up from inside the spine. PWR switches the battery side to the boost, and AUD switches the amp supply. Their LEDs are 12 V, so they stay dark on a 3.7–5 V system unless you add a small 12 V boost for them. |

## Wrist rest

| Decision | Why |
|---|---|
| **Part of the case, not a pad** | It follows the V of the deck, pushed 70 mm forward (`WR_D`), with the same width and sides as the deck. Its top sits 6 mm above the deck surface (`WR_RISE`), about 63 mm off the table. TPU palm pads are inlaid flush on each side (`palm_pad` ×2). |
| **Construction** | Two halves (keyed at X = 0) printed floor down. The back is open: it closes against the base front, so wiring and the e-ink go in from behind. Ribs carry the roof. A floor flange runs under the base front and screws up into 4 base inserts. The front TPU feet are on the rest. |
| **Front I/O** (`previews/front_panel.png`) | Left face: full-size SD slot (USB reader on a shelf) above 3 × USB-A. Centre: USB-C charging (bq24074 inside the rest). Right face: status button + 2.13" e-ink. |
| **Footprint** | 335 × 366 mm overall, with the wrist rest and the audio bar. |

| **Middle bay** | The class-D amp, the Pi's USB-C power and audio plugs, and all the wiring. The slatted cover comes off with 4 screws. |
| **Audio kill** | The left-facet toggle switches the amp's 5 V supply. That saves the amp's idle draw (~0.1 W) and everything it draws while playing (1–3 W). |


### Power wiring (one cell group, 3.0–4.2 V)

```
2 x P105 panel ─┬─ jack ─┐
                └─ jack ─┴─ 1S MPPT charger ─┐
USB-C ── bq24074 (charge only, LOAD unused) ─┤
                                             ├── BMS (1S, >=10 A) ── 12 cells in parallel
                                             │                        (one fuse per cell, on the tray)
PWR missile switch ── 5 V 3 A+ boost ────────┘
      └─ 5 V ── bar middle bay ── Pi 4 USB-C (+ hub, screen)
                    └── AUD missile switch ── amp ── 2 x 3" drivers
LC709203F: sense leads only, across the cell bus (its JST ports are 2 A, so keep load current off them)
e-ink MCU: 3.3 V low-Iq LDO from the cell bus, reads the gauge over I2C, wakes on the status button / timer
```

- Insert cells at about the same charge (within 0.1 V of each other). Paralleled cells at different voltages
  dump current into each other, and the per-cell fuses only limit the damage.
- Neither the MPPT nor the bq24074 stop charging below 0 °C unless you fit a thermistor (bq24074 TS pin).
  Don't charge frozen cells.
- Pi 5 V feed: a short USB-C lead from the bar's middle bay into the Pi's USB-C port (it opens into the bay).
- Screen size and runtime: the 7" draws about 2–2.5 W. A 10.1" 1280 × 800 panel draws about 3.5–5 W at full
  brightness, which takes runtime from about 25 h to 17–19 h (21–23 h dimmed). It would also be about 240–250 mm
  wide, overlapping the inner edge of the speakers, and need a stronger hinge.

## Dimensions confirmed from sources

| Item | Value | Source |
|---|---|---|
| Cheapino key pitch | **19.0 mm** (not 19.05) | KiCad switch footprints (69.012 → 88.011 → 107.010) |
| Cheapino half outline | 132.53 × 95.08, 9 × M2 holes, RJ45 on the inner edge, RP2040-Zero USB-C at the top edge | `pcb/cheapino.kicad_pcb` Edge.Cuts + footprints |
| Cheapino stack | PCB 1.6, PCB top → switch plate 5.0 | `case/modules.scad`, `case/cheapino.scad` |
| Display | Official 7" v1 (800×480): lens 192.96 × 110.76, LCD AA 154.08 × 85.92 at 19.44 / 11.41, stack 5.96, frame 164.9 × 100.6, 4 × M3 on 126.2 × 65.65 | RPi drawing RP-008246-DS-1 (LMD-D/5624/KIT-LC-V3) |
| Pi 4 | 85 × 56, holes 58 × 49; USB-C 11.2, HDMI 26.0 / 39.5, audio 54.0; USB 9 / 27, Ethernet 45.75; heights 3.2 / 3.0 / 6.0 / 16 / 13.5 | Raspberry Pi 4 mechanical drawing |
| CH334F hub | 20.32 × 30.48; 4 × Ø2.5 plated holes at (2.54, 2.54), (17.78, 2.54), (2.54, 27.94), (17.78, 27.94); USB-C upstream; downstream ports are solder pads | Adafruit EAGLE board file (product 5997) |
| Cirque TM035035 | Ø35.00, PCB + overlay 1.15, total 5.17, component area Ø24, sensing Ø33, overlay Ø34.8 × 0.32 | Cirque TM035035 spec + drawing 02-001070-00 |
| Voltaic P105 panel | 222 × 137 × 4.0, 188 g, 6.12 V / 0.94 A peak, Voc 7.13 V, 3.5 × 1.1 plug on a 50 cm lead | Adafruit 5367 |
| LC709203F fuel gauge | 25.4 × 20.3 × 7.1, 2 × JST PH + 2 × STEMMA QT | Adafruit 4712 |
| bq24074 charger | 1.0 A default charge (1.5 A jumper), 5–10 V in (6–10 V solar), LOAD ≤ 1.5 A / ≤ 4.4 V | Adafruit 4755 |

## CONFIRM before the final print

1. **Cirque pads and wiring.** The spec I could get is for the newer TM035035-**1-306I** (Gen6s, HID over I2C,
   address **0x2C**, 6-pin FFC: VDD, SDA, GND, SCL, VDDIO, DR). Your **-2024-002** is the Pinnacle 1CA027
   generation that QMK's `cirque_pinnacle_i2c` driver supports (default **0x2A**). Cirque's drawing for the
   35 mm board shows a 12-pin J1 labelled for SPI (1 GND, 2 SCK, 3 GND, 4 MISO, 5 GND, 6 SS, 7 GND, 8 DR,
   9 GND, 10 MOSI, 11 GND, 12 3.3 V). I could not confirm which test pads carry SDA/SCL in I2C mode, or
   whether R1 needs changing. Check your module's datasheet or silkscreen before soldering.
2. **Which side J1 is on** (`PAD_FFC_ANGLE`, default −90°, toward the buttons). The seat ring has a notch there.
3. **Module thickness**: if your part differs from 1.15 / 5.17, adjust `PAD_PCB_OVL_T` / `PAD_TOTAL_T`. The test print checks this.
4. **Display adapter board envelope** behind the frame (`ADAPTER_ENV`, 114 × 73 × 10 assumed) and the M3 thread
   depth in the display frame (it decides the screw length).
5. **Pi cooling**: the spine is closed apart from the roof vents. Fit a low-profile Pi 4 heatsink (≤ 12 mm above the SoC) and check temperatures under load.
6. **RJ45 cable**: plug + boot length `KB_PLUG_LEN` (24 assumed; use a slim/flat patch cable) and jack height `KB_JACK_H`.
7. **Pointer MCU**: modelled as an RP2040-Zero (23.5 × 18) in a cradle. Change `PMCU_*` for another board.
8. **Keycap clearance at the thumb tip**: the bezel's outer edge is 1.4 mm from the thumb-cluster PCB tip at deck level. The caps sit higher, but check with your keycaps.

Power base (`power_base.py`):

9. **18650 holders**: footprint `HOLDER_L` × `HOLDER_W` (76.5 × 20.7 assumed) and floor `HOLDER_BASE_T` (1.2).
   Their side walls must stay below the bumper line (cell top). Pick the holders first, then set these.
10. **Board envelopes** (`BOARDS`): MPPT 60 × 45 × 16, boost 45 × 30 × 14, BMS 20 × 40 × 6, bq24074 33 × 26
    (USB-C on the front edge), e-ink MCU 21 × 17.5. All are generic sizes, so set them to the boards you buy.
11. **E-ink module** (`EINK_MODULE`): 65 × 30.2 × 4.5 assumed (2.13" module with driver board), window 50 × 25
    centred on the board. Check that the active area is centred on your module.
12. **Panel thickness and lead exit**: 4.0 mm (Adafruit's figure). If the junction box or lead sticks out further,
    raise `PANEL_T`. Move `PLUG_NOTCH` / the plug notches to where the leads exit.
13. **Panel jacks** (`PANEL_JACK_D` 8.2) and **status button** (`wrist_rest.BUTTON`): set these to the parts you buy.
    Missile switches are modelled from your drawing (`MSW_*` in `terminal_dawn.py`: 12 mm hole, 15.7 × 25.5 × 17 body).
14. **USB extension female ends** (`wrist_rest.USB_FEMALE` 16.5 × 9 × 30) and **SD reader board** (`SD_READER`
    28 × 28 × 5, card centre `SD_SLOT_DZ` above the shelf). The fins, shelf and cutouts follow these.
15. **3" drivers** (`audio_bar.py`): round frame Ø80, 4 holes on a 74 mm circle, 45 mm deep, magnet Ø50.
    Round frames only: the baffle screw bosses sit in the box corners.
16. **Amp** (`AMP` 40 × 30 × 14). Any 5 V stereo class-D board (PAM8406 / MAX98306 class) with an enable or
    supply you can switch.

## Printing

No part needs supports. Everything is oriented in the STLs; the bridges are listed below.

| Printer | Parts |
|---|---|
| QIDI Plus 3, ASA (PETG fine except near the Pi) | deck_left / center / right, spine_left / right, screen_housing, screen_back_cover, rj45_hood, hinge_saddle ×2, splice_bar ×4, display_spacer ×4 |
| QIDI Plus 3, ASA or PETG | base_left / right (floor down), cell_ceiling, sleeve_floor (lips up), battery_tray, media_cassette (plate down), eink_retainer, bar_left / right (floor down), speaker_baffle ×2 (mirror one), bar_cover, wrist_left / right (floor down), switch_pod ×2 (base down; `switch_pod(-1)` is AUD, `switch_pod(1)` is PWR) |
| Snapmaker U1 | **Test print** (PETG): test_pad_coupon, pad_bezel_body + pad_bezel_diffuser (one multi-material job, dark + translucent), button_cap ×2. Also: light_diffuser ×2 (translucent PETG), label_plate_base + label_plate_text (two colours, same coordinates) |
| Snapmaker U1, TPU 95A | cell_bumper ×12, media_gasket (85A seals better), sleeve_plug, foot ×5 (tray/cassette), foot_tall ×8 (base floor + bar) |
| Snapmaker U1, TPU | palm_pad ×2 (mirror one) |

Bridges to expect (no supports):
- Spine port and slot tops: ≤ 17 mm (Ethernet). The light-slot ribs keep its bridges ≤ 14 mm.
- Deck wire tunnel: 8 mm. Splice-bar and foot recesses on the underside: ≤ 15 mm.
- Housing label recess (front face down): 11 mm.
- Hinge saddle M4 hole: small horizontal overhang.
- Spine and audio bar: the shared Pi-port opening is about 59 mm wide (the top of it bridges on the bar; on the spine,
  printed roof down, it's the opening's bottom edge). Bridge it carefully, or add a 0.2 mm support blocker in the slicer.
- Base: floor vents 2.5 mm, USB-C cut 12 mm, USB-A cuts 15 mm, panel jack holes 8.2 mm, toggle hole 12.2 mm. The e-ink slot is open at the top
  (the module drops in before the deck goes on). Cassette USB sockets: 12.3 mm.

## Test print (first output)

`test_pad_coupon.stl` is the centre deck cut down to the pointer area at full height. It contains:
- the pad seat (Ø35.5 pocket, 1.5 mm ledge, J1 notch, Ø32 component/wire cavity)
- the LED channel (r 19.0–21.5, 4 deep)
- both MX plate cutouts (14.0 square, 1.5 mm plate, clip reliefs)
- the wire paths

Print it with the bezel (body + diffuser) and two button caps. Then check:
- the pad drops in and sits flush with the surface, and the bezel lip (1 mm overlap) clamps it without rocking
- the bezel keys seat in the LED channel
- MX switches clip in firmly, and the caps travel 4 mm without touching the deck

![section](previews/test_print_section_x0.png)

## Hardware (per complete build)

| Item | Qty | Where |
|---|---|---|
| M2 heat-set insert (Ø3.2) + M2 × 4 screw | 18 | Cheapino PCB bosses |
| M2 heat-set insert + M2 × 5 screw | 4 | CH334F hub |
| M2.5 heat-set insert (Ø3.6) + M2.5 × 5 screw | 4 | Pi 4 standoffs |
| M3 heat-set insert (Ø4.2 × 4) | 44 | spine bosses 16, splice bars 16, hood 4, housing corners 4, hinge saddles 4 |
| M3 × 8 countersunk | 8 | spine to deck, front row (from below) |
| M3 × 14 button head | 8 | base rear columns → deck → rear spine inserts (replace the rear spine screws) |
| M3 × 10 button head | 2 | base front columns → deck |
| M3 heat-set insert (Ø4.2 × 4) | 39 | power base: 13 posts × 2, 5 tray bosses, 4 bar inserts in the rear wall; 2 in the deck underside; 2 e-ink (wrist rest) |
| M3 heat-set insert (Ø4.2 × 4) | 12 | audio bar plate bosses |
| M3 × 8 countersunk | 12 | speaker baffles + bar cover |
| M3 × 10 countersunk + nut | 8 | drivers to baffles |
| M3 × 10 button head | 4 | audio bar → base rear wall (from inside the bar) |
| M3 × 8 countersunk | 4 | wrist-rest flange → base floor inserts |
| M3 heat-set insert (Ø4.2 × 4) | 8 | base floor (wrist rest) 4, switch pods 4 |
| M3 × 8 button head | 4 | switch pods (from inside the spine) |
| M3 × 8 countersunk | 27 | plates → posts (13), battery tray (8), media cassette (6) |
| M3 × 8 button head | 2 | e-ink retainer |
| M3 × 6 countersunk | 16 | splice bars |
| M3 × 14 button head | 4 | RJ45 hood |
| M3 × 6 button head | 8 | back cover corners, hinge saddles (from inside the spine) |
| M3 × 18 button head | 4 | back cover → spacers → display frame (check thread depth) |
| M4 × 20 + nyloc + 2 washers | 2 | friction hinge |
| MX switches | 2 | click buttons |
| 2020 addressable LEDs or a side-emitting strip | — | iris channel + light slots |
| USB extension lead, A male → A female, ~60 cm (USB3 for two of them) | 3 | Pi → wrist rest left face |
| USB SD card reader board (full-size slot) + short USB lead | 1 | wrist rest left face, on the hub's spare port |
| 3" full-range driver, round frame Ø80, 4 Ω | 2 | audio bar |
| 5 V stereo class-D amp + 3.5 mm lead | 1 | audio bar middle bay |
| Short USB-C power lead (5 V, 3 A) | 1 | boost → Pi |
| 18650 cells, 3400–3500 mAh, matched (LG MJ1 / Samsung 35E / Panasonic NCR18650B) | 12 | battery tray |
| Single 18650 holder | 12 | battery tray |
| Per-cell fuse (5 A) + 18 AWG bus wire, XT30 pair | 12 / 1 | tray → BMS |
| 1S protection board, ≥ 10 A | 1 | rear bay |
| 1S MPPT solar charger, ≥ 3 A, 6 V panel input | 1 | rear bay |
| 5 V 3 A+ boost | 1 | rear bay |
| Voltaic P105 panel (have 1) | 2 | sleeve |
| Panel-mount 3.5 × 1.1 DC jack | 2 | right wall |
| Missile switch (lighted 20 A toggle + flip cover, 12 mm) | 2 | spine pods: PWR (right), AUD (left) |
| 7 mm momentary button | 1 | wrist rest right face (status) |
| 2.13" e-paper module + small MCU (XIAO-size) + low-Iq 3.3 V LDO | 1 | right front facet / front bay |
| Silica gel sachet | 1 | media cassette |
