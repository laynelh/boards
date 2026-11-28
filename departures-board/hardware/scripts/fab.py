"""Fabrication outputs for every board: DRC, Gerbers + Excellon (zipped), and BOM/CPL for main.

    python3 fab.py [bezel spacer spacer_rear main]

Writes hardware/fab/<board>/ and hardware/fab/<board>-gerbers.zip. Main-board Gerbers are refused while the
board has unrouted connections or DRC errors, so a half-finished board can't be ordered by mistake.
Run inside the KiCad 8 container.
"""
import csv, json, os, re, shutil, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
HW = os.path.normpath(os.path.join(HERE, ".."))
FAB = os.path.join(HW, "fab")
LAYERS_COPPER = "F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts"
LAYERS_ASSY = LAYERS_COPPER + ",F.Paste"


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode not in (0, 5):     # 5 = DRC violations with --exit-code-violations
        print(r.stdout, r.stderr)
        raise SystemExit(f"failed: {' '.join(a)}")
    return r


def drc(board, pcb, parity=False):
    out = os.path.join(FAB, board, f"{board}-drc.json")
    args = ["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", out, pcb]
    if parity:
        args.insert(3, "--schematic-parity")
    run(*args)
    d = json.load(open(out))
    errs = [v for v in d.get("violations", []) if v["severity"] == "error"]
    warns = [v for v in d.get("violations", []) if v["severity"] == "warning"]
    unconnected = len(d.get("unconnected_items", []))
    parity_errs = len(d.get("schematic_parity", []))
    summary = dict(errors=len(errs), warnings=len(warns), unconnected=unconnected, parity=parity_errs,
                   error_types=sorted({v["type"] for v in errs}), warning_types=sorted({v["type"] for v in warns}))
    print(f"  DRC {board}: {summary}")
    return summary


def gerbers(board, pcb, layers):
    gdir = os.path.join(FAB, board, "gerbers")
    shutil.rmtree(gdir, ignore_errors=True)
    os.makedirs(gdir)
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask", "-o", gdir + "/", pcb)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "pdf", "-o", gdir + "/", pcb)
    z = os.path.join(FAB, f"{board}-gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(gdir)):
            zf.write(os.path.join(gdir, f), f)
    print(f"  gerbers -> {os.path.relpath(z, HW)} ({len(os.listdir(gdir))} files)")


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def bom_cpl():
    import pcbnew, design
    out = os.path.join(FAB, "main")
    groups = {}
    for p in design.PARTS:
        if not p["in_bom"] or p["dnp"]:
            continue
        c = design.catalogue(p)
        groups.setdefault(c["mpn"], dict(c, refs=[]))["refs"].append(p["ref"])
    rows = sorted(groups.values(), key=lambda g: natural(sorted(g["refs"], key=natural)[0]))
    with open(os.path.join(out, "BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Manufacturer Part Number", "Qty"])
        for g in rows:
            refs = sorted(g["refs"], key=natural)
            w.writerow([",".join(refs), g["mpn"], len(refs)])
    with open(os.path.join(out, "BOM_detailed.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Qty", "Value", "Manufacturer", "Manufacturer Part Number", "LCSC (reference)", "Footprint", "Notes"])
        for g in rows:
            refs = sorted(g["refs"], key=natural)
            w.writerow([",".join(refs), len(refs), g["value"], g["mfr"], g["mpn"], g["lcsc"], g["footprint"].split(":")[1], g["desc"]])
    b = pcbnew.LoadBoard(os.path.join(HW, "main", "main.kicad_pcb"))
    H = json.load(open(os.path.join(HW, "..", "out", "board.json")))["outline"]["h"]
    n = 0
    with open(os.path.join(out, "CPL.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for fp in sorted(b.GetFootprints(), key=lambda fp: natural(fp.GetReference())):
            if fp.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES or fp.GetReference() not in {p["ref"] for p in design.PARTS}:
                continue
            pos = fp.GetPosition()
            x, y = pcbnew.ToMM(pos.x), H - pcbnew.ToMM(pos.y)      # origin bottom-left, +y up
            rot = fp.GetOrientationDegrees() % 360
            w.writerow([fp.GetReference(), f"{x:.3f}mm", f"{y:.3f}mm", "Bottom" if fp.IsFlipped() else "Top", f"{rot:.1f}"])
            n += 1
    print(f"  BOM.csv: {len(rows)} lines; CPL.csv: {n} placements")


def docs():
    out = os.path.join(FAB, "main")
    run("kicad-cli", "sch", "export", "pdf", "-o", os.path.join(out, "main-schematic.pdf"), os.path.join(HW, "main", "main.kicad_sch"))
    erc = os.path.join(out, "main-erc.json")
    run("kicad-cli", "sch", "erc", "--format", "json", "--severity-all", "-o", erc, os.path.join(HW, "main", "main.kicad_sch"))
    d = json.load(open(erc))
    v = [x for s in d.get("sheets", []) for x in s.get("violations", [])]
    print(f"  ERC: {sum(x['severity'] == 'error' for x in v)} errors, {sum(x['severity'] == 'warning' for x in v)} warnings")


def main(boards):
    status = {}
    for board in boards:
        print(f"== {board}")
        os.makedirs(os.path.join(FAB, board), exist_ok=True)
        pcb = os.path.join(HW, board, f"{board}.kicad_pcb")
        s = drc(board, pcb, parity=(board == "main"))
        status[board] = s
        if board == "main":
            docs()
            bom_cpl()
            if s["errors"] or s["unconnected"] or s["parity"]:
                print(f"  main NOT exported: {s['unconnected']} unrouted, {s['errors']} DRC errors, {s['parity']} parity errors")
                status[board]["gerbers"] = False
                continue
            gerbers(board, pcb, LAYERS_ASSY)
        else:
            if s["errors"]:
                raise SystemExit(f"{board}: DRC errors, not exporting")
            gerbers(board, pcb, LAYERS_COPPER)
        status[board]["gerbers"] = True
    json.dump(status, open(os.path.join(FAB, "status.json"), "w"), indent=2)


if __name__ == "__main__":
    main(sys.argv[1:] or ["bezel", "spacer", "spacer_rear", "main"])
