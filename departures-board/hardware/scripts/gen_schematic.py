"""Generate main/main.kicad_sch from design.py.

The schematic is drawn "label style": every connected pin carries a global net label, unconnected pins carry a
no-connect flag. Parts are grouped by functional block. Run inside the KiCad 8 container.
Symbol UUIDs are deterministic (uuid5 of the reference), so gen_pcb.py can link footprints to them.
"""
import os, sys, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import Q, dump
import symlib, design

PROJ = "main"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "main", "main.kicad_sch")
NS = uuid.UUID("6f1c3a52-5d0e-4c5e-9a5b-1b2c3d4e5f60")
ROOT = str(uuid.uuid5(NS, "root-sheet"))


def uid(*k):
    return Q(str(uuid.uuid5(NS, "/".join(map(str, k)))))


def sym_uuid(ref):
    return str(uuid.uuid5(NS, "sym/" + ref))


G = 2.54
snap = lambda v: round(v / G) * G


def resolve_pins(p, sym):
    """pin number -> net (None = no connect) for every pin of the symbol."""
    pins = symlib.pins(sym)
    out = {}
    for key, net in p["pins"].items():
        if key.startswith("@"):
            hits = [x["number"] for x in pins if x["name"] == key[1:]]
            if not hits:
                raise KeyError(f'{p["ref"]}: no pin named {key[1:]}')
            for n in hits:
                out[n] = net
        else:
            out[key] = net
    numbers = {x["number"] for x in pins}
    for n in out:
        if n not in numbers:
            # footprint-only pads (e.g. FPC mounting pads "MP") are allowed
            pass
    for x in pins:
        out.setdefault(x["number"], None)
    return out


def bbox(sym):
    ps = symlib.pins(sym)
    xs = [x["x"] for x in ps] + [0]
    ys = [x["y"] for x in ps] + [0]
    return min(xs), max(xs), min(ys), max(ys)


def font(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def prop(name, value, x, y, hide=False, justify=None, angle=0):
    return ["property", Q(name), Q(value), ["at", x, y, angle], font(justify=justify, hide=hide)]


def glabel(net, x, y, ang, u):
    """Global label (net names stay unprefixed, matching the PCB)."""
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
    shape = "passive"
    return ["global_label", Q(net), ["shape", shape], ["at", x, y, ang], ["fields_autoplaced", "yes"],
            ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]], ["uuid", u],
            ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", x, y, 0],
             ["effects", ["font", ["size", 1.27, 1.27]], ["hide", "yes"]]]]


def build():
    parts = design.PARTS
    libsyms, used = [], set()
    items = []
    netlist = {}  # (ref,pin) -> net, for verification

    # ---- block regions on an A1 sheet (841 x 594 mm)
    regions = {   # x, y, width on an A2 sheet (594 x 420 mm)
        "Power":                  (12, 22, 175),
        "ESP32-S3":               (200, 22, 160),
        "E-paper":                (372, 22, 210),
        "Audio":                  (12, 215, 175),
        "Buttons + light sensor": (200, 215, 160),
        "Row LEDs":               (372, 215, 210),
    }
    cursor = {k: [v[0] + 10, v[1] + 20, 0] for k, v in regions.items()}   # x, y, row height
    for name, (x0, y0, w) in regions.items():
        items.append(["text", Q(name.upper()), ["exclude_from_sim", "no"], ["at", x0, y0, 0],
                      ["effects", ["font", ["size", 2.5, 2.5], ["thickness", 0.5], "bold"], ["justify", "left", "bottom"]], ["uuid", uid("t", name)]])

    flags = []
    for p in parts:
        cat = design.catalogue(p)
        sym = symlib.load(cat["symbol"])
        if cat["symbol"] not in used:
            used.add(cat["symbol"])
            libsyms.append(sym)
        pinmap = resolve_pins(p, sym)
        xmin, xmax, ymin, ymax = bbox(sym)
        spins = symlib.pins(sym)
        def lablen(angles):
            ls = [len(pinmap.get(x["number"]) or "") for x in spins if int(x["angle"]) % 360 in angles and pinmap.get(x["number"])]
            return (max(ls) * 1.0 + 3) if ls else 1.5
        lab = lablen((0, 180))      # horizontal label length (each side)
        labv = lablen((90, 270))    # vertical label length (top/bottom)
        w = (xmax - xmin) + 2 * lab + 14
        w = max(w, (xmax - xmin) / 2 + lab + 4 + len(cat["value"]) * 1.15)   # value text sits right of the body
        h = (ymax - ymin) + 2 * labv + 8
        rx0, ry0, rw = regions[p["block"]]
        cx, cy, rowh = cursor[p["block"]]
        if cx + w > rx0 + rw:
            cx, cy, rowh = rx0 + 10, cy + rowh, 0
        X = snap(cx + lab - xmin)
        Y = snap(cy + ymax + labv + 2)
        cursor[p["block"]] = [cx + w, cy, max(rowh, h)]

        ref = p["ref"]
        props = [prop("Reference", ref, X + xmax + 1.5, Y - ymax - 2.5, justify="left"),
                 prop("Value", cat["value"], X + xmax + 1.5, Y - ymin + 3.5, justify="left"),
                 prop("Footprint", cat["footprint"], X, Y, hide=True),
                 prop("Datasheet", "", X, Y, hide=True),
                 prop("Description", cat["desc"], X, Y, hide=True),
                 prop("Manufacturer", cat["mfr"], X, Y, hide=True),
                 prop("MPN", cat["mpn"], X, Y, hide=True),
                 prop("LCSC", cat["lcsc"], X, Y, hide=True)]
        inst = ["symbol", ["lib_id", Q(cat["symbol"])], ["at", X, Y, 0], ["unit", 1],
                ["exclude_from_sim", "no"], ["in_bom", "yes" if p["in_bom"] else "no"], ["on_board", "yes"],
                ["dnp", "yes" if p["dnp"] else "no"], ["uuid", Q(sym_uuid(ref))]] + props
        pins = symlib.pins(sym)
        for pn in sorted({x["number"] for x in pins}):
            inst.append(["pin", Q(pn), ["uuid", uid(ref, "pin", pn)]])
        inst.append(["instances", ["project", Q(PROJ), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", 1]]]])
        items.append(inst)

        # labels / no-connects at each pin location (stacked pins share one label)
        done = set()
        for pin in pins:
            net = pinmap.get(pin["number"])
            netlist[(ref, pin["number"])] = net
            px, py = round(X + pin["x"], 2), round(Y - pin["y"], 2)
            if (px, py) in done:
                continue
            if net is None:
                if pin["type"] == "no_connect" or pin["hidden"]:
                    continue
                done.add((px, py))
                items.append(["no_connect", ["at", px, py], ["uuid", uid(ref, "nc", pin["number"])]])
                continue
            done.add((px, py))
            ang = {0: 180, 180: 0, 90: 270, 270: 90}[int(pin["angle"]) % 360]
            just = {0: "left bottom", 180: "right bottom", 90: "left bottom", 270: "right bottom"}[ang]
            items.append(glabel(net, px, py, ang, uid(ref, "lbl", pin["number"])))
        # extra footprint-only pins (e.g. FPC "MP") are carried by the PCB generator directly

    # ---- PWR_FLAGs so ERC knows these nets are driven
    pf = symlib.load("power:PWR_FLAG")
    libsyms.append(pf)
    fx, fy = 20, 195
    for i, net in enumerate(["+5V", "GND", "VLED", "VMID", "PREVGH", "PREVGL"]):
        X, Y = snap(fx + i * 20), snap(fy)
        ref = f"#FLG{i+1:02d}"
        items.append(["symbol", ["lib_id", Q("power:PWR_FLAG")], ["at", X, Y, 0], ["unit", 1], ["exclude_from_sim", "no"],
                      ["in_bom", "no"], ["on_board", "yes"], ["dnp", "no"], ["uuid", Q(sym_uuid(ref))],
                      prop("Reference", ref, X, Y - 5, hide=True), prop("Value", "PWR_FLAG", X, Y - 4, hide=True),
                      prop("Footprint", "", X, Y, hide=True), prop("Datasheet", "", X, Y, hide=True),
                      prop("Description", "", X, Y, hide=True),
                      ["pin", Q("1"), ["uuid", uid(ref, "p1")]],
                      ["instances", ["project", Q(PROJ), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", 1]]]]])
        items.append(glabel(net, X, Y, 270, uid(ref, "lbl")))

    sch = ["kicad_sch", ["version", 20231120], ["generator", Q("eeschema")], ["generator_version", Q("8.0")],
           ["uuid", Q(ROOT)], ["paper", Q("A2")],
           ["title_block", ["title", Q("Family Departures Board - main board")], ["date", Q("2026-11-28")], ["rev", Q("A.1")],
            ["company", Q("LLH Labs")], ["comment", 1, Q("Generated by hardware/scripts/gen_schematic.py from design.py - edit design.py, not this file")],
            ["comment", 2, Q("Panel: Good Display GDEY075T7 (UC8179). Boost values pending datasheet p.40 check - see docs/OPEN_ITEMS.md")]],
           ["lib_symbols"] + libsyms] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(dump(sch) + "\n")
    return netlist


if __name__ == "__main__":
    nl = build()
    nets = sorted({n for n in nl.values() if n})
    print(f"schematic -> {os.path.normpath(OUT)}: {len(design.PARTS)} parts, {len(nets)} nets")
