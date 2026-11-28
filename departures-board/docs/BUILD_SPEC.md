# Family Departures Board: build spec (rev A)

A Vestaboard-style board for Dad, made almost entirely of circuit boards. A 7.5″ black-and-white e-paper panel shows a **22 × 7 grid of letter tiles**, and the whole grid is free text. Nothing is printed or fixed: names, places, the dogs, a countdown and messages are all just letters, and Home Assistant can change any of them. When a tile changes, the board animates it like a flap turning (it shows a couple of random letters, then the new one) and plays a short split-flap "clack" from a small speaker. A color LED beside each row shows whose row it is. Two brass-ringed buttons (A and B) default to "Indigo fed" and "Abe fed".

**Instructions for the coding agent:** turn this spec into **three KiCad 8 projects, Gerbers, drill files, a BOM and a pick-and-place file**. `board.json` holds every coordinate and is the source of truth. If a number here disagrees with `board.json`, `board.json` wins. Finish everything in "Before routing" first.

---

## 0. Files that come with this spec

| File | What it is |
|---|---|
| `out/board.json` | Board outline, holes, cutouts, light windows, panel position, pixel-to-mm mapping, and every part's x/y/rotation (mm, origin top-left, +y down) |
| `out/layers.svg` / `out/layers.png` | The three boards side by side with cutouts and part positions |
| `out/front_mockup.svg` / `out/front.png` | What the finished front looks like (sample text) |
| `tools/gen_board.py` | Regenerates all of the above. Change a constant at the top and rerun it |

## 1. The stack (front to back)

```
  FRONT  ┌──────────────────────────────┐  1 · BEZEL   1.6 mm FR4, matte black, ENIG. Window over the active area,
         │  ▓▓▓▓▓▓ window ▓▓▓▓▓▓        │              square holes for the 2 buttons, bare-FR4 light windows
         ├──────────────────────────────┤  2 · SPACER  2.0 mm FR4, matte black, no copper. A pocket holds the panel,
         │  [ e-paper glass 1.25 mm ]   │              and cutouts clear the parts on the main board
         ├──────────────────────────────┤  3 · MAIN    1.6 mm FR4, matte black, ENIG. All parts on its FRONT
  BACK   └──────────────────────────────┘              (the side facing the panel); printed guide on the back
           4 × M3 screws through all three boards at the corners
```

- All three boards are **191 × 156 mm** (7.5 × 6.1 in) with R4 corners and four M3 holes (3.2 mm NPTH) at (4.5, 4.5), (186.5, 4.5), (4.5, 151.5) and (186.5, 151.5).
- The panel is trapped in the spacer pocket, between the bezel in front and the main board behind. There is no glue and no tape.
- The panel is **1.25 mm** thick and the spacer is **2.0 mm**. That leaves **3.6 mm** above the main board's front copper for parts under the bezel (spacer + bezel). Every front-side part outside the panel area must be **≤ 3.4 mm tall**. The only exceptions are SW1/SW2, which poke through the bezel.
- There are **no parts under the panel.** All electronics sit in the 31 mm strip below the panel and the 12 mm strip to its left.

## 2. Before routing: confirm these against the panel datasheet

The panel is the **Good Display GDEY075T7**: 800 × 480 pixels, UC8179 controller, 24-pin 0.5 mm FPC, glass 170.2 × 111.2 × 1.25 mm, active area 163.2 × 97.92 mm, pixel pitch 0.204 mm. A copy of the datasheet is at https://www.laskakit.cz/user/related_files/gdey075t7.pdf. Read the **outline drawing (page 7)** and the **reference circuit (page 40)**, which are images, and then:

1. **Active-area offset.** `AA_DX` and `AA_DY` in `gen_board.py` are placeholders (3.5 mm, 3.5 mm). Set them to the real offset of the active area from the glass's top-left corner, with the FPC edge at the bottom, and rerun the script. The bezel window and the row-LED y positions move with them.
2. **FPC tail.** Find which edge it leaves from, its centre position, width and length, and which face its contacts are on. Orient the panel so the tail leaves the **bottom** edge. Set `FPC` x in the script to the tail's centre. If the tail can't reach J2 at y = 130 without stress, move J2. If the contacts face the panel's back, J2 should be top-contact. Swap C2856805 (bottom contact) for a top-contact 24P 0.5 mm part if needed.
3. **Boost circuit values.** Take L1, the pump capacitor, the 1 µF 25–50 V capacitors and R1 from the page-40 reference circuit. Waveshare's driver board uses **R1 (RESE) = 0.47 Ω** for the 7.5″ panel. Use that unless page 40 says otherwise.
4. **Row LED footprint.** Check the XL-2020RGBC-WS2812B pinout and pin-1 corner against its datasheet. The fallback is Worldsemi WS2812B-2020 (C965555), which LCSC lists as discontinued.

## 3. Schematic

### Power
- **J1** USB-C (TYPE-C-31-M-12): VBUS → `+5V`. CC1 and CC2 each go to GND through 5.1 kΩ. D+ and D− go through **U4** USBLC6-2SC6 to ESP32 IO20 (D+) and IO19 (D−). Bulk capacitance on `+5V` is 2 × 22 µF 0805.
- **U2** AMS1117-3.3: `+5V` → `+3V3`, with 22 µF on the input and 22 µF on the output.
- **Power budget:** ESP32 Wi-Fi peaks at about 350 mA, the amp at about 300 mA, LEDs (capped in firmware) at about 60 mA and the panel during refresh at under 20 mA. That's under 1 A from `+5V`, so use any 5 V / 1 A or larger USB-C charger.

### ESP32-S3 (U1, ESP32-S3-WROOM-1-N8R2)
| Signal | GPIO | Notes |
|---|---|---|
| EPD_SCK | IO12 | |
| EPD_MOSI | IO11 | to panel SDA (pin 14) |
| EPD_CS | IO10 | |
| EPD_DC | IO9 | |
| EPD_RST | IO14 | |
| EPD_BUSY | IO13 | input |
| I2S_BCLK | IO4 | to U3 |
| I2S_LRCLK | IO5 | to U3 |
| I2S_DIN | IO6 | to U3 |
| AMP_SD | IO7 | to U3 SD_MODE through 1 kΩ. High = on (left channel), low = shutdown |
| LED_DATA | IO38 | through 33 Ω to LED1 DIN |
| BTN_A | IO15 | SW1 to GND, internal pull-up + 100 nF to GND |
| BTN_B | IO16 | SW2 to GND, internal pull-up + 100 nF to GND |
| LIGHT | IO1 (ADC1) | U5 between `+3V3` and IO1, 10 kΩ from IO1 to GND |
| USB D−/D+ | IO19 / IO20 | native USB for flashing and logs |
| EN | EN | 10 kΩ to `+3V3`, 1 µF to GND, TP_EN pads on back |
| BOOT | IO0 | 10 kΩ to `+3V3`, TP_BOOT pads on back |

Don't use IO26–IO32 (flash/PSRAM), and keep IO3, IO45 and IO46 at their strapping defaults. Put 10 µF + 100 nF at the module's 3V3 pin.

### E-paper (J2 to the GDEY075T7, pin numbers from the datasheet)
| Pin | Name | Connect to |
|---|---|---|
| 1, 4 | NC | open |
| 2 | GDR | Q1 gate, 10 kΩ gate to GND |
| 3 | RESE | Q1 source and R1 (0.47 Ω) to GND |
| 5 | VSHR | 1 µF to GND |
| 6, 7 | TSCL, TSDA | open (no external temperature sensor) |
| 8 | BS1 | GND (4-wire SPI) |
| 9 | BUSY | IO13 |
| 10 | RES# | IO14 |
| 11 | D/C# | IO9 |
| 12 | CS# | IO10 |
| 13 | SCL | IO12 |
| 14 | SDA | IO11 |
| 15, 16 | VDDIO, VCI | `+3V3`, 1 µF + 100 nF to GND |
| 17 | VSS | GND |
| 18 | VDD | 1 µF to GND |
| 19 | VPP | 1 µF to GND |
| 20 | VSH1 | 1 µF to GND |
| 21 | VGH | `PREVGH`, 1 µF (≥ 25 V) to GND |
| 22 | VSL | 1 µF to GND |
| 23 | VGL | `PREVGL`, 1 µF (≥ 25 V) to GND |
| 24 | VCOM | 1 µF to GND |

**Boost and charge pump** (this is the standard Good Display/Waveshare topology, and page 40 wins on any value). L1 runs from `+3V3` to node SW, which is Q1's drain. D3 (MBR0530) goes from SW (anode) to `PREVGH` (cathode). A pump capacitor runs from SW to node X. D1 goes from X (cathode) to GND (anode), and D2 from `PREVGL` (anode) to X (cathode). Keep the SW node short and small, and keep this whole cluster within 15 mm of J2.

### Audio
**U3** MAX98357AETE+T: VDD from `+5V` with 10 µF + 100 nF. GAIN_SLOT is left open (9 dB). OUTP/OUTN go through vias to pads **SPK+/SPK−** on the back at the speaker grille. **LS1** is a 20 mm, 8 Ω, 1 W speaker stuck to the back over the grille, with its two wires hand-soldered. Cap the volume in firmware because the speaker is rated 1 W.

### Row LEDs
LED1 to LED7 are XL-2020RGBC-WS2812B, chained from IO38 in row order, top to bottom. Their supply `VLED` comes from `+5V` through **D4 + D5 in series** (MBR0530), which gives about 4.4 V so the ESP32's 3.3 V data reads as high. Put 100 nF beside each LED.

## 4. Mechanical details per board (all numbers in board.json)

**Bezel (front, 1.6 mm):**
- Display window: 164.0 × 98.72 mm (active area + 0.4 mm all round), R0.5 corners. Mill internal corners with a 1 mm tool, so R0.5 is the minimum.
- Two 12.6 mm square holes for SW1/SW2.
- **Light windows**, 3 mm circles at each row LED and over U5: **no copper on either layer and no soldermask on either side.** The bare FR4 glows softly from the LED behind it. Drill 2 mm holes instead only if a test board is too dim.
- An **exposed ENIG ring** (OD 16, ID 13.6) around each button: the "brass".
- Exposed ENIG rings around the four corner holes.
- A 14 × 6 mm notch for the USB-C plug.
- 19 × Ø1.0 mm grille holes.
- Silkscreen: "A" and "B" under the buttons and "LLH LABS" bottom right. Nothing else; the panel carries all the text.
- No copper in the antenna keep-out.

**Spacer (2.0 mm):**
- Panel pocket: 170.8 × 111.8 mm (glass + 0.3 mm per side), R0.5.
- A component cutout open into the pocket's bottom edge: x 9 to 186.5, y down to 147.
- Ø6 holes over each row LED.
- Ø9 cavities over the keyholes.
- The USB notch.
- No copper anywhere, and black mask on both sides.

**Main (back, 1.6 mm):**
- All parts on the front (panel side), single-sided assembly.
- Two keyholes for wall hanging: Ø7 head, 3.5 mm slot running 5 mm upward.
- The grille holes.
- Antenna keep-out (x ≥ 178, y ≥ 124) on both copper layers.
- GND pour on both layers elsewhere.
- **Back silkscreen**, the same idea as the Family Map: "FAMILY DEPARTURES · HOW IT WORKS" with a flow diagram (iPhones → Home Assistant → Wi-Fi → board), the parts table, the row/button defaults, the SPK and TP pad labels, and a title block (size, rev, date, LLH Labs).

## 5. Part placement (main board front)

Taken from `board.json`. (x, y) is the part centre in mm from the top-left corner.

| Ref | Part | x | y | Rot | Note |
|---|---|---|---|---|---|
| U1 | ESP32-S3-WROOM-1-N8R2 | 172.75 | 137.0 | 90 | antenna toward the right board edge. Copper keep-out x ≥ 178 on ALL three boards |
| J1 | TYPE-C-31-M-12 | 62.0 | 152.4 | 0 | mouth flush with the bottom edge |
| J2 | FPC-05F-24PH20 | 97.1 | 130.0 | 0 | x must match the panel's FPC tail centre |
| U2 | AMS1117-3.3 | 78.0 | 140.0 | 0 | |
| U3 | MAX98357AETE+T | 128.0 | 133.0 | 0 | speaker pads on the BACK at the grille |
| U4 | USBLC6-2SC6 | 62.0 | 143.0 | 0 | close to J1 |
| U5 | ALS-PT19-315C/L177/TR8 | 48.0 | 136.0 | 0 | under its bezel light window |
| Q1 | SI1308EDL-T1-GE3 | 108.0 | 140.0 | 0 | e-paper boost cluster: keep Q1/L1/D1–D3/R1 within 15 mm of J2 |
| L1 | boost inductor (see BOM) | 100.0 | 141.0 | 0 | |
| D1–D3 | LMBR0530T1G | 92.0 | 141.0 | 0 | |
| D4, D5 | LMBR0530T1G (series pair) | 26.0 | 128.0 | 0 | drops 5 V to about 4.4 V for the row LEDs |
| SW1 | TS-1103S-B-H | 15.0 | 138.0 | 0 | button A |
| SW2 | TS-1103S-B-H | 34.0 | 138.0 | 0 | button B |
| LED1 | XL-2020RGBC-WS2812B | 6.0 | 24.436 | 0 | row 1 |
| LED2 | XL-2020RGBC-WS2812B | 6.0 | 38.308 | 0 | row 2 |
| LED3 | XL-2020RGBC-WS2812B | 6.0 | 52.18 | 0 | row 3 |
| LED4 | XL-2020RGBC-WS2812B | 6.0 | 66.052 | 0 | row 4 |
| LED5 | XL-2020RGBC-WS2812B | 6.0 | 79.924 | 0 | row 5 |
| LED6 | XL-2020RGBC-WS2812B | 6.0 | 93.796 | 0 | row 6 |
| LED7 | XL-2020RGBC-WS2812B | 6.0 | 107.668 | 0 | row 7 |

Passives go next to the part they serve. Treat the positions as the intended layout: nudge for routing, but keep the LEDs, the buttons, U5, J1 and U1 exactly where they are, because the bezel and spacer holes depend on them.

## 6. What to deliver

1. Three KiCad 8 projects: `bezel/`, `spacer/`, `main/`. Bezel and spacer are outline/cutout boards with no netlist, apart from the bezel's decorative copper rings.
2. For each board: Gerbers (RS-274X) + Excellon drill, zipped. The outline goes on Edge.Cuts. The internal cutouts are closed shapes on Edge.Cuts too.
3. For main: `BOM.csv` in Seeed Fusion format (`Designator, Manufacturer Part Number, Qty`), one row per unique part with every designator listed, plus `CPL.csv` (Designator, Mid X, Mid Y, Layer, Rotation).
4. DRC clean against Seeed Fusion's standard capabilities (6/6 mil, 0.3 mm drill).
5. A 3D render of the stacked boards with the panel as a 170.2 × 111.2 × 1.25 box, to check heights and that the FPC reaches J2.

## 7. Fabrication options to choose at order time

| | Bezel | Spacer | Main |
|---|---|---|---|
| Layers | 2 | 2 (no copper) | 2 |
| Thickness | 1.6 mm | **2.0 mm** | 1.6 mm |
| Mask / silk | matte black / white | matte black / none | matte black / white |
| Finish | ENIG (for the gold rings) | n/a (no copper, choose cheapest) | ENIG (flat pads for the 0.5 mm FPC) |
| Assembly | none | none | turnkey PCBA, top side, + hand-solder LS1 |

## 8. Bill of materials and where to buy it

**One place: Seeed Studio.** Order the three PCBs from Seeed Fusion PCB, the assembled main board from **Seeed Fusion PCBA (turnkey)**, which sources parts by manufacturer part number, and the e-paper panel from the Seeed store, all in one cart. JLCPCB doesn't work as a single source here: it doesn't sell this panel, and it won't ship loose parts.

LCSC numbers are for reference: they're the same parts, and a fallback if you build at JLCPCB.

**Assembled onto the main board (Seeed Fusion PCBA, turnkey):**

| Ref | Qty | Manufacturer part number | Maker | LCSC ref | What it is |
|---|---|---|---|---|---|
| U1 | 1 | ESP32-S3-WROOM-1-N8R2 | Espressif | C2913204 | Wi-Fi/BLE module, 8 MB flash, 2 MB PSRAM |
| U2 | 1 | AMS1117-3.3 | AMS | C6186 | 3.3 V regulator |
| U3 | 1 | MAX98357AETE+T | Analog Devices | C910544 | I2S class-D amp for the clack |
| U4 | 1 | USBLC6-2SC6 | ST | C7519 | USB ESD protection |
| U5 | 1 | ALS-PT19-315C/L177/TR8 | Everlight | C146233 | ambient light sensor |
| J1 | 1 | TYPE-C-31-M-12 | Korean Hroparts | C165948 | USB-C receptacle, 16-pin |
| J2 | 1 | FPC-05F-24PH20 | XUNPU | C2856805 | 24-pin 0.5 mm FPC connector, flip lock, bottom contact, 2.0 mm tall |
| Q1 | 1 | SI1308EDL-T1-GE3 | Vishay | C469327 (alt C7603347) | boost MOSFET for the e-paper |
| D1–D5 | 5 | LMBR0530T1G | LRC | C18863 | 30 V 0.5 A Schottky (3 boost + 2 LED supply) |
| L1 | 1 | per datasheet p.40 | — | — | boost inductor, shielded, ≥ 0.5 A |
| LED1–7 | 7 | XL-2020RGBC-WS2812B | XINGLIGHT | C5349955 | addressable RGB, 2 × 2 mm |
| SW1, SW2 | 2 | TS-1103S-B-H | XKB | C561254 | 12 × 12 mm tactile, 7.5 mm tall, round black button |
| R1 | 1 | 0.47 Ω 0603 1 % | any (Seeed OPL) | — | boost current sense |
| R | 2 | 5.1 kΩ 0402 | any | — | USB-C CC |
| R | 5 | 10 kΩ 0402 | any | — | EN, IO0, Q1 gate, light sensor |
| R | 1 | 1 kΩ 0402 | any | — | amp SD_MODE |
| R | 1 | 33 Ω 0402 | any | — | LED data |
| C | 4 | 22 µF 0805 10 V | any | — | bulk 5 V / 3.3 V |
| C | 2 | 10 µF 0603 10 V | any | — | module, amp |
| C | ~16 | 100 nF 0402 | any | — | decoupling, 1 per LED, buttons |
| C | 9 | 1 µF 0603 **50 V** | any | — | e-paper pins 5, 18–24, VCI |
| C | 1 | 1 µF 0402 | any | — | EN delay |
| C | 1 | pump cap per p.40 (typ. 4.7 µF 50 V 0805) | any | — | charge pump |

The agent fills in exact Seeed Open Parts Library numbers for the passives when writing `BOM.csv`.

**Hand-soldered at assembly (ask in the PCBA order notes):**

| Qty | Manufacturer part number | LCSC ref | What it is |
|---|---|---|---|
| 1 | GSPK2004PN-8R1W-L100 (INGHAi) | C530544 | Ø20 × 3.8 mm 8 Ω 1 W speaker with 100 mm wires, stuck over the grille on the back, wires to SPK+/SPK− |

**From the Seeed store (same cart):**

| Qty | Item | Seeed SKU | Price seen 2026-11-28 |
|---|---|---|---|
| 1 | 7.5″ Monochrome ePaper Display, 800 × 480 (GDEY075T7, UC8179) | 104990861 | US$31.50 |

**The only items not from Seeed:** 4 × M3 × 10 mm pan-head screws and 4 × M3 nuts (brass or black). Any hardware store or a small M3 kit covers this. The board also needs a 5 V / 1 A or larger USB-C charger and cable, which you probably already have.

**Order quantities:** Seeed's minimum is usually 5 bare PCBs per design. Order PCBA for **2** main boards: one to build, one spare.

## 9. Assembly (about 10 minutes, no special tools)

1. Lay the bezel face down on a soft cloth.
2. Set the spacer on it, lining up the corner holes.
3. Drop the e-paper panel into the pocket, face down, with the FPC tail at the bottom.
4. Bring the main board down with its parts facing the panel. Before it closes, open J2's flip lock, slide in the FPC tail, and close the lock.
5. Push the 4 screws through from the front and tighten the nuts on the back. Snug is enough: the panel is glass.
6. Plug in USB-C.

## 10. Firmware outline

- **Display:** Arduino (or ESP-IDF) with the **GxEPD2** library's GDEY075T7 driver (`GxEPD2_750_GDEY075T7`; check the class name in the current release). The grid is 22 columns × 7 rows. Tile (c, r) has its top-left at pixel (4 + 36c, 2 + 68r) and is 33 × 64 px. Black tiles with white letters and a thin split line across the middle. The font is a bold condensed monospace at about 44 px tall.
- **Flip effect:** when text arrives, diff it against the current grid. For each changed row, do 2 or 3 partial refreshes of that row band (800 × 68 px), showing random letters in the changed tiles, then the final text. The UC8179's partial window is 8-pixel aligned horizontally, which is why this works per row band and not per tile. Stagger rows by about 150 ms and play one clack sample per changed tile. Do a full refresh once a night to clear ghosting.
- **Clack:** a 16 kHz mono WAV of about 80 ms in flash, sent over I2S, with AMP_SD low when silent.
- **Data:** MQTT from Home Assistant, the same hub as the Family Map. One message per update:
  ```json
  {"lines":["LAYNE  NEW YORK   HOME","ADAM   PARK CITY  HOME", "...7 lines..."],
   "row_colors":["#ff6048","#ffaa28","#78e6a0","#5ab4ff","#a078ff","#ffe2be","#ffd27a"]}
  ```
  Home Assistant builds the lines from the iCloud3 locations, the family calendar and the dogs' status. Names are just text, so anyone can be added, removed or renamed in Home Assistant with no hardware change.
- **Buttons:** publish `departures/button/A` and `.../B`. By default Home Assistant treats A as "Indigo fed" and B as "Abe fed", sets FED on that row, and clears it at mealtimes. A long press on both buttons shows the board's IP address and Wi-Fi status.
- **Quiet hours** (10 pm to 7 am by default): no sound and LEDs off. Updates wait until 7 am, or redraw silently, whichever you configure.
- **LED brightness:** follows the light sensor, capped at 25 %.
