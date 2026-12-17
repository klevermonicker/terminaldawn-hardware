# Terminal Dawn orb (space-age, CadQuery)

A tangerine orb with the 10.1" screen in its flat face, carried on a pivot in a cream cradle. The split Cheapino sits
sunk in the cradle's front. For travel the orb rolls forward 102° until its face is down in the bowl, and a cover
closes the keys and the front opening, leaving one rounded block.

`massing.py` is the proportion study this came from. It is kept for reference.

## What it is

- **Orb (307 mm, 286 across the pole flats):** a 3 mm PETG shell cut flat by the face plane, 50 mm in front of the
  pivot. The face leans back 12°.
  - **Face:** a black panel with the 'CRT mask' window over the active area and a raised 7 mm mask frame round it,
    clamped by a bright 12 mm trim ring with 12 chrome button heads. Round the screen:
    - **Above:** the 2.13" e-ink readout between two amber lamps.
    - **Below:** the reel door. It is hinged at its foot. Tip it forward and lift out the cassette: 24 microSD cards
      stand edge-up in click slits along its top, and two reel hubs show through the smoked window.
    - **Sides:** a 30 mm fader each, volume on the left and brightness on the right.
  - **Ears (cheeks):** three chrome push buttons above each hub (`orb_ear_buttons.png`): Adafruit rugged metal 16 mm
    latching on/off with an LED ring. The bezel stands 1.5 mm proud, so nothing catches in travel. Wire each ring's
    LED through the button's own NO contact and it lights only while that job is on (built-in resistor, 3–6 V).
    Suggested jobs, all low-current logic lines to the Pi / boost:
    - left: **POWER** (the boost's enable line), **LAMPS**, **SPEAKERS** (amp mute)
    - right: **RADIO** (Wi-Fi/Bluetooth kill), **KEY LIGHT** (the pad's iris LEDs), **E-INK** (status refresh on/off)
  - **Side sockets:** each ear has a flat pole where the yoke's pivot enters. Above the yoke, that flat carries the
    orb's cable sockets: **power** (GX12 2-pin) and **audio** (3.5 mm) on the left, **USB** (GX12 4-pin) on the right.
    Coiled cables drop from them to matching sockets on the cradle's sides, right under the hub caps
    (`orb_open_iso.png`). Unplug them before rolling the orb for travel; they stow in the cable drawers. Cap the empty
    sockets (GX12s come with screw caps).
  - **Back:** a vent belt either side of the crown/belly seam.
  - **Inside:** two side frames carry the display, through its corner holes, and the hub bosses. The Pi 4 sits on the
    display's own standoffs. The 5 V boost lives in the orb next to the Pi: the power cable carries raw battery
    voltage, so a long coiled lead costs nothing at the Pi.
- **Pivot:** 20 mm aluminium tube trunnions fixed in the yoke ears, each clamped by a grub screw. Each turns in a
  20 × 26 × 20 oilite bushing in a hub boss.
  - The tubes are purely mechanical: no cable crosses the pivot.
  - An M6 spring plunger in the right boss clicks into two dimples in its tube, one for open and one for travel.
  - The orb is almost exactly balanced on the axis (see the report), so the bushings' friction holds any angle in
    between.
- **Cradle:** a slab with the keyboard tray, a pedestal and a bowl that hugs the orb 4 mm off. The bowl rises into two
  yoke ears with bright hub caps. Below each cap, the cradle ends of the orb's cables: power and audio on the left
  (to the drawer and the amp), USB on the right (to the hub). Their sockets sit in a pocket that opens to the
  saddle's underside, so fit them before stacking the saddle on the drawer layer.
  - The pedestal and bowl are cut on the face's own plane, so the screen and the two 2" drivers (in sealed teardrop
    boxes behind slotted grilles) share one tilted front.
  - **Under the bowl:** the power drawer (12 × 18650 in single holders, the solar charger and the fuel gauge). It
    slides out the back and carries the panel jacks.
  - **Under that:** the panel bay. Both Voltaic P105s lie side by side and slide out the back.
  - **Right side:** two USB-A couplers from the hub.
  - **Stick banks:** two banks in the saddle's back face, either side of the drawer pull. Each holds 6 USB sticks
    lying flat in 3 × 2 slots, plugged into dummy USB-A sockets, behind a magnetic hatch. A notch down each column
    lets you pinch a stick out. A TPU ring in a groove round each hatch's edge seals against the recess walls
    (0.6 mm squeeze), so the bank is dust- and splash-tight; put a desiccant sachet in with the sticks. Sticks up to 20 × 9.5 mm, 46–60 mm long including the plug; tie a cord loop on
    shorter ones.
  - **Cable drawers:** the drawer layer's two back corners pull straight out, and a magnet holds each shut. Left:
    a solar lead, the power cable and the audio cable. Right: a solar lead and the USB cable. To charge, plug the leads into the power drawer's jacks and lay the panels
    out behind (`orb_solar_out.png`); the deck stays usable.
  - **Panel stands:** off the cradle, each key-lid half is a stand. A 45° slot along the lid's front edge (in a
    solid band ahead of the keycaps) takes a P105 by its short edge. The panel leans back over the lid, with its
    centre of mass over the lid's footprint. For calm weather; weigh the lid down in wind.
- **Pointer:** v4's Cirque 35 mm circle trackpad, between the keyboard halves in the lit iris bezel
  (`keyboard_trackpad.png`).
- **Keyboard:** v4's hand-wired plate shells, unchanged. They drop into the tray and screw up from below, and the tray
  floor is the deck floor.

## How it splits (everything ≤ 255 mm, no supports)

Seams are design lines. The planes x = ±108.5 cut the shell, the face panel and the trim ring alike, so a seam runs
straight from each screen corner through the ring and round the ear.

| Group | Parts | Print |
|---|---|---|
| Shell | crown, belly | standing on a seam face, x up; every surface within 45° of vertical |
| Shell | cheek ×2 | standing on the face edge; brim |
| Face | top, bottom, side ×2, mask, door, pane | face down |
| Ring | segments ×4 | face down |
| Chassis | side frames ×2 | standing on their inboard face |
| Cradle | kb ×2, floor ×2, drawer layer ×2, saddle ×2 | upright; the three back layers split at x = +50, −50 and 0, so every seam is bridged |
| Cover | lid ×2 (upside down), fill ×2 (upright, solid infill) | |
| Small | hub caps, grilles, drawer, cassette, e-ink retainer, cable drawers ×2 (upright), bank hatches ×2 (face down), hatch seals ×2 (TPU, flat) | |

```
.venv/bin/python cad/orb/build.py              # STLs (print orientation), previews, fit checks -> build_report.md
.venv/bin/python cad/orb/build.py --no-render --no-stl
```

| File | What it holds |
|---|---|
| `params.py` | Proportions, the orb ⇄ world frames, part data (display / Pi / keyboard come from `cad/v4`). |
| `shell.py` | Orb shell pieces, lips and joint bosses, pole flats, button lands, vent belt. |
| `face.py` | Face panel pieces, mask, trim ring, reel door + pane, cassette, e-ink retainer, face hardware refs. |
| `chassis.py` | Side frames (display mount + hub bosses), tubes, bushings, display / Pi refs. |
| `cradle.py` | Cradle (one solid, split into layers), power drawer, hub caps, grilles, travel cover, keyboard placement. |
| `build.py` | Print orientations, fit checks through the whole roll, balance, renders, STL export. |

## Hardware

- **Pivot:**
  - 2 × 20 mm OD / 16 ID aluminium tube, 48 mm long; one gets two spot-drilled dimples 102° apart
  - 2 × oilite flanged bushing 20 × 26 × 20
  - 1 × M6 spring plunger
  - 2 × M3 grub screws
- **Screws and inserts:**
  - M3 heat-set inserts throughout: shell joints, ring, pole flats, stack, drivers, hub caps
  - M3 button heads: ring ×12, rivet lines ×18 and 6 stack screws (M3 × 40)
  - M2.5 for the display corners and the e-ink retainer
- **Face hardware:**
  - 2 mm steel pin for the door hinge
  - 4 × 6 × 2 mm magnets for the door catch
  - 2 × 5 mm amber LEDs in 8 mm chrome holders
- **Controls and drivers:**
  - 2 × 30 mm-travel slide pots
  - 6 × Adafruit rugged metal 16 mm latching on/off buttons with LED ring (ears): 482 green, 915 blue, 916 red,
    917 white; e.g. POWER red, RADIO blue, the rest white
  - 1 × mini toggle with an M6 bushing, rated ≥ 5 A DC, for the battery cut-off
  - 2 × 2" drivers
- **USB and power:**
  - 2 × panel-mount USB-A couplers
  - 2 × 5.5/2.1 panel jacks
- **Magnets:** 28 × 6 × 3 mm discs, glued in pairs that attract (check the polarity before the glue sets):
  - key lid ↔ plinth top: 4 pairs
  - front fill ↔ its ledge: 4 pairs
  - stick-bank hatches: 4 pairs
  - cable drawers: 2 pairs
- **Cables:**
  - 2 × coiled 5.5/2.1 DC extension (male to female, about 1.5 m stretched), plus the 3.5/1.1 → 5.5/2.1 adapters
    for the P105 leads
  - orb ↔ cradle, short coils (about 30 cm stretched), coil OD ≤ 12 mm so they stow: power GX12 2-pin both ends
    (18–20 AWG; the cradle socket is the female), USB GX12 4-pin both ends, audio 3.5 mm TRS both ends
  - panel sockets to match: 2 × GX12 2-pin, 2 × GX12 4-pin, 2 × 3.5 mm TRS jacks
- **Feet:** 6 printed TPU feet

## CONFIRM before printing

- **Display:**
  - the module's corner holes (thread or clearance)
  - where the Pi standoffs sit on its back
  - the slim edge adapters
- **Side sockets:** GX12 socket length behind the panel (≤ 16 mm modelled), and that your coiled cables' coils
  and plugs fit the cable drawers (coil OD ≤ 12, plug ≤ 12.5 dia).
- **Boost:** mount it in the orb (not modelled): a 1S-input 5 V ≥ 5 A board on the inside of the belly, near the Pi.
- **Buttons, toggle and pots:** the buttons' 16.3 mm hole and 35 mm depth behind the bezel (Adafruit's drawing), the
  cut-off toggle's body size, and the slide-pot body and tab spacing.
- **2" driver:** its flange diameter and screw circle (modelled as 55 mm with a 62 mm circle).
- **Cell holders:** 76.5 × 20.7 × 19.8 (as in v4).
- **E-ink:** the module outline (65 × 30.5).

## Not done yet

- **Wiring:** inside the cradle the runs are grooves and holes; inside the orb, wires are free-routed (tie them
  to the side frames).
- **Fasteners:** no alignment pins at the face panel seams; the mask frame ties them.
