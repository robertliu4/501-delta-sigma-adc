"""Minimal xschem toolkit: read symbols, build and write schematics, extract nets, render to PNG.

xschem isn't installed here, so this module does three things xschem would otherwise do:
  - write .sch/.sym files in xschem's text format (file_version 1.2), using the PDK's own
    symbols for transistors and resistors and project symbols for everything else;
  - extract connectivity from a .sch exactly the way xschem's netlister sees it (wire endpoints,
    instance pins and labels that coincide are one net);
  - render a .sch to PNG/SVG with the real symbol graphics, so the sheets can be reviewed now.

Conventions kept so the files are safe in real xschem:
  - instances use rot 0 (or rot 1 only for 2-pin symmetric symbols such as caps), plus flip;
  - every connection is endpoint-to-endpoint or endpoint-to-pin: wires are split wherever a pin,
    label or other wire endpoint lands on them, and a wire may not pass over a foreign pin.
"""
import math
import os
import re
from pathlib import Path

PDK_ROOT = Path(os.environ.get("PDK_ROOT", Path.home() / ".ciel")) / "gf180mcuD"
PDK_SYM = PDK_ROOT / "libs.tech" / "xschem"          # symbols are referenced as symbols/<name>.sym
HERE = Path(__file__).resolve().parent


# ----------------------------------------------------------------------------- parsing
def _read_braced(s, i):
    """s[i] == '{'. Return (content, index after the closing brace), honouring backslash escapes."""
    assert s[i] == "{"
    depth, j, out = 0, i, []
    while j < len(s):
        c = s[j]
        if c == "\\" and j + 1 < len(s):
            out.append(s[j:j + 2])
            j += 2
            continue
        if c == "{":
            depth += 1
            if depth > 1:
                out.append(c)
        elif c == "}":
            depth -= 1
            if depth == 0:
                return "".join(out), j + 1
            out.append(c)
        else:
            out.append(c)
        j += 1
    raise ValueError("unbalanced braces")


def parse_records(text):
    """Yield (tag, [fields], [braced strings]) for every record in an xschem file."""
    i, n = 0, len(text)
    while i < n:
        while i < n and text[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        tag = text[i]
        i += 1
        fields, braces = [], []
        while i < n:
            while i < n and text[i] in " \t":
                i += 1
            if i >= n or text[i] in "\r\n":
                # records end at a newline that is not inside braces
                break
            if text[i] == "{":
                b, i = _read_braced(text, i)
                braces.append(b)
            else:
                m = re.match(r"[^\s{]+", text[i:])
                fields.append(m.group(0))
                i += len(m.group(0))
        yield tag, fields, braces


def parse_attrs(s):
    """'name=M1 L=2u model=x' or multi-line, with optional quoted values -> dict."""
    out = {}
    for m in re.finditer(r'(\w+)\s*=\s*("(?:[^"\\]|\\.)*"|[^\s]+)', s):
        v = m.group(2)
        if v.startswith('"'):
            v = v[1:-1]
        out[m.group(1)] = v
    return out


class Symbol:
    def __init__(self, path):
        self.path = Path(path)
        self.pins = []          # (name, x, y, dir)
        self.prims = []         # ('L'|'B'|'P'|'A'|'T', layer, data, attrs)
        self.k = {}
        for tag, f, b in parse_records(self.path.read_text()):
            if tag == "K" and b:
                self.k = parse_attrs(b[0])
            elif tag == "B" and f and f[0] == "5":
                a = parse_attrs(b[0]) if b else {}
                x1, y1, x2, y2 = map(float, f[1:5])
                self.pins.append((a.get("name"), (x1 + x2) / 2, (y1 + y2) / 2, a.get("dir", "inout")))
            elif tag in "LBPA" and f:
                self.prims.append((tag, int(f[0]), [float(v) for v in f[1:]], parse_attrs(b[0]) if b else {}))
            elif tag == "T" and b:
                a = parse_attrs(b[1]) if len(b) > 1 else {}
                self.prims.append(("T", 0, [float(v) for v in f], {"text": b[0], **a}))
        self.template = parse_attrs(self.k.get("template", ""))
        self.type = self.k.get("type", "")


class Lib:
    def __init__(self, paths=(HERE, PDK_SYM)):
        self.paths = [Path(p) for p in paths]
        self.cache = {}

    def get(self, ref):
        if ref not in self.cache:
            for p in self.paths:
                if (p / ref).exists():
                    self.cache[ref] = Symbol(p / ref)
                    break
            else:
                raise FileNotFoundError(ref)
        return self.cache[ref]


def xform(px, py, x, y, rot, flip):
    """xschem's ROTATION/flip of a symbol-local point, then translation."""
    if flip:
        px = -px
    if rot == 0:
        rx, ry = px, py
    elif rot == 1:
        rx, ry = -py, px
    elif rot == 2:
        rx, ry = -px, -py
    else:
        rx, ry = py, -px
    return x + rx, y + ry


def key(p):
    return (round(p[0] * 8) / 8, round(p[1] * 8) / 8)


# ----------------------------------------------------------------------------- building
class Sch:
    """Schematic builder. Instances get a per-pin net map (used for auto labels only; the checker
    re-extracts connectivity from the written geometry)."""

    def __init__(self, name, lib, title=""):
        self.name, self.lib, self.title = name, lib, title
        self.insts = []         # dict(ref, sym, x, y, rot, flip, attrs, nets)
        self.wires = []         # [(p1, p2)]
        self.labels = []        # (point, net, kind, flip, below)
        self.texts = []         # (x, y, text, size)
        self.byref = {}

    # -- instances and pins
    def inst(self, ref, sym, x, y, nets=None, flip=0, rot=0, **attrs):
        d = dict(ref=ref, sym=sym, x=x, y=y, rot=rot, flip=flip, attrs=attrs, nets=nets or {})
        self.insts.append(d)
        self.byref[ref] = d
        return d

    def pin(self, ref_pin):
        ref, pn = ref_pin.rsplit(".", 1)
        d = self.byref[ref]
        s = self.lib.get(d["sym"])
        for name, px, py, _ in s.pins:
            if name == pn:
                return xform(px, py, d["x"], d["y"], d["rot"], d["flip"])
        raise KeyError(ref_pin)

    def _pt(self, p):
        return self.pin(p) if isinstance(p, str) else (float(p[0]), float(p[1]))

    def w(self, *pts):
        """Polyline through points or pin refs ('M1.D'). Consecutive points must share x or y,
        except that a pair of pin refs/points that don't is routed with one corner (x first)."""
        ps = [self._pt(p) for p in pts]
        out = [ps[0]]
        for p in ps[1:]:
            q = out[-1]
            if q[0] != p[0] and q[1] != p[1]:
                out.append((p[0], q[1]))
            out.append(p)
        for a, b in zip(out, out[1:]):
            if a != b:
                self.wires.append((a, b))
        return out

    def wv(self, *pts):
        """Like w() but routes the corner y first."""
        ps = [self._pt(p) for p in pts]
        out = [ps[0]]
        for p in ps[1:]:
            q = out[-1]
            if q[0] != p[0] and q[1] != p[1]:
                out.append((q[0], p[1]))
            out.append(p)
        for a, b in zip(out, out[1:]):
            if a != b:
                self.wires.append((a, b))
        return out

    def lab(self, p, net, d=None, stub=20):
        """Net label at p (or at the end of a stub in direction d: 'l','r','u','d')."""
        p = self._pt(p)
        if d:
            dx, dy = {"l": (-stub, 0), "r": (stub, 0), "u": (0, -stub), "d": (0, stub)}[d]
            q = (p[0] + dx, p[1] + dy)
            self.wires.append((p, q))
            p = q
        self.labels.append((p, net, "lab", 1 if d == "l" else 0, d == "d"))

    def port(self, p, net, kind="in", d=None, stub=20):
        p = self._pt(p)
        if d:
            dx, dy = {"l": (-stub, 0), "r": (stub, 0), "u": (0, -stub), "d": (0, stub)}[d]
            q = (p[0] + dx, p[1] + dy)
            self.wires.append((p, q))
            p = q
        self.labels.append((p, net, kind, 0 if d == "r" else 1, False))

    def text(self, x, y, s, size=0.4):
        self.texts.append((x, y, s, size))

    # -- finishing
    def _pin_points(self):
        pts = {}
        for d in self.insts:
            s = self.lib.get(d["sym"])
            for name, px, py, _ in s.pins:
                pts.setdefault(key(xform(px, py, d["x"], d["y"], d["rot"], d["flip"])), []).append(
                    (d["ref"], name))
        return pts

    def _outward(self, d, pname):
        s = self.lib.get(d["sym"])
        xs = [p[1] for p in s.pins] + [0]
        ys = [p[2] for p in s.pins] + [0]
        for name, px, py, _ in s.pins:
            if name != pname:
                continue
            # pick the side of the symbol the pin sits on
            cands = [(px - min(xs), "l"), (max(xs) - px, "r"), (py - min(ys), "u"), (max(ys) - py, "d")]
            if s.type in ("nmos", "pmos") and pname in ("D", "S"):
                cands = [c for c in cands if c[1] in "ud"]
            side = min(cands, key=lambda c: (c[0], c[1] in "ud"))[1]
            if d["flip"] and side in "lr":
                side = "r" if side == "l" else "l"
            if d["rot"] == 1:
                side = {"l": "u", "r": "d", "u": "r", "d": "l"}[side]
            return side
        raise KeyError(pname)

    def finish(self):
        """Auto-label every pin that nothing touches, then split wires at every junction point."""
        touched = set()
        for a, b in self.wires:
            touched.add(key(a))
            touched.add(key(b))
        for p, *_ in self.labels:
            touched.add(key(p))
        pins = self._pin_points()
        multi = {k for k, v in pins.items() if len(v) > 1}
        for d in self.insts:
            s = self.lib.get(d["sym"])
            for name, px, py, _ in s.pins:
                k = key(xform(px, py, d["x"], d["y"], d["rot"], d["flip"]))
                if k in touched or k in multi:
                    continue
                net = d["nets"].get(name)
                if net is None:
                    raise ValueError(f"{self.name}: {d['ref']}.{name} is unconnected and has no net")
                self.lab(k, net, self._outward(d, name), stub=20)
                touched.add(k)
        self._split()

    def _split(self):
        pts = set(self._pin_points())
        for a, b in self.wires:
            pts.add(key(a))
            pts.add(key(b))
        for p, *_ in self.labels:
            pts.add(key(p))
        out = []
        for a, b in self.wires:
            a, b = key(a), key(b)
            inner = []
            for p in pts:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    inner.append(p)
                elif a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    inner.append(p)
                elif a[0] != b[0] and a[1] != b[1]:
                    raise ValueError(f"{self.name}: diagonal wire {a}-{b}")
            seq = sorted([a, b] + inner, key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
            out += [(p, q) for p, q in zip(seq, seq[1:]) if p != q]
        # drop duplicates and zero-length
        seen, uniq = set(), []
        for a, b in out:
            k2 = tuple(sorted([a, b]))
            if k2 not in seen:
                seen.add(k2)
                uniq.append((a, b))
        self.wires = uniq

    def write(self, path=None):
        self.finish()
        path = Path(path or HERE / f"{self.name}.sch")
        L = ["v {xschem version=3.4.5 file_version=1.2}", "G {}", "K {}", "V {}", "S {}", "E {}"]
        if self.title:
            L.append(f"T {{{self.title}}} {self.title_xy[0]} {self.title_xy[1]} 0 0 0.6 0.6 {{}}")
        for x, y, s, size in self.texts:
            L.append(f"T {{{s}}} {x:g} {y:g} 0 0 {size} {size} {{}}")
        for (x1, y1), (x2, y2) in self.wires:
            L.append(f"N {x1:g} {y1:g} {x2:g} {y2:g} {{}}")
        for d in self.insts:
            a = {"name": d["ref"], **d["attrs"]}
            body = "\n".join(f"{k}={v}" for k, v in a.items())
            L.append(f"C {{{d['sym']}}} {d['x']:g} {d['y']:g} {d['rot']} {d['flip']} {{{body}}}")
        for i, (p, net, kind, flip, below) in enumerate(self.labels):
            sym = {"lab": "dsm_lab_b.sym" if below else "dsm_lab.sym", "in": "dsm_ipin.sym",
                   "out": "dsm_opin.sym", "io": "dsm_iopin.sym"}[kind]
            nm = ("l" if kind == "lab" else "p") + str(i + 1)
            L.append(f"C {{{sym}}} {p[0]:g} {p[1]:g} 0 {flip} {{name={nm}\nlab={net}}}")
        path.write_text("\n".join(L) + "\n")
        return path

    title_xy = (0, -400)


# ----------------------------------------------------------------------------- reading back
def read_sch(path):
    insts, wires, texts = [], [], []
    for tag, f, b in parse_records(Path(path).read_text()):
        if tag == "C":
            insts.append(dict(sym=b[0], x=float(f[0]), y=float(f[1]), rot=int(f[2]), flip=int(f[3]),
                              attrs=parse_attrs(b[1]) if len(b) > 1 else {}))
        elif tag == "N":
            wires.append(((float(f[0]), float(f[1])), (float(f[2]), float(f[3]))))
        elif tag == "T":
            texts.append((b[0], float(f[0]), float(f[1]), float(f[4]) if len(f) > 4 else 0.4))
    return insts, wires, texts


def extract(path, lib):
    """Return ({(inst_name, pin): net}, {port_net: kind}, warnings) from the geometry of a .sch."""
    insts, wires, _ = read_sch(path)
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    warn = []
    ends = set()
    for a, b in wires:
        union(key(a), key(b))
        ends.add(key(a))
        ends.add(key(b))
    pinpts = []
    names = {}
    ports = {}
    for d in insts:
        s = lib.get(d["sym"])
        for pname, px, py, _ in s.pins:
            k = key(xform(px, py, d["x"], d["y"], d["rot"], d["flip"]))
            find(k)
            pinpts.append((d["attrs"].get("name"), pname, k, s.type))
            if s.type in ("label", "ipin", "opin", "iopin"):
                net = d["attrs"]["lab"]
                names.setdefault(find(k), set()).add(net)
                if s.type != "label":
                    ports[net] = s.type
    # anything landing in the middle of a wire would be ambiguous in xschem: flag it
    allpts = ends | {p[2] for p in pinpts}
    for a, b in wires:
        a, b = key(a), key(b)
        for p in allpts:
            if p in (a, b):
                continue
            if (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or \
               (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])):
                warn.append(f"point {p} lies inside wire {a}-{b}")
    # merge name sets after all unions
    netname = {}
    for k in list(parent):
        r = find(k)
    groups = {}
    for (inst, pname, k, typ) in pinpts:
        groups.setdefault(find(k), []).append((inst, pname, typ))
    for (inst, pname, k, typ) in pinpts:
        r = find(k)
        nm = set()
        for kk, v in names.items():
            if find(kk) == r:
                nm |= v
        if len(nm) > 1:
            warn.append(f"net with several names {sorted(nm)}")
        netname[r] = sorted(nm)[0] if nm else f"#net{len(netname)}"
    conn = {}
    for (inst, pname, k, typ) in pinpts:
        if typ in ("label", "ipin", "opin", "iopin"):
            continue
        conn[(inst, pname)] = netname[find(k)]
    # pins that touch nothing else
    for r, members in groups.items():
        real = [m for m in members if m[2] not in ("label", "ipin", "opin", "iopin")]
        has_wire = any(find(e) == r for e in ends)
        if len(members) == 1 and not has_wire and members[0][2] not in ("label", "ipin", "opin", "iopin"):
            warn.append(f"dangling pin {members[0][0]}.{members[0][1]}")
        if not real and len(members) and not has_wire:
            warn.append(f"label/port alone: {members}")
    return conn, ports, warn


# ----------------------------------------------------------------------------- rendering
COLORS = {"wire": "#1f5fa8", "sym": "#1b1b1b", "pin": "#c0392b", "lab": "#7b2d8b", "port": "#b35900",
          "text": "#444444", "param": "#2e7d32", "dot": "#1f5fa8"}


def _subst(t, attrs, sym):
    def rep(m):
        k = m.group(1)
        if k == "symname":
            return Path(sym.path).stem
        if k == "spiceprefix":
            return ""
        return str(attrs.get(k, sym.template.get(k, "")))
    return re.sub(r"@(\w+)", rep, t)


def render(path, lib, out, scale=0.9):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Circle, Arc

    insts, wires, texts = read_sch(path)
    xs, ys = [], []
    for a, b in wires:
        xs += [a[0], b[0]]
        ys += [a[1], b[1]]
    for d in insts:
        xs.append(d["x"])
        ys.append(d["y"])
    for t, x, y, s in texts:
        xs.append(x)
        ys.append(y)
    x0, x1, y0, y1 = min(xs) - 120, max(xs) + 160, min(ys) - 80, max(ys) + 80
    upi = 100 / scale                                    # xschem units per inch
    fig = plt.figure(figsize=((x1 - x0) / upi, (y1 - y0) / upi))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y1, y0)
    ax.set_aspect("equal")
    ax.axis("off")
    pt_per_unit = 72 / upi

    def fs(size):
        return max(4.0, size * 42 * pt_per_unit)

    for a, b in wires:
        ax.plot([a[0], b[0]], [a[1], b[1]], color=COLORS["wire"], lw=1.1, solid_capstyle="round", zorder=2)
    # junction dots: 3+ wire ends, or a pin with 2+ wire ends
    cnt = {}
    for a, b in wires:
        for p in (key(a), key(b)):
            cnt[p] = cnt.get(p, 0) + 1
    pinpos = {}
    for d in insts:
        s = lib.get(d["sym"])
        if s.type in ("label", "ipin", "opin", "iopin"):
            continue
        for pname, px, py, _ in s.pins:
            k = key(xform(px, py, d["x"], d["y"], d["rot"], d["flip"]))
            pinpos[k] = pinpos.get(k, 0) + 1
    for p, c in cnt.items():
        if c >= 3 or (c >= 2 and p in pinpos):
            ax.add_patch(Circle(p, 3.2, color=COLORS["dot"], zorder=3))
    for d in insts:
        s = lib.get(d["sym"])
        X = lambda px, py: xform(px, py, d["x"], d["y"], d["rot"], d["flip"])
        is_lab = s.type in ("label", "ipin", "opin", "iopin")
        col = COLORS["lab"] if s.type == "label" else COLORS["port"] if is_lab else COLORS["sym"]
        for tag, layer, v, a in s.prims:
            if tag == "L":
                p, q = X(v[0], v[1]), X(v[2], v[3])
                ax.plot([p[0], q[0]], [p[1], q[1]], color=col, lw=1.0, zorder=4)
            elif tag == "B" and layer != 5:
                c = [X(v[0], v[1]), X(v[2], v[1]), X(v[2], v[3]), X(v[0], v[3])]
                ax.add_patch(Polygon(c, closed=True, fill=False, ec=col, lw=1.0, zorder=4))
            elif tag == "P":
                n = int(v[0])
                c = [X(v[1 + 2 * i], v[2 + 2 * i]) for i in range(n)]
                # matplotlib drops a repeated closing vertex when closed=False, so close explicitly
                closed = key(c[0]) == key(c[-1])
                ax.add_patch(Polygon(c[:-1] if closed else c, closed=closed, fill=a.get("fill") == "true",
                                     fc=col, ec=col, lw=1.0, zorder=4))
            elif tag == "A":
                cx, cy = X(v[0], v[1])
                ax.add_patch(Arc((cx, cy), 2 * v[2], 2 * v[2], theta1=0, theta2=360, ec=col, lw=1.0,
                                 zorder=4))
            elif tag == "T":
                if a.get("hide") == "true" or a["text"].startswith("tcleval"):
                    continue
                txt = _subst(a["text"], d["attrs"], s).strip()
                if not txt or txt in ("1 x", "nf=1"):
                    continue
                txt = txt.replace("1 x ", "")
                if txt.startswith("nf="):
                    continue
                tx, ty = X(v[0], v[1])
                trot, tflip = int(v[2]), int(v[3])
                flip = tflip ^ d["flip"]
                rot = (trot + d["rot"]) % 4
                layer_t = a.get("layer", "")
                c = COLORS["lab"] if s.type == "label" else COLORS["port"] if is_lab else \
                    COLORS["param"] if layer_t == "13" else COLORS["text"]
                if s.type in ("nmos", "pmos") and txt in ("D", "S", "G"):
                    continue
                ha = "left" if (rot in (0, 1)) ^ bool(flip) else "right"
                va = "top" if rot in (0, 3) else "bottom"
                ax.text(tx, ty, txt, ha=ha, va=va, fontsize=fs(v[4]), color=c, zorder=5,
                        rotation=0 if rot in (0, 2) else 90, family="DejaVu Sans")
    for t, x, y, s in texts:
        ax.text(x, y, t, ha="left", va="top", fontsize=fs(s), color="#222222", zorder=5,
                family="DejaVu Sans", linespacing=1.3)
    fig.savefig(out, dpi=150, facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- symbol writer
def write_symbol(name, kind, pins, graphics, texts=(), fmt=None, template="name=x1", extra_k=""):
    """pins: [(name, x, y, dir)] in netlist order. graphics: list of record strings ('L 4 ...')."""
    fmt = fmt or "@name @pinlist @symname"
    L = ["v {xschem version=3.4.5 file_version=1.2}", "G {}",
         f'K {{type={kind}\nformat="{fmt}"\ntemplate="{template}"{extra_k}}}', "V {}", "S {}", "E {}"]
    L += list(graphics)
    for pn, x, y, d in pins:
        L.append(f"B 5 {x - 2.5:g} {y - 2.5:g} {x + 2.5:g} {y + 2.5:g} {{name={pn} dir={d}}}")
    L += list(texts)
    (HERE / f"{name}.sym").write_text("\n".join(L) + "\n")
