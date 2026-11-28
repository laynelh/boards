"""Tiny S-expression reader/writer for KiCad files.

Atoms are kept as str. Quoted strings are wrapped in `Q` so they round-trip with quotes.
"""
import re

class Q(str):
    """A quoted string atom."""

_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError(f"parse error at {pos}: {text[pos:pos+40]!r}")
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(Q(m.group(3).replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(m.group(4))
    assert not stack, "unbalanced parens"
    return cur[0] if len(cur) == 1 else cur


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, bool):
        return "yes" if a else "no"
    if isinstance(a, float):
        s = f"{a:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(e, indent=0):
    if not isinstance(e, list):
        return _atom(e)
    simple = all(not isinstance(x, list) for x in e)
    if simple:
        return "(" + " ".join(_atom(x) for x in e) + ")"
    # keep element order exactly (KiCad's parser is order-sensitive, e.g. `(pin_names (offset 1) hide)`)
    pad = "\t" * (indent + 1)
    out = "("
    first = True
    for x in e:
        if isinstance(x, list):
            out += "\n" + pad + dump(x, indent + 1)
        else:
            out += ("" if first else " ") + _atom(x)
        first = False
    return out + "\n" + "\t" * indent + ")"


def find(e, key):
    """First child list whose head is key."""
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]
