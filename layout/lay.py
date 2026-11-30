"""Scripted layout toolkit for the delta-sigma tile on gf180mcuD (PLAN.md §7).

Everything is drawn from Python with the KLayout database module, so the layout is reproducible
and every rule it relies on is written down here. Coordinates are integers in nm (dbu = 1 nm) and
every edge lands on the 5 nm manufacturing grid.

The rule values come from the PDK's KLayout DRC deck (libs.tech/klayout/tech/drc/rule_decks,
open_pdks e8daeda, the version the Tiny Tapeout precheck runs), 3.3 V ("LV") devices only:
  contact 0.22, space 0.25 (0.28 in 4x4+ arrays); COMP and Poly2 enclose contact 0.07;
  Metal1 encloses contact 0.06 (taken on all sides, which covers CO.6a/b); contact to gate 0.15;
  poly contact to COMP 0.17; gate overhang (poly end cap) 0.22; poly space 0.24;
  COMP width 0.22, space 0.28, extension past the gate 0.24; N+/P+ enclose COMP 0.16 and the
  gate 0.23 (0.25 used); implant width and space 0.40; Nwell encloses PCOMP 0.43 and NCOMP 0.12,
  Nwell to outside NCOMP 0.43, width 0.86, space 0.6; taps within 20 um of every device;
  Metal1 0.23/0.23, Metal2-4 0.28/0.28; via 0.26, space 0.26 (0.36 in 4x4+ arrays), metal
  encloses via 0.06 (all sides, covers the line-end rule); metal area >= 0.1444 um^2.

Structure: a Lib holds the layout; a Cell is a KLayout cell plus `ports`, a dict net -> list of
(layer, Box) that higher levels route to. place() returns the child's ports moved into the parent.
"""
from collections import defaultdict
from pathlib import Path

import klayout.db as db

LAYER = dict(
    nwell=(21, 0), comp=(22, 0), poly=(30, 0), pplus=(31, 0), nplus=(32, 0), cont=(33, 0),
    m1=(34, 0), v1=(35, 0), m2=(36, 0), v2=(38, 0), m3=(42, 0), v3=(40, 0), m4=(46, 0),
    m1l=(34, 10), m2l=(36, 10), m3l=(42, 10), m4l=(46, 10),
    sab=(49, 0), resistor=(62, 0), res_mk=(110, 5), pr_bndry=(0, 0), cap_mk=(117, 5),
)
METALS = ("m1", "m2", "m3", "m4")
VIA_OF = {("m1", "m2"): "v1", ("m2", "m3"): "v2", ("m3", "m4"): "v3"}
LABEL_OF = {"m1": "m1l", "m2": "m2l", "m3": "m3l", "m4": "m4l"}

# ---- rules (nm)
GRID = 5
CO, CO_SP, CO_EN = 220, 250, 70           # contact size, space, COMP/poly enclosure
CO_M1 = 60                                # Metal1 enclosure of contact
CO_GATE = 150                             # contact on COMP to gate
POLYCO_COMP = 170
ENDCAP = 220
POLY_SP = 240
COMP_SP = 280
IMP_DEV = 250                             # implant around transistors (gate overlap 0.23)
IMP_TAP = 180                             # implant around taps (0.16)
NW_P, NW_N, NW_OUT_N = 430, 120, 430
M1W, M1S = 230, 230
MXW, MXS = 280, 280
VIA, VIA_SP, VIA_EN = 260, 260, 60
PAD = VIA + 2 * VIA_EN                     # 380: metal pad around one via
M1_STRIP = CO + 2 * CO_M1                  # 340: Metal1 over a contact column
AREA_MIN = 144400                          # nm^2 (0.1444 um^2)
E_END = CO_GATE + CO + CO_EN               # 440: end diffusion, gate edge to COMP edge
E_IN = CO_GATE + CO + CO_GATE              # 520: shared diffusion between two gates


def snap(x):
    """Round nm to the 5 nm grid."""
    return int(round(x / GRID)) * GRID


def um(x):
    """um (float) -> nm on the grid."""
    return snap(x * 1000)


class Lib:
    def __init__(self):
        self.ly = db.Layout()
        self.ly.dbu = 0.001
        self._li = {}
        self.cells = {}

    def li(self, name):
        if name not in self._li:
            self._li[name] = self.ly.layer(db.LayerInfo(*LAYER[name]))
        return self._li[name]

    def cell(self, name):
        c = Cell(self, name)
        self.cells[name] = c
        return c

    def write(self, path, top=None):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if top is None:
            self.ly.write(str(path))
        else:
            opts = db.SaveLayoutOptions()
            opts.select_cell(top.c.cell_index())
            self.ly.write(str(path), opts)
        return path


class Cell:
    def __init__(self, lib, name):
        self.lib = lib
        self.name = name
        self.c = lib.ly.create_cell(name)
        self.ports = defaultdict(list)

    # ---- shapes
    def rect(self, layer, x0, y0, x1, y1, net=None):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        for v in (x0, y0, x1, y1):
            if v % GRID:
                raise ValueError(f"{self.name}: {layer} edge {v} nm is off the 5 nm grid")
        if x1 <= x0 or y1 <= y0:
            raise ValueError(f"{self.name}: empty {layer} box {(x0, y0, x1, y1)}")
        b = db.Box(x0, y0, x1, y1)
        self.c.shapes(self.lib.li(layer)).insert(b)
        if net is not None:
            self.ports[net].append((layer, b))
        return b

    def poly_shape(self, layer, pts):
        self.c.shapes(self.lib.li(layer)).insert(db.Polygon([db.Point(x, y) for x, y in pts]))

    def label(self, layer, text, x, y):
        """Net-name text on the metal's label layer (what LVS and the precheck read)."""
        lay = LABEL_OF.get(layer, layer)
        self.c.shapes(self.lib.li(lay)).insert(db.Text(text, db.Trans(db.Vector(x, y))))

    def pin(self, net, layer, box, label=True):
        """Declare an external pin: a labelled metal box (the box must already be drawn)."""
        if label:
            self.label(layer, net, box.center().x, box.center().y)
        self.ports[net].append((layer, box))

    # ---- hierarchy
    def place(self, child, x=0, y=0, flip_x=False, flip_y=False, rot=0):
        """Instantiate child; return its ports moved into this cell's coordinates.
        flip_x mirrors left-right (x -> -x), flip_y mirrors up-down; then the offset is applied."""
        if flip_x and flip_y:
            t = db.Trans(2, False, db.Vector(x, y))
        elif flip_x:
            t = db.Trans(2, True, db.Vector(x, y))
        elif flip_y:
            t = db.Trans(0, True, db.Vector(x, y))
        else:
            t = db.Trans(rot, False, db.Vector(x, y))
        self.c.insert(db.CellInstArray(child.c.cell_index(), t))
        out = defaultdict(list)
        for net, items in child.ports.items():
            for layer, b in items:
                out[net].append((layer, b.transformed(t)))
        return out

    def bbox(self):
        return self.c.bbox()

    def bbox_of(self, *layers):
        r = db.Region()
        for lay in layers:
            r.insert(self.c.begin_shapes_rec(self.lib.li(lay)))
        return r.bbox()

    # ---- wires and vias
    def wire(self, layer, x0, y0, x1, y1, w=None, net=None):
        """Straight Manhattan segment of width w, extended by w/2 past both ends (so corners close)."""
        w = w or (M1W if layer == "m1" else MXW)
        h = snap(w / 2)
        if x0 == x1:
            return self.rect(layer, x0 - h, min(y0, y1) - h, x0 - h + 2 * h, max(y0, y1) + h, net)
        if y0 == y1:
            return self.rect(layer, min(x0, x1) - h, y0 - h, max(x0, x1) + h, y0 - h + 2 * h, net)
        raise ValueError("wire must be horizontal or vertical")

    def path(self, layer, pts, w=None, net=None):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.wire(layer, x0, y0, x1, y1, w, net)

    def via(self, lo, hi, x, y, nx=1, ny=1, net=None, pad=None):
        """Via stack from metal `lo` up to metal `hi` centred on (x, y): an nx x ny array per cut
        level, with a metal pad on every level that covers the array plus the 0.06 enclosure."""
        i0, i1 = METALS.index(lo), METALS.index(hi)
        sp = VIA_SP if (nx < 4 or ny < 4) else 360
        wx = nx * VIA + (nx - 1) * sp
        wy = ny * VIA + (ny - 1) * sp
        px = max(wx + 2 * VIA_EN, pad or 0)
        py = max(wy + 2 * VIA_EN, pad or 0)
        # make sure isolated pads meet the minimum area
        while px * py < AREA_MIN:
            px += 2 * GRID
            py += 2 * GRID
        for i in range(i0, i1 + 1):
            self.rect(METALS[i], x - snap(px / 2), y - snap(py / 2), x - snap(px / 2) + px,
                      y - snap(py / 2) + py, net)
        for i in range(i0, i1):
            v = VIA_OF[(METALS[i], METALS[i + 1])]
            for ix in range(nx):
                for iy in range(ny):
                    cx = x - snap(wx / 2) + ix * (VIA + sp)
                    cy = y - snap(wy / 2) + iy * (VIA + sp)
                    self.rect(v, cx, cy, cx + VIA, cy + VIA)

    def contacts(self, x0, y0, x1, y1, layer_below, nmax=None):
        """Fill a box (already enclosed by its COMP/poly) with contacts on a 0.47 um pitch,
        centred, keeping CO_EN from the box edges. Returns the list of contact boxes."""
        out = []
        pitch = CO + CO_SP
        nx = max(1, (x1 - x0 - 2 * CO_EN - CO) // pitch + 1)
        ny = max(1, (y1 - y0 - 2 * CO_EN - CO) // pitch + 1)
        if nmax:
            nx, ny = min(nx, nmax[0]), min(ny, nmax[1])
        if nx >= 4 and ny >= 4:               # CO.2b: 0.28 space in big arrays
            pitch = CO + 280
            nx = max(1, (x1 - x0 - 2 * CO_EN - CO) // pitch + 1)
            ny = max(1, (y1 - y0 - 2 * CO_EN - CO) // pitch + 1)
        wx = nx * CO + (nx - 1) * (pitch - CO)
        wy = ny * CO + (ny - 1) * (pitch - CO)
        sx = snap((x0 + x1 - wx) / 2)
        sy = snap((y0 + y1 - wy) / 2)
        for ix in range(nx):
            for iy in range(ny):
                cx, cy = sx + ix * pitch, sy + iy * pitch
                out.append(self.rect("cont", cx, cy, cx + CO, cy + CO))
        return out


# ------------------------------------------------------------------------------------------------
# transistors

def finger_diffs(gates, src, drain):
    """Diffusion nets for a row of fingers with shared diffusions, alternating source/drain.
    gates: gate net per finger; src: source net shared by all; drain: dict gate net -> drain net.
    Raises if the pattern can't share diffusions (e.g. ABAB with separate drains)."""
    diffs = [drain[gates[0]]]
    for i, g in enumerate(gates):
        left = diffs[-1]
        if left == src:
            diffs.append(drain[g])
        elif left == drain[g]:
            diffs.append(src)
        else:
            raise ValueError(f"finger {i} ({g}) can't share diffusion {left}")
    return diffs


def mos_row(lib, name, kind, w, l, gates, diffs, route, gate_side, dummies=0):
    """A row of fingers sharing one diffusion strip (no well, implant or taps: see region()).

    kind 'n'/'p'; w, l in um; gates: gate net per finger; diffs: nf+1 diffusion nets;
    route: diffusion net -> (side 't'/'b', 'm1'/'m2'): each net gets a horizontal bar on that side,
      Metal2 bars nearest the device (any number), then at most one Metal1 bar per side;
    gate_side: gate net -> 't'/'b': each gate net gets a poly bar with a Metal1 strap, outermost.
      At most one gate net per side.
    dummies: poly-only dummy fingers on each end (no device, so no LVS change).
    Ports: every bar, by net, plus 'comp' and 'gate_region' boxes for the caller."""
    W, L = um(w), um(l)
    if W < CO + 2 * CO_EN:
        raise ValueError(f"{name}: W {w} um is too narrow for a contact (0.36 um)")
    nf = len(gates)
    assert len(diffs) == nf + 1
    c = lib.cell(name)
    # x positions of diffusion regions and gates
    xs, x = [], 0
    for i in range(nf + 1):
        width = E_END if i in (0, nf) else E_IN
        xs.append((x, x + width))
        x += width + (L if i < nf else 0)
    x_end = x
    gx = [(xs[i][1], xs[i][1] + L) for i in range(nf)]
    c.rect("comp", 0, 0, x_end, W)
    for gxa, gxb in gx:                       # the gates themselves
        c.rect("poly", gxa, 0, gxb, W)
    # contacts and Metal1 strips per diffusion
    strip = {}
    for i, (a, b) in enumerate(xs):
        cx = (a + b) // 2 if 0 < i < nf else (a + CO_EN + CO // 2 if i == 0 else b - CO_EN - CO // 2)
        cx = snap(cx)
        cos = c.contacts(cx - CO // 2, 0, cx - CO // 2 + CO, W, "comp")
        ylo = min(b_.bottom for b_ in cos) - CO_M1
        yhi = max(b_.top for b_ in cos) + CO_M1
        strip[i] = (cx, ylo, yhi)

    # level plan per side
    def levels(side):
        m2 = [n for n, (s, lay) in route.items() if s == side and lay == "m2"]
        m1 = [n for n, (s, lay) in route.items() if s == side and lay == "m1"]
        g = [n for n, s in gate_side.items() if s == side]
        assert len(m1) <= 1 and len(g) <= 1, (name, side, m1, g)
        return m2, m1, g

    gate_nets = set(gates)
    ports = c.ports
    for side in ("t", "b"):
        m2, m1, g = levels(side)
        sgn = 1 if side == "t" else -1
        edge = W if side == "t" else 0
        # cursor: distance outward from the COMP edge
        cur = 200
        bar_y = {}
        for n in m2:
            bar_y[n] = ("m2", cur + PAD // 2)
            cur += PAD + MXS
        if m1:
            cur += 0 if not m2 else (M1S - MXS + 40)
            bar_y[m1[0]] = ("m1", cur + 200)
            cur += 400 + M1S + 40
        if g:
            # +40: the strap's via pad (0.38) must clear the bar pads below it by 0.28
            cur += 40 if (m1 or m2) else 0
            # poly bar must clear the end caps of the other fingers (ENDCAP + POLY_SP)
            cur = max(cur, ENDCAP + POLY_SP)
            bar_y[g[0]] = ("poly", cur + 180)
            cur += 360
        for n, (lay, d) in bar_y.items():
            yc = edge + sgn * d
            if lay == "poly":
                fingers = [i for i in range(nf) if gates[i] == n]
                cxs = []
                for i in fingers:
                    gxa, gxb = gx[i]
                    # finger from the COMP edge to the bar
                    c.rect("poly", gxa, min(edge, yc), gxb, max(edge, yc))
                    if gxb - gxa >= CO + 2 * CO_EN:          # long gate: a row of contacts
                        nco = (gxb - gxa - 2 * CO_EN - CO) // (CO + CO_SP) + 1
                        span = nco * CO + (nco - 1) * CO_SP
                        x0 = snap((gxa + gxb - span) / 2)
                        cxs += [x0 + k * (CO + CO_SP) + CO // 2 for k in range(nco)]
                    else:
                        cxs.append(snap((gxa + gxb) / 2))
                for cx in cxs:
                    c.rect("cont", cx - CO // 2, yc - CO // 2, cx - CO // 2 + CO, yc - CO // 2 + CO)
                xa = min(gx[fingers[0]][0], cxs[0] - CO // 2 - CO_EN)
                xb = max(gx[fingers[-1]][1], cxs[-1] + CO // 2 + CO_EN)
                c.rect("poly", xa, yc - 180, xb, yc + 180)
                c.rect("m1", cxs[0] - CO // 2 - CO_M1, yc - 170, cxs[-1] + CO // 2 + CO_M1, yc + 170, net=n)
                continue
            idx = [i for i in range(nf + 1) if diffs[i] == n]
            # bars run the full row length, so any net can be reached anywhere along the row
            xa = strip[0][0] - M1_STRIP // 2
            xb = strip[nf][0] + M1_STRIP // 2
            if lay == "m2":
                c.rect("m2", xa - 20, yc - PAD // 2, xb + 20, yc + PAD // 2, net=n)
            else:
                c.rect("m1", xa, yc - 200, xb, yc + 200, net=n)
            for i in idx:
                sx, ylo, yhi = strip[i]
                y_end = yc + (PAD // 2 if side == "t" else -PAD // 2) if lay == "m2" else yc
                c.rect("m1", sx - M1_STRIP // 2, min(ylo, y_end), sx + M1_STRIP // 2, max(yhi, y_end))
                if lay == "m2":
                    c.rect("v1", sx - VIA // 2, yc - VIA // 2, sx + VIA // 2, yc + VIA // 2)
        # gate fingers that do not go to a bar on this side get an end cap
        for i in range(nf):
            if gate_side.get(gates[i]) != side:
                gxa, gxb = gx[i]
                if side == "t":
                    c.rect("poly", gxa, W, gxb, W + ENDCAP)
                else:
                    c.rect("poly", gxa, -ENDCAP, gxb, 0)
    # diffusion nets with no route still get their Metal1 strips (for the caller to reach)
    for i in range(nf + 1):
        if diffs[i] not in route:
            sx, ylo, yhi = strip[i]
            c.rect("m1", sx - M1_STRIP // 2, ylo, sx + M1_STRIP // 2, yhi, net=diffs[i])
    # dummy poly fingers (field poly, PL.5b: 0.1 um from the related COMP edge is the minimum)
    # Placed one gate pitch out, but at least 0.1 um clear of the COMP: floating, no device.
    off = max(E_IN, E_END + 100)
    for k in range(dummies):
        for xd in (-(off - E_END) - L - k * (L + off), x_end + (off - E_END) + k * (L + off)):
            c.rect("poly", xd, -ENDCAP, xd + L, W + ENDCAP)
    c.ports["comp"].append(("comp", db.Box(0, 0, x_end, W)))
    c.diffs = list(diffs)
    c.strips = [strip[i][0] for i in range(nf + 1)]
    c.kind = kind
    c.W, c.L, c.nf = W, L, nf
    return c


# ------------------------------------------------------------------------------------------------
# wells, implants and guard rings

def expand(box, d):
    x0, y0, x1, y1 = box
    return (x0 - d, y0 - d, x1 + d, y1 + d)


def guard(c, kind, box, net, ring_w=360, gap=500, sides="lrtb"):
    """Implant, well and tap ring around a device region.

    box: (x0, y0, x1, y1) extents of the transistors' COMP and poly (bars included).
    kind 'n': N+ fill of the region, a P+ substrate tap ring tied to `net` (vss).
    kind 'p': P+ fill, an N+ well-tap ring tied to `net` (vdd), Nwell over all of it.
    The ring's COMP inner edge is `gap` outside the box; the two implants abut halfway.
    Returns the ring's outer box. Signals leave the ring on Metal2 or above (the ring is Metal1)."""
    dev_imp, tap_imp = ("nplus", "pplus") if kind == "n" else ("pplus", "nplus")
    r_in = expand(box, gap)
    r_out = expand(r_in, ring_w)
    c.rect(dev_imp, *expand(r_in, -IMP_TAP))
    x0, y0, x1, y1 = r_out
    a0, b0, a1, b1 = r_in
    parts = {"b": (x0, y0, x1, b0), "t": (x0, b1, x1, y1),
             "l": (x0, b0, a0, b1), "r": (a1, b0, x1, b1)}
    for s, (p0, q0, p1, q1) in parts.items():
        c.rect("comp", p0, q0, p1, q1)
        if s in "bt":
            c.contacts(p0, q0, p1, q1, "comp")
        else:   # keep the side contacts a contact space clear of the corner contacts
            c.contacts(p0, q0 + 200, p1, q1 - 200, "comp")
        # Metal1 over the ring, 0.06 past the contacts
        if s in "bt":
            c.rect("m1", p0 + CO_EN - CO_M1, q0 + CO_EN - CO_M1, p1 - CO_EN + CO_M1, q1 - CO_EN + CO_M1, net=net)
        else:
            c.rect("m1", p0 + CO_EN - CO_M1, q0 - 10, p1 - CO_EN + CO_M1, q1 + 10, net=net)
    # tap implant: an annulus IMP_TAP past the ring on both sides
    o = expand(r_out, IMP_TAP)
    i = expand(r_in, -IMP_TAP)
    c.rect(tap_imp, o[0], o[1], o[2], i[1])
    c.rect(tap_imp, o[0], i[3], o[2], o[3])
    c.rect(tap_imp, o[0], i[1], i[0], i[3])
    c.rect(tap_imp, i[2], i[1], o[2], i[3])
    if kind == "p":
        c.rect("nwell", *expand(r_out, max(NW_N, IMP_TAP)))
    return r_out


# ------------------------------------------------------------------------------------------------
# finger patterns and routing helpers

def pair_tags(m):
    """Common-centroid order for two devices of m fingers each with a shared source:
    ABBA repeated, plus AB when m is odd (centroids then differ by 1/(2m) of a finger pitch)."""
    return list("ABBA" * (m // 2) + ("AB" if m % 2 else ""))


def fingers(tags, src, dev):
    """Per-finger device tags -> (gate nets, diffusion nets). dev: tag -> (gate net, drain net);
    all devices share the source `src`, and neighbouring fingers share a diffusion."""
    gates = [dev[t][0] for t in tags]
    diffs = [dev[tags[0]][1]]
    for i, t in enumerate(tags):
        g, d = dev[t]
        left = diffs[-1]
        if left == src:
            diffs.append(d)
        elif left == d:
            diffs.append(src)
        else:
            raise ValueError(f"finger {i} ({t}) can't share diffusion {left}")
    return gates, diffs


def port(ports, net, layer=None, pick=0):
    """One (layer, Box) of a net from placed ports, optionally on a given layer."""
    items = [it for it in ports[net] if layer is None or it[0] == layer]
    if not items:
        raise KeyError(f"no port {net} on {layer}")
    return items[pick]


def drop(c, item, x, to="m3", net=None):
    """Via stack from a horizontal bar (layer, Box) up to `to` at x, centred on the bar.
    Returns (x, y)."""
    layer, b = item
    y = b.center().y
    half = PAD // 2
    if not (b.left + half - 30 <= x <= b.right - half + 30):
        raise ValueError(f"drop at x={x} is off the {layer} bar {b}")
    c.via(layer, to, x, y, net=net)
    return x, y


def xr(item):
    """x range of a bar."""
    return item[1].left, item[1].right


# ------------------------------------------------------------------------------------------------
# metal-finger (MOM) capacitor

def mom(lib, name, ngap, length, layers=("m1", "m2", "m3"), w=280, s=280, a="a", b="b"):
    """Interdigitated metal-finger capacitor: ngap finger-to-finger gaps (ngap + 1 fingers,
    alternating a/b), fingers `length` nm long, stacked identically on each metal layer.
    Net a's comb hangs from a spine along the top, b's from a spine along the bottom; the spines
    are tied between layers by via rows, so there are no via arrays among the fingers.
    Capacitance is close to proportional to ngap * length, so ratios come from finger counts."""
    c = lib.cell(name)
    pitch = w + s
    width = ngap * pitch + w
    sp_h = PAD                       # spine height (one via row)
    y_b0, y_b1 = 0, sp_h             # bottom spine (b)
    y_f0 = y_b1 + s                  # fingers' common span starts
    y_f1 = y_f0 + length
    y_t0, y_t1 = y_f1 + s, y_f1 + s + sp_h   # top spine (a)
    for lay_ in layers:
        c.rect(lay_, 0, y_t0, width, y_t1, net=a)
        c.rect(lay_, 0, y_b0, width, y_b1, net=b)
        for k in range(ngap + 1):
            x0 = k * pitch
            if k % 2 == 0:      # a finger: from the top spine down to just above the bottom spine
                c.rect(lay_, x0, y_f0, x0 + w, y_t0)
            else:
                c.rect(lay_, x0, y_b1, x0 + w, y_f1)
    # via rows in the spines
    for lo, hi in zip(layers, layers[1:]):
        v = VIA_OF[(lo, hi)]
        n = (width - 2 * VIA_EN - VIA) // (VIA + VIA_SP) + 1
        for y0 in (y_b0, y_t0):
            for k in range(n):
                x = VIA_EN + k * (VIA + VIA_SP)
                c.rect(v, x, y0 + VIA_EN, x + VIA, y0 + VIA_EN + VIA)
    c.size = (width, y_t1)
    return c


def mom_v(lib, name, ngap, length, layers=("m1", "m2", "m3"), w=280, s=280, a="a", b="b"):
    """Metal-finger capacitor with vertical spines: net a's spine on the left, b's on the right,
    ngap + 1 horizontal fingers between them (alternating a/b), each `length` nm of overlap.
    Both spines run the full height, so either end can be extended down to a rail.
    Magic (gf180mcuD tech) extracts 0.353 fF per gap per um of overlap for M1-M3."""
    c = lib.cell(name)
    pitch = w + s
    height = ngap * pitch + w
    sw = PAD                                  # spine width (one via column)
    x_a0, x_a1 = 0, sw
    x_f0 = x_a1 + s                           # overlap region starts
    x_f1 = x_f0 + length
    x_b0, x_b1 = x_f1 + s, x_f1 + s + sw
    for lay_ in layers:
        c.rect(lay_, x_a0, 0, x_a1, height, net=a)
        c.rect(lay_, x_b0, 0, x_b1, height, net=b)
        for k in range(ngap + 1):
            y0 = k * pitch
            if k % 2 == 0:
                c.rect(lay_, x_a1, y0, x_f1, y0 + w)
            else:
                c.rect(lay_, x_f0, y0, x_b0, y0 + w)
    for lo, hi in zip(layers, layers[1:]):
        v = VIA_OF[(lo, hi)]
        n = (height - 2 * VIA_EN - VIA) // (VIA + VIA_SP) + 1
        for x0 in (x_a0, x_b0):
            for k in range(n):
                y = VIA_EN + k * (VIA + VIA_SP)
                c.rect(v, x0 + VIA_EN, y, x0 + VIA_EN + VIA, y + VIA)
    c.size = (x_b1, height)
    c.spines = {a: (x_a0 + sw // 2), b: (x_b0 + sw // 2)}
    return c


def tap_strip(c, kind, x0, x1, y0, net, h=360):
    """Horizontal substrate (kind 'n' region -> P+ tap) or well (kind 'p' -> N+ tap) strip with
    contacts and Metal1, COMP from y0 to y0 + h. Returns the implant box (x0, y0, x1, y1)."""
    imp = "pplus" if kind == "n" else "nplus"
    c.rect("comp", x0, y0, x1, y0 + h)
    c.contacts(x0, y0, x1, y0 + h, "comp")
    c.rect("m1", x0 + CO_EN - CO_M1, y0 + CO_EN - CO_M1, x1 - CO_EN + CO_M1, y0 + h - CO_EN + CO_M1, net=net)
    box = (x0 - IMP_TAP, y0 - IMP_TAP, x1 + IMP_TAP, y0 + h + IMP_TAP)
    c.rect(imp, *box)
    return box


# ------------------------------------------------------------------------------------------------
# PDK pcells (resistors, MOS caps), from the PDK's KLayout-API pcell library

_PDK_LIB = None


def pdk_pcell(lib, cell_name, pcell, **params):
    """Instantiate a PDK pcell (gf180mcu klayout_api_cells) as a static cell in this layout and
    wrap it in a Cell. Ports are not inferred; the caller reads shapes or knows the geometry."""
    global _PDK_LIB
    import sys as _sys
    if _PDK_LIB is None:
        _sys.modules.setdefault("pya", db)
        from pathlib import Path as _P
        p = (_P.home() / ".ciel/ciel/gf180mcu/versions/e8daeda73ca8f5814dbc0b11d1d05802251a3750"
             / "gf180mcuD/libs.tech/klayout/tech/pymacros")
        _sys.path.insert(0, str(p))
        import klayout_api_cells as K
        _PDK_LIB = K.gf180mcu_klayoutapi()
    ly = lib.ly
    plib = db.Library.library_by_name("GF180MCU KLayout API Pcells") if False else _PDK_LIB
    decl = plib.layout().pcell_declaration(pcell)
    pid = plib.layout().pcell_id(pcell)
    vals = [params.get(p.name, p.default) for p in decl.get_parameters()]
    lib_cell_idx = ly.add_pcell_variant(plib, pid, vals)
    c = Cell.__new__(Cell)
    c.lib, c.name = lib, cell_name
    c.ports = defaultdict(list)
    wrapper = ly.create_cell(cell_name)
    wrapper.insert(db.CellInstArray(lib_cell_idx, db.Trans()))
    wrapper.flatten(True)
    c.c = wrapper
    lib.cells[cell_name] = c
    return c


def shapes_on(cell, layer):
    """Boxes of a layer in a (flat) cell."""
    li = cell.lib.li(layer)
    return [s.bbox() for s in cell.c.shapes(li).each()]
