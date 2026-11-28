# Family Departures Board

A split-flap-style "departures board" for Dad, built almost entirely from circuit boards. A 7.5″ e-paper panel
shows a **22 × 7 grid of letter tiles**. Every tile is free text that Home Assistant sets. When a tile changes,
it flips through a couple of random letters, and a small speaker clacks. A colour LED beside each row shows
whose row it is, and two buttons in brass frames (A / B) default to "Indigo fed" and "Abe fed".

![front](out/front.png)

## Status

| | State |
|---|---|
| Geometry (`tools/gen_board.py` → `out/board.json`) | done, rev A.1 (see [spec changes](docs/SPEC_CHANGES.md)) |
| Bezel, front spacer, rear spacer | **ready to order**: 0 DRC violations, Gerbers in `hardware/fab/*-gerbers.zip` |
| Main board schematic | done: ERC 0 errors, `hardware/fab/main/main-schematic.pdf` |
| Main board PCB | placed and netlisted, schematic parity clean, mechanical fit check passes; **not routed yet** |
| BOM / CPL | `hardware/fab/main/BOM.csv` (Seeed format), `BOM_detailed.csv`, `CPL.csv` |
| Stack check | `out/stack_check.png`, `hardware/fab/3d/*.step` |
| Firmware | written (`firmware/`); core logic unit-tested; ESP32 build not yet compiled |
| Home Assistant | `homeassistant/departures_board.yaml` package |

**Before ordering the main board**, work through [docs/OPEN_ITEMS.md](docs/OPEN_ITEMS.md): routing, and four
values to confirm from the GDEY075T7 datasheet.

## The stack (front to back)

```
  FRONT  1 · BEZEL        1.6 mm FR4, matte black, ENIG: window, button holes with brass frames, light windows
         2 · SPACER       2.0 mm, no copper: panel pocket + component cutout
         3 · REAR SPACER  1.6 mm, no copper: component cutout only; the panel rests on it   (new in A.1)
  BACK   4 · MAIN         1.6 mm, ENIG, all parts on the panel-facing side; "how it works" silkscreen on the back
         4 × M3 × 12 screws + nuts through all four boards
```

![layers](out/layers.png)

## Repository layout

```
docs/BUILD_SPEC.md          the original spec (rev A), unchanged
docs/SPEC_CHANGES.md        what rev A.1 changes and why
docs/OPEN_ITEMS.md          what must be confirmed before ordering
tools/gen_board.py          single source of geometry -> out/board.json, mockups
tools/stack_check.py        cross-sections + fit check -> out/stack_check.png
hardware/scripts/design.py  main-board parts, placement and netlist (drives schematic AND PCB)
hardware/scripts/           gen_schematic.py, gen_pcb.py, gen_footprints.py, fab.py
hardware/{bezel,spacer,spacer_rear,main}/   KiCad 8 projects (generated - edit the scripts, not these)
hardware/lib/departures.pretty              local footprints
hardware/fab/               Gerber zips, BOM, CPL, DRC/ERC reports, STEP models
firmware/                   PlatformIO project for the ESP32-S3
homeassistant/              Home Assistant package
```

## Regenerating

All KiCad work runs in the official KiCad 8 Docker image, so nothing needs installing beyond Docker and Python 3.

```bash
make            # geometry -> footprints -> schematic -> 4 boards -> DRC/Gerbers/BOM/CPL -> stack check
```

```bash
make route FREEROUTING_JAR=~/freerouting-2.1.0.jar   # autoroute the main board, pour GND, refill
```

```bash
make fab        # re-run DRC and outputs after routing
```

```bash
make test       # firmware logic tests
```

`make hardware` re-places the main board from `design.py`, which discards its routing. Run `make route` after it.

## Ordering (Seeed, one cart)

| Board | Fusion PCB options |
|---|---|
| Bezel | 2 layers, 1.6 mm, matte black / white silk, **ENIG** (gold frames and rings), qty 5 |
| Spacer | 2 layers, **2.0 mm**, matte black, no silk, cheapest finish, qty 5 |
| Rear spacer | 2 layers, **1.6 mm**, matte black, no silk, cheapest finish, qty 5 |
| Main | 2 layers, 1.6 mm, matte black / white silk, ENIG; **Fusion PCBA turnkey**, top side, qty 2 |

PCBA order notes: *"Please hand-solder the speaker INGHAi GSPK2004PN-8R1W-L100 (LCSC C530544): stick it over
the grille on the back and solder its wires to pads SPK+ / SPK−."*

From the Seeed store, same cart: the 7.5″ monochrome ePaper display (GDEY075T7, SKU 104990861).
From anywhere else: 4 × M3 × 12 pan-head screws and 4 × M3 nuts, plus a 5 V / 1 A USB-C charger.

The CPL uses mm with the origin at the board's bottom-left corner and +y up. Rotations are KiCad's
(counter-clockwise). Ask Seeed to check the U1 rotation: its antenna must point toward the right-hand board
edge.

## Assembly (about 10 minutes)

1. Lay the bezel face down on a soft cloth.
2. Add the front spacer (2.0 mm, with the big pocket), lining up the corner holes.
3. Drop the e-paper panel into the pocket, face down, FPC tail at the bottom.
4. Add the rear spacer (1.6 mm, no pocket). The panel's back now rests on it.
5. Bring the main board down, parts facing the panel. Before it closes, open J2's flip lock, slide in the
   tail, and close the lock.
6. Push the 4 screws through from the front, tighten the nuts on the back. Snug is enough: the panel is glass.
7. Plug in USB-C. For the first flash, short the BOOT pads on the back while plugging in.

## Firmware and Home Assistant

`firmware/`: copy `include/secrets.example.h` to `include/secrets.h`, then `pio run -t upload`.

MQTT (root `departures/`):

| Topic | Direction | Payload |
|---|---|---|
| `departures/board/set` | to board | `{"lines":[7 strings], "row_colors":["#rrggbb", ...], "silent":false}` (any field optional) |
| `departures/board/row/<1-7>/set` | to board | plain text for one row |
| `departures/board/state` | from board, retained | `{"lines":[...]}` |
| `departures/button/A`, `.../B` | from board | `press` |
| `departures/sensor/light` | from board | 0–4095 every minute |
| `departures/status` | from board, retained | `online` / `offline` |

The board also announces itself over MQTT discovery: two button triggers and a light-level sensor.
`homeassistant/departures_board.yaml` builds the seven rows from iCloud3 locations, the dogs' status and a
countdown, and publishes them. Its buttons toggle FED, which clears again at mealtimes. Names are just text,
so add, remove or rename people in that file with no hardware change.

Behaviour: one tile row at a time flips through 2–3 random-letter frames, then shows the new text, with a
clack per changed tile. Quiet hours are 10 pm – 7 am: no sound and LEDs off, while updates still redraw
silently (`QUIET_DEFER_UPDATES` holds them instead). A full refresh at 3 am clears ghosting. LED brightness
follows the light sensor and is capped at 25 %. Hold A + B for 2 s to show Wi-Fi, IP and MQTT status for 10 s.
