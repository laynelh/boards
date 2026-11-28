#!/usr/bin/env python3
"""Stack check drawing: two cross-sections plus a top view of the four-board stack.

Reads out/board.json and hardware/main/part_boxes.json (written by gen_pcb.py main-place) and writes
out/stack_check.png. Heights are body maxima (see HEIGHTS in hardware/scripts/gen_pcb.py).
z = 0 is the main board's front (component) surface; +z points toward the viewer.
"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B = json.load(open(os.path.join(ROOT, "out", "board.json")))
PARTS = json.load(open(os.path.join(ROOT, "hardware", "main", "part_boxes.json")))
W, H = B["outline"]["w"], B["outline"]["h"]
T_MAIN, T_REAR, T_FRONT, T_BEZ = B["main"]["thickness"], B["spacer_rear"]["thickness"], B["spacer"]["thickness"], B["bezel"]["thickness"]
Z_REAR, Z_FRONT, Z_BEZ = 0.0, T_REAR, T_REAR + T_FRONT
Z_TOP = Z_BEZ + T_BEZ
G = B["panel"]["glass"]
HMAX = B["stack"]["part_height_max"]

C_FR4, C_SP, C_BEZ, C_GLASS, C_PART, C_BAD, C_FPC = "#2d2d30", "#55555a", "#1b1b1d", "#bcd7e6", "#d97757", "#d03030", "#c9a24a"


def spans(axis_val, axis, lo, hi, holes):
    """Solid intervals of a board along a section line, given (a0, a1) open intervals."""
    out, cur = [], lo
    for a0, a1 in sorted(holes):
        a0, a1 = max(a0, lo), min(a1, hi)
        if a1 <= a0:
            continue
        if a0 > cur:
            out.append((cur, a0))
        cur = max(cur, a1)
    if cur < hi:
        out.append((cur, hi))
    return out


def section_y(ax, x):
    """Section at constant x, looking from the right: horizontal axis = y."""
    ax.set_title(f"Section at x = {x:.1f} mm (through J2 and the FPC tail)", fontsize=10, loc="left")
    sp, sr, bz = B["spacer"], B["spacer_rear"], B["bezel"]
    # openings along y at this x
    pk = sp["pocket"]; cut = sp["component_cutout"]; cutr = sr["component_cutout"]; win = bz["window"]
    front_holes = [(pk["y"], pk["y"] + pk["h"]), (cut["y"], cut["y"] + cut["h"])]
    rear_holes = [(cutr["y"], cutr["y"] + cutr["h"])]
    bez_holes = [(win["y"], win["y"] + win["h"])]
    ax.add_patch(Rectangle((0, -T_MAIN), H, T_MAIN, color=C_FR4))
    for a, b_ in spans(x, "y", 0, H, rear_holes):
        ax.add_patch(Rectangle((a, Z_REAR), b_ - a, T_REAR, color=C_SP))
    for a, b_ in spans(x, "y", 0, H, front_holes):
        ax.add_patch(Rectangle((a, Z_FRONT), b_ - a, T_FRONT, color=C_SP))
    for a, b_ in spans(x, "y", 0, H, bez_holes):
        ax.add_patch(Rectangle((a, Z_BEZ), b_ - a, T_BEZ, color=C_BEZ))
    ax.add_patch(Rectangle((G["y"], Z_FRONT), G["h"], G["t"], color=C_GLASS))
    for p in PARTS:
        if p["x0"] <= x <= p["x1"]:
            bad = p["h"] > HMAX and p["cat"] != "SW"
            ax.add_patch(Rectangle((p["y0"], 0), p["y1"] - p["y0"], p["h"], color=C_BAD if bad else C_PART))
            ax.text((p["y0"] + p["y1"]) / 2, p["h"] + 0.15, p["ref"], ha="center", fontsize=7)
    # FPC tail: leaves the glass's bottom edge and drops in an S-curve into J2's mouth
    j2 = next(p for p in PARTS if p["ref"] == "J2")
    y0, z0 = G["y"] + G["h"], Z_FRONT + 0.15         # tail is bonded on the back face of the glass
    y1, z1 = j2["y0"] + 1.6, 1.0                       # into J2's mouth (contacts start ~1.6 mm in)
    n = 40
    ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    zs = [z0 + (z1 - z0) * (1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    ys = [y0 - 3] + ys + [y1 + 1.4]
    zs = [z0] + zs + [z1]
    ax.plot(ys, zs, color=C_FPC, lw=2.2)
    tail = sum(math.hypot(ys[i + 1] - ys[i], zs[i + 1] - zs[i]) for i in range(1, len(ys) - 1))
    ax.annotate(f"FPC tail must reach about {tail:.1f} mm past the glass edge into J2\n"
                "(placeholder: confirm tail length and position on the GDEY075T7 drawing)",
                xy=((y0 + y1) / 2, (z0 + z1) / 2), xytext=(y0 + 12, Z_TOP + 1.6), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.axhline(Z_BEZ, color="#888", lw=0.6, ls="--")
    ax.text(H - 1, Z_BEZ + 0.1, f"bezel underside z={Z_BEZ:.1f}", ha="right", fontsize=7, color="#555")
    ax.set_xlim(G["y"] + G["h"] - 14, H + 1)
    ax.set_ylim(-T_MAIN - 0.5, Z_TOP + 3.5)
    ax.set_xlabel("y (mm)"); ax.set_ylabel("z (mm)")
    ax.set_aspect("equal")


def section_x(ax, y):
    """Section at constant y across the bottom strip: horizontal axis = x."""
    ax.set_title(f"Section at y = {y:.1f} mm (bottom strip: every part vs. the bezel underside)", fontsize=10, loc="left")
    sp, sr, bz = B["spacer"], B["spacer_rear"], B["bezel"]
    cut, cutr, n = sp["component_cutout"], sr["component_cutout"], sp["usb_notch"]
    ax.add_patch(Rectangle((0, -T_MAIN), W, T_MAIN, color=C_FR4))
    for a, b_ in spans(y, "x", 0, W, [(cutr["x"], cutr["x"] + cutr["w"])]):
        ax.add_patch(Rectangle((a, Z_REAR), b_ - a, T_REAR, color=C_SP))
    for a, b_ in spans(y, "x", 0, W, [(cut["x"], cut["x"] + cut["w"])]):
        ax.add_patch(Rectangle((a, Z_FRONT), b_ - a, T_FRONT, color=C_SP))
    holes = [(h["x"] - 6.3, h["x"] + 6.3) for h in bz["button_holes_square_12_6"] if abs(h["y"] - y) < 6.3]
    for a, b_ in spans(y, "x", 0, W, holes):
        ax.add_patch(Rectangle((a, Z_BEZ), b_ - a, T_BEZ, color=C_BEZ))
    for p in PARTS:
        if p["y0"] <= y <= p["y1"]:
            bad = p["h"] > HMAX and p["cat"] != "SW"
            ax.add_patch(Rectangle((p["x0"], 0), p["x1"] - p["x0"], p["h"], color=C_BAD if bad else C_PART))
            ax.text((p["x0"] + p["x1"]) / 2, p["h"] + 0.2, f'{p["ref"]}\n{p["h"]:.1f}', ha="center", fontsize=6.5)
    ax.axhline(Z_BEZ, color="#888", lw=0.6, ls="--")
    ax.axhline(HMAX, color=C_BAD, lw=0.6, ls=":")
    ax.text(48, HMAX + 0.15, f"part height limit {HMAX} mm", ha="left", fontsize=7, color=C_BAD)
    ax.set_xlim(-1, W + 1); ax.set_ylim(-T_MAIN - 0.5, 9)
    ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)")


def top_view(ax):
    ax.set_title("Top view: main-board parts (orange) inside the rear-spacer openings (grey outline); "
                 "panel glass (blue), bezel window (dashed)", fontsize=10, loc="left")
    sr, bz = B["spacer_rear"], B["bezel"]
    ax.add_patch(Rectangle((0, 0), W, H, color="#e9e7e1"))
    ax.add_patch(Rectangle((G["x"], G["y"]), G["w"], G["h"], color=C_GLASS, alpha=0.6))
    wd = bz["window"]
    ax.add_patch(Rectangle((wd["x"], wd["y"]), wd["w"], wd["h"], fill=False, ls="--", lw=0.8, ec="#333"))
    for o in (sr["component_cutout"], sr["usb_notch"]):
        ax.add_patch(Rectangle((o["x"], o["y"]), o["w"], o["h"], fill=False, lw=1.2, ec="#555"))
    for h_ in sr["led_holes_d6"]:
        ax.add_patch(plt.Circle((h_["x"], h_["y"]), 3.0, fill=False, lw=1.0, ec="#555"))
    for p in PARTS:
        ax.add_patch(Rectangle((p["x0"], p["y0"]), p["x1"] - p["x0"], p["y1"] - p["y0"], color=C_PART, alpha=0.85))
        if p["cat"] in ("ESP32", "USBC", "FPC", "SW", "LDO", "AMP", "IND"):
            ax.text((p["x0"] + p["x1"]) / 2, (p["y0"] + p["y1"]) / 2, p["ref"], ha="center", va="center", fontsize=7)
    ko = B["main"]["antenna_keepout_all_boards"]
    ax.add_patch(Rectangle((ko["x"], ko["y"]), ko["w"], ko["h"], color="#ffd27a", alpha=0.45))
    ax.set_xlim(-1, W + 1); ax.set_ylim(H + 1, -1); ax.set_aspect("equal")
    ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")


def main():
    fig = plt.figure(figsize=(15, 16), dpi=110)
    gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.0, 2.2], hspace=0.35)
    j2 = next(p for p in PARTS if p["ref"] == "J2")
    section_y(fig.add_subplot(gs[0]), (j2["x0"] + j2["x1"]) / 2)
    section_x(fig.add_subplot(gs[1]), 137.0)
    top_view(fig.add_subplot(gs[2]))
    worst = max((p for p in PARTS if p["cat"] != "SW"), key=lambda p: p["h"])
    fig.suptitle(f"Departures board stack check  -  tallest part {worst['ref']} {worst['h']} mm, limit {HMAX} mm "
                 f"(bezel underside at {Z_BEZ:.1f} mm)", fontsize=12, x=0.06, ha="left")
    out = os.path.join(ROOT, "out", "stack_check.png")
    fig.savefig(out, bbox_inches="tight")
    print("wrote", os.path.normpath(out))


if __name__ == "__main__":
    main()
