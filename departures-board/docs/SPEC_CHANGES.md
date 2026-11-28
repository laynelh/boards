# Changes from the build spec (rev A → rev A.1)

`docs/BUILD_SPEC.md` is the original spec, unchanged. Building it exactly as written runs into the
problems below, so the generated boards differ from it in these places. Every change lives in
`tools/gen_board.py` (and so in `out/board.json`); the KiCad boards are generated from that.

## 1. A fourth board: a 1.6 mm rear spacer

**Problem.** The spec allows 3.6 mm of part height ("spacer + bezel"). The bezel is solid over the bottom strip,
so parts under it only get the spacer's **2.0 mm**. Three parts don't fit:

| Part | Height | Room in rev A |
|---|---|---|
| U1 ESP32-S3-WROOM-1 | 3.1 mm (3.2 max) | 2.0 mm |
| J1 USB-C TYPE-C-31-M-12 | 3.26 mm (3.31 max) | 2.0 mm |
| J2 FPC connector | 2.0 mm | 2.0 mm (no margin) |

**Fix.** Add a **rear spacer**: 1.6 mm, no copper, black mask. It sits between the front spacer and the main board.
It has the component cutout, the row-LED holes, the keyhole cavities and the USB notch, but **no panel pocket**,
so the glass rests on it. That gives 2.0 + 1.6 = **3.6 mm** of room, so the spec's own "parts ≤ 3.4 mm"
budget is now true. The panel still floats 0.75 mm in the front spacer's 2.0 mm pocket, the same as in rev A.
The stack is bezel / spacer / rear spacer / main, and the screws grow to **M3 × 12**.

`out/stack_check.png` shows both cross-sections. The tallest part is J1 at 3.31 mm, and every main-board part
sits inside the rear spacer's openings (`hardware/main/fit_check.txt`).

*Alternative:* if your fab offers one 3.6 mm board, use it as the only spacer: set `SPACER_T = 3.6`, drop
`spacer_rear`, and put the pocket in a 2.0 mm layer. Most PCB fabs (Seeed included) stop at 2.0 or 3.2 mm, so
two boards is the safe choice.

## 2. Spacer USB notches reach the component cutout

In rev A the spacer was solid between y = 147 and y = 150, right over the USB-C receptacle body
(y ≈ 147.1 – 156). Both spacers' notches now start at y = 146, so they merge with the component cutout.
Each spacer is then a single C-shaped outline that opens at the bottom edge.

## 3. Component cutout starts at x = 6.0 (was 9.0)

The 12 × 12 switches' gull-wing leads reach x ≈ 6.6, which would put them under the spacer.

## 4. Square brass frames around the buttons (were 16 mm rings)

A 12.6 mm square hole is 17.8 mm across its corners, so it cuts straight through a 16 / 13.6 mm ring. There
isn't room for a ring that clears the square (SW1 and SW2 are only 19 mm apart). The bezel now has a **square
ENIG frame**: 1.2 mm wide, 0.35 mm back from the hole edge, outer size 15.7 mm. The square hole stays because the
switch body (taller than the spacers) has to pass through the bezel.

## 5. No copper ring on the bottom-right corner hole

That hole sits inside the antenna keep-out (x ≥ 178, y ≥ 124), so it gets a plain hole. The other three keep
their exposed ENIG rings. Add it back in `gen_board.py` (`corner_rings`) if you'd rather have symmetry than a
clean keep-out.

## 6. Keyholes moved and their cavities lengthened

When the board hangs, the screw head ends up at the top of the slot, not in the round head hole. Rev A's Ø9
cavities only covered the head hole. Following the head up the 5 mm slot would have run the cavity off the top
edge of the board. Now:

- the keyhole head hole is at y = 9.5 (was 8.0) and the slot runs 4 mm up (was 5);
- each spacer has an 8.5 mm wide slot cavity that covers the head's whole travel. In the front spacer it opens
  into the panel pocket (a separate cavity would have left a 0.05 mm web). The head stays at least 1 mm clear
  of the glass.

Use a screw whose head is under 3.5 mm tall and under 7 mm across (e.g. a #6 pan head).

## 7. Test pads moved

TP_BOOT / TP_EN moved from (150, 150) / (156, 150) to (160, 151) / (166, 151), because the 20 mm speaker
covers the old spot. The speaker wire pads sit 12.5 mm either side of the grille centre, outside the speaker
body.

## 8. Smaller things

- The module's 0.2 mm thermal vias are enlarged to 0.3 mm (Seeed's minimum drill).
- The 12 × 12 switch footprint numbers only two **diagonal** pads. Diagonal terminals are never connected inside
  the switch, whichever internal pairing the XKB part uses.
- Netclasses: Power (GND/+5V/+3V3/VLED, 0.5 mm), Boost (SW/X/PREVGH/PREVGL/RESE, 0.4 mm), Audio (0.4 mm),
  and Default 0.2 mm / 0.16 mm clearance.
