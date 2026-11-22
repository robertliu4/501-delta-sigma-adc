"""Generate the xschem schematics of the modulator, render them, and check them against dsm_net.py.

    ../.venv/bin/python make_schematics.py          # write *.sym/*.sch, png/*.png, and run the check

The sheets are built from the same sizes and capacitor values as sim/ngspice/dsm_net.py (the
netlist behind sim/results/modulator*.txt). The check flattens both the schematics (connectivity
extracted from the drawn wires, pins and labels) and the simulated deck. It then requires the
same set of devices with the same W/L/m or value, and a consistent one-to-one net mapping.
That's an LVS of schematic vs simulation.

Open in xschem (once IIC-OSIC-TOOLS is installed):  cd xschem && xschem --rcfile xschemrc dsm_core.sch
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "sim" / "ngspice"))
import xsch                       # noqa: E402
from xsch import Sch, write_symbol  # noqa: E402
import dsm_net                    # noqa: E402

LIB = xsch.Lib()
NF, PF = "symbols/nfet3_03v3.sym", "symbols/pfet3_03v3.sym"
SC = dsm_net.SC
T = "T {{{}}} {} {} {} {} {} {} {{}}"


def fmt_w(w):
    return f"{w:.6g}u"


def mos(s, ref, kind, x, y, wlm, nets, flip=0, w_scale=1.0):
    w, l, m = wlm
    return s.inst(ref, NF if kind == "n" else PF, x, y, nets=nets, flip=flip,
                  W=fmt_w(w * w_scale), L=f"{l:g}u", nf=1, m=m, body="vss" if kind == "n" else "vdd",
                  model="nfet_03v3" if kind == "n" else "pfet_03v3", spiceprefix="X")


# ============================================================================ symbols
def gen_symbols():
    # net labels and ports (pin at the origin)
    write_symbol("dsm_lab", "label", [("p", 0, 0, "inout")], ["L 4 0 0 3 -3 {}", "L 4 0 0 3 3 {}"],
                 [T.format("@lab", 4, -4, 2, 1, 0.22, 0.22)], fmt="*.alias @lab", template="name=l1 lab=xxx")
    write_symbol("dsm_lab_b", "label", [("p", 0, 0, "inout")], ["L 4 0 0 3 -3 {}", "L 4 0 0 -3 -3 {}"],
                 [T.format("@lab", 4, 4, 0, 0, 0.22, 0.22)], fmt="*.alias @lab", template="name=l1 lab=xxx")
    port = ["P 4 6 0 0 8 -6 34 -6 34 6 8 6 0 0 {}"]
    write_symbol("dsm_ipin", "ipin", [("p", 0, 0, "out")], port, [T.format("@lab", 38, -6, 0, 0, 0.24, 0.24)],
                 fmt="*.ipin @lab", template="name=p1 lab=xxx")
    write_symbol("dsm_opin", "opin", [("p", 0, 0, "in")], ["P 4 6 0 -6 26 -6 34 0 26 6 0 6 0 -6 {}"],
                 [T.format("@lab", 38, -6, 0, 0, 0.24, 0.24)], fmt="*.opin @lab", template="name=p1 lab=xxx")
    write_symbol("dsm_iopin", "iopin", [("p", 0, 0, "inout")], ["P 4 7 0 0 8 -6 26 -6 34 0 26 6 8 6 0 0 {}"],
                 [T.format("@lab", 38, -6, 0, 0, 0.24, 0.24)], fmt="*.iopin @lab", template="name=p1 lab=xxx")
    # ideal capacitor and resistor (pins at +-30, symmetric, so rot 1 is safe)
    write_symbol("dsm_cap", "capacitor", [("p", 0, -30, "inout"), ("m", 0, 30, "inout")],
                 ["L 4 0 -30 0 -5 {}", "L 4 0 5 0 30 {}", "L 4 -12 -5 12 -5 {}", "L 4 -12 5 12 5 {}"],
                 [T.format("@name", 15, -16, 0, 0, 0.2, 0.2), T.format("@value", 15, 1, 0, 0, 0.2, 0.2)],
                 fmt="@name @pinlist @value", template="name=C1 value=1p")
    zz = [-20, -14, -7, 0, 7, 14, 20]
    pts = " ".join(f"{(6 if i % 2 else -6) if 0 < i < len(zz) - 1 else 0} {y}" for i, y in enumerate(zz))
    write_symbol("dsm_res", "resistor", [("P", 0, -30, "inout"), ("M", 0, 30, "inout")],
                 ["L 4 0 -30 0 -20 {}", "L 4 0 20 0 30 {}", f"P 4 {len(zz)} {pts} {{}}"],
                 [T.format("@name", 12, -16, 0, 0, 0.2, 0.2), T.format("@value", 12, 1, 0, 0, 0.2, 0.2)],
                 fmt="@name @pinlist @value", template="name=R1 value=1k")

    # transmission gate: a - b, closed while c is high (cb is its complement)
    tg_g = ["L 4 -40 0 -14 0 {}", "L 4 14 0 40 0 {}", "A 4 -12 0 2 0 360 {}", "A 4 12 0 2 0 360 {}",
            "L 4 -10 -1 12 -11 {}", "L 4 0 -40 0 -8 {}", "L 4 0 40 0 12 {}", "A 4 0 9 3 0 360 {}",
            "L 4 -30 -40 -30 -32 {}", "L 4 -30 40 -30 32 {}"]
    for nm in ("tg_2u", "tg_1u", "tg_05u"):
        write_symbol(nm, "subcircuit",
                     [("a", -40, 0, "inout"), ("b", 40, 0, "inout"), ("c", 0, -40, "in"), ("cb", 0, 40, "in"),
                      ("vdd", -30, -40, "inout"), ("vss", -30, 40, "inout")],
                     tg_g, [T.format("@name", 6, 2, 0, 0, 0.16, 0.16)])
    # inverters
    inv_g = ["L 4 -40 0 -20 0 {}", "P 4 4 -20 -18 -20 18 14 0 -20 -18 {}", "A 4 18 0 4 0 360 {}",
             "L 4 22 0 40 0 {}", "L 4 0 -30 0 -10 {}", "L 4 0 30 0 10 {}"]
    for nm in ("inv", "invs"):
        write_symbol(nm, "subcircuit", [("a", -40, 0, "in"), ("y", 40, 0, "out"), ("vdd", 0, -30, "inout"),
                                        ("vss", 0, 30, "inout")], inv_g,
                     [T.format("@name", -20, -32, 0, 0, 0.18, 0.18)])
    gate = ["L 4 -40 -10 -18 -10 {}", "L 4 -40 10 -18 10 {}", "L 4 0 -30 0 -18 {}", "L 4 0 30 0 18 {}",
            "L 4 26 0 40 0 {}"]
    nor = gate + ["P 4 9 -22 -18 0 -18 12 -12 18 0 12 12 0 18 -22 18 -14 0 -22 -18 {}", "A 4 22 0 4 0 360 {}"]
    nand = gate + ["P 4 8 -20 -18 2 -18 14 -12 18 0 14 12 2 18 -20 18 -20 -18 {}", "A 4 22 0 4 0 360 {}"]
    for nm, g in (("nor2", nor), ("nand2", nand)):
        write_symbol(nm, "subcircuit", [("a", -40, -10, "in"), ("b", -40, 10, "in"), ("y", 40, 0, "out"),
                                        ("vdd", 0, -30, "inout"), ("vss", 0, 30, "inout")], g,
                     [T.format("@name", -20, -34, 0, 0, 0.18, 0.18)])
    # fully differential OTA: + input top, - output top (the inverting output on the + input's side)
    ota_pins = [("inp", -100, -20, "in"), ("inn", -100, 20, "in"), ("outp", 100, 20, "out"),
                ("outn", 100, -20, "out"), ("vbn", 30, -80, "in"), ("vbt", -60, 80, "in"), ("vbp", -20, 80, "in"),
                ("vcp", 20, 80, "in"), ("vcn", 60, 80, "in"), ("vdd", -30, -80, "inout"), ("vss", 100, 60, "inout")]
    ota_g = ["P 4 5 -70 -60 -70 60 70 15 70 -15 -70 -60 {}", "L 4 -100 -20 -70 -20 {}", "L 4 -100 20 -70 20 {}",
             "L 4 70 -20 100 -20 {}", "L 4 70 20 100 20 {}", "L 4 30 -80 30 -27 {}", "L 4 -30 -80 -30 -46 {}",
             "L 4 -60 80 -60 50 {}", "L 4 -20 80 -20 37 {}", "L 4 20 80 20 24 {}", "L 4 60 80 60 20 {}",
             "L 4 100 60 40 60 {}", "L 4 40 60 40 25 {}"]
    for nm in ("ota1", "ota2"):
        write_symbol(nm, "subcircuit", ota_pins, ota_g,
                     [T.format("+", -66, -30, 0, 0, 0.26, 0.26), T.format("-", -64, 10, 0, 0, 0.26, 0.26),
                      T.format("-", 52, -36, 0, 0, 0.26, 0.26), T.format("+", 52, 16, 0, 0, 0.26, 0.26),
                      T.format("@symname", -40, -8, 0, 0, 0.26, 0.26), T.format("@name", -40, 50, 0, 0, 0.2, 0.2)])

    def box(name, left, right, top=(), bottom=(), w=180, title=None, order=None):
        h = max(len(left), len(right)) * 30 + 30
        x0, y0 = -w // 2, -h // 2
        pins, g, t = [], [f"B 4 {x0} {y0} {-x0} {-y0} {{}}"], []
        for i, p in enumerate(left):
            y = y0 + 30 + 30 * i
            pins.append((p, x0 - 20, y, "in"))
            g.append(f"L 4 {x0 - 20} {y} {x0} {y} {{}}")
            t.append(T.format(p, x0 + 4, y - 7, 0, 0, 0.18, 0.18))
        for i, p in enumerate(right):
            y = y0 + 30 + 30 * i
            pins.append((p, -x0 + 20, y, "out"))
            g.append(f"L 4 {-x0} {y} {-x0 + 20} {y} {{}}")
            t.append(T.format(p, -x0 - 4, y - 7, 0, 1, 0.18, 0.18))
        for i, p in enumerate(top):
            x = 60 * i
            pins.append((p, x, y0 - 20, "inout"))
            g.append(f"L 4 {x} {y0 - 20} {x} {y0} {{}}")
            t.append(T.format(p, x + 3, y0 + 3, 0, 0, 0.18, 0.18))
        for i, p in enumerate(bottom):
            x = 60 * i
            pins.append((p, x, -y0 + 20, "inout"))
            g.append(f"L 4 {x} {-y0} {x} {-y0 + 20} {{}}")
            t.append(T.format(p, x + 3, -y0 - 17, 0, 0, 0.18, 0.18))
        t.append(T.format(title or name, x0, y0 - 24, 0, 0, 0.26, 0.26))
        t.append(T.format("@name", -x0 - 40, -y0 + 4, 0, 0, 0.2, 0.2))
        if order:
            pins = sorted(pins, key=lambda p: order.index(p[0]))
        return pins, g, t

    write_symbol("bias", "subcircuit", *box("bias", [], ["vbt", "vbp", "vcp", "vcn", "vbn0"], ["vdd"], ["vss"],
                                            w=140, order=["vdd", "vss", "vbt", "vbp", "vcp", "vcn", "vbn0"]))
    write_symbol("comp", "subcircuit", *box("comp", ["inp", "inn", "clk"], ["q", "qb"], ["vdd"], ["vss"], w=160,
                                            title="comp (StrongARM)",
                                            order=["inp", "inn", "clk", "q", "qb", "vdd", "vss"]))
    write_symbol("clkgen", "subcircuit",
                 *box("clkgen", ["clk"], ["ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b"],
                      ["vdd"], ["vss"], w=160))
    integ_l = ["inp", "inn", "vrefp", "vrefn", "vcm", "vbn0", "vbt", "vbp", "vcp", "vcn", "vdd", "vss"]
    integ_r = ["outp", "outn", "ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b",
               "dacp", "dacp_b", "dacn", "dacn_b", "rst", "rst_b"]
    for nm in ("integrator1", "integrator2"):
        write_symbol(nm, "subcircuit", *box(nm, integ_l, integ_r, w=200))
    # standard cells: primitives netlisted straight to the library subckt (VNW = VDD, VPW = VSS)
    for cell, ins, out, shape in (("inv_2", ["I"], "ZN", "inv"), ("inv_4", ["I"], "ZN", "inv"),
                                  ("buf_4", ["I"], "Z", "buf"), ("dlyd_1", ["I"], "Z", "dly"),
                                  ("nor2_1", ["A1", "A2"], "ZN", "nor")):
        nm = SC + cell
        if shape == "nor":
            g = list(nor)
            pins = [("A1", -40, -10, "in"), ("A2", -40, 10, "in"), ("ZN", 40, 0, "out")]
        else:
            pins = [("I", -40, 0, "in"), (out, 40, 0, "out")]
            if shape == "dly":
                g = ["L 4 -40 0 -22 0 {}", "B 4 -22 -14 22 14 {}", "L 4 22 0 40 0 {}"]
            else:
                g = ["L 4 -40 0 -20 0 {}", "P 4 4 -20 -18 -20 18 14 0 -20 -18 {}"]
                g += ["A 4 18 0 4 0 360 {}", "L 4 22 0 40 0 {}"] if shape == "inv" else ["L 4 14 0 40 0 {}"]
            g += ["L 4 0 -30 0 -14 {}", "L 4 0 30 0 14 {}"] if shape == "dly" else \
                 ["L 4 0 -30 0 -10 {}", "L 4 0 30 0 10 {}"]
        pins += [("VDD", 0, -30, "inout"), ("VSS", 0, 30, "inout")]
        sig = " ".join(f"@@{p[0]}" for p in pins[:-2])
        write_symbol(nm, "primitive", pins, g,
                     [T.format(cell, -22 if shape != "dly" else -20, -46 if shape != "dly" else -9,
                               0, 0, 0.17, 0.17), T.format("@name", 6, 18, 0, 0, 0.15, 0.15)],
                     fmt=f"@name {sig} @@VDD @@VDD @@VSS @@VSS {nm}", template="name=x1")


# ============================================================================ leaf cells
def gen_tg(name, wn, wp):
    s = Sch(name, LIB)
    mos(s, "MN", "n", 0, 0, (wn, 0.28, 1), {})
    mos(s, "MP", "p", 260, 0, (wp, 0.28, 1), {})
    # NMOS: D = a, S = b. PMOS: S (top) = b, D (bottom) = a, as in dsm_net (MP a cb b vdd)
    s.port("MN.D", "a", "io", "u", 40)
    s.lab("MP.D", "a", "d", 40)
    s.port("MN.S", "b", "io", "d", 40)
    s.lab("MP.S", "b", "u", 40)
    s.port("MN.G", "c", "in", "l", 40)
    s.port("MP.G", "cb", "in", "l", 40)
    s.port((480, -40), "vdd", "io")
    s.port((480, 40), "vss", "io")
    s.text(-60, -150, f"{name}: transmission gate, NMOS {wn} / 0.28 um, PMOS {wp} / 0.28 um", 0.3)
    s.text(-60, -122, "closed while c is high (cb = complement)", 0.22)
    return s


def gen_inv(name, wn, wp):
    s = Sch(name, LIB)
    mos(s, "MP", "p", 0, 0, (wp, 0.28, 1), {})
    mos(s, "MN", "n", 0, 120, (wn, 0.28, 1), {})
    s.w("MP.D", "MN.D")
    s.w("MP.G", "MN.G")
    s.port((20, 60), "y", "out", "r", 60)
    s.port((-20, 60), "a", "in", "l", 40)
    s.port("MP.S", "vdd", "io", "u", 30)
    s.port("MN.S", "vss", "io", "d", 30)
    s.text(-80, -110, f"{name}: inverter, NMOS {wn} / 0.28 um, PMOS {wp} / 0.28 um", 0.3)
    return s


def gen_nand2():
    s = Sch("nand2", LIB)
    mos(s, "MP1", "p", 0, 0, (2, 0.28, 1), {"G": "a"})
    mos(s, "MP2", "p", 220, 0, (2, 0.28, 1), {"G": "b"})
    mos(s, "MN1", "n", 0, 130, (2, 0.28, 1), {"G": "a"})
    mos(s, "MN2", "n", 0, 260, (2, 0.28, 1), {"G": "b"})
    s.w("MP1.S", (20, -60), (240, -60), "MP2.S")
    s.w("MP1.D", "MN1.D")
    s.w("MP2.D", (240, 65), (20, 65))
    s.w("MN1.S", "MN2.D")
    s.w("MP1.G", "MN1.G")
    s.port((240, 65), "y", "out", "r", 60)
    s.port((-20, 65), "a", "in", "l", 40)
    s.port("MN2.G", "b", "in", "l", 40)
    s.port((130, -60), "vdd", "io", "u", 30)
    s.port("MN2.S", "vss", "io", "d", 30)
    s.text(-100, -150, "nand2: all devices 2 / 0.28 um", 0.3)
    return s


def gen_nor2():
    s = Sch("nor2", LIB)
    mos(s, "MP1", "p", 0, 0, (4, 0.28, 1), {})
    mos(s, "MP2", "p", 0, 130, (4, 0.28, 1), {})
    mos(s, "MN1", "n", 0, 290, (1, 0.28, 1), {"G": "a"})
    mos(s, "MN2", "n", 220, 290, (1, 0.28, 1), {"G": "b"})
    s.w("MP1.D", "MP2.S")
    s.w("MP2.D", "MN1.D")
    s.w((20, 210), (240, 210), "MN2.D")
    s.w("MN1.S", (20, 350), (240, 350), "MN2.S")
    s.port((240, 210), "y", "out", "r", 60)
    s.port("MP1.G", "a", "in", "l", 40)
    s.port("MP2.G", "b", "in", "l", 40)
    s.port("MP1.S", "vdd", "io", "u", 30)
    s.port((130, 350), "vss", "io", "d", 30)
    s.text(-100, -110, "nor2: NMOS 1 / 0.28 um, PMOS 4 / 0.28 um (series PMOS sized up)", 0.3)
    return s


# ============================================================================ OTA
def gen_ota(name, sz):
    s = Sch(name, LIB)
    L, R = 0, 900
    mos(s, "MP3", "p", L, 0, sz["ptop"], {"G": "vbp"})
    mos(s, "MP5", "p", L, 130, sz["pcas"], {"G": "vcp"})
    mos(s, "MN5", "n", L, 290, sz["ncas"], {"G": "vcn"})
    mos(s, "MN3", "n", L, 420, sz["nbot"], {"G": "vbn"})
    mos(s, "MP4", "p", R, 0, sz["ptop"], {"G": "vbp"}, flip=1)
    mos(s, "MP6", "p", R, 130, sz["pcas"], {"G": "vcp"}, flip=1)
    mos(s, "MN6", "n", R, 290, sz["ncas"], {"G": "vcn"}, flip=1)
    mos(s, "MN4", "n", R, 420, sz["nbot"], {"G": "vbn"}, flip=1)
    mos(s, "M1", "n", 300, 210, sz["inp"], {})
    mos(s, "M2", "n", 600, 210, sz["inp"], {}, flip=1)
    mos(s, "MT", "n", 450, 340, sz["tail"], {})
    s.w("MP3.S", (20, -60), (880, -60), "MP4.S")
    s.w("MP3.D", "MP5.S")
    s.w("MP4.D", "MP6.S")
    s.w("M1.D", (320, 65), (20, 65))
    s.w("M2.D", (580, 65), (880, 65))
    s.w("MP5.D", "MN5.D")
    s.w("MP6.D", "MN6.D")
    s.w("MN5.S", "MN3.D")
    s.w("MN6.S", "MN4.D")
    s.w("M1.S", (320, 280), (580, 280), "M2.S")
    s.w("MT.D", (470, 280))
    s.w("MN3.S", (20, 490), (880, 490), "MN4.S")
    s.w("MT.S", (470, 490))
    s.port((20, 210), "outn", "out", "l", 90)
    s.port((880, 210), "outp", "out", "r", 90)
    s.port("M1.G", "inp", "in", "l", 40)
    s.port("M2.G", "inn", "in", "r", 40)
    s.port("MT.G", "vbt", "in", "l", 40)
    s.port("MP3.G", "vbp", "in", "l", 40)
    s.port("MP5.G", "vcp", "in", "l", 40)
    s.port("MN5.G", "vcn", "in", "l", 40)
    s.port("MN3.G", "vbn", "in", "l", 40)
    s.port((450, -60), "vdd", "io", "u", 30)
    s.port((450, 490), "vss", "io", "d", 30)
    s.lab((20, 65), "f1", "l", 1)
    s.lab((880, 65), "f2", "r", 1)
    s.lab((20, 350), "b1", "l", 1)
    s.lab((880, 350), "b2", "r", 1)
    s.lab((470, 280), "tail", "u", 1)
    i = sz["tail"]
    s.text(-120, -200, f"{name}: fully differential folded cascode, NMOS input"
                       + (" (OTA1 at 1/4 width; shares OTA1's bias voltages)" if name == "ota2" else ""), 0.34)
    s.text(-120, -165, "inp up -> f1 down -> outn down: outn is the inverting output of inp. "
                       "vbn comes from the switched-cap CMFB.", 0.22)
    s.text(-120, -140, "Sizes are W per finger / L, x m fingers (from sim/ngspice/dsm_net.py).", 0.22)
    return s


# ============================================================================ bias
def gen_bias():
    s = Sch("bias", LIB)
    o1 = dsm_net.OTA1
    k = 16.0
    mos(s, "MB4", "p", 0, 0, (20, 2, 1), {"G": "n2"})
    mos(s, "MB1", "n", 0, 230, (10, 2, 1), {})
    mos(s, "MB3", "p", 260, 0, (20, 2, 1), {})
    mos(s, "MB2", "n", 260, 230, (10, 2, 4), {"G": "n1"})
    s.inst("XRB", "symbols/ppolyf_u_1k.sym", 280, 330, nets={"B": "vss"}, W="2e-6", L="15.8e-6", m=1,
           model="ppolyf_u_1k", spiceprefix="X")
    s.w("MB4.D", "MB1.D")
    s.wv("MB1.G", (-20, 180), (20, 180))
    s.w("MB3.D", "MB2.D")
    s.wv("MB3.G", (240, 50), (280, 50))
    s.w("MB2.S", "XRB.P")
    # startup
    mos(s, "MS1", "p", -520, 0, (0.5, 20, 1), {"G": "vss"})
    mos(s, "MS2", "n", -520, 230, (2, 1, 1), {"G": "n1"})
    mos(s, "MS3", "n", -260, 115, (1, 1, 1), {"D": "n2", "S": "n1"})
    s.w("MS1.D", "MS2.D")
    s.w((-500, 115), "MS3.G")
    s.lab((-500, 115), "st", "l", 1)
    s.lab((20, 110), "n1", "r", 1)
    s.lab((280, 110), "n2", "r", 1)
    # mirror columns: (x, pmos ref, nmos ref, output, top is diode?)
    cols = [(560, "MPT", "MRT", "vbt", False, (20, 2, 1), (o1["tail"][0] * o1["tail"][2] / 4, o1["tail"][1], 1)),
            (820, "MPN", "MRN", "vbn0", False, (20, 2, 1), (o1["nbot"][0], o1["nbot"][1], 1)),
            (1080, "MPC", "MRNC", "vcn", False, (20, 2, 2), (o1["ncas"][0] / k, o1["ncas"][1], 1)),
            (1340, "MRP", "MNP", "vbp", True, (o1["ptop"][0] * 0.875, o1["ptop"][1], 2), (10, 2, 1)),
            (1600, "MRPC", "MNC", "vcp", True, (o1["pcas"][0] / k, o1["pcas"][1], 2), (10, 2, 2))]
    for x, pr, nr, out, pdiode, psz, nsz in cols:
        mos(s, pr, "p", x, 0, psz, {} if pdiode else {"G": "n2"})
        mos(s, nr, "n", x, 230, nsz, {"G": "n1"} if pdiode else {})
        s.w(f"{pr}.D", f"{nr}.D")
        if pdiode:
            s.wv(f"{pr}.G", (x - 20, 50), (x + 20, 50))
        else:
            s.wv(f"{nr}.G", (x - 20, 180), (x + 20, 180))
        s.port((x + 20, 115), out, "out", "r", 50)
    xs = [-500, 20, 280] + [c[0] + 20 for c in cols]
    s.w((-500, -60), (xs[-1], -60))
    for x in xs:
        s.w((x, -30), (x, -60))
    s.w((-500, 400), (xs[-1], 400))
    for x in [-500, 20] + [c[0] + 20 for c in cols]:
        s.w((x, 260), (x, 400))
    s.w("XRB.M", (280, 400))
    s.port((-560, -60), "vdd", "io", "l", 1)
    s.port((-560, 400), "vss", "io", "l", 1)
    s.w((-560, -60), (-500, -60))
    s.w((-560, 400), (-500, 400))
    s.text(-620, -230, "bias: beta multiplier (10 uA at tt) with startup, mirrored into diode replicas", 0.34)
    s.text(-620, -195, "Replicas run at OTA1's current density, so OTA2 (1/4 width) shares every voltage. "
                       "vcp/vcn: wide-swing cascode bias (1/16 width). vbn0: CMFB reference.", 0.22)
    s.text(-620, -170, "Startup: st is pulled up by MS1 while the loop is off; MS3 then drags n2 down and n1 up. "
                       "Once n1 is up, MS2 pulls st low.", 0.22)
    return s


# ============================================================================ comparator
def gen_comp():
    s = Sch("comp", LIB)
    mos(s, "M5", "p", 0, 0, (2, 0.28, 1), {"G": "outp"})
    mos(s, "M3", "n", 0, 160, (2, 0.28, 1), {"G": "outp"})
    mos(s, "M1", "n", 0, 330, (4, 0.5, 1), {})
    mos(s, "M7", "p", -220, 0, (1, 0.28, 1), {"G": "clk"})
    mos(s, "M9", "p", -220, 200, (1, 0.28, 1), {"G": "clk", "S": "vdd"})
    mos(s, "M6", "p", 520, 0, (2, 0.28, 1), {"G": "outn"}, flip=1)
    mos(s, "M4", "n", 520, 160, (2, 0.28, 1), {"G": "outn"}, flip=1)
    mos(s, "M2", "n", 520, 330, (4, 0.5, 1), {}, flip=1)
    mos(s, "M8", "p", 740, 0, (1, 0.28, 1), {"G": "clk"}, flip=1)
    mos(s, "M10", "p", 740, 200, (1, 0.28, 1), {"G": "clk", "S": "vdd"}, flip=1)
    mos(s, "MT", "n", 260, 470, (4, 0.28, 1), {"G": "clk"})
    s.w("M7.S", (-200, -60), (720, -60), "M8.S")
    s.w("M5.S", (20, -60))
    s.w("M6.S", (500, -60))
    s.w("M5.D", "M3.D")
    s.w("M7.D", (-200, 75), (20, 75))
    s.w("M6.D", "M4.D")
    s.w("M8.D", (720, 75), (500, 75))
    s.w("M3.S", "M1.D")
    s.w("M9.D", (-200, 255), (20, 255))
    s.w("M4.S", "M2.D")
    s.w("M10.D", (720, 255), (500, 255))
    s.w("M1.S", (20, 400), (500, 400), "M2.S")
    s.w("MT.D", (280, 400))
    s.lab((20, 75), "outn", "r", 1)
    s.lab((500, 75), "outp", "l", 1)
    s.lab((20, 255), "a", "r", 1)
    s.lab((500, 255), "b", "l", 1)
    s.lab((280, 400), "t", "u", 1)
    s.port("M1.G", "inp", "in", "l", 40)
    s.port("M2.G", "inn", "in", "r", 40)
    s.port("MT.G", "clk", "in", "l", 40)
    s.port((260, -60), "vdd", "io", "u", 30)
    s.port("MT.S", "vss", "io", "d", 30)
    # output stage: matched inverters, then the NOR SR latch
    s.inst("XB1", "invs.sym", 960, 0, nets={"a": "outp", "vdd": "vdd", "vss": "vss"})
    s.inst("XB2", "invs.sym", 960, 200, nets={"a": "outn", "vdd": "vdd", "vss": "vss"})
    s.inst("XN1", "nor2.sym", 1160, 10, nets={"b": "qb", "vdd": "vdd", "vss": "vss"})
    s.inst("XN2", "nor2.sym", 1160, 210, nets={"b": "q", "vdd": "vdd", "vss": "vss"})
    s.w("XB1.y", "XN1.a")
    s.w("XB2.y", "XN2.a")
    s.lab((1060, 0), "sp", "u", 1)
    s.lab((1060, 200), "sn", "u", 1)
    s.port("XN1.y", "q", "out", "r", 60)
    s.port("XN2.y", "qb", "out", "r", 60)
    s.text(-300, -200, "comp: StrongARM latch, matched inverters, NOR SR latch (3.3 V devices)", 0.34)
    s.text(-300, -165, "clk high evaluates, clk low resets outp/outn/a/b to vdd. inp > inn: a, then outn, falls first "
                       "-> sn high -> q = 1.", 0.22)
    s.text(-300, -140, "The inverters give outp and outn identical loads; a NAND latch hung on them directly "
                       "gave 20-50 mV of hysteresis.", 0.22)
    return s


# ============================================================================ integrator
def gen_integrator(n):
    """Integrator n (1 or 2), as dsm_net.integrator(): bottom-plate sampling, separate DAC cap,
    reset switch and switched-cap CMFB."""
    c = dsm_net.CAPS
    cs, ci = (c["cs1"], c["ci1"]) if n == 1 else (c["cs2"], c["ci2"])
    cdac = cs / dsm_net.SPREAD
    cc, ccs = (0.2e-12, 0.1e-12) if n == 1 else (0.05e-12, 0.025e-12)
    cm_phase = "ph1" if n == 1 else "ph2"
    ref = "ph2" if cm_phase == "ph1" else "ph1"
    s = Sch(f"integrator{n}", LIB)

    def pf(v):
        return f"{v * 1e12:g}p"

    def sw(ref_, x, y, ph, size="tg_2u"):
        # subcircuit instances must start with X, or SPICE reads S1P as a switch element
        s.inst("X" + ref_, f"{size}.sym", x, y, nets={"c": ph, "cb": ph + "_b", "vdd": "vdd", "vss": "vss"})

    def cap(ref_, x, y, val, rot=0, nets=None):
        s.inst(ref_, "dsm_cap.sym", x, y, rot=rot, nets=nets or {}, value=pf(val))

    oy = 260                                   # OTA row centre
    for side, ys, sg in (("P", 0, -1), ("N", 520, 1)):
        p, q = ("p", "P"), ("n", "N")
        lo = side.lower()
        inp = "inp" if side == "P" else "inn"
        dac_a, dac_b = ("vrefp", "vrefn") if side == "P" else ("vrefn", "vrefp")
        # input switch, sampling cap, dump-to-VCM switch
        s.port((20, ys), inp, "in", "l", 1)
        s.w((20, ys), (60, ys))
        sw(f"S1{side}", 100, ys, "ph1d")
        s.w(f"XS1{side}.b", (240, ys))
        cap(f"CS{side}", 270, ys, cs, rot=1)
        s.w((190, ys), (190, ys - sg * 150))
        sw(f"S2{side}", 230, ys - sg * 150, "ph2d")
        s.lab(f"XS2{side}.b", "vcm", "r", 20)
        s.lab((190, ys), "t" + lo, "u" if sg < 0 else "d", 1)
        # bottom-plate node: S6 to VCM on phi1, S7 to the summing node on phi2
        s.w((300, ys), (560, ys))
        s.w((460, ys), (460, ys - sg * 150))
        sw(f"S6{side}", 500, ys - sg * 150, "ph1")
        s.lab(f"XS6{side}.b", "vcm", "r", 20)
        sw(f"S7{side}", 600, ys, "ph2")
        s.lab((360, ys), "b" + lo, "u" if sg > 0 else "d", 1)
        # DAC cap and its switches
        cap(f"CD{side}", 380, ys + sg * 60, cdac)
        top = (380, ys + sg * 90)
        s.w(top, (380, ys + sg * 190))
        s.w((380, ys), (380, ys + sg * 30))
        for j, (sref, ph, to, size) in enumerate(((f"S3{side}", "ph1d", "vcm", "tg_1u"),
                                                 (f"S4{side}", "dacp", dac_a, "tg_1u"),
                                                 (f"S5{side}", "dacn", dac_b, "tg_1u"))):
            yy = ys + sg * (190 + 150 * j)
            sw(sref, 240, yy, ph, size)
            s.w(f"X{sref}.b", (330, yy))
            s.lab(f"X{sref}.a", to, "l", 20)
        s.w((330, ys + sg * 190), (330, ys + sg * 490))
        s.w((330, ys + sg * 190), (380, ys + sg * 190))
        s.lab((380, ys + sg * 190), "d" + lo, "r", 1)
        # summing node to the OTA input, integrating cap and reset switch to the output
        sumn = "s" + lo
        s.w(f"XS7{side}.b", (800, ys), (800, oy + sg * 20), (900, oy + sg * 20))
        s.w((720, ys), (720, ys + sg * 150), (970, ys + sg * 150))
        cap(f"CI{side}", 1000, ys + sg * 150, ci, rot=1)
        s.w((720, ys + sg * 150), (720, ys + sg * 280), (960, ys + sg * 280))
        sw(f"R{side}", 1000, ys + sg * 280, "rst", "tg_1u")
        out = "outp" if side == "P" else "outn"
        s.w((1030, ys + sg * 150), (1160, ys + sg * 150), (1160, oy + sg * 20))
        s.w((1040, ys + sg * 280), (1160, ys + sg * 280), (1160, ys + sg * 150))
        s.lab((720, ys), sumn, "u" if sg < 0 else "d", 1)
    # OTA: + input top; its - output (top) is this integrator's outp
    s.inst("XOTA", f"ota{n}.sym", 1000, oy,
           nets={"vbt": "vbt", "vbp": "vbp", "vcp": "vcp", "vcn": "vcn", "vdd": "vdd", "vss": "vss"})
    s.w("XOTA.outn", (1160, oy - 20), (1420, oy - 20))
    s.w("XOTA.outp", (1160, oy + 20), (1300, oy + 20))
    s.w((1300, oy + 20), (1420, oy + 20))
    s.port((1420, oy - 20), "outp", "out", "r", 40)
    s.port((1420, oy + 20), "outn", "out", "r", 40)
    s.w("XOTA.vbn", (1030, oy - 140), (1380, oy - 140))
    s.lab((1250, oy - 140), "vbn", "u", 1)
    # CMFB sense caps Cc (outputs to vbn)
    cap("CCP", 1380, oy - 90, cc)
    s.w((1380, oy - 120), (1380, oy - 140))
    s.w((1380, oy - 60), (1380, oy - 20))
    cap("CCN", 1300, oy + 90, cc, nets={"m": "vbn"})
    s.w((1300, oy + 60), (1300, oy + 20))
    s.lab((1300, oy + 120), "vbn", "d", 20)
    # CMFB refresh caps: Cs_cm across Cc in cm_phase, recharged to VCM - vbn0 in the other phase
    for side, ya in (("P", -150), ("N", 450)):
        o = "outp" if side == "P" else "outn"
        sw(f"M1{side}", 1620, ya, cm_phase, "tg_05u")
        sw(f"M3{side}", 1780, ya, ref, "tg_05u")
        sw(f"M2{side}", 1620, ya + 170, cm_phase, "tg_05u")
        sw(f"M4{side}", 1780, ya + 170, ref, "tg_05u")
        s.lab(f"XM1{side}.a", o, "l", 20)
        s.lab(f"XM3{side}.b", "vcm", "r", 20)
        s.lab(f"XM2{side}.a", "vbn", "l", 20)
        s.lab(f"XM4{side}.b", "vbn0", "r", 20)
        s.w(f"XM1{side}.b", f"XM3{side}.a")
        s.w(f"XM2{side}.b", f"XM4{side}.a")
        cap(f"CM{side}", 1700, ya + 85, ccs)
        s.w((1700, ya), (1700, ya + 55))
        s.w((1700, ya + 115), (1700, ya + 170))
        s.lab((1700, ya), "m" + side.lower() + "t", "u", 1)
        s.lab((1700, ya + 170), "m" + side.lower() + "b", "d", 1)
    # supplies and control ports (they connect to same-named labels on the sheet)
    ports = ["vrefp", "vrefn", "vcm", "vbn0", "vbt", "vbp", "vcp", "vcn", "vdd", "vss",
             "ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b",
             "dacp", "dacp_b", "dacn", "dacn_b", "rst", "rst_b"]
    for i, pn in enumerate(ports):
        x, y = -560 + 150 * (i // 12), -560 + 34 * (i % 12)
        s.port((x, y), pn, "io", "r", 1)
        s.w((x - 1, y), (x, y))
    s.text(-580, -680, f"integrator{n}: SC integrator, bottom-plate sampling, separate DAC cap, SC CMFB", 0.36)
    s.text(-580, -645, f"Cs = {pf(cs)}, Cdac = Cs/2 = {pf(cdac)} on the 2 V VREFP/VREFN spread, Ci = {pf(ci)}; "
                       f"CMFB Cc = {pf(cc)}, Cs_cm = {pf(ccs)} (across Cc in {cm_phase}, refreshed to VCM - vbn0 "
                       f"in {ref}).", 0.22)
    s.text(-580, -620, "phi1: Cs samples the input, Cdac is emptied to VCM.  phi2: Cs dumps to VCM and Cdac "
                       "switches to VREFP/VREFN (dacp/dacn = phi2d AND q/qb),", 0.22)
    s.text(-580, -598, "so x = outp - outn steps by (Cs*u - Cdac*v*2V)/Ci. Summing-node switches use phi1/phi2, "
                       "input-side switches phi1d/phi2d (bottom-plate sampling).", 0.22)
    return s


# ============================================================================ clock generator
def gen_clkgen():
    s = Sch("clkgen", LIB)
    d0, d1 = dsm_net.CLK_DLY
    c = lambda ref, cell, x, y, nets: s.inst(ref, f"{SC}{cell}.sym", x, y,
                                                nets={"VDD": "vdd", "VSS": "vss", **nets})
    c("XI0", "inv_2", 0, 320, {})
    s.port("XI0.I", "clk", "in", "l", 60)
    for k, (yy, inA, fb) in (("1", (0, "clk", "ph2d")), ("2", (640, "clkb", "ph1d"))):
        n = "n" + k
        c(f"XN{k}", "nor2_1", 120, yy, {"A1": inA, "A2": fb})
        x = 260
        prev = f"XN{k}.ZN"
        for j, cell in enumerate(d0):
            ref = f"XD{k}a{j}" if len(d0) > 1 and j < len(d0) - 1 else f"XD{k}a"
            ref = f"XD{k}a{j}"
            c(ref, cell, x, yy, {})
            s.w(prev, f"{ref}.I")
            prev = f"{ref}.Z"
            x += 130
        ax = x
        s.w(prev, (ax, yy))
        for j, cell in enumerate(d1):
            ref = f"XD{k}b{j}"
            c(ref, cell, x + 60 + 130 * j, yy, {})
        s.w((ax, yy), f"XD{k}b0.I")
        for j in range(1, len(d1)):
            s.w(f"XD{k}b{j - 1}.Z", f"XD{k}b{j}.I")
        bx = x + 60 + 130 * (len(d1) - 1) + 80
        s.w(f"XD{k}b{len(d1) - 1}.Z", (bx, yy))
        # early tap: buf_4 / inv_4 from node a; late tap from node b
        c(f"XB{k}a", "buf_4", ax + 80, yy + 130, {})
        c(f"XV{k}a", "inv_4", ax + 80, yy + 270, {})
        s.w((ax, yy), (ax, yy + 270), f"XV{k}a.I")
        s.w((ax, yy + 130), f"XB{k}a.I")
        c(f"XB{k}b", "buf_4", bx + 80, yy, {})
        c(f"XV{k}b", "inv_4", bx + 80, yy + 140, {})
        s.w((bx, yy), f"XB{k}b.I")
        s.w((bx, yy), (bx, yy + 140), f"XV{k}b.I")
        s.port(f"XB{k}a.Z", f"ph{k}", "out", "r", 40)
        s.port(f"XV{k}a.ZN", f"ph{k}_b", "out", "r", 40)
        s.port(f"XB{k}b.Z", f"ph{k}d", "out", "r", 40)
        s.port(f"XV{k}b.ZN", f"ph{k}d_b", "out", "r", 40)
        s.lab((ax, yy), "a" + k, "u", 1)
        s.lab((bx, yy), "b" + k, "u", 1)
        s.lab(f"XN{k}.ZN", n, "d", 1)
    s.lab("XI0.ZN", "clkb", "r", 30)
    s.port((-200, 520), "vdd", "io", "r", 1)
    s.port((-200, 560), "vss", "io", "r", 1)
    s.w((-201, 520), (-200, 520))
    s.w((-201, 560), (-200, 560))
    s.text(-220, -180, "clkgen: non-overlapping two-phase clock from standard cells (gf180mcu_fd_sc_mcu7t5v0)", 0.34)
    s.text(-220, -145, "phi1 is high while clk is low. n1 = NOR(clk, phi2d): phi1 rises only after phi2d has fallen. "
                       f"{len(d0)} x {d0[0]} to the early tap (phi), {len(d1)} more to the late tap (phi_d).", 0.22)
    s.text(-220, -120, "Non-overlap >= 2.9 ns and bottom-plate advance >= 2.4 ns at every corner "
                       "(sim/results/clockgen.txt).", 0.22)
    return s


# ============================================================================ top level
def gen_top():
    s = Sch("dsm_core", LIB)
    vdd = 3.3
    vcm = vdd / 2
    taps = (vcm + dsm_net.SPREAD / 2, vcm, vcm - dsm_net.SPREAD / 2)
    seg = (vdd - taps[0], taps[0] - taps[1], taps[1] - taps[2], taps[2])
    r = [x / dsm_net.LADDER_I for x in seg]
    # reference ladder and decaps
    nodes = ["vdd", "vrefp", "vcm", "vrefn", "vss"]
    for i in range(4):
        y = 120 * i
        s.inst(f"RL{i + 1}", "dsm_res.sym", 0, y, value=f"{r[i]:.1f}")
        s.w((0, y + 30), (0, y + 90)) if i < 3 else None
    s.port((0, -30), "vdd", "io", "u", 30)
    s.port((0, 390), "vss", "io", "d", 30)
    for i, (nm, ref) in enumerate((("vrefp", "CDP"), ("vcm", "CDM"), ("vrefn", "CDN"))):
        y = 60 + 120 * i
        s.w((0, y), (120, y))
        s.inst(ref, "dsm_cap.sym", 120, y + 30, value=f"{dsm_net.DECAP * 1e12:g}p")
        s.lab((120, y + 60), "vss", "d", 15)
        s.lab((60, y), nm, "u", 1)
    s.text(-60, -120, f"Reference ladder from VDPWR, {dsm_net.LADDER_I * 1e6:.0f} uA "
                      f"(ideal R for now; ppolyf_u_1k in layout)", 0.24)
    s.text(-60, -95, f"VREFP {taps[0]:.2f} V, VCM {taps[1]:.2f} V, VREFN {taps[2]:.2f} V at 3.3 V; "
                     f"{dsm_net.DECAP * 1e12:g} pF MOS decap per node", 0.22)
    s.inst("XBIAS", "bias.sym", 120, 640, nets={n: n for n in ("vdd", "vss", "vbt", "vbp", "vcp", "vcn", "vbn0")})
    # integrators
    common = {n: n for n in ("vrefp", "vrefn", "vcm", "vbn0", "vbt", "vbp", "vcp", "vcn", "vdd", "vss",
                             "ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b",
                             "dacp", "dacp_b", "dacn", "dacn_b", "rst", "rst_b")}
    s.inst("Xi1", "integrator1.sym", 620, 230, nets={**common, "inp": "vinp", "inn": "vinn",
                                                    "outp": "outp1", "outn": "outn1"})
    s.inst("Xi2", "integrator2.sym", 1060, 230, nets={**common, "inp": "outp1", "inn": "outn1",
                                                     "outp": "outp2", "outn": "outn2"})
    s.port("Xi1.inp", "vinp", "in", "l", 60)
    s.port("Xi1.inn", "vinn", "in", "l", 100)
    s.w("Xi1.outp", "Xi2.inp")
    s.w("Xi1.outn", "Xi2.inn")
    s.lab((840, 5), "outp1", "u", 1)
    s.lab((840, 35), "outn1", "d", 1)
    # comparator and DAC logic
    s.inst("XCMP", "comp.sym", 1500, 35, nets={"vdd": "vdd", "vss": "vss", "clk": "ph1"})
    s.w("Xi2.outp", "XCMP.inp")
    s.w("Xi2.outn", "XCMP.inn")
    s.lab((1290, 5), "outp2", "u", 1)
    s.lab((1290, 35), "outn2", "d", 1)
    s.port("XCMP.q", "q", "out", "r", 80)
    for ref, cell, x, y, nets in (("XA1", "nand2", 1500, 300, {"a": "ph2d", "b": "q", "y": "dacp_b"}),
                                  ("XA2", "inv", 1650, 300, {"a": "dacp_b", "y": "dacp"}),
                                  ("XA3", "nand2", 1500, 460, {"a": "ph2d", "b": "qb", "y": "dacn_b"}),
                                  ("XA4", "inv", 1650, 460, {"a": "dacn_b", "y": "dacn"})):
        s.inst(ref, f"{cell}.sym", x, y, nets={"vdd": "vdd", "vss": "vss", **nets})
    s.w("XA1.y", "XA2.a")
    s.w("XA3.y", "XA4.a")
    s.lab((1575, 300), "dacp_b", "u", 1)
    s.lab((1575, 460), "dacn_b", "u", 1)
    s.lab("XCMP.qb", "qb", "r", 30)
    s.text(1420, 200, "DAC control: dacp = phi2d AND q, dacn = phi2d AND qb", 0.22)
    s.inst("XCG", "clkgen.sym", 1600, 760,
           nets={n: n for n in ("vdd", "vss", "ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b")})
    s.port("XCG.clk", "clk", "in", "l", 60)
    s.port((-120, 760), "rst", "in", "r", 1)
    s.port((-120, 800), "rst_b", "in", "r", 1)
    s.w((-121, 760), (-120, 760))
    s.w((-121, 800), (-120, 800))
    s.text(-120, -260, "dsm_core: 2nd-order 1-bit fully differential switched-capacitor delta-sigma modulator "
                       "(Boser-Wooley)", 0.42)
    s.text(-120, -215, "x1[n+1] = x1 + 0.5(u - v), x2[n+1] = x2 + 0.5(x1 - v), v = sign(x2). "
                       "Full scale +-1 V differential, fs = clk (2 MHz nominal). Output q = DOUT.", 0.24)
    s.text(-120, -188, "Transistor-level sim: 80.6-81.9 dB SNDR with kT/C at 5 corners "
                       "(sim/results/modulator.txt). Not yet here: IN_SEL test switches, ORDER1, rst_n inverter, "
                       "output buffers.", 0.22)
    return s


# ============================================================================ check vs dsm_net
UNITS = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "meg": 1e6, "g": 1e9}


def num(v):
    v = str(v).strip().lower().strip("{}")
    m = re.match(r"^([-+0-9.e]+)(meg|[fpnumkg])?", v)
    if not m:
        raise ValueError(v)
    x = float(m.group(1))
    return x * UNITS.get(m.group(2), 1.0) if m.group(2) else x


def flatten_spice(deck):
    """Flatten the dsm_net deck into {key: (type, [nets], params)}. Keys: type letter + instance
    path (leading x stripped) + leaf name, so they line up with the schematic hierarchy."""
    subs, top, cur = {}, [], None
    for line in deck.splitlines():
        t = line.strip()
        if not t or t[0] in "*.+" and not t.lower().startswith((".subckt", ".ends")):
            continue
        tl = t.lower()
        if tl.startswith(".subckt"):
            f = t.split()
            ports = [x for x in f[2:] if "=" not in x]
            defs = dict(x.split("=") for x in f[2:] if "=" in x)
            cur = subs[f[1].lower()] = dict(ports=ports, defs=defs, body=[])
        elif tl.startswith(".ends"):
            cur = None
        elif cur is not None:
            cur["body"].append(t)
        else:
            top.append(t)
    out = {}

    def walk(lines, prefix, netmap, params):
        def net(n):
            return netmap.get(n, f"{prefix}/{n}" if prefix else n)

        for t in lines:
            f = t.split()
            name = f[0].lower()
            kind = name[0]
            if kind == "m":
                d, g, sn, b, model = f[1:6]
                pr = dict(x.split("=", 1) for x in f[6:] if "=" in x)
                w = pr["W"]
                w = eval(w.strip("{}"), {}, params) if w.startswith("{") else num(w)
                out["m" + prefix + name[1:]] = ("mos:" + model, [net(d), net(g), net(sn), net(b)],
                                                dict(W=w, L=num(pr["L"]), m=int(pr.get("m", 1))))
            elif kind in "cr":
                out[kind + prefix + name[1:]] = (kind, [net(f[1]), net(f[2])], dict(value=num(f[3])))
            elif kind == "x":
                args = [x for x in f[1:] if "=" not in x]
                pr = dict(x.split("=", 1) for x in f[1:] if "=" in x)
                sub = args[-1].lower()
                nodes = args[:-1]
                if sub in subs:
                    sd = subs[sub]
                    nm = {p: net(n) for p, n in zip(sd["ports"], nodes)}
                    prm = {k: num(v) for k, v in {**sd["defs"], **pr}.items()}
                    walk(sd["body"], prefix + name[1:], nm, prm)
                else:
                    out["x" + prefix + name[1:]] = ("sub:" + sub, [net(n) for n in nodes],
                                                    {k: num(v) for k, v in pr.items()})

    keep = [t for t in top if t[0].lower() in "mcrx" and not re.match(r"(?i)^ri\dvbn", t)]
    walk(keep, "", {}, {})
    return out


def flatten_sch(name, prefix="", netmap=None, out=None):
    out = {} if out is None else out
    netmap = netmap or {}
    conn, ports, warn = xsch.extract(HERE / f"{name}.sch", LIB)
    for w in warn:
        if "label/port alone" in w and "ipin" not in w and "iopin" not in w and "opin" not in w:
            print(f"  WARN {name}: {w}")
        elif "label/port alone" not in w:
            print(f"  WARN {name}: {w}")
    insts, _, _ = xsch.read_sch(HERE / f"{name}.sch")

    def net(n):
        return netmap.get(n, f"{prefix}/{n}" if prefix else n)

    for d in insts:
        s = LIB.get(d["sym"])
        a = d["attrs"]
        nm = a.get("name", "")
        pins = {p[0]: conn.get((nm, p[0])) for p in s.pins}
        if s.type in ("label", "ipin", "opin", "iopin"):
            continue
        if s.type in ("nmos", "pmos"):
            body = a.get("body")
            out["m" + prefix + nm.lower()[1:]] = ("mos:" + a["model"],
                                                   [net(pins["D"]), net(pins["G"]), net(pins["S"]), net(body)],
                                                   dict(W=num(a["W"]), L=num(a["L"]), m=int(a.get("m", 1))))
        elif s.type == "capacitor":
            out["c" + prefix + nm.lower()[1:]] = ("c", [net(pins["p"]), net(pins["m"])],
                                                  dict(value=num(a["value"])))
        elif s.type == "resistor":
            out["r" + prefix + nm.lower()[1:]] = ("r", [net(pins["P"]), net(pins["M"])],
                                                  dict(value=num(a["value"])))
        elif s.type == "res":                       # PDK poly resistor (subckt in the PDK)
            out["x" + prefix + nm.lower()[1:]] = ("sub:" + a["model"],
                                                   [net(pins["P"]), net(pins["M"]), net(pins["B"])],
                                                   dict(r_width=num(a["W"]), r_length=num(a["L"])))
        elif s.type == "primitive":                 # standard cell
            sig = [p[0] for p in s.pins if p[0] not in ("VDD", "VSS")]
            nets = [net(pins[p]) for p in sig] + [net(pins["VDD"])] * 2 + [net(pins["VSS"])] * 2
            out["x" + prefix + nm.lower()[1:]] = ("sub:" + Path(d["sym"]).stem, nets, {})
        elif s.type == "subcircuit":
            child = Path(d["sym"]).stem
            cm = {p: net(pins[p]) for p in pins}
            flatten_sch(child, prefix + nm.lower()[1:] if nm.lower().startswith("x") else prefix + nm.lower(),
                        cm, out)
    return out


def compare(a, b):
    """a = schematic, b = simulation deck. Returns (errors, net map).
    Like an LVS tool: devices are matched by name; nets must map one-to-one; MOS drain and source
    are interchangeable (a transmission gate is symmetric), and so are the two ends of a C or R.
    Top-level nets with the same name in both are bound first, which anchors the orientation."""
    err = [f"only in schematic: {k}" for k in sorted(set(a) - set(b))]
    err += [f"only in deck: {k}" for k in sorted(set(b) - set(a))]
    fwd, rev = {}, {}

    def bind(na, nb, where):
        if fwd.setdefault(na, nb) != nb:
            err.append(f"{where}: schematic net {na} is deck {fwd[na]} elsewhere but {nb} here")
        if rev.setdefault(nb, na) != na:
            err.append(f"{where}: deck net {nb} is schematic {rev[nb]} elsewhere but {na} here")

    def fits(x, y):
        return fwd.get(x) in (None, y) and rev.get(y) in (None, x)

    top_a = {n for v in a.values() for n in v[1] if "/" not in n}
    top_b = {n for v in b.values() for n in v[1]}
    for n in sorted(top_a & top_b):
        bind(n, n, "top-level name")
    pending = []
    for k in sorted(set(a) & set(b)):
        ta, na, pa = a[k]
        tb, nb, pb = b[k]
        if ta.lower() != tb.lower():
            err.append(f"{k}: type {ta} vs {tb}")
            continue
        for p in pb:
            if p in pa and abs(pa[p] - pb[p]) > 1e-3 * max(abs(pb[p]), 1e-30):
                err.append(f"{k}: {p} {pa[p]:g} (schematic) vs {pb[p]:g} (deck)")
        if ta.startswith("mos"):
            bind(na[1], nb[1], k)                       # gate
            bind(na[3], nb[3], k)                       # body
            pending.append((k, (na[0], na[2]), (nb[0], nb[2])))
        elif ta in ("c", "r"):
            pending.append((k, tuple(na), tuple(nb)))
        else:
            for x, y in zip(na, nb):
                bind(x, y, k)
    # swappable pairs: settle the ones anchored by an already-bound net first, then the rest
    while pending:
        progress, rest = False, []
        for k, (x1, x2), (y1, y2) in pending:
            if not (x1 in fwd or x2 in fwd or y1 in rev or y2 in rev):
                rest.append((k, (x1, x2), (y1, y2)))
                continue
            if fits(x1, y1) and fits(x2, y2):
                bind(x1, y1, k), bind(x2, y2, k)
            elif fits(x1, y2) and fits(x2, y1):
                bind(x1, y2, k), bind(x2, y1, k)
            else:
                err.append(f"{k}: terminals ({x1}, {x2}) don't match deck ({y1}, {y2})")
            progress = True
        if not progress:
            k, (x1, x2), (y1, y2) = rest[0]
            bind(x1, y1, k), bind(x2, y2, k)
            rest = rest[1:]
        pending = rest
    return err, fwd


def main():
    gen_symbols()
    sheets = [gen_tg("tg_2u", 2, 4), gen_tg("tg_1u", 1, 2), gen_tg("tg_05u", 0.5, 1),
              gen_inv("inv", 1, 2), gen_inv("invs", 0.5, 1), gen_nand2(), gen_nor2(),
              gen_ota("ota1", dsm_net.OTA1), gen_ota("ota2", dsm_net.OTA2), gen_bias(), gen_comp(),
              gen_integrator(1), gen_integrator(2), gen_clkgen(), gen_top()]
    (HERE / "png").mkdir(exist_ok=True)
    for s in sheets:
        s.write()
    only = sys.argv[1:]
    for s in sheets:
        if not only or s.name in only:
            xsch.render(HERE / f"{s.name}.sch", LIB, HERE / "png" / f"{s.name}.png")
    # check: schematic hierarchy vs the simulated deck (standard-cell clocks)
    deck = dsm_net.modulator("tt_27C_3v3", 10, 0.5, 5, 4096, real_clocks=True)
    ref = flatten_spice(deck)
    sch = flatten_sch("dsm_core")
    err, fwd = compare(sch, ref)
    n_mos = sum(1 for v in ref.values() if v[0].startswith("mos"))
    print(f"schematic devices {len(sch)}, deck devices {len(ref)} ({n_mos} MOSFETs), nets mapped {len(fwd)}")
    if err:
        print(f"{len(err)} MISMATCHES")
        for e in err[:60]:
            print("  " + e)
        sys.exit(1)
    print("schematics match the simulated netlist (every device, size and connection)")


if __name__ == "__main__":
    main()
