"""Block layouts for the delta-sigma tile (PLAN.md §7), drawn with lay.py.

Each generator builds a cell whose devices and connectivity match a subcircuit of
sim/ngspice/dsm_net.py, so LVS can compare it against the netlist the simulations used.

Routing convention inside blocks: Metal1 inside the transistor rows; Metal2 runs horizontally
(row bars and exported nets); Metal3 runs vertically (connections between rows). An M2 wire
and an M3 wire can only meet at a deliberate via.
"""
import sys
from pathlib import Path

import klayout.db as db

from lay import (fingers, pair_tags, mos_row, guard, drop, port, expand, snap, PAD, MXW, MXS, M1W)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sim" / "ngspice"))
import dsm_net  # noqa: E402

ROW_GAP = 1200          # between transistor rows' bounding boxes
RING_GAP = 500          # device extents to the guard ring's COMP
RING_W = 360
WELL_GAP = 1600         # between an NMOS ring and a PMOS ring (outer edges)
EDGE = 1000             # exported wires stop this far outside the rings


def strip_x(row):
    """x centres of a row's diffusion contact columns (from its contact shapes)."""
    li = row.lib.li("cont")
    xs = set()
    for sh in row.c.shapes(li).each():
        b = sh.box
        if 0 <= b.bottom and b.top <= row.W:     # diffusion contacts only, not the gate bars
            xs.add(b.center().x)
    return sorted(xs)


class Placer:
    """Places rows in a cell and remembers their ports and placed bounding boxes."""

    def __init__(self, c):
        self.c = c
        self.P = {}
        self.box = {}

    def put(self, key, row, x, y, flip_x=False):
        self.P[key] = self.c.place(row, x, y, flip_x=flip_x)
        b = row.bbox()
        if flip_x:
            self.box[key] = (x - b.right, y + b.bottom, x - b.left, y + b.top)
        else:
            self.box[key] = (x + b.left, y + b.bottom, x + b.right, y + b.top)
        return self.P[key]

    def union(self, keys):
        bs = [self.box[k] for k in keys]
        return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def centred(row):
    """x offset that centres a row's bounding box on x = 0."""
    b = row.bbox()
    return -snap((b.left + b.right) / 2)


def vtrack(c, x, items, net=None, to="m3"):
    """Metal3 vertical at x joining several horizontal bars: a via stack on each bar, and the
    M3 wire between the lowest and highest drop."""
    ys = [drop(c, it, x, to, net)[1] for it in items]
    c.wire(to, x, min(ys), x, max(ys), net=net)
    return min(ys), max(ys)


def export_h(c, net, items, x0, x1, label=True):
    """Metal2 horizontal across [x0, x1] at the height of a gate strap (or bar), with a via
    stack onto each listed strap; labelled at both ends. Returns the y."""
    ys = {it[1].center().y for it in items}
    assert len(ys) == 1, (net, ys)
    y = ys.pop()
    for it in items:
        if it[0] == "m1":
            c.via("m1", "m2", it[1].center().x, y)
    c.wire("m2", x0, y, x1, y, net=net)
    if label:
        c.label("m2", net, x0 + 200, y)
        c.label("m2", net, x1 - 200, y)
    return y


def ota(lib, name, s):
    """Fully differential folded cascode, dsm_net.ota_subckt (ports inp inn outp outn vbn vbt vbp
    vcp vcn vdd vss), mirror-symmetric about x = 0 with the inp -> f1 -> outn half on the left.
    NMOS rows, bottom to top: tail MT; input pair M1/M2 (ABBA, dummy poly); MN3/MN4 (ABBA);
    MN5 | MN6. PMOS rows: MP5 | MP6; MP3/MP4 (ABBA). Every gate and output net leaves on a
    Metal2 line across the whole block, so the integrator can reach it from either side."""
    w_in, l_in, m_in = s["inp"]
    w_t, l_t, m_t = s["tail"]
    w_pt, l_pt, m_pt = s["ptop"]
    w_pc, l_pc, m_pc = s["pcas"]
    w_nc, l_nc, m_nc = s["ncas"]
    w_nb, l_nb, m_nb = s["nbot"]
    R = {}
    g, d = fingers(pair_tags(m_in), "tail", {"A": ("inp", "f1"), "B": ("inn", "f2")})
    R["in"] = mos_row(lib, f"{name}_in", "n", w_in, l_in, g, d,
                      route={"f1": ("t", "m2"), "f2": ("t", "m2"), "tail": ("b", "m1")},
                      gate_side={"inp": "t", "inn": "b"}, dummies=1)
    g, d = fingers(["A"] * m_t, "vss", {"A": ("vbt", "tail")})
    R["tail"] = mos_row(lib, f"{name}_tail", "n", w_t, l_t, g, d,
                        route={"tail": ("t", "m1"), "vss": ("b", "m1")}, gate_side={"vbt": "b"})
    g, d = fingers(pair_tags(m_nb), "vss", {"A": ("vbn", "b1"), "B": ("vbn", "b2")})
    R["nb"] = mos_row(lib, f"{name}_nb", "n", w_nb, l_nb, g, d,
                      route={"b1": ("t", "m2"), "b2": ("t", "m2"), "vss": ("b", "m1")},
                      gate_side={"vbn": "b"})
    for k, (b, o) in (("5", ("b1", "outn")), ("6", ("b2", "outp"))):
        g, d = fingers(["A"] * m_nc, b, {"A": ("vcn", o)})
        R["nc" + k] = mos_row(lib, f"{name}_nc{k}", "n", w_nc, l_nc, g, d,
                              route={o: ("t", "m1"), b: ("b", "m1")}, gate_side={"vcn": "t"})
    for k, (f, o) in (("5", ("f1", "outn")), ("6", ("f2", "outp"))):
        g, d = fingers(["A"] * m_pc, f, {"A": ("vcp", o)})
        R["pc" + k] = mos_row(lib, f"{name}_pc{k}", "p", w_pc, l_pc, g, d,
                              route={o: ("b", "m1"), f: ("t", "m1")}, gate_side={"vcp": "b"})
    g, d = fingers(pair_tags(m_pt), "vdd", {"A": ("vbp", "f1"), "B": ("vbp", "f2")})
    R["pt"] = mos_row(lib, f"{name}_pt", "p", w_pt, l_pt, g, d,
                      route={"f1": ("b", "m2"), "f2": ("b", "m2"), "vdd": ("t", "m1")},
                      gate_side={"vbp": "t"})

    c = lib.cell(name)
    pl = Placer(c)

    # --- M3 track plan for the left half (the right half mirrors).
    # f1 drops on MP5's f1 strip; outn on the MP5 outn strip farthest from it, which is also
    # MN5's outn strip; b1 on MN5's other strip, with MN5 flipped if that keeps b1 off f1.
    pc5, nc5 = R["pc5"], R["nc5"]
    f_loc = pc5.strips[pc5.diffs.index("f1")]
    o_loc = max((x for x, n in zip(pc5.strips, pc5.diffs) if n == "outn"), key=lambda x: abs(x - f_loc))
    no_loc = nc5.strips[nc5.diffs.index("outn")]
    nb_loc = nc5.strips[nc5.diffs.index("b1")]
    a = 3000
    while True:
        pc_x = -a - pc5.bbox().right               # MP5's right edge at x = -a
        x_f1, x_outn = pc_x + f_loc, pc_x + o_loc
        best = None
        for flip in (False, True):
            nc_x = x_outn + no_loc if flip else x_outn - no_loc
            x_b1 = nc_x - nb_loc if flip else nc_x + nb_loc
            if abs(x_b1 - x_f1) >= 700 and abs(x_b1 - x_outn) >= 700 and x_b1 <= -1500:
                best = (flip, nc_x, x_b1)
                break
        if best and abs(x_outn - x_f1) >= 700:
            nc_flip, nc_x, x_b1 = best
            break
        a += 500
    # tail: on the axis if both tail bars cross it, else on the TAIL row's tail strip nearest 0
    t_strips = [x + centred(R["tail"]) for x, n in zip(R["tail"].strips, R["tail"].diffs) if n == "tail"]
    x_tail = 0 if len(t_strips) > 1 else t_strips[0]

    y = 0
    def row_line(group, y):
        lo = min(R[k].bbox().bottom for k, _, _ in group)
        hi = max(R[k].bbox().top for k, _, _ in group)
        yy = y - lo
        for k, x, f in group:
            pl.put(k, R[k], x, yy, flip_x=f)
        return yy + hi + ROW_GAP

    for group in ([("tail", centred(R["tail"]), False)], [("in", centred(R["in"]), False)],
                  [("nb", centred(R["nb"]), False)],
                  [("nc5", nc_x, nc_flip), ("nc6", -nc_x, not nc_flip)]):
        y = row_line(group, y)
    nbox = pl.union(["tail", "in", "nb", "nc5", "nc6"])
    y = nbox[3] + 2 * (RING_GAP + RING_W) + WELL_GAP
    for group in ([("pc5", pc_x, False), ("pc6", -pc_x, True)], [("pt", centred(R["pt"]), False)]):
        y = row_line(group, y)
    pbox = pl.union(["pc5", "pc6", "pt"])
    # rings share one width so the block is a clean rectangle
    xl = min(nbox[0], pbox[0])
    xr_ = max(nbox[2], pbox[2])
    nring = guard(c, "n", (xl, nbox[1], xr_, nbox[3]), "vss", RING_W, RING_GAP)
    pring = guard(c, "p", (xl, pbox[1], xr_, pbox[3]), "vdd", RING_W, RING_GAP)
    X0, X1 = nring[0] - EDGE, nring[2] + EDGE
    P = pl.P

    # --- supplies: source bars run out sideways into the rings (Metal1)
    for key, net, ring in (("tail", "vss", nring), ("nb", "vss", nring), ("pt", "vdd", pring)):
        b = port(P[key], net, "m1")[1]
        c.rect("m1", ring[0] + 100, b.bottom, ring[2] - 100, b.top, net=net)

    # --- Metal3 verticals
    vtrack(c, x_tail, [port(P["tail"], "tail", "m1"), port(P["in"], "tail", "m1")], "tail")
    for sgn, f, o, b, k in ((-1, "f1", "outn", "b1", "5"), (1, "f2", "outp", "b2", "6")):
        vtrack(c, sgn * -x_f1, [port(P["in"], f, "m2"), port(P["pc" + k], f, "m1"),
                                port(P["pt"], f, "m2")], f)
        vtrack(c, sgn * -x_outn, [port(P["nc" + k], o, "m1"), port(P["pc" + k], o, "m1")], o)
        vtrack(c, sgn * -x_b1, [port(P["nb"], b, "m2"), port(P["nc" + k], b, "m1")], b)

    # --- exported nets on Metal2 lines across the block
    export_h(c, "inp", [port(P["in"], "inp", "m1")], X0, X1)
    export_h(c, "inn", [port(P["in"], "inn", "m1")], X0, X1)
    export_h(c, "vbt", [port(P["tail"], "vbt", "m1")], X0, X1)
    export_h(c, "vbn", [port(P["nb"], "vbn", "m1")], X0, X1)
    export_h(c, "vcn", [port(P["nc5"], "vcn", "m1"), port(P["nc6"], "vcn", "m1")], X0, X1)
    export_h(c, "vcp", [port(P["pc5"], "vcp", "m1"), port(P["pc6"], "vcp", "m1")], X0, X1)
    export_h(c, "vbp", [port(P["pt"], "vbp", "m1")], X0, X1)
    # outputs: Metal2 from the outn/outp verticals to the edges, halfway between the rings
    y_out = snap((nring[3] + pring[1]) / 2)
    for x in (x_outn, -x_outn):
        c.via("m2", "m3", x, y_out)
    c.wire("m2", X0, y_out, x_outn, y_out, net="outn")
    c.wire("m2", -x_outn, y_out, X1, y_out, net="outp")
    c.label("m2", "outn", X0 + 200, y_out)
    c.label("m2", "outp", X1 - 200, y_out)
    c.label("m1", "vss", (nring[0] + nring[2]) // 2, nring[1] + 180)
    c.label("m1", "vdd", (pring[0] + pring[2]) // 2, pring[3] - 180)
    c.ports["vss"].append(("m1", db.Box(nring[0], nring[1], nring[2], nring[1] + 360)))
    c.ports["vdd"].append(("m1", db.Box(pring[0], pring[3] - 360, pring[2], pring[3])))
    c.info = dict(x_f1=x_f1, x_outn=x_outn, x_b1=x_b1, nring=nring, pring=pring, y_out=y_out)
    return c


# ------------------------------------------------------------------------------------------------
# switched-capacitor integrator

from lay import (mom_v, tap_strip, um, IMP_DEV, IMP_TAP, NW_P, NW_N, VIA_EN, VIA)  # noqa: E402

SW_L = 0.28
DIODE_PITCH = 1500       # antenna diodes along the clock lines
SW_PITCH = 2400          # switch column pitch
RAIL_PITCH = 700         # Metal2 rails and clock lines
M3_PITCH = 700           # Metal3 verticals
STUB_W = 300             # Metal1 gate stubs
CAP_LEN_UM = 40.0        # finger overlap length used to size MOM caps
FF_PER_GAP_UM = 0.353    # Magic, M1-M3


def cap_gaps(c_farad, length_um=CAP_LEN_UM):
    return max(1, round(c_farad / (FF_PER_GAP_UM * 1e-15 * length_um)))


class M3Plan:
    """Keeps Metal3 verticals apart: segments (x, y0, y1) must be >= M3_PITCH apart in x
    wherever their y ranges come within 1 um."""

    def __init__(self):
        self.segs = []

    def free(self, x, y0, y1, net):
        for (x2, a, b, n2) in self.segs:
            if abs(x2 - x) < M3_PITCH and not (y1 + 1000 < a or b + 1000 < y0):
                return False
        return True

    def add(self, x, y0, y1, net):
        y0, y1 = min(y0, y1), max(y0, y1)
        if not self.free(x, y0, y1, net):
            raise ValueError(f"M3 conflict for {net} at x={x} y={y0}..{y1}")
        self.segs.append((x, y0, y1, net))


def switch_half(lib, name, switches, caps, rails, phases, plan, x0=0):
    """One half of an integrator: transmission-gate switches in columns (NMOS row, clock
    channel, PMOS row), Metal2 rails above them, MOM caps above the rails.

    switches: [(tag, a, b, phase, wn, wp)]; NMOS gate on `phase`, PMOS gate on `phase`_b.
    caps: [(tag, net_a, net_b, ngap, length_nm)] placed left to right.
    rails: rail nets bottom to top. phases: clock phases in channel order.
    Returns (cell, info) with the y of every rail and clock line."""
    c = lib.cell(name)
    info = {"rail": {}, "line": {}, "conn": {}}
    # --- rows
    nrows, prows = [], []
    for k, (tag, a, b, ph, wn, wp) in enumerate(switches):
        nrows.append(mos_row(lib, f"{name}_n{tag}", "n", wn, SW_L, [ph], [a, b], {}, {ph: "t"}))
        prows.append(mos_row(lib, f"{name}_p{tag}", "p", wp, SW_L, [ph + "_b"], [a, b], {}, {ph + "_b": "b"}))
    PN, PP = [], []
    for k, r in enumerate(nrows):
        PN.append(c.place(r, x0 + k * SW_PITCH, 0))
    n_top = max(r.bbox().top for r in nrows)
    n_bot = min(r.bbox().bottom for r in nrows)
    xr0 = x0 + min(r.bbox().left for r in nrows) - 200
    xr1 = x0 + (len(nrows) - 1) * SW_PITCH + max(r.bbox().right for r in nrows) + 200
    # N+ over the NMOS rows, P+ tap strip below them
    c.rect("nplus", xr0 - IMP_DEV, n_bot - IMP_DEV, xr1 + IMP_DEV, n_top + IMP_DEV)
    tap_y = n_bot - IMP_DEV - IMP_TAP - 360
    tap_strip(c, "n", xr0, xr1, tap_y, "vss")
    # --- clock channel
    lines = [ph for ph in phases] + [ph + "_b" for ph in phases]
    y = n_top + IMP_DEV + 600
    for ln in lines:
        info["line"][ln] = y
        y += RAIL_PITCH
    ch_top = y - RAIL_PITCH
    # --- PMOS rows: their gate straps are the lowest part of the row
    p_bot_local = min(r.bbox().bottom for r in prows)
    y_p = ch_top + 600 + IMP_DEV - p_bot_local
    for k, r in enumerate(prows):
        PP.append(c.place(r, x0 + k * SW_PITCH, y_p))
    p_top = y_p + max(r.bbox().top for r in prows)
    p_bot = y_p + p_bot_local
    c.rect("pplus", xr0 - IMP_DEV, p_bot - IMP_DEV, xr1 + IMP_DEV, p_top + IMP_DEV)
    ntap_y = p_top + IMP_DEV + IMP_TAP
    tap_strip(c, "p", xr0, xr1, ntap_y, "vdd")
    p_comp_bot = y_p
    c.rect("nwell", xr0 - NW_P - 200, p_comp_bot - NW_P - 200, xr1 + NW_P + 200, ntap_y + 360 + NW_N + 200)
    nw_top = ntap_y + 360 + NW_N + 200
    # --- rails
    y = nw_top + 900
    for rn in rails:
        info["rail"][rn] = y
        y += RAIL_PITCH
    rail_top = y - RAIL_PITCH
    conn = {rn: [] for rn in rails}
    # --- switch terminals: NMOS strip -> PMOS strip -> rail, all on one M3 vertical
    for k, (tag, a, b, ph, wn, wp) in enumerate(switches):
        nr, pr = nrows[k], prows[k]
        for net in (a, b):
            i = nr.diffs.index(net)
            x = x0 + k * SW_PITCH + nr.strips[i]
            yn = um(wn) // 2
            yp = y_p + um(wp) // 2
            yr = info["rail"][net]
            c.via("m1", "m3", x, snap(yn))
            c.via("m1", "m3", x, snap(yp))
            c.wire("m3", x, snap(yn), x, yr, net=net)
            c.via("m2", "m3", x, yr)
            plan.add(x, yn, yr, net)
            conn[net].append(x)
        # gate stubs
        gn = port(PN[k], ph, "m1")[1]
        gx = gn.center().x
        c.wire("m1", gx, gn.center().y, gx, info["line"][ph], w=STUB_W)
        c.via("m1", "m2", gx, info["line"][ph])
        gp = port(PP[k], ph + "_b", "m1")[1]
        c.wire("m1", gx, gp.center().y, gx, info["line"][ph + "_b"], w=STUB_W)
        c.via("m1", "m2", gx, info["line"][ph + "_b"])
    # --- caps above the rails
    y_cap = rail_top + 1500
    x = x0
    info["caps"] = {}
    for tag, na, nb, ngap, length in caps:
        cc = mom_v(lib, f"{name}_c{tag}", ngap, length, a=na, b=nb)
        # shift right until both spine drops are clear of every other M3 vertical
        while True:
            xa, xb = x + cc.spines[na], x + cc.spines[nb]
            if plan.free(xa, info["rail"][na], y_cap, na) and plan.free(xb, info["rail"][nb], y_cap, nb):
                break
            x += 200
        c.place(cc, x, y_cap)
        for net, xs in ((na, xa), (nb, xb)):
            yr = info["rail"][net]
            c.rect("m3", xs - PAD // 2, yr - PAD // 2, xs + PAD // 2, y_cap + 10)
            c.via("m2", "m3", xs, yr)
            plan.add(xs, yr, y_cap, net)
            conn[net].append(xs)
        info["caps"][tag] = (x, y_cap, x + cc.size[0], y_cap + cc.size[1])
        x += cc.size[0] + 1500
    info["conn"] = conn
    info["x_range"] = (min(xr0, x0), max(xr1, x - 1500))
    info["sw_x"] = (xr0, xr1)
    info["y_cap"] = y_cap
    info["rail_top"] = rail_top
    info["tap_y"] = tap_y
    info["nw_top"] = nw_top
    return c, info


def integrator(lib, name, i, ota_cell, caps_f, cc_f, ccs_f, cm_phase, vin=("vinp", "vinn"),
               out=("outp", "outn"), cap_ngap=144):
    """SC integrator i (dsm_net.integrator): two mirrored switch/cap halves around the OTA.

    Bottom to top: NMOS switches, the clock channel (continuous across), PMOS switches, Metal2
    rails (global ones continuous across), then the MOM caps in each half and the OTA in the
    middle. Metal3 tracks in the gaps beside the OTA join it to the rails, and carry its bias
    nets and supplies. caps_f = (Cs, Ci) in farads; Cdac = Cs / SPREAD."""
    p = f"i{i}"
    cs, ci = caps_f
    cdac = cs / dsm_net.SPREAD
    ref = "ph1" if cm_phase == "ph2" else "ph2"
    phases = ["ph1d", "ph2d", "dacp", "dacn", "ph1", "ph2", "rst"]
    vbn = f"{p}vbn"
    glob = ["vcm", "vrefp", "vrefn", "vbn0", vbn]

    def spec(s):
        vi, o = (vin[0], out[0]) if s == "p" else (vin[1], out[1])
        t, d, b, sm = f"{p}t{s}", f"{p}d{s}", f"{p}b{s}", f"{p}s{s}"
        mt, mb = f"{p}m{s}t", f"{p}m{s}b"
        rp, rn = ("vrefp", "vrefn") if s == "p" else ("vrefn", "vrefp")
        switches = [("S1", vi, t, "ph1d", 2, 4), ("S2", t, "vcm", "ph2d", 2, 4),
                    ("S3", d, "vcm", "ph1d", 1, 2), ("S4", d, rp, "dacp", 1, 2),
                    ("S5", d, rn, "dacn", 1, 2), ("S6", b, "vcm", "ph1", 2, 4),
                    ("S7", b, sm, "ph2", 2, 4), ("R", sm, o, "rst", 1, 2),
                    ("M1", mt, o, cm_phase, 0.5, 1), ("M2", mb, vbn, cm_phase, 0.5, 1),
                    ("M3", mt, "vcm", ref, 0.5, 1), ("M4", mb, "vbn0", ref, 0.5, 1)]
        # every cap of this integrator has cap_ngap gaps (one height); its value sets the
        # finger overlap length, so the ratios are length ratios
        G = cap_ngap
        def L_of(cf):
            return um(cf / (FF_PER_GAP_UM * 1e-15 * G))
        caps = [("s", t, b, G, L_of(cs)), ("dac", d, b, G, L_of(cdac)), ("i", sm, o, G, L_of(ci)),
                ("c", o, vbn, G, L_of(cc_f)), ("m", mt, mb, G, L_of(ccs_f))]
        rails = [vi, t, d, b, sm, o, mt, mb] + glob
        return switches, caps, rails, dict(vi=vi, o=o, sm=sm)

    halves = {}
    for s in ("p", "n"):
        sw, cp, rails, nets = spec(s)
        plan = M3Plan()
        hc, info = switch_half(lib, f"{name}_{s}", sw, cp, rails, phases, plan)
        halves[s] = (hc, info, rails, nets)
    hc_p, info, rails_p, nets_p = halves["p"]
    hx0, hx1 = info["x_range"]

    c = lib.cell(name)
    ob = ota_cell.bbox()
    ota_w2 = max(-ob.left, ob.right)
    GAP_TRACKS = 7
    gap = GAP_TRACKS * M3_PITCH + 1000
    xo_half = ota_w2 + gap                  # inner edge of each half, measured from x = 0
    xp = -xo_half - hx1                     # left half origin (its right edge at -xo_half)
    c.place(hc_p, xp, 0)
    hc_n = halves["n"][0]
    c.place(hc_n, -xp, 0, flip_x=True)      # mirrored right half
    n_lines = 2 * len(phases)
    # 2.5 um past each half: room for the Metal3 drops onto the input/output rails' ends
    X0, X1 = xp + hx0 - 2500, -xp - hx0 + 2500
    # clock lines, full width, each with an antenna diode at its left end
    for ln, y in info["line"].items():
        c.wire("m2", X0, y, X1, y, net=ln)
        c.label("m2", ln, X0 + 300, y)
    # antenna diodes in the empty middle, under the OTA (the halves' switch banks are far out)
    antenna_diodes(c, info["line"], -(n_lines * DIODE_PITCH) // 2, 0, info["tap_y"], None)
    # rails
    def half_x(s, x):                         # half-local x -> block x
        return xp + x if s == "p" else -(xp + x)
    rail_y = dict(halves["n"][1]["rail"])
    rail_y.update(info["rail"])
    extent = {}
    for s in ("p", "n"):
        _, inf, rails, nets = halves[s]
        for rn in rails:
            xs = [half_x(s, x) for x in inf["conn"][rn]]
            if rn in glob:
                continue
            lo, hi = min(xs) - 600, max(xs) + 600
            if rn in (nets["vi"], nets["o"]):          # inputs and outputs reach the outer edge
                lo, hi = (X0, hi) if s == "p" else (lo, X1)
            extent[(s, rn)] = [lo, hi]
    for rn in glob:
        c.wire("m2", X0, rail_y[rn], X1, rail_y[rn], net=rn)
        c.label("m2", rn, X0 + 300, rail_y[rn])
    # --- OTA above the rails, centred
    y_ota = info["rail_top"] + 2500 - ob.bottom
    P = c.place(ota_cell, 0, y_ota)
    oi = ota_cell.info
    # tracks: left gap for the p half, right gap mirrored. Track k sits k pitches out from the
    # OTA's line ends.
    xl_line = ob.left                         # OTA export lines end here (left)
    def track(k, side):
        return (ob.left - (k + 1) * M3_PITCH) if side == "p" else (ob.right + (k + 1) * M3_PITCH)
    def line_y(net):            # the OTA's exported line: its widest Metal2 shape of that net
        return max((b for l, b in P[net] if l == "m2"), key=lambda b: b.width()).center().y
    for s, (ota_in, ota_out) in (("p", ("inp", "outn")), ("n", ("inn", "outp"))):
        nets = halves[s][3]
        for k, (rnet, onet) in enumerate(((nets["sm"], ota_in), (nets["o"], ota_out))):
            x = track(k, s)
            yr, yo = rail_y[rnet], line_y(onet)
            ext = extent[(s, rnet)]
            if s == "p":
                ext[1] = max(ext[1], x + 300)
            else:
                ext[0] = min(ext[0], x - 300)
            c.via("m2", "m3", x, yr)
            c.via("m2", "m3", x, yo)
            c.wire("m3", x, yr, x, yo, net=rnet)
            # OTA line extension out to the track
            xe = ob.left if s == "p" else ob.right
            c.wire("m2", x, yo, xe + (500 if s == "p" else -500), yo)
    # vbn: global rail <-> OTA vbn line (left gap, track 2)
    x = track(2, "p")
    c.via("m2", "m3", x, rail_y[vbn])
    c.via("m2", "m3", x, line_y("vbn"))
    c.wire("m3", x, rail_y[vbn], x, line_y("vbn"), net=vbn)
    c.wire("m2", x, line_y("vbn"), ob.left + 500, line_y("vbn"))
    for (s, rn), (lo, hi) in extent.items():
        c.wire("m2", lo, rail_y[rn], hi, rail_y[rn], net=rn)
        # every rail is labelled: the caps are not LVS devices, so names are what tell the
        # matcher which mirrored half is which
        c.label("m2", rn, (lo + 300) if s == "p" else (hi - 300), rail_y[rn])
    # bias tracks: from the OTA lines up to the block's top edge
    y_top = max(y_ota + ob.top, max(b[3] for b in info["caps"].values())) + 3000
    bias_pads = {}
    for k, (s, net) in enumerate((("p", "vbt"), ("p", "vcn"), ("n", "vcp"), ("n", "vbp"))):
        x = track(3 + k % 2, s)
        bias_pads[net] = (x, y_top - 190)
        yo = line_y(net)
        c.via("m2", "m3", x, yo)
        c.wire("m3", x, yo, x, y_top, net=net)
        xe = ob.left if s == "p" else ob.right
        c.wire("m2", x, yo, xe + (500 if s == "p" else -500), yo)
        c.rect("m3", x - 190, y_top - 380, x + 190, y_top)
        c.label("m3", net, x, y_top - 190)
    # supplies: Metal1 tap strips run across the middle; OTA rings join them on gap tracks
    nring, pring = oi["nring"], oi["pring"]
    ntap = info["nw_top"] - 200 - NW_N - 360
    xb = xp + info["sw_x"][1] - 500          # bridges start inside each half's tap strip
    c.rect("m1", xb, info["tap_y"] + 10, -xb, info["tap_y"] + 350, net="vss")
    c.rect("m1", xb, ntap + 10, -xb, ntap + 350, net="vdd")
    for net, ring, s, k in (("vss", nring, "p", 5), ("vdd", pring, "n", 5)):
        x = track(k, s)
        yr = y_ota + ring[1] + 180 if net == "vss" else y_ota + (ring[1] + ring[3]) // 2
        edge = ring[0] if s == "p" else ring[2]
        c.rect("m1", min(x, edge) - 190, yr - 180, max(x, edge) + 190 if s == "n" else edge + 200, yr + 180)
        c.via("m1", "m3", x, yr)
        y_strip = info["tap_y"] + 180 if net == "vss" else ntap + 180
        c.via("m1", "m3", x, y_strip)
        c.wire("m3", x, y_strip, x, yr, net=net)
    c.label("m1", "vss", 0, info["tap_y"] + 180)
    c.label("m1", "vdd", 0, ntap + 180)
    c.info = dict(halves={s: halves[s][1] for s in halves}, xp=xp, y_ota=y_ota, X0=X0, X1=X1, y_top=y_top,
                  bias_pads=bias_pads, rail=rail_y, line=dict(info["line"]), tap_y=info["tap_y"], ntap=ntap)
    return c


def flat_tg_netlist(text):
    """Expand `X.. a b c cb vdd vss tg wn= wp=` lines into MOS lines and drop C/R lines
    (MOM caps are metal, not devices; the 10G DC-path resistor is simulation-only)."""
    out = []
    for line in text.splitlines():
        t = line.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0][0] in "CcRr":
            continue
        if t[0][0] in "Xx" and len(t) >= 8 and t[7] == "tg":
            name, a, b, cg, cb, vdd, vss = t[:7]
            kw = dict(x.split("=") for x in t[8:])
            wn, wp = float(kw.get("wn", 1)), float(kw.get("wp", 2))
            out.append(f"M{name}N {a} {cg} {b} {vss} nfet_03v3 W={wn}u L=0.28u")
            out.append(f"M{name}P {a} {cb} {b} {vdd} pfet_03v3 W={wp}u L=0.28u")
            continue
        out.append(line)
    return "\n".join(out)


def antenna_diodes(c, lines, x0, y0, tap_y, tap_x1):
    """One 1 um^2 N+/P-substrate diffusion per line (lines: net -> y of its Metal2 line), in a
    row starting at x0 with COMP bottoms at y0, each tied up to its line by a Metal1 strap.
    The DRC antenna rule counts the diode as 2x its area against the line's Metal2 perimeter.
    It is not an LVS device (no diode marker); a P+ tap strip from x0 to tap_x1 at tap_y keeps
    it within 20 um of a substrate tap."""
    D = 1000
    xs = []
    for k, (net, y) in enumerate(lines.items()):
        x = x0 + k * DIODE_PITCH
        c.rect("comp", x, y0, x + D, y0 + D)
        c.contacts(x, y0, x + D, y0 + D, "comp")
        c.rect("m1", x + 10, y0 + 10, x + D - 10, y0 + D - 10, net=net)
        c.wire("m1", x + D // 2, y0 + D // 2, x + D // 2, y, w=STUB_W)
        c.via("m1", "m2", x + D // 2, y)
        xs.append(x)
    c.rect("nplus", x0 - IMP_DEV, y0 - IMP_DEV, xs[-1] + D + IMP_DEV, y0 + D + IMP_DEV)
    if tap_x1 is None:
        tap_x1 = xs[-1] + D + 500
    tap_strip(c, "n", x0 - 500, tap_x1, tap_y, "vss")


# ------------------------------------------------------------------------------------------------
# generic device bank: one NMOS line, one PMOS line, every terminal to a named Metal2 rail

def netbank(lib, name, devices, rails=None, ports=(), slot_gap=900, extra_rail_gap=0, ports_right=()):
    """Small circuits (comparator, logic, bias). devices: [(name, kind, d, g, s, w, l, nf)].
    NMOS line at the bottom (source/drain bars on top, gate strap below), PMOS line on top
    (bars below, gate on top), Metal2 rails between them. Each terminal reaches its rail on a
    Metal3 vertical: drain on the leftmost strip, source on the rightmost, gate just right of
    the device (the strap runs out to it on Metal1). Bodies: NMOS to the substrate (vss tap
    strip below), PMOS to the well (vdd tap strip on top). ports are labelled at the left end."""
    c = lib.cell(name)
    plan = M3Plan()
    nets = []
    for dv in devices:
        for n in dv[2:5]:
            if n not in nets:
                nets.append(n)
    rails = list(rails or nets)
    for n in ("vss", "vdd"):
        if n not in rails:
            rails.append(n)
    cells = []
    for (dn, kind, d, g, s, w, l, nf) in devices:
        tags = ["A"] * nf
        gl, dl = fingers(tags, s, {"A": (g, d)}) if d != s else ([g] * nf, None)
        side_bars, side_g = ("t", "b") if kind == "n" else ("b", "t")
        route = {d: (side_bars, "m2"), s: (side_bars, "m2")}
        cells.append(mos_row(lib, f"{name}_{dn}", kind, w, l, gl, dl, route, {g: side_g}))
    # NMOS line
    placed = {}
    x = 0
    nrows = [(dv, cc) for dv, cc in zip(devices, cells) if dv[1] == "n"]
    prows = [(dv, cc) for dv, cc in zip(devices, cells) if dv[1] == "p"]
    n_top = max(cc.bbox().top for _, cc in nrows)
    n_bot = min(cc.bbox().bottom for _, cc in nrows)
    y_rail0 = n_top + 1500
    y = y_rail0
    rail_y = {}
    for rn in rails:
        rail_y[rn] = y
        y += RAIL_PITCH
    y_rail1 = y - RAIL_PITCH
    p_bot_local = min(cc.bbox().bottom for _, cc in prows)
    # a second well tap under the PMOS line (DF.13: every PCOMP within 20 um of a well tap)
    y_ptap2 = y_rail1 + 1500
    y_p = y_ptap2 + 360 + IMP_TAP + IMP_DEV + 300 + extra_rail_gap - p_bot_local
    conn = {rn: [] for rn in rails}

    def place_line(rows, y0, up):
        x = 0
        xs = []
        for dv, cc in rows:
            dn, kind, d, g, s, w, l, nf = dv
            bb = cc.bbox()
            while True:
                ox = x - bb.left
                xd = ox + cc.strips[0]
                xs_ = ox + cc.strips[-1]
                xg = ox + bb.right + 600
                yb = {}
                P = None
                # rail spans for the three verticals
                ok = True
                segs = []
                for net, xx in ((d, xd), (s, xs_), (g, xg)):
                    yy = rail_y[net]
                    y_dev = y0 + (bb.top if up else bb.bottom)
                    segs.append((xx, min(yy, y_dev), max(yy, y_dev), net))
                    if not plan.free(xx, min(yy, y_dev), max(yy, y_dev), net):
                        ok = False
                if ok:
                    break
                x += 200
            P = c.place(cc, ox, y0)
            placed[dn] = P
            bars = {n_: [b for l_, b in P[n_] if l_ == "m2"] for n_ in (d, s)}
            for net, xx in ((d, xd), (s, xs_)):
                bar = max(bars[net], key=lambda b: b.width())
                c.via("m2", "m3", xx, bar.center().y)
                c.wire("m3", xx, bar.center().y, xx, rail_y[net], net=net)
                c.via("m2", "m3", xx, rail_y[net])
                plan.add(xx, bar.center().y, rail_y[net], net)
                conn[net].append(xx)
            gs = [b for l_, b in P[g] if l_ == "m1"][0]
            c.rect("m1", gs.left, gs.bottom, xg + 190, gs.top)
            c.via("m1", "m3", xg, gs.center().y)
            c.wire("m3", xg, gs.center().y, xg, rail_y[g], net=g)
            c.via("m2", "m3", xg, rail_y[g])
            plan.add(xg, gs.center().y, rail_y[g], g)
            conn[g].append(xg)
            xs.append((ox + bb.left, ox + bb.right))
            x = xg + 190 + slot_gap
        return xs

    nx = place_line(nrows, 0, True)
    px = place_line(prows, y_p, False)
    x0 = min(a for a, _ in nx + px) - 300
    x1 = max(max(b for _, b in nx + px) + 1200, 0) + 1500     # last 1.5 um: the supply drops
    # implants, taps, well
    xn1 = max(b for _, b in nx) + 900
    c.rect("nplus", x0 - IMP_DEV, n_bot - IMP_DEV, xn1 + IMP_DEV, n_top + IMP_DEV)
    tap_n = n_bot - IMP_DEV - IMP_TAP - 360
    tap_strip(c, "n", x0, x1, tap_n, "vss")
    p_top = y_p + max(cc.bbox().top for _, cc in prows)
    p_bot = y_p + p_bot_local
    xp1 = max(b for _, b in px) + 900
    c.rect("pplus", x0 - IMP_DEV, p_bot - IMP_DEV, xp1 + IMP_DEV, p_top + IMP_DEV)
    tap_p = p_top + IMP_DEV + IMP_TAP
    xt = x0 - 1200
    tap_strip(c, "p", xt, x1, tap_p, "vdd")
    tap_strip(c, "p", xt, x1, y_ptap2, "vdd")
    c.wire("m1", xt + 300, y_ptap2 + 180, xt + 300, tap_p + 180, w=340)
    c.rect("nwell", xt - NW_P - 300, y_ptap2 - NW_N - 300, x1 + NW_P + 300, tap_p + 360 + NW_N + 300)
    # supply rails to the tap strips (Metal3 at the right end)
    for net, yt, xx in (("vss", tap_n + 180, x1 - 1100), ("vdd", tap_p + 180, x1 - 400)):
        c.via("m1", "m3", xx, yt)
        c.wire("m3", xx, yt, xx, rail_y[net], net=net)
        c.via("m2", "m3", xx, rail_y[net])
        plan.add(xx, yt, rail_y[net], net)
        conn[net].append(xx)
    for rn in rails:
        xs = conn[rn]
        if not xs and rn not in ports:
            continue
        lo = min(xs) - 400 if xs else x0
        hi = max(xs) + 400 if xs else x0 + 1000
        if rn in ports:
            lo = x0 - 1500
        if rn in ports_right:
            hi = x1 + 1500
        c.wire("m2", lo, rail_y[rn], hi, rail_y[rn], net=rn)
        c.label("m2", rn, lo + 300 if rn in ports else (hi - 300 if rn in ports_right else (lo + hi) // 2),
                rail_y[rn])
    c.label("m1", "vss", (x0 + x1) // 2, tap_n + 180)
    c.label("m1", "vdd", (x0 + x1) // 2, tap_p + 180)
    c.info = dict(rail_y=rail_y, x0=x0 - 1500, x1=x1 + (1500 if ports_right else 0), tap_n=tap_n,
                  tap_p=tap_p, placed=placed)
    return c


def netlist_devices(text, prefix=""):
    """MOS lines of a flat spice text -> netbank device tuples (nf from m=)."""
    out = []
    for line in text.splitlines():
        t = line.split()
        if not t or t[0][0] not in "Mm":
            continue
        name, d, g, s, b, model = t[:6]
        kw = {k.lower(): v for k, v in (x.split("=") for x in t[6:])}
        w = float(kw["w"].rstrip("uU"))
        if "e-" in kw["w"]:
            w = float(kw["w"]) * 1e6
        l = float(kw["l"].rstrip("uU"))
        m = int(float(kw.get("m", 1)))
        out.append((prefix + name, "n" if model.startswith("n") else "p", d, g, s, w, l, m))
    return out


def parse_subckts(text):
    """{name: (ports, body lines)} from spice text (no parameters)."""
    subs, cur = {}, None
    for line in text.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0].lower() == ".subckt":
            cur = t[1]
            subs[cur] = ([p for p in t[2:] if "=" not in p], [])
        elif t[0].lower() == ".ends":
            cur = None
        elif cur and not t[0].startswith("*"):
            subs[cur][1].append(line)
    return subs


def flatten(subs, lines, prefix="", nmap=None):
    """Expand X instances of known subckts into flat MOS lines (internal nets prefixed)."""
    nmap = nmap or {}
    out = []
    for line in lines:
        t = line.split()
        if t[0][0] in "Xx" and t[-1] in subs:
            ports, body = subs[t[-1]]
            args = [nmap.get(a, a) for a in t[1:1 + len(ports)]]
            sub_map = dict(zip(ports, args))
            inner = prefix + t[0][1:] + "_"
            mapped = []
            for bl in body:
                bt = bl.split()
                if bt[0][0] in "Mm":
                    nets = [sub_map.get(n, n if n in ("vdd", "vss") else inner + n) for n in bt[1:5]]
                    mapped.append(" ".join(["M" + inner + bt[0][1:]] + nets + bt[5:]))
                else:
                    mapped.append(bl)
            out += flatten(subs, mapped, inner, sub_map)
        else:
            out.append(line)
    return out


def cmpdac_netlist():
    subs = parse_subckts(dsm_net.subckts())
    top = ["XC inp inn clk q qb vdd vss comp",
           "XA1 ph2d q dacp_b vdd vss nand2", "XA2 dacp_b dacp vdd vss inv",
           "XA3 ph2d qb dacn_b vdd vss nand2", "XA4 dacn_b dacn vdd vss inv"]
    flat = flatten(subs, top)
    ports = "inp inn clk ph2d q qb dacp dacp_b dacn dacn_b vdd vss"
    return ports, flat


def cmpdac(lib, name="cmpdac"):
    ports, flat = cmpdac_netlist()
    devs = netlist_devices("\n".join(flat))
    left = [p for p in ports.split() if p not in ("inn", "vdd", "vss")]
    c = netbank(lib, name, devs, ports=left, ports_right=["inn"])
    ref = f".subckt {name} {ports}\n" + "\n".join(flat) + f"\n.ends {name}\n"
    return c, ref


def bias(lib, name="bias"):
    """Beta multiplier + mirrors (dsm_net bias subckt): a netbank of the MOSFETs, and the PDK's
    ppolyf_u_1k resistor (2 x 15.8 um, 7.9 kOhm) below it on the left: its s2 end rises on Metal3
    to the s2 rail, its other end and its substrate tap join the bank's vss tap strip."""
    from lay import pdk_pcell
    text = dsm_net.subckts()
    body = text[text.index(".subckt bias"):text.index(".ends bias")]
    devs = netlist_devices(body)
    ports = ["vbt", "vbp", "vcp", "vcn", "vbn0", "s2"]
    core = netbank(lib, f"{name}_core", devs, ports=ports)
    r = pdk_pcell(lib, f"{name}_rb", "ppolyf_u_high_Rs_resistor", l=2.0, w=15.8, volt="3.3V")
    c = lib.cell(name)
    c.place(core, 0, 0)
    ci = core.info
    rb = r.bbox()
    # resistor: right end (b) under the bank's left end, 3 um below the vss tap strip
    rx = ci["x0"] + 1500 - rb.right + 2000
    ry = ci["tap_n"] - 3000 - rb.top
    c.place(r, rx, ry)
    a_x = rx - 460                     # left terminal strip centre (s2)
    b_x = rx + 16260                   # right terminal strip centre (vss)
    t_x = rx - 1550                    # substrate tap strip centre
    ym = ry + 1000
    # s2: Metal3 from the left strip up to the s2 rail's left end
    xs = ci["x0"] + 400
    c.via("m1", "m3", a_x, ym)
    c.wire("m3", a_x, ym, a_x, ci["rail_y"]["s2"], net="s2")
    c.via("m2", "m3", a_x, ci["rail_y"]["s2"])
    c.wire("m2", a_x, ci["rail_y"]["s2"], xs, ci["rail_y"]["s2"])
    # vss: right strip straight up to the tap strip; substrate tap tied below the resistor
    c.wire("m1", b_x, ym, b_x, ci["tap_n"] + 180, w=340)
    y_low = ry + rb.bottom - 600
    c.wire("m1", t_x, ym, t_x, y_low, w=340)
    c.wire("m1", b_x, ym, b_x, y_low, w=340)
    c.wire("m1", t_x, y_low, b_x, y_low, w=340)
    ref_lines = [l for l in body.splitlines()[1:] if l.split() and l.split()[0][0] in "Mm"]
    ref = (f".subckt {name} vdd vss vbt vbp vcp vcn vbn0\n" + "\n".join(ref_lines) +
           "\nRRB s2 vss vss ppolyf_u_1k l=15.8u w=2u\n" + f".ends {name}\n")
    c.info = dict(core=ci)
    return c, ref


# ------------------------------------------------------------------------------------------------
# block entry points: (cell, LVS reference netlist)

CLK_PORTS = "ph1 ph1_b ph1d ph1d_b ph2 ph2_b ph2d ph2d_b dacp dacp_b dacn dacn_b rst rst_b"


def ota1(lib):
    return ota(lib, "ota1", dsm_net.OTA1), dsm_net.ota_subckt("ota1", dsm_net.OTA1)


def ota2(lib):
    return ota(lib, "ota2", dsm_net.OTA2), dsm_net.ota_subckt("ota2", dsm_net.OTA2)


def _int(lib, i):
    C = dsm_net.CAPS
    if i == 1:
        o, ota_ref = ota1(lib)
        args = (C["cs1"], C["ci1"]), 0.2e-12, 0.1e-12, "ph1"
        vin, out, ngap = ("vinp", "vinn"), ("outp1", "outn1"), 144
    else:
        o, ota_ref = ota2(lib)
        args = (C["cs2"], C["ci2"]), 0.05e-12, 0.025e-12, "ph2"
        vin, out, ngap = ("outp1", "outn1"), ("outp2", "outn2"), 36
    name = f"int{i}"
    c = integrator(lib, name, i, o, *args, vin=vin, out=out, cap_ngap=ngap)
    body = dsm_net.integrator(i, vin[0], vin[1], out[0], out[1], args[0][0], args[0][1], args[1],
                              args[2], f"ota{i}", args[3])
    ref = (ota_ref + f"\n.subckt {name} {vin[0]} {vin[1]} {out[0]} {out[1]} vcm vrefp vrefn vbn0 "
           f"{CLK_PORTS} vbt vbp vcp vcn vdd vss\n" + flat_tg_netlist(body) + f"\n.ends {name}\n")
    return c, ref


def int1(lib):
    return _int(lib, 1)


def int2(lib):
    return _int(lib, 2)


BLOCKS = ("ota1", "ota2", "int1", "int2", "cmpdac", "bias", "refs", "digital", "insel")


# ------------------------------------------------------------------------------------------------
# reference ladder with MOS decaps

# (left end, right end, width um): all 33.33 um long, ratios set by width, so the ends line up.
# R1 = R4 = 33.33/1.54 = 21.64 kOhm, R2 = R3 = 33.33 kOhm: 30 uA, taps 2.650 / 1.650 / 0.650 V.
LADDER_L = 33.33
LADDER = (("vdd", "vrefp", 1.54), ("vcm", "vrefp", 1.0), ("vcm", "vrefn", 1.0), ("vss", "vrefn", 1.54))
DECAP_UNIT = (26.0, 25.0)             # cap_nmos_03v3_b w x l (um): about 2.5 pF each
DECAP_UNITS = 3                       # per reference node: 8.3 pF extracted (PLAN §3.6, 1x2 tile)


def refs(lib, name="refs"):
    """VREFP / VCM / VREFN ladder (four ppolyf_u_1k from VDD, 30 uA) and DECAP_UNITS MOS caps per
    node (cap_nmos_03v3_b: gate plate on the reference, N-well plate on vss; 3.8-4.0 fF/um^2 at
    0.65-2.65 V, moscap.txt). Decap rows vrefn, vcm, vrefp from the bottom; the ladder above,
    as a serpentine whose joins are the taps. Ports: Metal2 rails at the left edge."""
    from lay import pdk_pcell
    c = lib.cell(name)
    unit = pdk_pcell(lib, f"{name}_cu", "cap_nmos_b", w=DECAP_UNIT[0], l=DECAP_UNIT[1], volt="3.3V")
    ub = unit.bbox()
    pitch_x = ub.width()                     # neighbouring units' vss side plates abut
    pitch_y = ub.height() + 1000
    rails = {}
    x_end = DECAP_UNITS * pitch_x
    for r, net in enumerate(("vrefn", "vcm", "vrefp")):
        y0 = r * pitch_y - ub.bottom
        for k in range(DECAP_UNITS):
            c.place(unit, k * pitch_x - ub.left, y0)
        yc = y0 + 9000                        # on the gate plates, clear of the plates' contacts
        for k in range(DECAP_UNITS):
            xc = k * pitch_x - ub.left + um(DECAP_UNIT[0]) // 2
            for dx in (-6000, 0, 6000):
                c.via("m1", "m2", xc + dx, yc, nx=2, ny=2)
        c.wire("m2", -6000, yc, x_end - 1500, yc, w=600, net=net)
        c.label("m2", net, -5600, yc)
        rails[net] = yc
    y_dtop = 2 * pitch_y + ub.height()
    c.rect("m1", 0, 0, 1000, y_dtop, net="vss")      # joins the rows' left vss plates
    c.label("m1", "vss", 500, y_dtop // 2)
    # ladder: identical lengths, stacked; a ends on the left, b ends on the right
    y = y_dtop + 3000
    R = []
    x0 = 9000
    for k, (a, b, w) in enumerate(LADDER):
        rc = pdk_pcell(lib, f"{name}_r{k + 1}", "ppolyf_u_high_Rs_resistor", l=w, w=LADDER_L, volt="3.3V")
        rb = rc.bbox()
        c.place(rc, x0, y - rb.bottom)
        R.append(dict(a=a, b=b, y=y - rb.bottom + um(w) // 2, y0=y, y1=y - rb.bottom + rb.top))
        y += rb.height() + 2500
    xa, xb, xt = x0 - 460, x0 + um(LADDER_L) + 460, x0 - 1550
    R = R[::-1]                                       # R[0] = R4 (bottom) ... R[3] = R1 (top)
    # substrate taps of all four (vss) on one Metal1 column, down to the decaps' vss strap
    c.wire("m1", xt, R[0]["y"], xt, R[-1]["y"], w=340, net="vss")
    c.path("m1", [(xt, R[0]["y"]), (xt, y_dtop + 1500), (500, y_dtop + 1500), (500, y_dtop - 500)], w=400)
    # R4's a end is vss: tie it to the tap column
    c.wire("m1", xa, R[0]["y"], xt, R[0]["y"], w=340)
    # joins: vrefn (R4.b-R3.b, right), vcm (R3.a-R2.a, left), vrefp (R2.b-R1.b, right)
    col = {"vrefn": xb + 1500, "vcm": xt - 2000, "vrefp": xb + 3000}
    for net, lo, hi, side in (("vrefn", 0, 1, "b"), ("vcm", 1, 2, "a"), ("vrefp", 2, 3, "b")):
        x = xb if side == "b" else xa
        c.wire("m1", x, R[lo]["y"], x, R[hi]["y"], w=340, net=net)
        ym = (R[lo]["y1"] + R[hi]["y0"]) // 2
        c.via("m1", "m2", x, ym)
        c.wire("m2", x, ym, col[net], ym)
        c.via("m2", "m3", col[net], ym)
        c.wire("m3", col[net], ym, col[net], rails[net], net=net)
        c.via("m2", "m3", col[net], rails[net])
    # R1's a end is vdd: up to a Metal3 pad above the ladder
    y_vdd = R[-1]["y1"] + 2000
    c.wire("m1", xa, R[-1]["y"], xa, y_vdd, w=340)
    c.via("m1", "m3", xa, y_vdd, nx=2, ny=2, net="vdd")
    c.label("m3", "vdd", xa, y_vdd)
    ref = [f".subckt {name} vdd vss vrefp vcm vrefn"]
    for k, (a, b, w) in enumerate(LADDER):
        ref.append(f"RL{k + 1} {a} {b} vss ppolyf_u_1k l={LADDER_L}u w={w}u")
    for net in ("vrefp", "vcm", "vrefn"):
        for k in range(DECAP_UNITS):
            # the pcell's gate is 0.88 um narrower than its w (the plate contacts), which is the
            # area LVS extracts
            ref.append(f"CD{net}{k} {net} vss cap_nmos_03v3_b l={DECAP_UNIT[1]}u "
                       f"w={DECAP_UNIT[0] - 0.88:.2f}u")
    ref.append(f".ends {name}")
    c.info = dict(rails=rails, unit=(unit.name, ub), y_vdd=y_vdd, vdd_pad=(xa, y_vdd))
    return c, "\n".join(ref) + "\n"


# ------------------------------------------------------------------------------------------------
# standard-cell row (clock generator, input/output buffers)

SC_PFX = "gf180mcu_fd_sc_mcu7t5v0__"
SC_DIR = (Path.home() / ".ciel/ciel/gf180mcu/versions/e8daeda73ca8f5814dbc0b11d1d05802251a3750"
          / "gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0")
SC_W = {"inv_1": 2.24, "inv_2": 3.36, "inv_4": 5.60, "buf_2": 4.48, "buf_4": 7.84, "nor2_1": 3.36,
        "dlyd_1": 19.04, "filltie": 1.12, "fill_1": 0.56, "fill_2": 1.12}
SC_H = 3920
# Via1 landing point (um, cell coordinates) on each pin's Metal1, and which routing band the pin
# uses ('u' above the row, 'd' below). Points sit on the widest part of each LEF pin shape, with
# >= 0.06 um line-end enclosure, and keep every two pads of a cell >= 0.28 um apart.
SC_ACCESS = {
    "inv_1": {"I": (0.8725, 1.40, "d"), "ZN": (1.43, 2.90, "u")},
    "inv_2": {"I": (1.39, 1.91, "d"), "ZN": (1.445, 3.035, "u")},
    "inv_4": {"I": (1.16, 1.945, "d"), "ZN": (2.52, 1.915, "u")},
    "buf_2": {"I": (1.18, 1.89, "d"), "Z": (3.64, 1.755, "u")},
    "buf_4": {"I": (1.385, 1.93, "d"), "Z": (4.76, 1.89, "u")},
    "nor2_1": {"A2": (0.8575, 2.90, "u"), "ZN": (1.4175, 1.00, "d"), "A1": (2.34, 1.96, "u")},
    "dlyd_1": {"I": (2.14, 1.40, "d"), "Z": (18.70, 1.96, "u")},
}
_SC_SRC = None


def std_cell(lib, cell):
    """Copy a gf180mcu_fd_sc_mcu7t5v0 cell (with its hierarchy) from the PDK GDS into lib."""
    global _SC_SRC
    name = SC_PFX + cell
    if name in lib.cells:
        return lib.cells[name]
    if _SC_SRC is None:
        _SC_SRC = db.Layout()
        _SC_SRC.read(str(SC_DIR / "gds" / "gf180mcu_fd_sc_mcu7t5v0.gds"))
    tgt = lib.ly.create_cell(name)
    tgt.copy_tree(_SC_SRC.cell(name))
    # drop the cell's own pin texts (I, ZN, ...): once the row is flattened they would name
    # the row's nets in place of its own labels
    for li in lib.ly.layer_indexes():
        sh = tgt.shapes(li)
        texts = [x for x in sh.each() if x.is_text()]
        for x in texts:
            sh.erase(x)
    from lay import Cell
    from collections import defaultdict
    c = Cell.__new__(Cell)
    c.lib, c.name, c.c, c.ports = lib, name, tgt, defaultdict(list)
    lib.cells[name] = c
    return c


def sc_spice(cells):
    """The PDK's spice subcircuits for the given cells (for LVS references)."""
    text = (SC_DIR / "spice" / "gf180mcu_fd_sc_mcu7t5v0.spice").read_text()
    out = []
    for cell in sorted(set(cells)):
        a = text.index(f".SUBCKT {SC_PFX}{cell} ")
        b = text.index(".ENDS", a)
        out.append(text[a:b + 5])
    return "\n".join(out) + "\n"


def stdrow(lib, name, insts, ports_l=(), ports_r=(), tie_every=28.0, reach=None, keepout=()):
    """One row of standard cells with Metal2 track bands above ('u' pins) and below ('d' pins).
    insts: [(inst, cell, {pin: net})] in order. Fillties at both ends and about every tie_every
    um (taps within 20 um); fill_1 cells are inserted where two pins' Metal3 drops would clash.
    Nets present in both bands are joined by a Metal3 vertical through the row. Nets in ports_l /
    ports_r get their track run to that edge and labelled. Returns (cell, spice instance lines)."""
    c = lib.cell(name)
    plan = M3Plan()
    BIG = 10 ** 7
    for xk in keepout:              # columns kept free of Metal2/3 for supply via stacks
        for dx in (-400, 0, 400):
            plan.segs.append((xk + dx, -BIG, BIG, "__keepout__"))
    pins = []                       # (net, x, y, band)
    x = 0
    since_tie = 0.0
    seq = [("TIE0", "filltie", {})]
    for it in insts:
        seq.append(it)
    seq.append(("TIE_END", "filltie", {}))
    k = 0
    lines = []
    placed_tie = 0
    while seq:
        inst, cell, conn = seq.pop(0)
        if cell != "filltie" and since_tie + SC_W[cell] > tie_every:
            seq.insert(0, (inst, cell, conn))
            inst, cell, conn = f"TIE{placed_tie + 1}", "filltie", {}
        if cell == "filltie":
            placed_tie += 1
            since_tie = 0.0
        acc = SC_ACCESS.get(cell, {})
        # shift with fill_1 until this cell's drops are clear of the previous cells'
        while True:
            segs = []
            for pin, net in conn.items():
                px, py, band = acc[pin]
                xx, yy = x + um(px), um(py)
                segs.append((xx, yy, BIG, net) if band == "u" else (xx, -BIG, yy, net))
            if all(plan.free(sx, a, b, n) for sx, a, b, n in segs):
                break
            fc = std_cell(lib, "fill_1")
            c.place(fc, x, 0)
            x += um(SC_W["fill_1"])
            since_tie += SC_W["fill_1"]
        sc = std_cell(lib, cell)
        c.place(sc, x, 0)
        for pin, net in conn.items():
            px, py, band = acc[pin]
            xx, yy = x + um(px), um(py)
            plan.add(xx, *(sorted((yy, BIG)) if band == "u" else sorted((-BIG, yy))), net)
            pins.append((net, xx, yy, band))
            # Via1 straight onto the pin's Metal1 (no Metal1 pad: it would crowd the cell's own
            # Metal1), then the usual Metal2/Metal3 pads
            c.rect("v1", xx - VIA // 2, yy - VIA // 2, xx - VIA // 2 + VIA, yy - VIA // 2 + VIA)
            c.via("m2", "m3", xx, yy)
        if cell != "filltie":
            pinlist = " ".join(conn[p] for p in _sc_pin_order(cell))
            lines.append(f"X{inst} {pinlist} vdd vdd vss vss {SC_PFX}{cell}")
        x += um(SC_W[cell])
        since_tie += SC_W[cell]
    x_end = x
    # bands: left-edge track assignment per band
    nets = sorted({p[0] for p in pins})
    both = [n for n in nets if {p[3] for p in pins if p[0] == n} == {"u", "d"}]
    span = {}
    for band in ("u", "d"):
        for n in nets:
            xs = [p[1] for p in pins if p[0] == n and p[3] == band]
            if xs:
                span[(band, n)] = [min(xs) - 500, max(xs) + 500]
    # cross-band joins: find a free x for each net present in both bands
    cross = {}
    for n in both:
        lo = min(span[("u", n)][0], span[("d", n)][0])
        hi = max(span[("u", n)][1], span[("d", n)][1])
        xx = lo + 500
        while not plan.free(xx, -BIG, BIG, n):
            xx += 100
        plan.add(xx, -BIG, BIG, n)
        cross[n] = xx
        for band in ("u", "d"):
            s0 = span[(band, n)]
            span[(band, n)] = [min(s0[0], xx - 500), max(s0[1], xx + 500)]
    for (band, n) in list(span):
        if reach and n in reach:            # run this net's track over an extra x (a pin above)
            span[(band, n)][0] = min(span[(band, n)][0], reach[n] - 1000)
            span[(band, n)][1] = max(span[(band, n)][1], reach[n] + 1000)
        if n in ports_l:
            span[(band, n)][0] = -3000
        if n in ports_r:
            span[(band, n)][1] = x_end + 3000
    track_y = {}
    for band in ("u", "d"):
        items = sorted(((s0, s1, n) for (b, n), (s0, s1) in span.items() if b == band))
        tracks = []
        for s0, s1, n in items:
            for t, end in enumerate(tracks):
                if end + MXS + 400 <= s0:
                    tracks[t] = s1
                    break
            else:
                tracks.append(s1)
                t = len(tracks) - 1
            y = (SC_H + 300 + 1200 + t * RAIL_PITCH) if band == "u" else (-300 - 1200 - t * RAIL_PITCH)
            track_y[(band, n)] = y
            c.wire("m2", s0, y, s1, y, net=n)
            if n in ports_l and s0 == -3000:
                c.label("m2", n, s0 + 300, y)
            if n in ports_r and s1 == x_end + 3000:
                c.label("m2", n, s1 - 300, y)
    for net, xx, yy, band in pins:
        yt = track_y[(band, net)]
        c.wire("m3", xx, yy, xx, yt, net=net)
        c.via("m2", "m3", xx, yt)
    for n, xx in cross.items():
        yu, yd = track_y[("u", n)], track_y[("d", n)]
        c.via("m2", "m3", xx, yu)
        c.via("m2", "m3", xx, yd)
        c.wire("m3", xx, yd, xx, yu, net=n)
    c.label("m1", "vdd", 600, SC_H)
    c.label("m1", "vss", 600, 0)
    c.info = dict(x_end=x_end, track_y=track_y, ytop=max(track_y.values()) + 500,
                  ybot=min(track_y.values()) - 500)
    # flatten the cells into the row: the PDK cells' well/substrate pins don't extract as pins,
    # so LVS compares this row flat against sc_flat()
    c.c.flatten(True)
    return c, lines


def sc_flat(lines):
    """Expand standard-cell instance lines into transistor lines (from the PDK spice)."""
    text = (SC_DIR / "spice" / "gf180mcu_fd_sc_mcu7t5v0.spice").read_text()
    out = []
    for line in lines:
        t = line.split()
        inst, cell = t[0][1:], t[-1]
        a = text.index(f".SUBCKT {cell} ")
        body = text[a:text.index(".ENDS", a)].splitlines()
        ports = body[0].split()[2:]
        m = dict(zip(ports, t[1:-1]))
        for bl in body[1:]:
            bt = bl.split()
            if not bt or bt[0].startswith("*"):
                continue
            nets = [m.get(n, f"{inst}_{n}") for n in bt[1:5]]
            out.append(" ".join([f"M{inst}_{bt[0]}"] + nets + bt[5:]))
    return out


def _sc_pin_order(cell):
    text = (SC_DIR / "spice" / "gf180mcu_fd_sc_mcu7t5v0.spice").read_text()
    a = text.index(f".SUBCKT {SC_PFX}{cell} ")
    head = text[a:text.index("\n", a)].split()[2:]
    return [p for p in head if p not in ("VDD", "VNW", "VPW", "VSS")]


def digital_insts():
    """The clock generator (dsm_net.clkgen_subckt, same cells and nets) plus the I/O buffers:
    DOUT = buf(q), CLK_OUT = buf(ph1), rst = inv(rst_n), rst_b = buf(rst_n), sel = buf(ui0),
    sel_b = inv(ui0). Instance order is the row order."""
    d0, d1 = dsm_net.CLK_DLY
    out = [("I0", "inv_2", {"I": "clk", "ZN": "clkb"}),
           ("N1", "nor2_1", {"A1": "clk", "A2": "ph2d", "ZN": "n1"})]
    def chain(tag, cells, a, b):
        nodes = [a] + [f"{tag}{j}" for j in range(len(cells) - 1)] + [b]
        return [(f"{tag}{j}", cell, {"I": nodes[j], "Z": nodes[j + 1]}) for j, cell in enumerate(cells)]
    for k, n in (("1", "n1"), ("2", "n2")):
        if k == "2":
            out.append(("N2", "nor2_1", {"A1": "clkb", "A2": "ph1d", "ZN": "n2"}))
        out += chain(f"D{k}a", d0, n, f"a{k}")
        out += [(f"B{k}a", "buf_4", {"I": f"a{k}", "Z": f"ph{k}"}), (f"V{k}a", "inv_4", {"I": f"a{k}", "ZN": f"ph{k}_b"})]
        out += chain(f"D{k}b", d1, f"a{k}", f"b{k}")
        out += [(f"B{k}b", "buf_4", {"I": f"b{k}", "Z": f"ph{k}d"}), (f"V{k}b", "inv_4", {"I": f"b{k}", "ZN": f"ph{k}d_b"})]
    out += [("OD", "buf_4", {"I": "q", "Z": "dout"}), ("OC", "buf_4", {"I": "ph1", "Z": "clkout"}),
            ("R1", "inv_2", {"I": "rst_n", "ZN": "rst"}), ("R2", "buf_2", {"I": "rst_n", "Z": "rst_b"})]
    return out


DIG_PORTS = ["clk", "rst_n", "q", "dout", "clkout", "ph1", "ph1_b", "ph1d", "ph1d_b", "ph2",
             "ph2_b", "ph2d", "ph2d_b", "rst", "rst_b"]


def digital(lib, name="digital", reach=None, keepout=()):
    """reach: {net: x in block coordinates} for nets that must also reach a pin above the row;
    keepout: x (block coordinates) of supply stripes that need a clear column for a via stack."""
    insts = digital_insts()
    c, lines = stdrow(lib, name, insts, ports_l=[p for p in DIG_PORTS if not (reach and p in reach)],
                      reach=reach, keepout=keepout)
    ref = (f".subckt {name} " + " ".join(DIG_PORTS) + " vdd vss\n" +
           "\n".join(sc_flat(lines)) + f"\n.ends {name}\n")
    return c, ref


def insel_netlist():
    """IN_SEL (ui_in[0]): 0 connects ua[0]/ua[1] to the integrator inputs, 1 shorts both inputs to
    VCM (idle-channel test with no analog pins). TGs sized like S1 (2/4 um); two 3.3 V inverters
    make sel_b and sel next to the switches, so only ui0 crosses the die."""
    lines = []
    for side, pad in (("p", "ua0"), ("n", "ua1")):
        v = f"vin{side}"
        lines += [f"MA{side}N {v} sel_b {pad} vss nfet_03v3 W=2u L=0.28u",
                  f"MA{side}P {v} sel {pad} vdd pfet_03v3 W=4u L=0.28u",
                  f"MB{side}N {v} sel vcm vss nfet_03v3 W=2u L=0.28u",
                  f"MB{side}P {v} sel_b vcm vdd pfet_03v3 W=4u L=0.28u"]
    lines += ["MI1N sel_b ui0 vss vss nfet_03v3 W=1u L=0.28u", "MI1P sel_b ui0 vdd vdd pfet_03v3 W=2u L=0.28u",
              "MI2N sel sel_b vss vss nfet_03v3 W=1u L=0.28u", "MI2P sel sel_b vdd vdd pfet_03v3 W=2u L=0.28u"]
    return lines


def insel(lib, name="insel"):
    lines = insel_netlist()
    c = netbank(lib, name, netlist_devices("\n".join(lines)), ports=["vinp", "vinn", "vcm", "ua1"],
                ports_right=["ua0", "ui0"])
    ref = f".subckt {name} ua0 ua1 vinp vinn vcm ui0 vdd vss\n" + "\n".join(lines) + f"\n.ends {name}\n"
    return c, ref
