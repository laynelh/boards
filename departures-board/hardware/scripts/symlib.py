"""Load KiCad library symbols (flattening `extends`) and list their pins."""
import copy, os
from sexpr import parse, find, findall, Q

SYMDIR = os.environ.get("KICAD8_SYMBOL_DIR", "/usr/share/kicad/symbols")
_cache = {}


def _lib(name):
    if name not in _cache:
        path = name if os.path.isabs(name) else os.path.join(SYMDIR, name + ".kicad_sym")
        _cache[name] = parse(open(path, encoding="utf-8").read())
    return _cache[name]


def _raw(lib, name):
    for s in findall(_lib(lib), "symbol"):
        if s[1] == name:
            return s
    raise KeyError(f"{lib}:{name}")


def load(lib_id, libfile=None):
    """Return a flattened symbol s-expr named `lib_id` (e.g. "Device:R")."""
    lib, name = lib_id.split(":")
    s = copy.deepcopy(_raw(libfile or lib, name))
    ext = find(s, "extends")
    if ext:
        parent = copy.deepcopy(_raw(libfile or lib, ext[1]))
        pname = parent[1]
        child_props = {p[1]: p for p in findall(s, "property")}
        out = [x for x in parent if not (isinstance(x, list) and x and x[0] == "property")]
        props = []
        for p in findall(parent, "property"):
            props.append(child_props.pop(p[1], p))
        props += list(child_props.values())
        # insert props after header atoms/flags
        head = [x for x in out if not (isinstance(x, list) and x[0] == "symbol")]
        subs = [x for x in out if isinstance(x, list) and x[0] == "symbol"]
        for sub in subs:
            sub[1] = Q(sub[1].replace(pname, name, 1))
        s = head + props + subs
    s[1] = Q(lib_id)
    return s


def pins(sym):
    """List of dict(number, name, x, y, angle, length, hidden, type, unit)."""
    res = []
    for sub in findall(sym, "symbol"):
        # sub name like NAME_U_S
        unit = int(str(sub[1]).rsplit("_", 2)[-2])
        for p in findall(sub, "pin"):
            at = find(p, "at")
            ln = find(p, "length")
            nm = find(p, "name")
            nb = find(p, "number")
            hidden = "hide" in p or (find(p, "hide") is not None and find(p, "hide")[1:] in ([], ["yes"]))
            res.append(dict(number=str(nb[1]), name=str(nm[1]), x=float(at[1]), y=float(at[2]),
                            angle=float(at[3]) if len(at) > 3 else 0.0, length=float(ln[1]) if ln else 0,
                            hidden=hidden, type=p[1], unit=unit))
    return res


def prop(sym, key):
    for p in findall(sym, "property"):
        if p[1] == key:
            return str(p[2])
    return None


if __name__ == "__main__":
    import sys
    for lid in sys.argv[1:]:
        s = load(lid)
        print("==", lid, "fp:", prop(s, "Footprint"))
        for p in sorted(pins(s), key=lambda p: (p["unit"], p["number"])):
            print(f'  u{p["unit"]} {p["number"]:>4} {p["name"]:<14} {p["type"]:<14} ({p["x"]},{p["y"]},{p["angle"]}){" hidden" if p["hidden"] else ""}')
