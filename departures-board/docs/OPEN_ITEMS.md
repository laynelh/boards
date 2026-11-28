# Open items before ordering

Check off each item, change the matching constant, then rerun `make` (and `make route`). Nothing here can be
confirmed from this repo alone; each item needs a maker's drawing.

## Must do before ordering the main board

- [ ] **Route the main board.** It is placed and netlisted, with full schematic parity and 0 DRC errors, but
      not routed yet. Run `make route` (Freerouting 2.x, `FREEROUTING_JAR=/path/to/freerouting.jar`), then
      `make fab`. `fab.py` won't write main-board Gerbers while any connection is unrouted.
- [ ] **GDEY075T7 active-area offset** (datasheet p.7). `AA_DX`, `AA_DY` in `tools/gen_board.py` are still the
      3.5 / 3.5 mm placeholders. They move the bezel window and the row-LED y positions.
- [ ] **GDEY075T7 FPC tail**: edge, centre x, width, length, contact side (p.7). Set `FPC` in `gen_board.py`.
      `out/stack_check.png` says the tail must reach about 4.9 mm past the glass edge into J2. If the contacts
      face the glass's back, J2 must be top-contact (swap the part).
- [ ] **Boost values** (datasheet p.40): L1 (10 µH NR4018T100M placeholder), pump cap C18 (4.7 µF 50 V
      placeholder), R6 (0.47 Ω, per Waveshare). Edit `CAT` in `hardware/scripts/design.py`.

## Footprints to check against the maker's drawing

| Part | Footprint used | Check |
|---|---|---|
| J2 XUNPU FPC-05F-24PH20 | KiCad `Hirose_FH12-24S-0.5SH` | pad length/pitch, mounting-pad position, contact side. Swap the footprint if XUNPU's land pattern differs |
| SW1/SW2 XKB TS-1103S-B-H | `departures:SW_Tactile_12x12mm_SMD` (typical 12 × 12 SMD) | pad positions; that it's SMD at all |
| U5 Everlight ALS-PT19 | `departures:Everlight_ALS-PT19` (1.7 × 0.8 mm class) | pad size; **pin 1 = collector** (goes to +3V3) |
| LED1–7 XL-2020RGBC-WS2812B | KiCad `LED_WS2812B-2020` (Worldsemi pinout: 1 DOUT, 2 GND, 3 DIN, 4 VDD) | pinout and pin-1 corner |

## Nice to have

- [ ] Order one bezel and hold a lit row LED behind a light window. If it's too dim, swap the 3 mm mask
      openings for 2 mm drilled holes (`light_windows_d3_no_copper_no_mask`).
- [ ] Record a real split-flap clack and replace the synthesised one (`firmware/src/audio.cpp`).
- [ ] Build the firmware (`pio run`). It could not be compiled where it was written, because PlatformIO's
      package servers were unreachable. The hardware-independent logic is covered by `make test`.
