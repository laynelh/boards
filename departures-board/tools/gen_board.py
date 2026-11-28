#!/usr/bin/env python3
"""Family Departures Board (e-paper letter grid) — single source of geometry.

rev A.1 changes vs the original spec (see docs/SPEC_CHANGES.md):
  * a second, 1.6 mm rear spacer (no panel pocket) so tall parts (ESP32 module 3.1 mm, USB-C 3.26 mm) clear the bezel
  * spacer USB notches reach the component cutout so the USB-C body isn't buried in the spacer
  * square ENIG frames around the square button holes (a 16 mm ring can't surround a 12.6 mm square hole)
  * no copper corner ring at the bottom-right hole, which sits in the antenna keep-out
  * keyholes moved to y=9.5 with a 4 mm slot; spacer cavities are slots that follow the screw head

Writes:
  out/board.json        every outline, cutout, part position and pixel->board mapping (mm, origin top-left, +y down)
  out/front_mockup.svg  what the finished board looks like (sample text)
  out/layers.svg        the three PCBs side by side, dimensioned, with part placement
Units: millimetres. Coordinates are KiCad-style (y grows downward).
"""
import json, math, os, sys

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
os.makedirs(OUT, exist_ok=True)

# ---------------- board + panel ----------------
W, H, R = 191.0, 156.0, 4.0                    # all three PCBs share this outline
PX, PY, PW, PH = 12.0, 14.0, 170.2, 111.2      # GDEY075T7 glass outline position on the boards
AA_W, AA_H = 163.2, 97.92                      # active area (datasheet)
AA_DX, AA_DY = 3.5, 3.5                        # PLACEHOLDER offsets of active area inside glass -> confirm from datasheet p.7
AA_X, AA_Y = PX + AA_DX, PY + AA_DY
PITCH = 0.204                                  # mm per pixel (both axes)
RES = (800, 480)

# ---------------- letter grid (on the e-paper) ----------------
COLS, ROWS = 22, 7
CELL_PX = (36, 68)          # pitch in pixels
TILE_PX = (33, 64)          # drawn tile size
ORIGIN_PX = (4, 2)          # top-left of tile (0,0)

def px2mm(px, py):
    return (round(AA_X + px * PITCH, 3), round(AA_Y + py * PITCH, 3))

def row_center_py(r):
    return ORIGIN_PX[1] + r * CELL_PX[1] + TILE_PX[1] / 2

# ---------------- features ----------------
SPACER_T, SPACER_REAR_T = 2.0, 1.6                # front spacer holds the panel; rear spacer adds part height
PART_HEIGHT_MAX = SPACER_T + SPACER_REAR_T - 0.2   # under-bezel height budget for main-board parts
BUTTON_FRAME = dict(hole=12.6, pullback=0.35, width=1.2, corner_r=1.0)   # square ENIG frame
HOLES = [(4.5, 4.5), (W - 4.5, 4.5), (4.5, H - 4.5), (W - 4.5, H - 4.5)]   # M3, 3.2 mm NPTH on all boards
KEYHOLES = [(45.0, 9.5), (146.0, 9.5)]          # head-hole centres (main board); was y=8 in rev A
KEY_HEAD_D, KEY_SLOT_W, KEY_SLOT_UP = 7.0, 3.5, 4.0
KEY_CAVITY_W = 8.5                               # spacer cavity: a slot covering the screw head's whole travel
CUT_X0, CUT_X1, CUT_Y1 = 6.0, 186.5, 147.0          # spacer component cutout (x0 was 9.0 in rev A; 12x12 switch leads need 6.0)
ROW_LED_X = 6.0
ROW_LEDS = [(ROW_LED_X, px2mm(0, row_center_py(r))[1]) for r in range(ROWS)]
SW = [(15.0, 138.0), (34.0, 138.0)]                                      # 12x12 buttons
SENSOR = (48.0, 136.0)
USB = (62.0, H - 3.6)        # receptacle centre, mouth on bottom edge
FPC = (PX + PW / 2, 130.0)   # assumes tail centred on bottom edge -> confirm from datasheet
MODULE = dict(x0=160.0, y0=128.0, x1=185.5, y1=146.0, antenna_side="right")
GRILLE = (140.0, 139.0)
GRILLE_HOLES = [(GRILLE[0], GRILLE[1])] + [
    (round(GRILLE[0] + rr * math.cos(a), 3), round(GRILLE[1] + rr * math.sin(a), 3))
    for rr, n in ((2.5, 6), (5.0, 12)) for a in [2 * math.pi * k / n for k in range(n)]]

parts_front = [
    ("U1", "ESP32-S3-WROOM-1-N8R2", (MODULE["x0"] + MODULE["x1"]) / 2, (MODULE["y0"] + MODULE["y1"]) / 2, 90, "antenna toward right board edge; copper keep-out x>=178 on ALL three boards"),
    ("J1", "TYPE-C-31-M-12", USB[0], USB[1], 0, "mouth flush with bottom edge"),
    ("J2", "FPC-05F-24PH20", FPC[0], FPC[1], 0, "x must match the panel's FPC tail centre"),
    ("U2", "AMS1117-3.3", 78.0, 140.0, 0, ""),
    ("U3", "MAX98357AETE+T", 128.0, 133.0, 0, "speaker pads on BACK at grille"),
    ("U4", "USBLC6-2SC6", 62.0, 143.0, 0, "close to J1"),
    ("U5", "ALS-PT19-315C/L177/TR8", SENSOR[0], SENSOR[1], 0, "under bezel light window"),
    ("Q1", "SI1308EDL-T1-GE3", 108.0, 140.0, 0, "e-paper boost cluster: keep Q1/L1/D1-D3/R1 within 15 mm of J2"),
    ("L1", "boost inductor (see BOM)", 100.0, 141.0, 0, ""),
    ("D1-D3", "LMBR0530T1G", 92.0, 141.0, 0, ""),
    ("D4,D5", "LMBR0530T1G (series pair)", 26.0, 128.0, 0, "drops 5 V to ~4.4 V for the row LEDs"),
    ("SW1", "TS-1103S-B-H", SW[0][0], SW[0][1], 0, "button A"),
    ("SW2", "TS-1103S-B-H", SW[1][0], SW[1][1], 0, "button B"),
] + [(f"LED{r+1}", "XL-2020RGBC-WS2812B", x, round(y, 3), 0, f"row {r+1}") for r, (x, y) in enumerate(ROW_LEDS)]

board = {
    "units": "mm", "origin": "top-left, +y down", "outline": {"w": W, "h": H, "corner_radius": R},
    "mounting_holes_M3": [{"x": x, "y": y, "drill": 3.2, "plated": False} for x, y in HOLES],
    "panel": {"model": "Good Display GDEY075T7", "glass": {"x": PX, "y": PY, "w": PW, "h": PH, "t": 1.25},
              "active_area": {"x": AA_X, "y": AA_Y, "w": AA_W, "h": AA_H, "offset_is_placeholder": True},
              "pixel_pitch": PITCH, "resolution": RES},
    "grid": {"cols": COLS, "rows": ROWS, "cell_px": CELL_PX, "tile_px": TILE_PX, "origin_px": ORIGIN_PX,
             "row_centers_mm_y": [round(y, 3) for _, y in ROW_LEDS]},
    "bezel": {"thickness": 1.6,
              "window": {"x": round(AA_X - 0.4, 3), "y": round(AA_Y - 0.4, 3), "w": AA_W + 0.8, "h": round(AA_H + 0.8, 3), "corner_radius": 0.5},
              "button_holes_square_12_6": [{"x": x, "y": y} for x, y in SW],
              "gold_frames": [{"x": x, "y": y, "inner": BUTTON_FRAME["hole"] + 2 * BUTTON_FRAME["pullback"],
                               "outer": BUTTON_FRAME["hole"] + 2 * (BUTTON_FRAME["pullback"] + BUTTON_FRAME["width"]),
                               "corner_r": BUTTON_FRAME["corner_r"]} for x, y in SW],
              "corner_rings": [{"x": x, "y": y, "od": 5.6} for x, y in HOLES if not (x >= 178.0 and y >= 124.0)],
              "light_windows_d3_no_copper_no_mask": [{"x": x, "y": round(y, 3)} for x, y in ROW_LEDS] + [{"x": SENSOR[0], "y": SENSOR[1]}],
              "usb_notch": {"x": USB[0] - 7, "y": H - 6, "w": 14, "h": 6},
              "grille_holes_d1": GRILLE_HOLES},
    "spacer": {"thickness": SPACER_T,
               "pocket": {"x": PX - 0.3, "y": PY - 0.3, "w": PW + 0.6, "h": PH + 0.6, "corner_radius": 0.5},
               "component_cutout": {"x": CUT_X0, "y": PY + PH, "w": CUT_X1 - CUT_X0, "h": CUT_Y1 - (PY + PH)},
               "led_holes_d6": [{"x": x, "y": round(y, 3)} for x, y in ROW_LEDS],
               "keyhole_cavities": [{"x": x, "y_top": y - KEY_SLOT_UP, "y_bottom": y, "w": KEY_CAVITY_W} for x, y in KEYHOLES],
               "usb_notch": {"x": USB[0] - 7, "y": 146.0, "w": 14, "h": H - 146.0}},
    "spacer_rear": {"thickness": SPACER_REAR_T, "note": "no panel pocket: the panel rests on this board",
               "component_cutout": {"x": CUT_X0, "y": PY + PH - 0.5, "w": CUT_X1 - CUT_X0, "h": CUT_Y1 - (PY + PH - 0.5)},
               "led_holes_d6": [{"x": x, "y": round(y, 3)} for x, y in ROW_LEDS],
               "keyhole_cavities": [{"x": x, "y_top": y - KEY_SLOT_UP, "y_bottom": y, "w": KEY_CAVITY_W} for x, y in KEYHOLES],
               "usb_notch": {"x": USB[0] - 7, "y": 146.0, "w": 14, "h": H - 146.0}},
    "stack": {"order_front_to_back": ["bezel", "spacer", "spacer_rear", "main"],
              "part_height_max": round(PART_HEIGHT_MAX, 2), "screws": "4 x M3 x 12 pan head + nuts"},
    "main": {"thickness": 1.6, "assembly_side": "front (faces the panel), single-sided",
             "keyholes": [{"x": x, "y": y, "head_d": KEY_HEAD_D, "slot_w": KEY_SLOT_W, "slot_up": KEY_SLOT_UP} for x, y in KEYHOLES],
             "grille_holes_d1": GRILLE_HOLES,
             "antenna_keepout_all_boards": {"x": 178.0, "y": 124.0, "w": W - 178.0, "h": H - 124.0},
             "parts_front": [{"ref": r, "part": p, "x": round(x, 3), "y": round(y, 3), "rot": a, "note": n} for r, p, x, y, a, n in parts_front],
             "back_side": [{"ref": "LS1", "part": "GSPK2004PN-8R1W-L100", "x": GRILLE[0], "y": GRILLE[1], "note": "stick over grille, hand-solder 2 wires to pads SPK+/SPK-"},
                           {"ref": "TP_BOOT", "x": 160.0, "y": 151.0, "note": "bare pads: short to GND while plugging in to force bootloader"},
                           {"ref": "TP_EN", "x": 166.0, "y": 151.0, "note": "bare pads: short to GND to reset"}]},
}
with open(os.path.join(OUT, "board.json"), "w") as f:
    json.dump(board, f, indent=2)

# ---------------- SVG helpers ----------------
S = 4.0  # px per mm in drawings
def rect(x, y, w, h, **a): return f'<rect x="{x*S:.1f}" y="{y*S:.1f}" width="{w*S:.1f}" height="{h*S:.1f}" ' + " ".join(f'{k.replace("_","-")}="{v}"' for k, v in a.items()) + "/>"
def circ(x, y, r, **a): return f'<circle cx="{x*S:.1f}" cy="{y*S:.1f}" r="{r*S:.1f}" ' + " ".join(f'{k.replace("_","-")}="{v}"' for k, v in a.items()) + "/>"
def text(x, y, t, size=9, **a):
    t = t.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x*S:.1f}" y="{y*S:.1f}" font-size="{size}" ' + " ".join(f'{k.replace("_","-")}="{v}"' for k, v in a.items()) + f">{t}</text>"

COLORS = ["#ff6048", "#ffaa28", "#78e6a0", "#5ab4ff", "#a078ff", "#ffe2be", "#ffd27a"]
SAMPLE = ["LAYNE  NEW YORK   HOME",
          "ADAM   PARK CITY  HOME",
          "PAT    PARK CITY  HOME",
          "LUCY   IN AIR > CASHRS",
          "INDIGO NAPPING    FED",
          "ABE    ON A WALK  FED",
          "CASHIERS IN 26 DAYS"]

def front(ox, oy):
    g = [f'<g transform="translate({ox},{oy})">']
    g.append(rect(0, 0, W, H, rx=R*S, fill="#151516"))
    # e-paper glass + active area
    g.append(rect(AA_X - 0.4, AA_Y - 0.4, AA_W + 0.8, AA_H + 0.8, fill="#e7e4dc"))
    for r in range(ROWS):
        line = SAMPLE[r].ljust(COLS)
        for c in range(COLS):
            x, y = px2mm(ORIGIN_PX[0] + c * CELL_PX[0], ORIGIN_PX[1] + r * CELL_PX[1])
            tw, th = TILE_PX[0] * PITCH, TILE_PX[1] * PITCH
            g.append(rect(x, y, tw, th, rx="2", fill="#1d1d1f"))
            g.append(f'<line x1="{x*S:.1f}" y1="{(y+th/2)*S:.1f}" x2="{(x+tw)*S:.1f}" y2="{(y+th/2)*S:.1f}" stroke="#e7e4dc" stroke-width="0.8"/>')
            ch = line[c]
            if ch.strip():
                g.append(text(x + tw / 2, y + th / 2 + 2.5, ch, size=27, fill="#f4f0e6", font_family="JetBrains Mono, Menlo, monospace", font_weight="700", text_anchor="middle"))
    for r, (x, y) in enumerate(ROW_LEDS):
        g.append(circ(x, y, 1.6, fill=COLORS[r]))
        g.append(circ(x, y, 3.0, fill=COLORS[r], opacity="0.25"))
    for fr in board["bezel"]["gold_frames"]:
        o, i = fr["outer"], fr["inner"]
        g.append(rect(fr["x"] - o / 2, fr["y"] - o / 2, o, o, rx=fr["corner_r"] * S, fill="#c9a24a"))
        g.append(rect(fr["x"] - i / 2, fr["y"] - i / 2, i, i, fill="#151516"))
        g.append(circ(fr["x"], fr["y"], 5.6, fill="#2a2a2c", stroke="#000", stroke_width="1"))
    g.append(text(SW[0][0], SW[0][1] + 11.5, "A", size=11, fill="#cfcac0", text_anchor="middle", font_family="Inter, sans-serif"))
    g.append(text(SW[1][0], SW[1][1] + 11.5, "B", size=11, fill="#cfcac0", text_anchor="middle", font_family="Inter, sans-serif"))
    g.append(circ(*SENSOR, 1.5, fill="#3a3a3c"))
    for (x, y) in GRILLE_HOLES:
        g.append(circ(x, y, 0.5, fill="#000"))
    for cr in board["bezel"]["corner_rings"]:
        g.append(circ(cr["x"], cr["y"], cr["od"] / 2, fill="#c9a24a"))
    for (x, y) in HOLES:
        g.append(circ(x, y, 1.6, fill="#0a0a0a"))
    g.append(text(W - 14, H - 4, "LLH LABS", size=11, fill="#cfcac0", text_anchor="end", font_family="Inter, sans-serif", letter_spacing="2"))
    g.append(rect(USB[0] - 7, H - 6, 14, 6, fill="#e8e4dc"))
    g.append("</g>")
    return "\n".join(g)

# front mockup
fw, fh = W * S + 80, H * S + 110
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{fw:.0f}" height="{fh:.0f}" viewBox="0 0 {fw:.0f} {fh:.0f}" font-family="Inter, sans-serif">',
       f'<rect width="100%" height="100%" fill="#e8e4dc"/>', front(40, 30),
       f'<text x="40" y="{H*S+70:.0f}" font-size="16" fill="#26241f" font-weight="600">Family Departures Board — front, actual layout ({W:.0f} × {H:.0f} mm, {W/25.4:.1f} × {H/25.4:.1f} in)</text>',
       f'<text x="40" y="{H*S+92:.0f}" font-size="13" fill="#5c584f">22 × 7 letter tiles drawn on a 7.5″ e-paper panel · one colour LED per row · two buttons · sample text</text>',
       "</svg>"]
open(os.path.join(OUT, "front_mockup.svg"), "w").write("\n".join(svg))

# layers drawing
def layer(ox, oy, title, body):
    return f'<g transform="translate({ox},{oy})">' + text(0, -4, title, size=14, fill="#26241f", font_weight="600") + body + "</g>"
def outline(): return rect(0, 0, W, H, rx=R*S, fill="none", stroke="#26241f", stroke_width="1.5")
def holes(): return "".join(circ(x, y, 1.6, fill="none", stroke="#26241f") for x, y in HOLES)

b = board["bezel"]; sp = board["spacer"]; sr = board["spacer_rear"]; mn = board["main"]
bez = [outline(), holes(), rect(b["window"]["x"], b["window"]["y"], b["window"]["w"], b["window"]["h"], fill="#e7e4dc", stroke="#26241f"),
       text(AA_X + AA_W / 2, AA_Y + AA_H / 2, f"WINDOW {b['window']['w']:.1f} × {b['window']['h']:.2f}", size=13, text_anchor="middle", fill="#26241f")]
for h_ in b["button_holes_square_12_6"]:
    bez.append(rect(h_["x"] - 6.3, h_["y"] - 6.3, 12.6, 12.6, fill="#e7e4dc", stroke="#26241f"))
    bez.append(rect(h_["x"] - 7.5, h_["y"] - 7.5, 15.0, 15.0, fill="none", stroke="#c9a24a", stroke_width="3"))
for lw in b["light_windows_d3_no_copper_no_mask"]:
    bez.append(circ(lw["x"], lw["y"], 1.5, fill="#f3d9a0", stroke="#26241f", stroke_width="0.5"))
bez.append(rect(b["usb_notch"]["x"], b["usb_notch"]["y"], 14, 6, fill="#e7e4dc", stroke="#26241f"))
bez += [circ(x, y, 0.5, fill="#26241f") for x, y in GRILLE_HOLES]

spc = [outline(), holes(),
       rect(sp["pocket"]["x"], sp["pocket"]["y"], sp["pocket"]["w"], sp["pocket"]["h"], fill="#e7e4dc", stroke="#26241f"),
       rect(sp["component_cutout"]["x"], sp["component_cutout"]["y"], sp["component_cutout"]["w"], sp["component_cutout"]["h"], fill="#e7e4dc", stroke="#26241f"),
       text(PX + PW / 2, PY + PH / 2, f"PANEL POCKET {sp['pocket']['w']:.1f} × {sp['pocket']['h']:.1f}", size=13, text_anchor="middle", fill="#26241f"),
       text(PX + PW / 2, PY + PH + 12, "COMPONENT CUTOUT (open into pocket)", size=11, text_anchor="middle", fill="#26241f"),
       rect(sp["usb_notch"]["x"], sp["usb_notch"]["y"], sp["usb_notch"]["w"], sp["usb_notch"]["h"], fill="#e7e4dc", stroke="#26241f")]
spc += [circ(h_["x"], h_["y"], 3, fill="#e7e4dc", stroke="#26241f") for h_ in sp["led_holes_d6"]]
def cavity(h_): return rect(h_["x"] - h_["w"] / 2, h_["y_top"] - h_["w"] / 2, h_["w"], h_["y_bottom"] - h_["y_top"] + h_["w"], rx=h_["w"] / 2 * S, fill="#e7e4dc", stroke="#26241f")
spc += [cavity(h_) for h_ in sp["keyhole_cavities"]]
spr = [outline(), holes(),
       rect(PX, PY, PW, PH, fill="none", stroke="#9a968d", stroke_dasharray="6 4"),
       text(PX + PW / 2, PY + PH / 2, "panel rests here (solid)", size=13, text_anchor="middle", fill="#9a968d"),
       rect(sr["component_cutout"]["x"], sr["component_cutout"]["y"], sr["component_cutout"]["w"], sr["component_cutout"]["h"], fill="#e7e4dc", stroke="#26241f"),
       text(PX + PW / 2, PY + PH + 12, "COMPONENT CUTOUT", size=11, text_anchor="middle", fill="#26241f"),
       rect(sr["usb_notch"]["x"], sr["usb_notch"]["y"], sr["usb_notch"]["w"], sr["usb_notch"]["h"], fill="#e7e4dc", stroke="#26241f")]
spr += [circ(h_["x"], h_["y"], 3, fill="#e7e4dc", stroke="#26241f") for h_ in sr["led_holes_d6"]]
spr += [cavity(h_) for h_ in sr["keyhole_cavities"]]

mai = [outline(), holes(), rect(PX, PY, PW, PH, fill="none", stroke="#9a968d", stroke_dasharray="6 4"),
       text(PX + PW / 2, PY + PH / 2, "panel sits here (no parts under it)", size=13, text_anchor="middle", fill="#9a968d"),
       rect(mn["antenna_keepout_all_boards"]["x"], mn["antenna_keepout_all_boards"]["y"], mn["antenna_keepout_all_boards"]["w"], mn["antenna_keepout_all_boards"]["h"], fill="#ffd27a", opacity="0.35")]
mai.append(rect(MODULE["x0"], MODULE["y0"], MODULE["x1"] - MODULE["x0"], MODULE["y1"] - MODULE["y0"], fill="#cfd8e3", stroke="#26241f"))
for p in mn["parts_front"]:
    if p["ref"] == "U1":
        mai.append(text(p["x"], p["y"] + 1, "U1 ESP32-S3", size=10, text_anchor="middle", fill="#26241f")); continue
    mai.append(circ(p["x"], p["y"], 1.4, fill="#d97757"))
    if not p["ref"].startswith("LED"):
        mai.append(text(p["x"], p["y"] - 2.4, p["ref"], size=9, text_anchor="middle", fill="#26241f"))
    else:
        mai.append(text(p["x"] + 2.6, p["y"] + 1, p["ref"], size=8, fill="#26241f"))
for k in mn["keyholes"]:
    mai.append(circ(k["x"], k["y"], 3.5, fill="none", stroke="#26241f"))
    mai.append(rect(k["x"] - k["slot_w"] / 2, k["y"] - k["slot_up"] - k["slot_w"] / 2, k["slot_w"], k["slot_up"] + k["slot_w"] / 2, rx=k["slot_w"] / 2 * S, fill="none", stroke="#26241f"))
mai += [circ(x, y, 0.5, fill="#26241f") for x, y in GRILLE_HOLES]

gap = 30
lw_ = 4 * W * S + 3 * gap + 60
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{lw_:.0f}" height="{H*S+120:.0f}" viewBox="0 0 {lw_:.0f} {H*S+120:.0f}" font-family="Inter, sans-serif">',
       '<rect width="100%" height="100%" fill="#ffffff"/>',
       layer(30, 40, "1 · BEZEL (front) — 1.6 mm, black, ENIG", "".join(bez)),
       layer(30 + W * S + gap, 40, "2 · SPACER — 2.0 mm, black, no copper", "".join(spc)),
       layer(30 + 2 * (W * S + gap), 40, "3 · REAR SPACER — 1.6 mm, black, no copper", "".join(spr)),
       layer(30 + 3 * (W * S + gap), 40, "4 · MAIN (back) — 1.6 mm, parts on panel-facing side", "".join(mai)),
       f'<text x="30" y="{H*S+80:.0f}" font-size="13" fill="#5c584f">All four boards are {W:.0f} × {H:.0f} mm with R{R:.0f} corners and the same four M3 holes. Positions in board.json. Yellow = antenna keep-out on every board.</text>',
       "</svg>"]
open(os.path.join(OUT, "layers.svg"), "w").write("\n".join(svg))

# placement table for the spec
rows = ["| Ref | Part | x | y | Rot | Note |", "|---|---|---|---|---|---|"]
for p in mn["parts_front"]:
    rows.append(f"| {p['ref']} | {p['part']} | {p['x']} | {p['y']} | {p['rot']} | {p['note']} |")
open(os.path.join(OUT, "placement_table.md"), "w").write("\n".join(rows) + "\n")
print("ok", W, H, "row LED y:", [round(y, 2) for _, y in ROW_LEDS])
