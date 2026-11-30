"""Top level of tt_um_robertliu4_dsm on the Tiny Tapeout GF180 1x2 analog tile (PLAN.md §7).

Places the blocks from blocks.py, routes between them, draws the VDPWR/VGND Metal4 stripes and
the template pins, and writes gds/ and lef/. Run:  ../.venv/bin/python top.py [--check]

Floorplan (um, 346.64 x 325.36):
  left column   int1 (bottom), int2 above it, the comparator above that
  right column  IN_SEL switches by ua[0]/ua[1], the reference ladder + decaps, bias
  top edge      the standard-cell row (clock generator, I/O buffers), under the digital pins
  x 1.5..12     Metal3 channel: clock phases, rst, DAC controls, q
  x 242.5..249  Metal3 gap: vcm, vrefp, vrefn, vbn0 and the OTA bias nets
Routing: Metal2 horizontal, Metal3 vertical, Metal4 for the stripes, pins and pin stubs.
"""
import importlib.util
import sys
from pathlib import Path

import klayout.db as db

import blocks
from lay import Lib, um, snap, PAD

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TOP = "tt_um_robertliu4_dsm"
_spec = importlib.util.spec_from_file_location("mdg", HERE / "make_dummy_gds.py")
mdg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mdg)
W_DIE, H_DIE, PINS = mdg.parse_def(HERE / "tt_analog_1x2.def")


def pin_x(name):
    r = PINS[name]["rect"]
    return um((r[0] + r[2]) / 2)


STRIPE_W = um(2.0)
STRIPE_Y = (um(5.0), um(320.36))
STRIPES = [("VGND", um(117.0)), ("VDPWR", um(137.0)), ("VGND", um(299.0)), ("VDPWR", um(307.0))]


class Placed:
    def __init__(self, top, cell, x, y, ref=None):
        """Place cell with its bounding box's lower-left corner at (x, y) nm."""
        b = cell.bbox()
        self.dx, self.dy = x - b.left, y - b.bottom
        self.cell, self.ref = cell, ref
        self.ports = top.place(cell, self.dx, self.dy)
        self.box = (x, y, x + b.width(), y + b.height())

    def at(self, x, y):
        return x + self.dx, y + self.dy


def build():
    lib = Lib()
    top = lib.cell(TOP)
    B = {}
    int1, ref1 = blocks.int1(lib)
    B["int1"] = Placed(top, int1, um(14.0), um(6.0), ref1)
    int2, ref2 = blocks.int2(lib)
    xc = (B["int1"].box[0] + B["int1"].box[2]) // 2
    B["int2"] = Placed(top, int2, xc - int2.bbox().width() // 2, um(128.0), ref2)
    cmp_, refc = blocks.cmpdac(lib)
    B["cmpdac"] = Placed(top, cmp_, um(105.0), um(223.6), refc)
    ins, refi = blocks.insel(lib)
    B["insel"] = Placed(top, ins, um(287.0), um(8.0), refi)
    rf, refr = blocks.refs(lib)
    B["refs"] = Placed(top, rf, um(250.0), um(36.0), refr)
    bi, refb = blocks.bias(lib)
    B["bias"] = Placed(top, bi, um(250.0), um(150.0), refb)
    X_DIG = um(16.0)
    reach = {n: pin_x(p) - X_DIG for n, p in (("clk", "clk"), ("rst_n", "rst_n"),
                                               ("dout", "uo_out[0]"), ("clkout", "uo_out[1]"))}
    keep = [x + STRIPE_W // 2 - X_DIG for _, x in STRIPES]
    dg, refd = blocks.digital(lib, reach=reach, keepout=keep)
    db_ = dg.bbox()
    # the row's cells start at block x = 0: put that at X_DIG, top of the block at 321.5 um
    B["digital"] = Placed(top, dg, X_DIG + db_.left, um(321.5) - db_.height(), refd)
    return lib, top, B


# ------------------------------------------------------------------------------------------------
# routing helpers

def vbus(top, net, x, taps, w=None):
    """Metal3 vertical at x; each tap (y, x_to) gets a via2 at (x, y) and a Metal2 run to x_to."""
    ys = [y for y, _ in taps]
    top.wire("m3", x, min(ys), x, max(ys), net=net)
    for y, x_to in taps:
        top.via("m2", "m3", x, y)
        if x_to is not None and abs(x_to - x) > 200:
            top.wire("m2", x, y, x_to, y)


def drop3(top, x, y0, y1, net=None):
    """Metal3 vertical between two Metal2 points, with via2 at both ends."""
    top.via("m2", "m3", x, y0)
    top.via("m2", "m3", x, y1)
    top.wire("m3", x, y0, x, y1, net=net)


CLOCKS = ["ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b", "rst", "rst_b",
          "dacp", "dacp_b", "dacn", "dacn_b"]
CMP_PORT = {"ph1": "clk", "ph2d": "ph2d", "dacp": "dacp", "dacp_b": "dacp_b", "dacn": "dacn",
            "dacn_b": "dacn_b", "q": "q"}


def route(top, B):
    I1, I2, C, S, R, BI, D = (B[k] for k in ("int1", "int2", "cmpdac", "insel", "refs", "bias", "digital"))
    i1, i2 = I1.cell.info, I2.cell.info
    ci, si, ri, di = C.cell.info, S.cell.info, R.cell.info, D.cell.info
    bci = BI.cell.info["core"]

    def iy(P, y):
        return P.at(0, y)[1]

    def ix(P, x):
        return P.at(x, 0)[0]
    # ---- clock channel (x 2.0 .. 11.8 um)
    for k, net in enumerate(CLOCKS + ["q"]):
        x = um(2.0) + k * 700
        taps = []
        for P, info in ((I1, i1), (I2, i2)):
            if net in info["line"]:
                taps.append((iy(P, info["line"][net]), ix(P, info["X0"]) + 300))
        if net in CMP_PORT:
            taps.append((iy(C, ci["rail_y"][CMP_PORT[net]]), ix(C, ci["x0"]) + 300))
        band = "d" if ("d", net) in di["track_y"] else "u"
        if (band, net) in di["track_y"]:
            taps.append((iy(D, di["track_y"][(band, net)]), ix(D, -3000) + 300))
        vbus(top, net, x, taps)
    # ---- integrator chain through the channels between blocks
    yA = [I1.box[3] + 600 + k * 700 for k in range(6)]          # channel above int1
    yB = [I2.box[3] + 600 + k * 700 for k in range(6)]          # channel above int2
    x1L, x1R = ix(I1, i1["X0"]), ix(I1, i1["X1"])
    x2L, x2R = ix(I2, i2["X0"]), ix(I2, i2["X1"])
    r1, r2 = i1["rail"], i2["rail"]
    # outp1: int1 left margin -> channel A -> int2 left margin
    drop3(top, x1L + 1500, iy(I1, r1["outp1"]), yA[0], "outp1")
    top.wire("m2", x1L + 1500, yA[0], x2L + 1500, yA[0])
    drop3(top, x2L + 1500, yA[0], iy(I2, r2["outp1"]), "outp1")
    drop3(top, x1R - 1500, iy(I1, r1["outn1"]), yA[1], "outn1")
    top.wire("m2", x1R - 1500, yA[1], x2R - 1500, yA[1])
    drop3(top, x2R - 1500, yA[1], iy(I2, r2["outn1"]), "outn1")
    # outp2 / outn2: int2 margins -> channel B -> comparator inputs (inp left end, inn right end)
    xcl, xcr = ix(C, ci["x0"]) + 300, ix(C, ci["x1"]) - 300
    drop3(top, x2L + 1500, iy(I2, r2["outp2"]), yB[0], "outp2")
    top.wire("m2", x2L + 1500, yB[0], xcl, yB[0])
    drop3(top, xcl, yB[0], iy(C, ci["rail_y"]["inp"]), "outp2")
    drop3(top, x2R - 1500, iy(I2, r2["outn2"]), yB[1], "outn2")
    top.wire("m2", x2R - 1500, yB[1], xcr, yB[1])
    drop3(top, xcr, yB[1], iy(C, ci["rail_y"]["inn"]), "outn2")
    # ---- right gap (x 242.6 ..): references, vbn0 and the OTA bias nets
    gap = {n: um(242.6) + k * 700 for k, n in enumerate(("vcm", "vrefp", "vrefn", "vbn0", "vbt", "vcn", "vcp", "vbp"))}
    bias_x = ix(BI, bci["x0"]) + 300
    for n in ("vcm", "vrefp", "vrefn", "vbn0"):
        taps = [(iy(I1, r1[n]), x1R - 300), (iy(I2, r2[n]), x2R - 300)]
        if n in ri["rails"]:
            taps.append((iy(R, ri["rails"][n]), ix(R, -6000) + 300))
        if n == "vbn0":
            taps.append((iy(BI, bci["rail_y"][n]), bias_x))
        if n == "vcm":
            taps.append((iy(S, si["rail_y"]["vcm"]), ix(S, si["x0"]) + 300))
        vbus(top, n, gap[n], taps)
    for k, n in enumerate(("vbt", "vcn", "vcp", "vbp")):
        taps = [(iy(BI, bci["rail_y"][n]), bias_x)]
        for P, info, ych in ((I1, i1, yA[2 + k]), (I2, i2, yB[2 + k])):
            px, py = P.at(*info["bias_pads"][n])
            top.wire("m3", px, py, px, ych, net=n)
            top.via("m2", "m3", px, ych)
            taps.append((ych, px))
        vbus(top, n, gap[n], taps)
    # ---- inputs: IN_SEL outputs to int1's input rails along the bottom (Metal2 at y 2.5 / 3.2)
    for n, yb, xr, xo in (("vinp", um(2.5), x1L + 500, 300), ("vinn", um(3.2), x1R - 500, 1100)):
        xs = ix(S, si["x0"]) + xo
        drop3(top, xs, yb, iy(S, si["rail_y"][n]), n)
        top.wire("m2", xs, yb, xr, yb)
        drop3(top, xr, yb, iy(I1, r1[n]), n)
    return dict(yA=yA, yB=yB, gap=gap)


# ------------------------------------------------------------------------------------------------
# power, pins, LEF, LVS reference

def occupancy(top, layer):
    return db.Region(top.c.begin_shapes_rec(top.lib.li(layer))).merged()


def power(top, B):
    """Stripes, and a via stack (M1 -> M4, two cuts per level) wherever a stripe crosses one of
    the blocks' supply strips and Metal2/Metal3 are free around the stack."""
    for net, x in STRIPES:
        top.rect("m4", x, STRIPE_Y[0], x + STRIPE_W, STRIPE_Y[1], net=net)
    occ = {l: occupancy(top, l) for l in ("m2", "m3")}
    strips = []                                   # (net, y centre, x0, x1) in top coordinates
    for k in ("int1", "int2"):
        P, info = B[k], B[k].cell.info
        for net, y in (("vss", info["tap_y"] + 180), ("vdd", info["ntap"] + 180)):
            strips.append((net, P.at(0, y)[1], P.box[0], P.box[2]))
    for k in ("cmpdac", "insel"):
        P, info = B[k], B[k].cell.info
        strips += [("vss", P.at(0, info["tap_n"] + 180)[1], P.box[0], P.box[2]),
                   ("vdd", P.at(0, info["tap_p"] + 180)[1], P.box[0], P.box[2])]
    P, info = B["bias"], B["bias"].cell.info["core"]
    strips += [("vss", P.at(0, info["tap_n"] + 180)[1], P.box[0], P.box[2]),
               ("vdd", P.at(0, info["tap_p"] + 180)[1], P.box[0], P.box[2])]
    P = B["digital"]
    strips += [("vss", P.at(0, 0)[1], P.box[0], P.box[2]), ("vdd", P.at(0, 3920)[1], P.box[0], P.box[2])]
    P = B["refs"]
    strips.append(("vss", P.at(0, 500)[1], P.box[0], P.box[2]))
    placed = []
    for net, yc, a, b in strips:
        want = "VGND" if net == "vss" else "VDPWR"
        for sn, x in STRIPES:
            xc = x + STRIPE_W // 2
            if sn != want or not (a + 2000 < xc < b - 2000):
                continue
            win = db.Region(db.Box(xc - 450 - 300, yc - 190 - 300, xc + 450 + 300, yc + 190 + 300))
            if any(not (occ[l] & win).is_empty() for l in ("m2", "m3")):
                placed.append((net, xc, yc, "blocked"))
                continue
            for dx in (-260, 260):
                for v in ("v1", "v2", "v3"):
                    top.rect(v, xc + dx - 130, yc - 130, xc + dx + 130, yc + 130)
            for l in ("m2", "m3"):
                top.rect(l, xc - 450, yc - 190, xc + 450, yc + 190)
            placed.append((net, xc, yc, "ok"))
    # refs: its only vdd point is the ladder's top pad; run it on Metal3 to the right VDPWR stripe
    R = B["refs"]
    xa, ya = R.at(R.cell.info["vdd_pad"][0], R.cell.info["y_vdd"])
    xs = STRIPES[3][1] + STRIPE_W // 2
    # on Metal2: Metal3 here would cross the ladder's vrefp/vrefn columns
    top.wire("m2", xa, ya, xs, ya, w=600)
    for dx in (-260, 260):
        for v in ("v2", "v3"):
            top.rect(v, xs + dx - 130, ya - 130, xs + dx + 130, ya + 130)
    for l in ("m2", "m3"):
        top.rect(l, xs - 450, ya - 300, xs + 450, ya + 300)
    return placed


def pins(top, B):
    """Template pins (Metal4 + Metal4 label + text, all in the top cell) and the stubs from the
    used ones into the design."""
    for name, p in PINS.items():
        r = [um(v) for v in p["rect"]]
        top.rect("m4", *r)
        top.rect("m4l", *r)
        top.label("m4", name, (r[0] + r[2]) // 2, (r[1] + r[3]) // 2)
    for net, x in STRIPES:
        top.rect("m4l", x, STRIPE_Y[0], x + STRIPE_W, STRIPE_Y[1])
        top.label("m4", net, x + STRIPE_W // 2, STRIPE_Y[1] - 2000)
    S, D = B["insel"], B["digital"]
    si, di = S.cell.info, D.cell.info

    def stub(pin, y_to, w=um(0.6)):
        """Metal4 from the pin's edge to y_to, then a via stack down to Metal2 at y_to."""
        r = [um(v) for v in PINS[pin]["rect"]]
        x = (r[0] + r[2]) // 2
        y_from = r[3] if r[1] < um(H_DIE) / 2 else r[1]
        top.wire("m4", x, y_from, x, y_to, w=w)
        top.via("m2", "m4", x, y_to)
        return x
    # analog inputs: the IN_SEL rails run out to the pin x, then up the Metal4 stub
    for pin, net in (("ua[0]", "ua0"), ("ua[1]", "ua1")):
        y = S.at(0, si["rail_y"][net])[1]
        r = [um(v) for v in PINS[pin]["rect"]]
        x = (r[0] + r[2]) // 2
        xe = S.at(si["x1"], 0)[0] - 300 if net == "ua0" else S.at(si["x0"], 0)[0] + 300
        top.wire("m2", min(x, xe), y, max(x, xe), y)
        stub(pin, y, w=um(1.0))
    # ui0: down to just above IN_SEL, then over to the free end of its ui0 rail (past the last
    # device and the supply drops) and down on Metal3
    y_ab = S.box[3] + um(1.0)
    xr = S.at(si["x1"] - 700, 0)[0]
    x = stub("ui_in[0]", y_ab)
    top.wire("m2", x, y_ab, xr, y_ab)
    drop3(top, xr, y_ab, S.at(0, si["rail_y"]["ui0"])[1], "ui0")
    # digital pins: the std row's tracks already reach these x's
    for pin, net in (("clk", "clk"), ("rst_n", "rst_n"), ("uo_out[0]", "dout"), ("uo_out[1]", "clkout")):
        band = "u" if ("u", net) in di["track_y"] else "d"
        stub(pin, D.at(0, di["track_y"][(band, net)])[1])


def write_lef(path):
    out = ["VERSION 5.7 ;", "  NOWIREEXTENSIONATPIN ON ;", '  DIVIDERCHAR "/" ;', '  BUSBITCHARS "[]" ;',
           f"MACRO {TOP}", "  CLASS BLOCK ;", f"  FOREIGN {TOP} ;", "  ORIGIN 0.000 0.000 ;",
           f"  SIZE {W_DIE:.3f} BY {H_DIE:.3f} ;"]
    for name, p in PINS.items():
        r = p["rect"]
        out += [f"  PIN {name}", f"    DIRECTION {p['direction']} ;", f"    USE {p['use']} ;",
                "    PORT", "      LAYER Metal4 ;", f"        RECT {r[0]:.3f} {r[1]:.3f} {r[2]:.3f} {r[3]:.3f} ;",
                "    END", f"  END {name}"]
    for net, use in (("VDPWR", "POWER"), ("VGND", "GROUND")):
        out += [f"  PIN {net}", "    DIRECTION INOUT ;", f"    USE {use} ;", "    PORT", "      LAYER Metal4 ;"]
        for n, x in STRIPES:
            if n == net:
                out.append(f"        RECT {x / 1000:.3f} {STRIPE_Y[0] / 1000:.3f} {(x + STRIPE_W) / 1000:.3f} "
                           f"{STRIPE_Y[1] / 1000:.3f} ;")
        out += ["    END", f"  END {net}"]
    # black box, as the dummy that passed the precheck: M1-M3 fully blocked, M4 blocked except
    # the stripes and the pin bands at the top and bottom edges
    out += ["  OBS"] + [f"      LAYER {m} ;\n        RECT 0.000 0.000 {W_DIE:.3f} {H_DIE:.3f} ;"
                        for m in ("Metal1", "Metal2", "Metal3")] + ["      LAYER Metal4 ;"]
    edges = [0.0]
    for _, x in sorted(STRIPES, key=lambda t: t[1]):
        edges += [x / 1000 - 0.3, (x + STRIPE_W) / 1000 + 0.3]
    edges.append(W_DIE)
    for x1, x2 in zip(edges[::2], edges[1::2]):
        out.append(f"        RECT {x1:.3f} 1.500 {x2:.3f} {H_DIE - 1.5:.3f} ;")
    out += ["  END", f"END {TOP}", "END LIBRARY"]
    Path(path).write_text("\n".join(out) + "\n")


def reference(B):
    """Full-chip LVS reference: each block's subcircuit plus the top-level connections."""
    subs = "\n".join(P.ref for P in B.values())
    clk = blocks.CLK_PORTS                    # the integrators' own port order
    top = f""".subckt {TOP} ua[0] ua[1] ui_in[0] clk rst_n uo_out[0] uo_out[1] VDPWR VGND
XI1 vinp vinn outp1 outn1 vcm vrefp vrefn vbn0 {clk} vbt vbp vcp vcn VDPWR VGND int1
XI2 outp1 outn1 outp2 outn2 vcm vrefp vrefn vbn0 {clk} vbt vbp vcp vcn VDPWR VGND int2
XC outp2 outn2 ph1 ph2d q qb dacp dacp_b dacn dacn_b VDPWR VGND cmpdac
XS ua[0] ua[1] vinp vinn vcm ui_in[0] VDPWR VGND insel
XR VDPWR VGND vrefp vcm vrefn refs
XB VDPWR VGND vbt vbp vcp vcn vbn0 bias
XD clk rst_n q uo_out[0] uo_out[1] ph1 ph1_b ph1d ph1d_b ph2 ph2_b ph2d ph2d_b rst rst_b VDPWR VGND digital
.ends {TOP}
"""
    return subs + "\n" + top


if __name__ == "__main__":
    lib, top, B = build()
    for k, p in B.items():
        print(f"{k:8s} x {p.box[0]/1000:7.2f}..{p.box[2]/1000:7.2f}  y {p.box[1]/1000:7.2f}..{p.box[3]/1000:7.2f}")
    route(top, B)
    pw = power(top, B)
    print("power stacks:", sum(1 for p in pw if p[3] == "ok"), "placed,", [p[:3] for p in pw if p[3] != "ok"], "blocked")
    pins(top, B)
    top.rect("pr_bndry", 0, 0, um(W_DIE), um(H_DIE))
    (HERE / "out" / f"{TOP}.spice").write_text(reference(B))
    write_lef(HERE / "out" / f"{TOP}.lef")
    gds = lib.write(HERE / "out" / f"{TOP}.gds", top)
    import render
    render.render(gds, TOP, HERE / "out" / "top.png", 1400)
    if "--release" in sys.argv:          # what the Tiny Tapeout action submits
        import shutil
        shutil.copy(gds, REPO / "gds" / f"{TOP}.gds")
        shutil.copy(HERE / "out" / f"{TOP}.lef", REPO / "lef" / f"{TOP}.lef")
        print("wrote gds/ and lef/")
    if "--check" in sys.argv:
        import verify
        verify.drc(gds, TOP)
        ok, _ = verify.lvs(gds, TOP, HERE / "out" / f"{TOP}.spice", sub="VGND")
        print("LVS", "CLEAN" if ok else "FAILED")
