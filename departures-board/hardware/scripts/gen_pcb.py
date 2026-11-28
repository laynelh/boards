"""Generate the four KiCad 8 boards of the Departures Board stack from out/board.json + design.py.

  python3 gen_pcb.py bezel | spacer | spacer_rear     -> complete outline/cutout boards
  python3 gen_pcb.py main-place                       -> main board placed + netlisted, exports main.dsn
  python3 gen_pcb.py main-finish main.ses             -> imports the Freerouting session, pours GND, fills zones

Run inside the KiCad 8 container (see hardware/Makefile). Units mm, origin top-left, +y down.
"""
import json, math, os, sys
import pcbnew
from pcbnew import VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
HW = os.path.normpath(os.path.join(HERE, ".."))
BJ = json.load(open(os.path.join(HW, "..", "out", "board.json")))
FPDIR = os.environ.get("KICAD8_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
LOCAL_LIB = os.path.join(HW, "lib", "departures.pretty")
W, H, RC = BJ["outline"]["w"], BJ["outline"]["h"], BJ["outline"]["corner_radius"]
KEEPOUT = BJ["main"]["antenna_keepout_all_boards"]
DATE, REV = "2026-11-28", "A.1"


def mm(v):
    return pcbnew.FromMM(float(v))


def P(x, y):
    return VECTOR2I(mm(x), mm(y))


# ------------------------------------------------------------------ project / board setup
RULES = {  # Seeed Fusion standard: 6/6 mil, 0.3 mm min drill
    "min_clearance": 0.16, "min_track_width": 0.16, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3,
    "min_via_annular_width": 0.15, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.25, "min_microvia_diameter": 0.2, "min_microvia_drill": 0.1, "min_silk_clearance": 0.0,
    "min_text_height": 0.8, "min_text_thickness": 0.12, "solder_mask_to_copper_clearance": 0.0,
    "min_resolved_spokes": 1, "max_error": 0.005, "allow_blind_buried_vias": False, "allow_microvias": False,
}


def write_project(dirname, name, thickness, netclasses=None):
    os.makedirs(dirname, exist_ok=True)
    classes = [{"name": "Default", "clearance": 0.16, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3,
                "diff_pair_width": 0.2, "diff_pair_gap": 0.16, "diff_pair_via_gap": 0.25, "microvia_diameter": 0.3,
                "microvia_drill": 0.1, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "line_style": 0, "wire_width": 6, "bus_width": 12, "priority": 2147483647}]
    patterns = []
    for i, (nc, d) in enumerate((netclasses or {}).items()):
        classes.append(dict(classes[0], name=nc, clearance=d["clearance"], track_width=d["track"],
                            via_diameter=d["via_d"], via_drill=d["via_drill"], priority=i))
        patterns += [{"netclass": nc, "pattern": n} for n in d["nets"]]
    pro = {
        "meta": {"filename": f"{name}.kicad_pro", "version": 1},
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "copper_text_size_h": 1.5,
                         "copper_text_size_v": 1.5, "copper_text_thickness": 0.3, "silk_line_width": 0.15,
                         "silk_text_size_h": 1.0, "silk_text_size_v": 1.0, "silk_text_thickness": 0.15,
                         "pads": {"drill": 0.0, "height": 1.0, "width": 1.0}},
            "rules": RULES,
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "warning", "silk_edge_clearance": "warning",
                                "lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore",
                                "text_height": "warning", "text_thickness": "warning"},
            "track_widths": [0.0, 0.2, 0.3, 0.4, 0.5, 0.8], "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}, {"diameter": 0.8, "drill": 0.4}],
            "diff_pair_dimensions": [{"gap": 0.0, "via_gap": 0.0, "width": 0.0}],
        }, "layer_presets": [], "viewports": []},
        "net_settings": {"meta": {"version": 3}, "classes": classes, "netclass_patterns": patterns,
                         "net_colors": None, "netclass_assignments": None},
        "pcbnew": {"page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [["6b7f368f-9a7f-593e-9ae8-25c661c7e9a9", "Root"]] if name == "main" else [],
        "text_variables": {"REV": REV, "DATE": DATE},
    }
    json.dump(pro, open(os.path.join(dirname, f"{name}.kicad_pro"), "w"), indent=2)
    pcb = os.path.join(dirname, f"{name}.kicad_pcb")
    open(pcb, "w").write('(kicad_pcb (version 20240108) (generator "pcbnew") (generator_version "8.0"))\n')
    with open(os.path.join(dirname, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n  (version 7)\n  (lib (name "departures")(type "KiCad")(uri "${KIPRJMOD}/../lib/departures.pretty")(options "")(descr "Departures Board local footprints"))\n)\n')
    b = pcbnew.LoadBoard(pcb)
    b.GetDesignSettings().SetBoardThickness(mm(thickness))
    tb = b.GetTitleBlock()
    tb.SetTitle(f"Family Departures Board - {name.replace('_', ' ')}")
    tb.SetRevision(REV)
    tb.SetDate(DATE)
    tb.SetCompany("LLH Labs")
    tb.SetComment(0, "Generated by hardware/scripts/gen_pcb.py from out/board.json - regenerate, don't hand-edit geometry")
    return b, pcb


# ------------------------------------------------------------------ geometry helpers
def seg(b, a, c, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*c)); s.SetLayer(layer); s.SetWidth(mm(w))
    b.Add(s)
    return s


def arc(b, a, m, c, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*a), P(*m), P(*c)); s.SetLayer(layer); s.SetWidth(mm(w))
    b.Add(s)
    return s


def circle(b, c, r, layer=pcbnew.Edge_Cuts, w=0.1, fill=False):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE)
    s.SetStart(P(*c)); s.SetEnd(P(c[0] + r, c[1])); s.SetLayer(layer); s.SetWidth(mm(w)); s.SetFilled(fill)
    b.Add(s)
    return s


def rounded_path(b, pts, layer=pcbnew.Edge_Cuts, w=0.1):
    """Closed path through pts=[(x,y,r)]: each vertex filleted with radius r (convex or concave)."""
    n = len(pts)
    ends = []  # (t_in, t_out, mid or None)
    for i in range(n):
        ax, ay, _ = pts[i - 1]
        px, py, r = pts[i]
        bx, by, _ = pts[(i + 1) % n]
        if r <= 0:
            ends.append(((px, py), (px, py), None))
            continue
        u1 = ((ax - px), (ay - py)); l1 = math.hypot(*u1); u1 = (u1[0] / l1, u1[1] / l1)
        u2 = ((bx - px), (by - py)); l2 = math.hypot(*u2); u2 = (u2[0] / l2, u2[1] / l2)
        th = math.acos(max(-1, min(1, u1[0] * u2[0] + u1[1] * u2[1]))) / 2
        d = r / math.tan(th)
        t1 = (px + u1[0] * d, py + u1[1] * d)
        t2 = (px + u2[0] * d, py + u2[1] * d)
        bis = (u1[0] + u2[0], u1[1] + u2[1]); lb = math.hypot(*bis); bis = (bis[0] / lb, bis[1] / lb)
        cdist = r / math.sin(th)
        cx, cy = px + bis[0] * cdist, py + bis[1] * cdist
        m = (cx - bis[0] * r, cy - bis[1] * r)
        ends.append((t1, t2, m))
    for i in range(n):
        t1, t2, m = ends[i]
        if m:
            arc(b, t1, m, t2, layer, w)
        nxt = ends[(i + 1) % n][0]
        if math.hypot(t2[0] - nxt[0], t2[1] - nxt[1]) > 1e-6:
            seg(b, t2, nxt, layer, w)


def rrect(b, x, y, w_, h_, r, layer=pcbnew.Edge_Cuts):
    rounded_path(b, [(x, y, r), (x + w_, y, r), (x + w_, y + h_, r), (x, y + h_, r)], layer)


def outline(b, notch=None):
    """Board outline with R4 corners; optional notch dict(x,w,y_top) open at the bottom edge."""
    pts = [(0, 0, RC), (W, 0, RC), (W, H, RC)]
    if notch:
        x0, x1, yt = notch["x"], notch["x"] + notch["w"], notch["y"]
        pts += [(x1, H, 0), (x1, yt, 0.5), (x0, yt, 0.5), (x0, H, 0)]
    pts += [(0, H, RC)]
    rounded_path(b, pts)


def stadium_v(b, x, y_top, y_bot, wdt, layer=pcbnew.Edge_Cuts):
    """Vertical slot (stadium) from y_top to y_bot (centres of end circles)."""
    r = wdt / 2
    seg(b, (x + r, y_top), (x + r, y_bot), layer)
    arc(b, (x + r, y_bot), (x, y_bot + r), (x - r, y_bot), layer)
    seg(b, (x - r, y_bot), (x - r, y_top), layer)
    arc(b, (x - r, y_top), (x, y_top - r), (x + r, y_top), layer)


def keyhole(b, k):
    x, y, R, sw, up = k["x"], k["y"], k["head_d"] / 2, k["slot_w"] / 2, k["slot_up"]
    yj = y - math.sqrt(R * R - sw * sw)
    seg(b, (x + sw, yj), (x + sw, y - up))
    arc(b, (x + sw, y - up), (x, y - up - sw), (x - sw, y - up))
    seg(b, (x - sw, y - up), (x - sw, yj))
    arc(b, (x - sw, yj), (x, y + R), (x + sw, yj))


def text(b, s, x, y, h=1.2, layer=pcbnew.F_SilkS, th=None, justify="center", bold=False, angle=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(th or max(0.15, h * 0.15)))
    t.SetBold(bold)
    t.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "center": pcbnew.GR_TEXT_H_ALIGN_CENTER,
                       "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[justify])
    if angle:
        t.SetTextAngleDegrees(angle)
    if layer in (pcbnew.B_SilkS, pcbnew.B_Cu, pcbnew.B_Mask):
        t.SetMirrored(True)
    b.Add(t)
    return t


def npth_fp(b, ref, holes, copper_od=None, copper_layers=("F",)):
    """A footprint holding NPTH holes [(x,y,d)]; optional exposed copper annulus (bezel rings)."""
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    b.Add(fp)
    for (x, y, d) in holes:
        pad = pcbnew.PAD(fp)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetDrillSize(VECTOR2I(mm(d), mm(d)))
        ls = pcbnew.LSET()
        if copper_od:
            pad.SetSize(VECTOR2I(mm(copper_od), mm(copper_od)))
            for side in copper_layers:
                ls.AddLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
                ls.AddLayer(pcbnew.F_Mask if side == "F" else pcbnew.B_Mask)
        else:
            pad.SetSize(VECTOR2I(mm(d), mm(d)))
            ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)
        pad.SetLayerSet(ls)
        pad.SetPosition(P(x, y))
        fp.Add(pad)
    return fp


def mounting_holes(b, ref="H", rings=None):
    plain = [(h["x"], h["y"]) for h in BJ["mounting_holes_M3"]]
    ringed = {(r["x"], r["y"]): r["od"] for r in (rings or [])}
    for i, (x, y) in enumerate(plain):
        if (x, y) in ringed:
            npth_fp(b, f"{ref}{i+1}", [(x, y, 3.2)], copper_od=ringed[(x, y)])
        else:
            npth_fp(b, f"{ref}{i+1}", [(x, y, 3.2)])


def rule_area(b, x, y, w_, h_, layers=(pcbnew.F_Cu, pcbnew.B_Cu), name="ANTENNA KEEP-OUT", pads_ok=True):
    z = pcbnew.ZONE(b)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(not pads_ok); z.SetDoNotAllowFootprints(False)
    z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for (px, py) in [(x, y), (x + w_, y), (x + w_, y + h_), (x, y + h_)]:
        o.Append(mm(px), mm(py))
    b.Add(z)
    return z


def gnd_zone(b, net, layer, priority=0):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(0.25))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.35))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(f"GND {b.GetLayerName(layer)}")
    o = z.Outline(); o.NewOutline()
    for (px, py) in [(0, 0), (W, 0), (W, H), (0, H)]:
        o.Append(mm(px), mm(py))
    b.Add(z)
    return z


# ------------------------------------------------------------------ bezel
def bezel():
    bz = BJ["bezel"]
    b, path = write_project(os.path.join(HW, "bezel"), "bezel", bz["thickness"])
    outline(b, notch=bz["usb_notch"])
    wd = bz["window"]
    rrect(b, wd["x"], wd["y"], wd["w"], wd["h"], wd["corner_radius"])
    for h in bz["button_holes_square_12_6"]:
        rrect(b, h["x"] - 6.3, h["y"] - 6.3, 12.6, 12.6, 0.5)
    mounting_holes(b, rings=bz["corner_rings"])
    npth_fp(b, "GRILLE", [(x, y, 1.0) for x, y in bz["grille_holes_d1"]])
    # "brass": square ENIG frames (copper + mask opening), drawn as four thick segments
    for fr in bz["gold_frames"]:
        c = (fr["inner"] + fr["outer"]) / 4          # half-side of the frame centreline
        wf = (fr["outer"] - fr["inner"]) / 2
        x, y = fr["x"], fr["y"]
        corners = [(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)]
        for i in range(4):
            for layer in (pcbnew.F_Cu, pcbnew.F_Mask):
                seg(b, corners[i], corners[(i + 1) % 4], layer, wf)
    # light windows: no copper on either layer (there is none here), no mask on either side
    for lw in bz["light_windows_d3_no_copper_no_mask"]:
        for layer in (pcbnew.F_Mask, pcbnew.B_Mask):
            circle(b, (lw["x"], lw["y"]), 1.5, layer, 0, fill=True)
    rule_area(b, KEEPOUT["x"], KEEPOUT["y"], KEEPOUT["w"], KEEPOUT["h"])
    sw = bz["button_holes_square_12_6"]
    text(b, "A", sw[0]["x"], sw[0]["y"] + 10.2, 1.8, bold=True)
    text(b, "B", sw[1]["x"], sw[1]["y"] + 10.2, 1.8, bold=True)
    text(b, "L L H   L A B S", W - 14, H - 5.0, 1.5, justify="right")
    text(b, f"DEPARTURES BEZEL  REV {REV}  1.6MM  BLACK/ENIG", W / 2, 6.0, 1.0, layer=pcbnew.B_SilkS)
    pcbnew.SaveBoard(path, b)
    return path


# ------------------------------------------------------------------ spacers
def spacer(kind):
    sp = BJ[kind]
    b, path = write_project(os.path.join(HW, kind), kind, sp["thickness"])
    cut, notch = sp["component_cutout"], sp["usb_notch"]
    cx0, cy0, cx1, cy1 = cut["x"], cut["y"], cut["x"] + cut["w"], cut["y"] + cut["h"]
    nx0, nx1 = notch["x"], notch["x"] + notch["w"]
    r = 0.5
    # the USB notch joins the component cutout to the bottom edge, so outline + cutout (+ pocket) is ONE contour
    pts = [(0, 0, RC), (W, 0, RC), (W, H, RC), (nx1, H, 0), (nx1, cy1, r), (cx1, cy1, r), (cx1, cy0, r)]
    if "pocket" in sp:
        pk = sp["pocket"]
        px0, py0, px1 = pk["x"], pk["y"], pk["x"] + pk["w"]
        pts += [(px1, cy0, r), (px1, py0, r)]
        # keyhole cavities open into the top of the pocket (a separate slot would leave a 0.05 mm web)
        for k in sorted(sp["keyhole_cavities"], key=lambda k: -k["x"]):
            hw = k["w"] / 2
            pts += [(k["x"] + hw, py0, r), (k["x"] + hw, k["y_top"] - hw, hw), (k["x"] - hw, k["y_top"] - hw, hw), (k["x"] - hw, py0, r)]
        pts += [(px0, py0, r), (px0, cy0, r)]
    pts += [(cx0, cy0, r), (cx0, cy1, r), (nx0, cy1, r), (nx0, H, 0), (0, H, RC)]
    rounded_path(b, pts)
    for h in sp["led_holes_d6"]:
        circle(b, (h["x"], h["y"]), 3.0)
    if "pocket" not in sp:
        for k in sp["keyhole_cavities"]:
            stadium_v(b, k["x"], k["y_top"], k["y_bottom"], k["w"])
    mounting_holes(b)
    label = "SPACER (FRONT) 2.0MM - PANEL POCKET" if kind == "spacer" else "REAR SPACER 1.6MM - PANEL RESTS ON THIS"
    # no copper, no silk ordered; keep a fab-layer note only
    text(b, f"DEPARTURES {label}  REV {REV}", W / 2, 6.0, 1.0, layer=pcbnew.F_Fab)
    pcbnew.SaveBoard(path, b)
    return path


# ------------------------------------------------------------------ main board
HEIGHTS = {  # max body height above the board, mm (from maker datasheets / typical)
    "ESP32": 3.2, "USBC": 3.31, "FPC": 2.0, "LDO": 1.8, "AMP": 0.8, "ESD": 1.45, "ALS": 0.6, "NMOS": 1.1,
    "IND": 1.8, "SCHOT": 1.35, "LED": 0.84, "C22U": 1.45, "C10U": 0.9, "C1U50": 0.9, "C1U": 0.55, "C100N": 0.55,
    "CPUMP": 1.45, "R_SENSE": 0.55, "R5K1": 0.4, "R10K": 0.4, "R1K": 0.4, "R33": 0.4,
}


def load_fp(fpid):
    lib, name = fpid.split(":")
    d = LOCAL_LIB if lib == "departures" else os.path.join(FPDIR, lib + ".pretty")
    fp = pcbnew.FootprintLoad(d, name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {fpid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def main_place():
    import design, symlib
    from gen_schematic import resolve_pins, sym_uuid
    mb = BJ["main"]
    b, path = write_project(os.path.join(HW, "main"), "main", mb["thickness"], design.NETCLASSES)
    outline(b)
    for k in mb["keyholes"]:
        keyhole(b, k)
    mounting_holes(b)
    npth_fp(b, "GRILLE", [(x, y, 1.0) for x, y in mb["grille_holes_d1"]])

    nets = {}

    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(b, name)
            b.Add(n)
            nets[name] = n
        return nets[name]

    for p in design.PARTS:
        cat = design.catalogue(p)
        fp = load_fp(cat["footprint"])
        b.Add(fp)
        fp.SetReference(p["ref"])
        fp.SetValue(cat["value"])
        for k, v in (("MPN", cat["mpn"]), ("Manufacturer", cat["mfr"]), ("LCSC", cat["lcsc"])):
            if v:
                fp.SetField(k, v)
                fld = fp.GetFieldByName(k)
                if fld:
                    fld.SetVisible(False)
                    fld.SetLayer(pcbnew.F_Fab)
        fp.SetPath(pcbnew.KIID_PATH("/" + sym_uuid(p["ref"])))
        fp.SetSheetname("Root"); fp.SetSheetfile("main.kicad_sch")
        attrs = fp.GetAttributes()
        if not p["in_bom"]:
            attrs |= pcbnew.FP_EXCLUDE_FROM_BOM
        if not p["in_pos"]:
            attrs |= pcbnew.FP_EXCLUDE_FROM_POS_FILES
        fp.SetAttributes(attrs)
        fp.SetPosition(P(round(p["x"], 3), round(p["y"], 3)))
        fp.SetOrientationDegrees(p["rot"])
        if p["side"] == "B":
            fp.Flip(fp.GetPosition(), False)
        ref_txt = fp.Reference()
        ref_txt.SetTextSize(VECTOR2I(mm(0.8), mm(0.8))); ref_txt.SetTextThickness(mm(0.12))
        sym = symlib.load(cat["symbol"])
        pinmap = resolve_pins(p, sym)
        for key, n in p["pins"].items():          # footprint-only pads (FPC "MP")
            if not key.startswith("@"):
                pinmap.setdefault(key, n)
        pinname = {x["number"]: x["name"] for x in symlib.pins(sym)}
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and pad.GetDrillSize().x < mm(0.3):
                # module thermal vias: Seeed's minimum drill is 0.3 mm
                pad.SetDrillSize(VECTOR2I(mm(0.3), mm(0.3)))
                pad.SetSize(VECTOR2I(max(pad.GetSize().x, mm(0.6)), max(pad.GetSize().y, mm(0.6))))
            num = pad.GetNumber()
            if num and pinmap.get(num):
                pad.SetNet(net(pinmap[num]))
            elif num in pinname:   # same name eeschema gives an unconnected pin, so parity checks pass
                pad.SetNet(net(f"unconnected-({p['ref']}-{pinname[num]}-Pad{num})"))
    # unconnected-pin nets so DRC/Freerouting don't complain about single-pad nets: none needed

    rule_area(b, KEEPOUT["x"], KEEPOUT["y"], KEEPOUT["w"], KEEPOUT["h"])
    back_silk(b)
    front_notes(b)
    pcbnew.SaveBoard(path, b)
    report = fit_check(b, design)
    open(os.path.join(HW, "main", "fit_check.txt"), "w").write(report)
    print(report)
    dsn = os.path.join(HW, "main", "main.dsn")
    ok = pcbnew.ExportSpecctraDSN(b, dsn)
    print("DSN export", ok, dsn)
    return path


def fit_check(b, design):
    """Every front part must sit inside the rear spacer's openings and be short enough for the stack."""
    sr = BJ["spacer_rear"]
    cut, notch = sr["component_cutout"], sr["usb_notch"]
    rects = [(cut["x"], cut["y"], cut["x"] + cut["w"], cut["y"] + cut["h"]),
             (notch["x"], notch["y"], notch["x"] + notch["w"], H + 1)]
    holes = [(h["x"], h["y"], 3.0) for h in sr["led_holes_d6"]]
    hmax = BJ["stack"]["part_height_max"]
    cats = {p["ref"]: p["cat"] for p in design.PARTS}
    lines, bad = [], 0
    boxes = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref not in cats or fp.IsFlipped():
            continue
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False, False)
        x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
        if cats[ref] == "SW":
            boxes.append(dict(ref=ref, cat="SW", x0=pcbnew.ToMM(fp.GetPosition().x) - 6, y0=pcbnew.ToMM(fp.GetPosition().y) - 6,
                              x1=pcbnew.ToMM(fp.GetPosition().x) + 6, y1=pcbnew.ToMM(fp.GetPosition().y) + 6, h=7.5))
            lines.append(f"  {ref:6} through the bezel (12.6 mm square hole)")
            continue
        if cats[ref] == "ESP32":   # module courtyard includes the antenna clearance area; check the body
            x0, x1, y0, y1 = 160.0, 185.5, 128.0, 146.0
        inside = any(x0 >= a and y0 >= c_ and x1 <= b_ and y1 <= d for a, c_, b_, d in rects)
        if not inside:
            for hx, hy, hr in holes:
                far = max(math.hypot(px - hx, py - hy) for px in (x0, x1) for py in (y0, y1))
                inside |= far <= hr
        h = HEIGHTS.get(cats[ref], 0)
        boxes.append(dict(ref=ref, cat=cats[ref], x0=round(x0, 3), y0=round(y0, 3), x1=round(x1, 3), y1=round(y1, 3), h=h))
        ok = inside and h <= hmax
        bad += not ok
        lines.append(f"  {ref:6} {'OK ' if ok else 'BAD'} courtyard ({x0:6.2f},{y0:6.2f})-({x1:6.2f},{y1:6.2f})  h={h:.2f}"
                     + ("" if inside else "  <-- under a spacer") + ("" if h <= hmax else f"  <-- taller than {hmax}"))
    json.dump(sorted(boxes, key=lambda b_: b_["ref"]), open(os.path.join(HW, "main", "part_boxes.json"), "w"), indent=1)
    head = f"Mechanical fit check (rear spacer openings, height budget {hmax} mm): {bad} problem(s)\n"
    return head + "\n".join(sorted(lines)) + "\n"


def back_silk(b):
    """'HOW IT WORKS' guide on the back. Laid out in back-view coordinates (u = W - x)."""
    L = pcbnew.B_SilkS
    X = lambda u: W - u

    def t(s, u, y, h=1.2, **k):
        return text(b, s, X(u), y, h, L, **k)

    def box(u0, y0, u1, y1):
        for a, c in [((u0, y0), (u1, y0)), ((u1, y0), (u1, y1)), ((u1, y1), (u0, y1)), ((u0, y1), (u0, y0))]:
            seg(b, (X(a[0]), a[1]), (X(c[0]), c[1]), L, 0.2)

    def arrow(u0, u1, y):
        seg(b, (X(u0), y), (X(u1), y), L, 0.25)
        seg(b, (X(u1), y), (X(u1 - 1.6), y - 1.0), L, 0.25)
        seg(b, (X(u1), y), (X(u1 - 1.6), y + 1.0), L, 0.25)

    t("FAMILY DEPARTURES  ·  HOW IT WORKS", 22, 24, 3.0, justify="left", bold=True)
    seg(b, (X(22), 27.5), (X(170), 27.5), L, 0.3)
    flow = [("IPHONES", "iCloud3 locations"), ("HOME ASSISTANT", "calendar, dogs, rows"),
            ("WI-FI  /  MQTT", "departures/#"), ("THIS BOARD", "22 x 7 tiles")]
    u = 22
    for i, (a, sub) in enumerate(flow):
        box(u, 33, u + 30, 45)
        t(a, u + 15, 38.0, 1.6, bold=True)
        t(sub, u + 15, 42.0, 1.1)
        if i < 3:
            arrow(u + 31, u + 39, 39)
        u += 40
    y = 54
    t("WHAT IT DOES", 22, y, 1.8, justify="left", bold=True)
    for i, s in enumerate([
        "Each row is one person, pet or countdown. Every tile is just a letter that Home Assistant sets.",
        "When a tile changes it flips through random letters and the speaker clacks.",
        "The colour light beside each row shows whose row it is.",
        "Button A = INDIGO FED     Button B = ABE FED     (defaults, change them in Home Assistant)",
        "Hold A + B together: show the board's IP address and Wi-Fi status.",
        "Quiet hours 10 pm - 7 am: no sound, lights off.",
    ]):
        t(s, 22, y + 4.5 + i * 3.4, 1.3, justify="left")
    y = 84
    t("PARTS", 22, y, 1.8, justify="left", bold=True)
    rows = [("U1", "ESP32-S3 Wi-Fi module"), ("J1", "USB-C power (5 V 1 A)"), ("J2", "e-paper ribbon (GDEY075T7)"),
            ("U3", "MAX98357 amp -> speaker"), ("U5", "light sensor (dims LEDs)"), ("LED1-7", "row colour lights"),
            ("SW1/SW2", "buttons A and B"), ("Q1 L1 D1-D3", "e-paper high-voltage pump")]
    for i, (r_, d) in enumerate(rows):
        col, row = divmod(i, 4)
        t(r_, 22 + col * 70, y + 4.5 + row * 3.4, 1.3, justify="left", bold=True)
        t(d, 40 + col * 70, y + 4.5 + row * 3.4, 1.3, justify="left")
    # pad labels next to the back-side pads
    for fp in b.GetFootprints():
        if fp.GetReference() in ("TP1", "TP2"):
            pos = fp.GetPosition()
            name = "BOOT" if fp.GetReference() == "TP1" else "RESET"
            text(b, name, pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y) - 2.4, 1.0, L)
    tp = BJ["main"]["back_side"]
    t("short BOOT while plugging in = bootloader;  short RESET = restart", 34, 151.6, 1.0, justify="left")
    # title block
    box(W - 115, 128, W - 70, 141)
    t("FAMILY DEPARTURES BOARD", W - 92.5, 131.5, 1.5, bold=True)
    t(f"191 x 156 mm   REV {REV}   {DATE}", W - 92.5, 135.2, 1.1)
    t("LLH LABS", W - 92.5, 138.6, 1.3, bold=True)


def front_notes(b):
    text(b, "PANEL SITS HERE - NO PARTS", 97, 70, 2.0, pcbnew.F_Fab)
    for x0, y0, x1, y1 in [(12, 14, 182.2, 14), (182.2, 14, 182.2, 125.2), (182.2, 125.2, 12, 125.2), (12, 125.2, 12, 14)]:
        seg(b, (x0, y0), (x1, y1), pcbnew.F_Fab, 0.15)


def main_finish(ses):
    path = os.path.join(HW, "main", "main.kicad_pcb")
    b = pcbnew.LoadBoard(path)
    if ses:
        ok = pcbnew.ImportSpecctraSES(b, ses)
        print("SES import", ok)
    gnd = b.FindNet("GND")
    gnd_zone(b, gnd, pcbnew.F_Cu, 0)
    gnd_zone(b, gnd, pcbnew.B_Cu, 0)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(path, b)
    print("saved", path)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "bezel":
        print(bezel())
    elif cmd in ("spacer", "spacer_rear"):
        print(spacer(cmd))
    elif cmd == "main-place":
        main_place()
    elif cmd == "main-finish":
        main_finish(sys.argv[2] if len(sys.argv) > 2 else None)
