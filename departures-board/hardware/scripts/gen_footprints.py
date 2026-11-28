"""Write the project-local footprint library hardware/lib/departures.pretty.

Footprints here are for parts KiCad's stock library doesn't cover. Each one is marked VERIFY in its
description until it has been checked against the maker's drawing (see docs/OPEN_ITEMS.md).
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "departures.pretty")
os.makedirs(OUT, exist_ok=True)


def font(size=1.0, th=0.15, mirror=False):
    j = " (justify mirror)" if mirror else ""
    return f"(effects (font (size {size} {size}) (thickness {th})){j})"


def fp(name, descr, body, layer="F", attr="smd", ref_y=-2.0, val_y=2.0):
    m = layer == "B"
    s = f'''(footprint "{name}"
\t(version 20240108)
\t(generator "departures_gen")
\t(layer "{layer}.Cu")
\t(descr "{descr}")
\t(property "Reference" "REF**" (at 0 {ref_y} 0) (layer "{layer}.SilkS") {font(0.8, 0.12, m)})
\t(property "Value" "{name}" (at 0 {val_y} 0) (layer "{layer}.Fab") {font(0.8, 0.12, m)})
\t(property "Footprint" "" (at 0 0 0) (layer "{layer}.Fab") (hide yes) {font()})
\t(property "Datasheet" "" (at 0 0 0) (layer "{layer}.Fab") (hide yes) {font()})
\t(property "Description" "" (at 0 0 0) (layer "{layer}.Fab") (hide yes) {font()})
\t(attr {attr})
{body})
'''
    open(os.path.join(OUT, name + ".kicad_mod"), "w").write(s)


def rect(layer, x0, y0, x1, y1, w=0.05):
    return f'\t(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))\n'


def line(layer, x0, y0, x1, y1, w=0.12):
    return f'\t(fp_line (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (layer "{layer}"))\n'


def circle(layer, x, y, r, w=0.12):
    return f'\t(fp_circle (center {x} {y}) (end {x + r} {y}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))\n'


def text(layer, x, y, t, size=0.8, mirror=False):
    return f'\t(fp_text user "{t}" (at {x} {y} 0) (layer "{layer}") {font(size, 0.12, mirror)})\n'


def smd(num, x, y, w, h, side="F", shape="roundrect"):
    rr = " (roundrect_rratio 0.25)" if shape == "roundrect" else ""
    return f'\t(pad "{num}" smd {shape} (at {x} {y}) (size {w} {h}) (layers "{side}.Cu" "{side}.Paste" "{side}.Mask"){rr})\n'


# ---- 12 x 12 mm SMD tactile switch (XKB TS-1103S-B-H) -------------------------------------------
# Typical 12x12 SMD gull-wing land pattern. Only two DIAGONAL pads are numbered: diagonal terminals are
# never internally connected in either 12x12 convention, so the switch works whichever pair is common.
b = ""
for i, (x, y) in enumerate([(-7.0, -2.5), (7.0, -2.5), (-7.0, 2.5), (7.0, 2.5)]):
    num = {0: "1", 3: "2"}.get(i, "")
    b += smd(num, x, y, 2.2, 1.6)
b += rect("F.Fab", -6.0, -6.0, 6.0, 6.0, 0.1) + circle("F.Fab", 0, 0, 3.5, 0.1)
b += rect("F.SilkS", -6.1, -6.1, 6.1, 6.1, 0.12).replace("(fill none)", "(fill none)")
b += rect("F.CrtYd", -8.4, -6.5, 8.4, 6.5)
fp("SW_Tactile_12x12mm_SMD",
   "12x12mm SMD tactile switch, typical land pattern; VERIFY against XKB TS-1103S-B-H drawing. Diagonal pads 1/2 used.",
   b, ref_y=-7.3, val_y=7.3)

# ---- Everlight ALS-PT19 (1.7 x 0.8 mm, 0603-class package) --------------------------------------
b = smd("1", -0.8, 0, 0.8, 0.9) + smd("2", 0.8, 0, 0.8, 0.9)
b += rect("F.Fab", -0.85, -0.4, 0.85, 0.4, 0.1)
b += line("F.SilkS", -1.6, -0.7, -1.6, 0.7)            # pin-1 bar
b += rect("F.CrtYd", -1.5, -0.75, 1.5, 0.75)
fp("Everlight_ALS-PT19",
   "Everlight ALS-PT19 ambient light sensor; VERIFY pad size and pin 1 (collector) against Everlight drawing",
   b, ref_y=-1.5, val_y=1.5)

# ---- speaker wire pads either side of the grille -------------------------------------
b = smd("1", -12.5, 0, 2.6, 2.0, shape="rect") + smd("2", 12.5, 0, 2.6, 2.0, shape="rect")
b += text("F.SilkS", -12.5, 2.2, "SPK+", 0.9) + text("F.SilkS", 12.5, 2.2, "SPK-", 0.9)
b += circle("F.SilkS", 0, 0, 10.3, 0.15)               # outline of the 20 mm speaker
b += rect("F.CrtYd", -14.0, -10.5, 14.0, 10.5)
fp("SpeakerPads_Back", "Hand-solder pads for a 20mm speaker stuck over the grille (back side)", b, ref_y=-11.3, val_y=11.3)

# ---- two bare pads (placed on the BACK) (pad 2 = GND) ------------------------------------------------------
b = smd("1", -1.1, 0, 1.6, 1.6, shape="rect") + smd("2", 1.1, 0, 1.6, 1.6, shape="rect")
b += rect("F.CrtYd", -2.1, -1.0, 2.1, 1.0)
fp("TestPads_2x_Back", "Two bare pads, short with tweezers (pad 2 = GND)", b, ref_y=-1.8, val_y=1.8)

print("footprints ->", os.path.normpath(OUT))
