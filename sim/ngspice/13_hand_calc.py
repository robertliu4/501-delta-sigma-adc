"""Hand calculations for every block, side by side with the simulated numbers (PLAN.md §9, stage 5).

This is the gm/ID method written down. Every device parameter used below (gm, gds, gmb, VGS, Vdsat,
gate and junction capacitance, gate-referred 1/f noise) is read off a single-transistor ngspice
sweep at that device's own W, L, m, current and terminal voltages: the lookup a designer reads
off the gm/ID charts. The circuit equations that combine those parameters are written out here
by hand, and the node voltages they need are solved by hand too (body effect included). No
circuit is simulated in this script except one: the comparator, swept over input to measure its
regeneration time constant, because no results file had that number. Gate-level clock timing
comes from the standard-cell liberty file (tt, 25 C, 3.3 V), the way a digital designer would
estimate it.

The simulated numbers are read from the existing results files (ota_fc.txt, modulator.txt,
comparator.txt, clockgen.txt, bias.txt); nothing there is rerun.

Run from sim/ngspice: python3 13_hand_calc.py (about 1 minute)
Outputs: results/hand_calc.txt, results/hand_calc.json, results/hand_calc.png
"""
import hashlib
import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import spice
import dsm_net

K_B = 1.380649e-23
Q_E = 1.602176634e-19
VDD, VCM = 3.3, 1.65
BW = 7812.5                      # fs / (2 OSR) at 2 MHz
F_LO = 10.0                      # noise integration starts here (as in 08_ota_fc.py)
LIB = (spice.PDK_ROOT / "libs.ref" / "gf180mcu_fd_sc_mcu7t5v0" / "lib"
       / "gf180mcu_fd_sc_mcu7t5v0__tt_025C_3v30.lib")

# --------------------------------------------------------------------------- device lookup
PARAMS = ("gm", "gds", "gmbs", "cgg", "cdd", "css", "cdg", "capbd", "capbs", "cgdo", "cgso", "vdsat", "vth")
_sweeps = {}


def _sweep(kind, w, l, m, vds, vsb, corner, temp, diode):
    """One DC sweep of VGS for a single device at fixed VDS and VSB, with BSIM4 parameters saved."""
    key = (kind, round(w, 5), l, m, round(vds, 4), round(vsb, 4), corner, temp, diode)
    if key in _sweeps:
        return _sweeps[key]
    tag = "hc_" + hashlib.md5(repr(key).encode()).hexdigest()[:12]
    s = 1 if kind == "n" else -1
    model = "nfet_03v3" if kind == "n" else "pfet_03v3"
    if diode:
        dev, bias, probe = f"M1 g g 0 b {model} W={w}u L={l}u m={m}", "", "i(VG)"
    else:
        dev, bias, probe = f"M1 d g 0 b {model} W={w}u L={l}u m={m}", f"VD d 0 {s * vds}", "i(VD)"
    save = " ".join([probe] + [f"@m1[{p}]" for p in PARAMS])
    deck = f"""* {tag} {key}
{spice.models(corner, mim=False, res=False)}
.temp {temp}
{bias}
VG g 0 0
VB b 0 {-s * vsb}
{dev}
.save {save}
.control
dc VG 0 {s * 3.6} {s * 0.002}
wrdata {tag}.txt {save}
.endc
.end
"""
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    spice.run(tag, deck)
    d = spice.wrdata(f"{tag}.txt")
    out = {"vgs": np.abs(d[:, 0]), "id": np.abs(d[:, 1])}
    for j, p in enumerate(PARAMS):
        out[p] = np.abs(d[:, 2 * j + 3])
    _sweeps[key] = out
    return out


def vgs_at(sw, i):
    """VGS where the swept device carries current i (array or scalar). The sweep starts in leakage,
    where log(I) is not monotonic, so only the part above 1 nA is used."""
    ok = sw["id"] > 1e-9
    k0 = np.argmax(ok)
    x, y = sw["vgs"][k0:], np.log(np.maximum(sw["id"][k0:], 1e-9))
    y = np.maximum.accumulate(y)
    return np.interp(np.log(i), y, x)


def dev(kind, w, l, m=1, *, i=None, vgs=None, vds=1.65, vsb=0.0, corner="typical", temp=27, diode=False):
    """Device parameters at drain current i (or at gate voltage vgs). Magnitudes throughout."""
    sw = _sweep(kind, w, l, m, vds, vsb, corner, temp, diode)
    if vgs is None:
        vgs = float(vgs_at(sw, i))
    r = {p: float(np.interp(vgs, sw["vgs"], sw[p])) for p in PARAMS}
    r["vgs"] = vgs
    r["id"] = float(np.interp(vgs, sw["vgs"], sw["id"]))
    r["vds"] = r["vgs"] if diode else vds
    r["ro"] = 1 / r["gds"]
    return r


def size(sizes, key):
    w, l, m = sizes[key]
    return w, l, m


def flicker(kind, w, l, m, vgs, vds, vsb=0.0):
    """Gate-referred noise density of one device at its bias (V/sqrt(Hz)): drain held at VDS,
    drain current read through a CCVS so the output is the drain-current noise / gm."""
    key = ("noise", kind, w, l, m, round(vgs, 5), round(vds, 4), round(vsb, 4))
    tag = "hc_" + hashlib.md5(repr(key).encode()).hexdigest()[:12]
    s = 1 if kind == "n" else -1
    model = "nfet_03v3" if kind == "n" else "pfet_03v3"
    deck = f"""* {tag} {key}
{spice.models('typical', mim=False, res=False)}
VD d1 0 {s * vds}
VM d1 d 0
H1 out 0 VM 1
VG g 0 DC {s * vgs} AC 1
VB b 0 {-s * vsb}
M1 d g 0 b {model} W={w}u L={l}u m={m}
.control
option sparse
noise v(out) VG dec 20 1 1e8 1
setplot noise1
wrdata {tag}.txt inoise_spectrum
.endc
.end
"""
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    spice.run(tag, deck)
    d = spice.wrdata(f"{tag}.txt")
    return d[:, 0], d[:, 1]


# --------------------------------------------------------------------------- OTA by hand
def ota_nodes(sz, i_in, i_bot, vcn, vcp, vcm=VCM, vdd=VDD):
    """Node voltages of the folded cascode by hand: tail node, fold node f1, cascode node b1.
    Each comes from a VGS read off the device curve at its own current, VDS and VSB, iterated
    because the body effect depends on the answer."""
    wn5, ln5, mn5 = size(sz, "ncas")
    wp5, lp5, mp5 = size(sz, "pcas")
    w1, l1, m1 = size(sz, "inp")
    vb1, vf1, vt = 0.4, 2.9, 0.7
    for _ in range(4):
        vb1 = vcn - dev("n", wn5, ln5, mn5, i=i_bot, vds=vcm - vb1, vsb=vb1)["vgs"]
        vf1 = vcp + dev("p", wp5, lp5, mp5, i=i_bot, vds=vf1 - vcm, vsb=vdd - vf1)["vgs"]
        vt = vcm - dev("n", w1, l1, m1, i=i_in, vds=vf1 - vt, vsb=vt)["vgs"]
    return dict(vb1=vb1, vf1=vf1, vt=vt)


def ota_devices(sz, i_tail, i_bot, nodes, vcm=VCM, vdd=VDD):
    """Every OTA device at its hand-solved bias point."""
    v = nodes
    i_in, i_top = i_tail / 2, i_tail / 2 + i_bot
    return {
        "m1": dev("n", *size(sz, "inp"), i=i_in, vds=v["vf1"] - v["vt"], vsb=v["vt"]),
        "mt": dev("n", *size(sz, "tail"), i=i_tail, vds=v["vt"]),
        "mp3": dev("p", *size(sz, "ptop"), i=i_top, vds=vdd - v["vf1"]),
        "mp5": dev("p", *size(sz, "pcas"), i=i_bot, vds=v["vf1"] - vcm, vsb=vdd - v["vf1"]),
        "mn5": dev("n", *size(sz, "ncas"), i=i_bot, vds=vcm - v["vb1"], vsb=v["vb1"]),
        "mn3": dev("n", *size(sz, "nbot"), i=i_bot, vds=v["vb1"]),
    }


def ota1_hand():
    """OTA1 in its sizing bench (08_ota_fc.py): ideal 40 uA tail and 20 uA bottom currents,
    cascode bias from diode replicas at 1/16 width carrying 20 uA."""
    sz, i_tail, i_bot = dsm_net.OTA1, 40e-6, 20e-6
    w, l, m = sz["ncas"]
    vcn = dev("n", w / 16, l, m, i=i_bot, diode=True)["vgs"]
    w, l, m = sz["pcas"]
    vcp = VDD - dev("p", w / 16, l, m, i=i_bot, diode=True)["vgs"]
    nodes = ota_nodes(sz, i_tail / 2, i_bot, vcn, vcp)
    d = ota_devices(sz, i_tail, i_bot, nodes)
    m1, mt, mp3, mp5, mn5, mn3 = (d[k] for k in ("m1", "mt", "mp3", "mp5", "mn5", "mn3"))
    gm1 = m1["gm"]
    r = dict(nodes=nodes, vcn=vcn, vcp=vcp, dev=d, gm1=gm1, gmid1=gm1 / (i_tail / 2))

    # DC gain: gm1 x (cascoded up || cascoded down); the cascode gain includes the body effect
    r_up = (mp5["gm"] + mp5["gmbs"]) * mp5["ro"] * (1 / (mp3["gds"] + m1["gds"]))
    r_dn = (mn5["gm"] + mn5["gmbs"]) * mn5["ro"] * mn3["ro"]
    r_out = 1 / (1 / r_up + 1 / r_dn)
    r.update(r_up=r_up, r_dn=r_dn, r_out=r_out, a0=gm1 * r_out, a0_db=20 * math.log10(gm1 * r_out))

    # output node: bench load plus the two cascode drains (junction + gate-drain overlap + intrinsic)
    drain = lambda x: x["capbd"] + x["cgdo"] + x["cdd"]
    c_par = drain(mp5) + drain(mn5)
    cl_bench = 0.70e-12
    gbw = gm1 / (2 * math.pi * (cl_bench + c_par))
    beta_bench = 0.59
    fc = beta_bench * gbw
    # fold node f1: MP3 drain, M1 drain, MP5 source (intrinsic + overlap + junction)
    c_f1 = drain(mp3) + drain(m1) + mp5["css"] + mp5["cgso"] + mp5["capbs"]
    fp2 = (mp5["gm"] + mp5["gmbs"]) / (2 * math.pi * c_f1)
    # the long input pair (L = 2 um, fT = gm/2pi Cgg) adds its own lag: the quasi-static drain charge
    # follows the gate through the transcapacitance Cdg, i_d = (gm - jw|Cdg|) v_g
    f_t1 = gm1 / (2 * math.pi * m1["cgg"])
    ph_in = math.degrees(math.atan(2 * math.pi * fc * m1["cdg"] / gm1))
    ph_p2 = math.degrees(math.atan(fc / fp2))
    pm = 90 - ph_p2 - ph_in
    r.update(c_par=c_par, gbw=gbw, fc=fc, c_f1=c_f1, fp2=fp2, pm=pm, f_t1=f_t1, ph_in=ph_in, ph_p2=ph_p2,
             pm_one_pole=90 - ph_p2)

    # closed-loop step bench: Cs 0.5, Ci 1, Cp 0.1, CL 0.3 pF, plus M1's own gate capacitance
    cs, ci, cp, cl = 0.5e-12, 1.0e-12, 0.1e-12, 0.3e-12
    c_in = cs + cp + m1["cgg"]
    c_out = cl + c_par
    beta_step = ci / (ci + c_in)
    c_eff = c_out + ci * c_in / (ci + c_in)
    # slewing: all of I_tail flows in one input device; the other is off and keeps only its overlap
    # and depletion charge, so its summing node (and that side's C_eff) is lighter. Each side slews
    # at (I_tail/2)/C_eff of its own side.
    m_off = dev("n", *size(sz, "inp"), vgs=0.3, vds=nodes["vf1"] - nodes["vt"], vsb=nodes["vt"])
    c_in_off = cs + cp + m_off["cgg"]
    c_eff_off = c_out + ci * c_in_off / (ci + c_in_off)
    sr = i_tail / 2 * (1 / c_eff + 1 / c_eff_off)
    step = 0.75
    # the input edge kicks the summing node, and Ci carries it straight to the output: the wrong way
    v_in = step * ci / cs                                  # the bench's differential step on the Cs plates
    kick_sum = v_in * cs / (cs + cp + m1["cgg"] + ci * c_out / (ci + c_out))
    feedthrough = -kick_sum * ci / (ci + c_out)
    # linear settling with the fold-node pole: s^2 + wp2 s + wp2 wc = 0; the slow root sets the tail
    wc, wp2 = beta_step * gm1 / c_eff, 2 * math.pi * fp2
    root = math.sqrt(max(wp2 ** 2 - 4 * wp2 * wc, 0.0))
    p1, p2 = (wp2 - root) / 2, (wp2 + root) / 2
    tau = 1 / p1
    v_lin = sr * tau
    slew_dist = step - feedthrough
    t_slew = max(slew_dist - v_lin, 0) / sr
    t_lin = tau * math.log(p2 / (p2 - p1) * min(slew_dist, v_lin) / (1e-3 * step))
    r.update(beta_step=beta_step, c_eff=c_eff, c_eff_off=c_eff_off, cgg_off=m_off["cgg"], sr_both_on=i_tail / c_eff, sr=sr, tau=tau, tau_one_pole=1 / wc, v_lin=v_lin,
             feedthrough=feedthrough, slew_dist=slew_dist, t_slew=t_slew, t_lin=t_lin,
             t_settle=t_slew + t_lin)

    # output swing: each side stays saturated between the two cascode stacks' Vdsat sums
    v_hi = VDD - mp3["vdsat"] - mp5["vdsat"]
    v_lo = mn3["vdsat"] + mn5["vdsat"]
    r.update(v_hi=v_hi, v_lo=v_lo, swing=2 * min(v_hi - VCM, VCM - v_lo))

    # thermal noise, input-referred, differential: 2 x 4kT gamma / gm1 x (1 + gm3/gm1 + gmn3/gm1)
    kt = K_B * 300.15
    gamma = 2 / 3
    ratio_p, ratio_n = mp3["gm"] / gm1, mn3["gm"] / gm1
    s_th = 2 * 4 * kt * gamma / gm1 * (1 + ratio_p + ratio_n)
    v_th = math.sqrt(s_th * (BW - F_LO))
    # 1/f: each device's gate-referred density from its own noise sweep, referred by (gm_x/gm1)^2
    fl = {}
    for k in ("m1", "mp3", "mn3"):
        x = d[k]
        kind = "p" if k.startswith("mp") else "n"
        keyname = {"m1": "inp", "mp3": "ptop", "mn3": "nbot"}[k]
        f, sv = flicker(kind, *size(sz, keyname), x["vgs"], x["vds"], vsb=nodes["vt"] if k == "m1" else 0.0)
        lo = (f >= 10) & (f <= 1000)
        slope = np.polyfit(np.log(f[lo]), np.log(sv[lo] ** 2), 1)[0]
        s1k = float(np.interp(math.log(1e3), np.log(f), sv ** 2))
        white = float(np.median(sv[(f > 3e7) & (f < 1e8)] ** 2))
        alpha = -slope
        integral = s1k * 1e3 ** alpha * ((BW ** (1 - alpha) - F_LO ** (1 - alpha)) / (1 - alpha)
                                          if abs(alpha - 1) > 1e-3 else math.log(BW / F_LO))
        fl[k] = dict(s1k=s1k, alpha=alpha, integral=integral, gamma=white * x["gm"] / (4 * kt))
    w_ref = {"m1": 1.0, "mp3": ratio_p ** 2, "mn3": ratio_n ** 2}
    v_fl_parts = {k: math.sqrt(2 * w_ref[k] * fl[k]["integral"]) for k in fl}
    v_fl = math.sqrt(sum(v ** 2 for v in v_fl_parts.values()))
    s_fl_1k = 2 * sum(w_ref[k] * fl[k]["s1k"] for k in fl)
    f_corner = 1e3 * (s_fl_1k / s_th) ** (1 / fl["m1"]["alpha"])
    s_th_dev = 2 * 4 * kt / gm1 * (fl["m1"]["gamma"] + fl["mp3"]["gamma"] * ratio_p + fl["mn3"]["gamma"] * ratio_n)
    r.update(s_th=s_th, v_th=v_th, v_th_dev=math.sqrt(s_th_dev * (BW - F_LO)), ratio_p=ratio_p, ratio_n=ratio_n, fl=fl, v_fl_parts=v_fl_parts,
             v_fl=v_fl, v_tot=math.hypot(v_th, v_fl), f_corner=f_corner)
    return r


# --------------------------------------------------------------------------- bias by hand
def r_poly(temp, rsh=1000.0, length=15.8e-6, width=2.0e-6):
    """ppolyf_u_1k resistance from its model card (sm141064.ngspice): body + two terminal heads."""
    r_dw, r_dl = 0.0148e-6, 3.85e-11
    l_eff, w_eff = length - 2 * r_dl, width - 2 * r_dw
    dt = temp - 25
    body = rsh * (l_eff / w_eff) * (1 - 9.39e-4 * dt + 2.51e-6 * dt ** 2)
    head = 85.45 * (1e-6 / w_eff) * (1 - 7.92e-3 * dt + 4.25e-5 * dt ** 2)
    return body + 2 * head


RES_CORNER = {"typical": 1000.0, "ss": 1200.0, "ff": 800.0, "sf": 1000.0, "fs": 1000.0}


def beta_multiplier(corner="typical", temp=27, vdd=VDD):
    """Solve VGS1(I) = VGS2(I) + I R with both VGS read off the device curves (M2 has 4x the width,
    so a quarter of the density, and its source sits at I R: body effect). Then the PMOS output
    mirror at VSD = VDD - 1 V, as in 07_bias.py."""
    R = r_poly(temp, RES_CORNER[corner])
    w, l, K = 10.0, 2.0, 4
    s1 = _sweep("n", w, l, 1, 0, 0, corner, temp, True)
    i_grid = np.geomspace(1e-6, 40e-6, 2000)
    vgs1 = vgs_at(s1, i_grid)
    vsbs = np.linspace(0.04, 0.16, 7)                    # M2's source sits at I R: interpolate between these
    vsg3, k_p, vd2 = 1.0, 1.0, vdd - 1.1
    for _ in range(3):
        # M2 carries I2 at a quarter of M1's density with its source at I2 R; M1 carries k_p I2 (MB4's copy)
        curves = np.array([vgs_at(_sweep("n", w, l, K, vd2 - v, v, corner, temp, False), i_grid) for v in vsbs])
        vgs2 = np.array([np.interp(i * R, vsbs, curves[:, j]) for j, i in enumerate(i_grid)])
        f = vgs_at(s1, k_p * i_grid) - vgs2 - i_grid * R      # > 0 at small I (n UT ln K beats I R)
        k = np.where((f[:-1] > 0) & (f[1:] <= 0))[0][0]
        i2 = float(i_grid[k] + f[k] / (f[k] - f[k + 1]) * (i_grid[k + 1] - i_grid[k]))
        vsg3 = dev("p", 20.0, 2.0, 1, i=i2, diode=True, corner=corner, temp=temp)["vgs"]
        vd2 = vdd - vsg3
        v_n1 = float(vgs_at(s1, k_p * i2))
        k_p = dev("p", 20.0, 2.0, 1, vgs=vsg3, vds=vdd - v_n1, corner=corner, temp=temp)["id"] / i2
    m1 = dev("n", w, l, 1, i=k_p * i2, diode=True, corner=corner, temp=temp)
    out = dev("p", 20.0, 2.0, 1, vgs=vsg3, vds=vdd - 1.0, corner=corner, temp=temp)
    return dict(R=R, i_ref=i2, i1=k_p * i2, k_p=k_p, i_out=out["id"], gmR=m1["gm"] * R,
                gmid=m1["gm"] / (k_p * i2), vgs1=m1["vgs"], vsg3=vsg3)


def bias_chain(i_ref, i1):
    """The bias network's mirrors (dsm_net.bias) by hand, with channel-length modulation read off
    the device curves: each copy runs at a different VDS from its diode. i_ref flows in MB3 (the
    PMOS diode, on the M2 side), i1 in MB1 (the NMOS diode)."""
    o1 = dsm_net.OTA1
    vsg3 = dev("p", 20.0, 2.0, 1, i=i_ref, diode=True)["vgs"]        # MB3, PMOS reference diode
    vgs1 = dev("n", 10.0, 2.0, 1, i=i1, diode=True)["vgs"]           # MB1, NMOS reference diode
    c = {}
    # vbt: MPT (20/2) copies into MRT, the tail at 1/4 width
    w, l, m = o1["tail"]
    vbt, i_mpt = 0.9, i_ref
    for _ in range(3):
        i_mpt = dev("p", 20.0, 2.0, 1, vgs=vsg3, vds=VDD - vbt)["id"]
        vbt = dev("n", w * m / 4, l, 1, i=i_mpt, diode=True)["vgs"]
    c.update(vbt=vbt, i_mpt=i_mpt)
    # vbn0: MPN (20/2) into MRN, a bottom source at 1/2 width
    w, l, m = o1["nbot"]
    vbn0, i_mpn = 0.9, i_ref
    for _ in range(3):
        i_mpn = dev("p", 20.0, 2.0, 1, vgs=vsg3, vds=VDD - vbn0)["id"]
        vbn0 = dev("n", w, l, 1, i=i_mpn, diode=True)["vgs"]
    c.update(vbn0=vbn0, i_mpn=i_mpn)
    # vbp: MNP (10/2) pulls from MRP, a top source at 1/4 width
    w, l, m = o1["ptop"]
    vbp, i_mnp = 2.2, i_ref
    for _ in range(3):
        i_mnp = dev("n", 10.0, 2.0, 1, vgs=vgs1, vds=vbp)["id"]
        vbp = VDD - dev("p", w * 0.875, l, 2, i=i_mnp, diode=True)["vgs"]
    c.update(vbp=vbp, i_mnp=i_mnp)
    # cascode biases: 2x mirrors into the 1/16-width replicas
    w, l, m = o1["ncas"]
    vcn, i_mpc = 1.2, 2 * i_ref
    for _ in range(3):
        i_mpc = dev("p", 20.0, 2.0, 2, vgs=vsg3, vds=VDD - vcn)["id"]
        vcn = dev("n", w / 16, l, m, i=i_mpc, diode=True)["vgs"]
    w, l, m = o1["pcas"]
    vcp, i_mnc = 2.0, 2 * i_ref
    for _ in range(3):
        i_mnc = dev("n", 10.0, 2.0, 2, vgs=vgs1, vds=vcp)["id"]
        vcp = VDD - dev("p", w / 16, l, m, i=i_mnc, diode=True)["vgs"]
    c.update(vcn=vcn, i_mpc=i_mpc, vcp=vcp, i_mnc=i_mnc, vsg3=vsg3, vgs1=vgs1)
    # startup: MS1 (0.5/20 PMOS, gate at ground) stays on and MS2 holds st near ground
    c["i_start"] = dev("p", 0.5, 20.0, 1, vgs=VDD, vds=VDD - 0.05)["id"]
    c["i_branches"] = i_ref + i1 + i_mpt + i_mpn + i_mnp + i_mpc + i_mnc + c["i_start"]
    return c


def ota_in_loop(sz, b):
    """An OTA on the real bias: tail and top currents from the mirrors (VGS from the bias network,
    VDS from the OTA's own nodes); the CMFB then sets the bottom current to I_top - I_tail/2 and
    moves vbn off vbn0 by whatever that takes, which shifts the output CM by the same amount."""
    i_tail, i_bot = 40e-6 * sz["tail"][0] * sz["tail"][2] / 11.0, 20e-6 * sz["nbot"][0] * sz["nbot"][2] / 20.0
    for _ in range(3):
        nodes = ota_nodes(sz, i_tail / 2, i_bot, b["vcn"], b["vcp"])
        i_tail = dev("n", *size(sz, "tail"), vgs=b["vbt"], vds=nodes["vt"])["id"]
        i_top = dev("p", *size(sz, "ptop"), vgs=VDD - b["vbp"], vds=VDD - nodes["vf1"])["id"]
        i_bot = i_top - i_tail / 2
    vbn = dev("n", *size(sz, "nbot"), i=i_bot, vds=nodes["vb1"])["vgs"]
    return dict(i_tail=i_tail, i_top=i_top, i_bot=i_bot, vbn=vbn, cm_shift=vbn - b["vbn0"], nodes=nodes)


# --------------------------------------------------------------------------- comparator
def comparator_hand():
    """Small-signal regeneration at the latch's metastable point. With clk high and the inputs
    equal, the balanced state is a DC solution (unstable, but the op point finds it by symmetry):
    outp = outn near VDD/2, and nodes a/b sit well above ground because the input pair is in
    triode. Linearised there, each output node obeys C dv/dt = -(gm_n,eff + gm_p) v_other - go v,
    so the difference grows as exp(t/tau) with
        tau = C_node / (gm_n,eff + gm_p - go),   gm_n,eff = gm3 / (1 + (gm3 + gmb3) / gds1)
    M3/M4 are degenerated by the input pair's triode resistance 1/gds1 (the tail node is a
    virtual ground for the difference). The device parameters come from that op point."""
    names = {"m1": "m.xc.m1", "m3": "m.xc.m3", "m4": "m.xc.m4", "m5": "m.xc.m5", "m6": "m.xc.m6",
             "m7": "m.xc.m7", "in": "m.xc.xb2.mn", "ip": "m.xc.xb2.mp"}
    ps = ("gm", "gmbs", "gds", "cgg", "cdd", "cdg", "capbd", "cgdo", "id")
    lets = "\n".join(f"let {k}_{q} = @{n}[{q}]" for k, n in names.items() for q in ps)
    prints = " ".join(f"{k}_{q}" for k in names for q in ps)
    deck = f"""* comparator metastable point
{spice.models('typical', mim=False, res=False)}
.temp 27
{dsm_net.subckts()}
VDD vdd 0 {VDD}
VSS vss 0 0
VCK ck 0 {VDD}
VP inp 0 {VCM}
VN inn 0 {VCM}
XC inp inn ck q qb vdd vss comp
.nodeset v(xc.outp)=1.6 v(xc.outn)=1.6 v(xc.a)=0.3 v(xc.b)=0.3
.control
op
{lets}
let v_out = v(xc.outp)
let v_a = v(xc.a)
let v_t = v(xc.t)
print {prints} v_out v_a v_t
.endc
.end
"""
    v = spice.meas(spice.run("hc_comp_op", deck))
    g = lambda k, q: abs(v[f"{k}_{q}"])
    drain = lambda k: g(k, "capbd") + g(k, "cgdo") + g(k, "cdd")
    # M3 and M5 have their gates on the other output, which moves the opposite way, so their drain
    # charge (transcapacitance Cdg, as in the OTA's input pair) loads this node as well
    c_drain = drain("m3") + drain("m5") + drain("m7") + g("m3", "cdg") + g("m5", "cdg")
    c_gate = g("m4", "cgg") + g("m6", "cgg") + g("m4", "cgdo") + g("m6", "cgdo")    # Miller on the far drain
    c_inv = g("in", "cgg") + g("ip", "cgg")
    c = c_drain + c_gate + c_inv
    r_s = 1 / g("m1", "gds")
    degen = 1 + (g("m3", "gm") + g("m3", "gmbs")) * r_s
    gm_n = g("m3", "gm") / degen
    go = g("m5", "gds") + g("m3", "gds") / degen
    return dict(c=c, c_drain=c_drain, c_gate=c_gate, c_inv=c_inv, gm3=g("m3", "gm"), gm_n=gm_n,
                gm_p=g("m5", "gm"), go=go, r_s=r_s, degen=degen, v_out=v["v_out"], v_a=v["v_a"], v_t=v["v_t"],
                i_latch=g("m3", "id"), tau=c / (gm_n + g("m5", "gm") - go),
                tau_naive=c / (g("m3", "gm") + g("m5", "gm")))


def comparator_regen_sim(dvs=(1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2)):
    """Simulated regeneration: time from the clock edge until |outp - outn| reaches VDD/2,
    vs input. In the linear regime that time is t0 - tau ln(dv), so the slope gives tau.
    Tight tolerances, because the default vntol (1 uV) is the size of the smallest inputs."""
    T, R_SRC, C_SRC = 40e-9, 5e3, 0.2e-12

    def one(dv):
        tag = f"hc_regen_{dv * 1e6:.0f}u"
        deck = f"""* comparator regeneration {tag}
{spice.models('typical', mim=False, res=False)}
.temp 27
{dsm_net.subckts()}
VDD vdd 0 {VDD}
VSS vss 0 0
VCK ck 0 PULSE(0 {VDD} {T / 2} 0.1n 0.1n {T / 2 - 0.1e-9} {T})
VP sp 0 {VCM + dv / 2}
VN sn 0 {VCM - dv / 2}
RP sp inp {R_SRC}
RN sn inn {R_SRC}
CP inp 0 {C_SRC}
CN inn 0 {C_SRC}
XC inp inn ck q qb vdd vss comp
.ic v(q)=0 v(qb)={VDD}
.options reltol=1e-5 vntol=1e-10 abstol=1e-15
.control
tran 2p {T / 2 + 4e-9} 0 2p
wrdata {tag}.txt v(ck) v(xc.outp)-v(xc.outn) v(xc.outp) v(xc.outn) v(xc.a) v(xc.b) v(xc.t)
.endc
.end
"""
        (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
        spice.run(tag, deck)
        d = spice.wrdata(f"{tag}.txt")
        t, ck, vd = d[:, 0], d[:, 1], d[:, 3]
        k = np.argmax((ck > VDD / 2) & (t > T / 4))
        t_ck = t[k - 1] + (VDD / 2 - ck[k - 1]) * (t[k] - t[k - 1]) / (ck[k] - ck[k - 1])
        j = np.argmax((np.abs(vd) > VDD / 2) & (t > t_ck))
        t_r = t[j - 1] + (VDD / 2 - abs(vd[j - 1])) * (t[j] - t[j - 1]) / (abs(vd[j]) - abs(vd[j - 1]))
        return t_r - t_ck

    with ThreadPoolExecutor(max_workers=5) as pool:
        times = list(pool.map(one, dvs))
    dvs, times = np.array(dvs), np.array(times)
    lin = dvs <= 1e-3
    slope, t0 = np.polyfit(np.log(dvs[lin]), times[lin], 1)
    return dict(dv=dvs, t=times, tau=-slope, t0=t0)


# --------------------------------------------------------------------------- clocks (liberty)
_lib_text = None


def lib_cell(cell):
    global _lib_text
    if _lib_text is None:
        _lib_text = LIB.read_text()
    name = f"cell(gf180mcu_fd_sc_mcu7t5v0__{cell})"
    a = _lib_text.index(name)
    b = _lib_text.find("\n  cell(", a + 10)
    block = _lib_text[a:b]
    caps = {m[1]: float(m[2]) for m in re.finditer(r"pin\((\w+)\)\s*\{[^}]*?\bcapacitance\s*:\s*([\d.eE+-]+)", block)}
    arcs = {}
    for t in re.split(r"\btiming\(\)\s*\{", block)[1:]:
        t = re.split(r"\binternal_power\(\)|\bpin\(", t)[0]
        rel = re.search(r'related_pin\s*:\s*"(\w+)"', t)[1]
        for m in re.finditer(r"\b(cell_rise|cell_fall|rise_transition|fall_transition)\(\w+\)\s*\{\s*"
                             r'index_1\("([^"]+)"\);\s*index_2\("([^"]+)"\);\s*values\(([^;]+)\);', t):
            i1 = np.array([float(x) for x in m[2].split(",")])
            i2 = np.array([float(x) for x in m[3].split(",")])
            rows = re.findall(r'"([^"]+)"', m[4])
            vals = np.array([[float(x) for x in r.split(",")] for r in rows])
            arcs[(rel, m[1])] = (i1, i2, vals)
    return caps, arcs


def lib_lookup(table, slew, load):
    i1, i2, vals = table
    col = np.array([np.interp(load, i2, row) for row in vals])
    return float(np.interp(slew, i1, col))


def stage(cell, pin, out_edge, slew, load):
    """Delay (50 % to 50 %) and output transition (30-70 %) of one cell arc from the liberty tables."""
    _, arcs = lib_cell(cell)
    d = lib_lookup(arcs[(pin, f"cell_{out_edge}")], slew, load)
    s = lib_lookup(arcs[(pin, f"{out_edge}_transition")], slew, load)
    return d, s


def clockgen_hand(load=0.3, fs=2e6):
    """Non-overlap and bottom-plate advance of dsm_net.clkgen_subckt from the cell tables, in the
    11_clockgen.py bench (0.3 pF on every output). Transitions are 30-70 % in the liberty file,
    so a 20 % or 80 % crossing sits 0.75 transition from the 50 % point."""
    cap = {c: lib_cell(c)[0] for c in ("dlyd_1", "buf_4", "inv_4", "nor2_1")}
    c_dly, c_buf, c_inv, c_nor = cap["dlyd_1"]["I"], cap["buf_4"]["I"], cap["inv_4"]["I"], cap["nor2_1"]["A2"]
    c_tap = c_dly + c_buf + c_inv                       # an early tap drives the next chain + buf_4 + inv_4
    # phase 2 turning off: b2 falls, phi2d (buf_4) falls, phi2d_b (inv_4) rises
    s = 0.5
    for _ in range(2):                                  # settle the slew coming down the delay chain
        _, s = stage("dlyd_1", "I", "fall", s, c_dly)
    _, s_b2 = stage("dlyd_1", "I", "fall", s, c_buf + c_inv)
    d_buf_f, s_ph2d = stage("buf_4", "I", "fall", s_b2, load + c_nor)
    d_inv_r, s_ph2db = stage("inv_4", "I", "rise", s_b2, load)
    t_off = max(0.75 * s_ph2d, (d_inv_r - d_buf_f) + 0.75 * s_ph2db)      # relative to phi2d at 50 %
    # phase 1 turning on: n1 = NOR(clk, phi2d) rises, three dlyd_1, then buf_4 / inv_4
    d_nor, s = stage("nor2_1", "A2", "rise", s_ph2d, c_dly)
    t = d_nor
    for j in range(3):
        d, s = stage("dlyd_1", "I", "rise", s, c_dly if j < 2 else c_tap)
        t += d
    d_buf_r, s_ph1 = stage("buf_4", "I", "rise", s, load)
    d_inv_f, s_ph1b = stage("inv_4", "I", "fall", s, load)
    t_on = min(t + d_buf_r - 0.75 * s_ph1, t + d_inv_f - 0.75 * s_ph1b)
    non_overlap = t_on - t_off
    # bottom-plate advance: phi1 (from a1) falls two dlyd_1 before phi1d (from b1) at 50 %
    s = 0.5
    for _ in range(2):
        _, s = stage("dlyd_1", "I", "fall", s, c_dly)
    _, s_a1 = stage("dlyd_1", "I", "fall", s, c_tap)
    d_b1a, s1 = stage("dlyd_1", "I", "fall", s_a1, c_dly)
    d_b1b, s_b1 = stage("dlyd_1", "I", "fall", s1, c_buf + c_inv)
    d_ph1, _ = stage("buf_4", "I", "fall", s_a1, load)
    d_ph1d, _ = stage("buf_4", "I", "fall", s_b1, load + c_nor)
    bp = d_b1a + d_b1b + d_ph1d - d_ph1
    # supply current: eight outputs, each charged once per period, plus no internal power
    idd = 8 * load * 1e-12 * VDD * fs
    # one dlyd_1 inside a chain of them (input slew from the previous dlyd_1, one dlyd_1 load)
    s_r = s_f = 0.5
    for _ in range(3):
        d_r, s_r = stage("dlyd_1", "I", "rise", s_r, c_dly)
        d_f, s_f = stage("dlyd_1", "I", "fall", s_f, c_dly)
    return dict(non_overlap=non_overlap * 1e-9, t_on=t_on, t_off=t_off, d_nor=d_nor, bp=bp * 1e-9, idd=idd,
                d_dly_rise=d_r * 1e-9, d_dly_fall=d_f * 1e-9)


def dlyd_transistor(junction_ext=0.6e-6):
    """One dlyd_1 between two others, simulated from the PDK's standard-cell spice netlist (the one
    11_clockgen.py and the loop use). Its nfet_05v0 / pfet_05v0 instances carry no ad/as/pd/ps, so
    the subcircuit defaults (0) leave out every junction capacitance, and there is no wiring. The
    second run adds drain and source areas for a typical diffusion extension, to see how much of the
    gap to the liberty file that accounts for."""
    text = spice.STDCELL_SPICE.read_text()
    a_ = text.index(f".SUBCKT {dsm_net.SC}dlyd_1 ")
    b_ = text.index(".ENDS", a_) + 5
    lines = []
    for line in text[a_:b_].replace(f"{dsm_net.SC}dlyd_1 ", f"{dsm_net.SC}dlyd_1j ").splitlines():
        m = re.search(r"\bW=([0-9.eE+-]+)", line)
        if line.startswith("X_") and m:
            w = float(m.group(1))
            line += (f" ad={w * junction_ext:.4e} as={w * junction_ext:.4e}"
                     f" pd={2 * (w + junction_ext):.4e} ps={2 * (w + junction_ext):.4e}")
        lines.append(line)
    res = {}
    for tag, cell, extra in (("hc_dlyd", "dlyd_1", ""), ("hc_dlyd_j", "dlyd_1j", "\n".join(lines))):
        deck = f"""* dlyd_1 chain, PDK cell netlist {tag}
{spice.models('typical', mim=False, res=False, stdcells=True)}
{extra}
.temp 25
VDD vdd 0 {VDD}
VIN a 0 PULSE(0 {VDD} 5n 1.25n 1.25n 25n 60n)
X1 a b vdd vdd 0 0 {dsm_net.SC}{cell}
X2 b c vdd vdd 0 0 {dsm_net.SC}{cell}
X3 c d vdd vdd 0 0 {dsm_net.SC}{cell}
.control
tran 5p 60n
meas tran t_rise trig v(b) val={VDD / 2} rise=1 targ v(c) val={VDD / 2} rise=1
meas tran t_fall trig v(b) val={VDD / 2} fall=1 targ v(c) val={VDD / 2} fall=1
.endc
.end
"""
        v = spice.meas(spice.run(tag, deck))
        res[tag] = (v["t_rise"], v["t_fall"])
    return dict(rise=res["hc_dlyd"][0], fall=res["hc_dlyd"][1], rise_j=res["hc_dlyd_j"][0],
                fall_j=res["hc_dlyd_j"][1], ext=junction_ext)


# --------------------------------------------------------------------------- references
def ladder_hand(i_ladder=30e-6, fs=2e6):
    """Reference droop from the DAC's average current. Every cycle exactly one DAC cap per integrator
    goes to VREFP (and the other to VREFN), whatever v is, so each draws Cdac (VREFP - VCM)."""
    taps = (VCM + 1.0, VCM, VCM - 1.0)
    seg = (VDD - taps[0], taps[0] - taps[1], taps[1] - taps[2], taps[2])
    r = [s_ / i_ladder for s_ in seg]
    g = np.array([[1 / r[0] + 1 / r[1], -1 / r[1], 0],
                  [-1 / r[1], 1 / r[1] + 1 / r[2], -1 / r[2]],
                  [0, -1 / r[2], 1 / r[2] + 1 / r[3]]])
    z = np.linalg.inv(g)                                # nodes P, M, N with VDD and ground as AC ground
    c_dac = (dsm_net.CAPS["cs1"] + dsm_net.CAPS["cs2"]) / dsm_net.SPREAD
    q = c_dac * 1.0                                      # Cdac x (VREFP - VCM), per cycle, per node
    i_dac = q * fs
    dv = i_dac * (z[0, 0] + z[2, 2] - 2 * z[0, 2])
    kick = q / dsm_net.DECAP
    return dict(r=r, z_pp=z[0, 0], z_pn=z[0, 2], i_dac=i_dac, vref=2.0 - dv, droop=dv, kick=kick,
                tau=z[0, 0] * dsm_net.DECAP)


# --------------------------------------------------------------------------- switches
def switch_hand():
    """Transmission-gate on-resistance at VCM (deep triode, VDS ~ 0) and the sampling time constant:
    the input-side switch and the bottom-plate switch in series with Cs1."""
    n = dev("n", 2.0, 0.28, 1, vgs=VDD - VCM, vds=0.01, vsb=VCM)
    p = dev("p", 4.0, 0.28, 1, vgs=VCM, vds=0.01, vsb=VDD - VCM)
    ron = 1 / (n["gds"] + p["gds"])
    tau = 2 * ron * dsm_net.CAPS["cs1"]
    return dict(ron=ron, tau=tau, n_tau=(250e-9 - 2 * dsm_net.T_NO) / tau)


# --------------------------------------------------------------------------- simulated numbers
def sim_numbers():
    R = spice.RESULTS
    s = {}
    ota = (R / "ota_fc.txt").read_text()
    row = re.search(r"^tt_27C_3v3\s+(.*)$", ota, re.M)[1].split()
    s.update(adc=float(row[0]), gbw=float(row[1]) * 1e6, fc=float(row[2]) * 1e6, pm=float(row[3]),
             swing=float(row[6]), a16=float(row[7].split("/")[0]), vn=float(row[8]) * 1e-6,
             f_corner=float(row[9]) * 1e3, sr=float(row[10]) * 1e6, t_settle=float(row[11]) * 1e-9)
    ops = {m[1]: dict(vds=float(m[2]), vdsat=float(m[3]), id=float(m[4]) * 1e-6, gm=float(m[5]) * 1e-6)
           for m in re.finditer(r"^\s+(\w+)\s+Vds\s+([+-][\d.]+)\s+Vdsat\s+([+-][\d.]+)\s+Id\s+([+-][\d.]+) uA\s+gm\s+([\d.]+) uS",
                                ota, re.M)}
    s["ops"] = ops
    s["cgg1"] = float(re.search(r"Cgg \(M1\) (\d+) fF", ota)[1]) * 1e-15
    nz = {m[1].strip(): (float(m[2]) * 1e-6, float(m[3]) * 1e-6)
          for m in re.finditer(r"^\s+(.+?)\s+1/f\s+([\d.]+)\s+thermal\s+([\d.]+)", ota, re.M)}
    s["noise"] = nz
    s["v_fl"] = math.sqrt(sum(a ** 2 for a, _ in nz.values()))
    s["v_th"] = math.sqrt(sum(b ** 2 for _, b in nz.values()))
    step = spice.OUT / "ota_tt_27C_3v3_step_tran.txt"           # written by 08_ota_fc.py
    if step.exists():
        d = np.loadtxt(step)
        t, y = d[:, 0], d[:, 1]
        y0, yf = np.interp(99e-9, t, y), np.mean(y[t > 350e-9])
        e = np.abs(y - yf)
        m = (t > 125e-9) & (t < 145e-9) & (e > 1e-6)
        s["tau_step"] = -1 / np.polyfit(t[m], np.log(e[m]), 1)[0]
        s["feedthrough"] = float(np.interp(101e-9, t, y) - y0)
    else:
        s["tau_step"] = s["feedthrough"] = float("nan")

    mod = (R / "modulator.txt").read_text()
    row = re.search(r"^tt_27C_3v3\s+(.*)$", mod, re.M)[1].split()
    s["vref"], s["idd"] = float(row[9]), float(row[10]) * 1e-6
    cm1, cm2 = (row[7].split(".."), row[8].split(".."))
    s["cm1"], s["cm2"] = np.mean([float(x) for x in cm1]), np.mean([float(x) for x in cm2])
    for name, key in (("ota1 tail", "tail1"), ("ota1 bottom", "bot1"), ("ota2 tail", "tail2"),
                      ("ota2 bottom", "bot2"), ("bias ref", "iref_loop")):
        s[key] = float(re.search(rf"^\s+{name}\s+([\d.]+)", mod, re.M)[1]) * 1e-6
    for k in ("cm1", "cm2"):
        seq = np.array([float(x) for x in re.search(rf"^\s+tt_27 {k}:\s+(.*)$", mod, re.M)[1].split()])
        e = s[k] - seq
        s[f"{k}_ratio"] = float((e[10] / e[1]) ** (1 / 9))
        s[f"{k}_seq"] = seq

    comp = (R / "comparator.txt").read_text()
    row = re.search(r"^tt_27C_3v3\s+(.*)$", comp, re.M)[1].split()
    s["t_dec_1m"], s["t_dec_30u"] = float(row[0]) * 1e-9, float(row[4]) * 1e-9

    clk = (R / "clockgen.txt").read_text()
    rows = re.findall(r"^tt_27C_3v3\s+(.*)$", clk, re.M)
    r2, r5 = rows[0].split(), rows[1].split()
    s.update(no=min(float(r2[1]), float(r2[2])) * 1e-9, bp=float(r2[3]) * 1e-9,
             idd_clk2=float(r2[7]) * 1e-6, idd_clk5=float(r5[7]) * 1e-6)

    b = (R / "bias.txt").read_text()
    s["bias"] = {m[1]: float(m[2]) * 1e-6 for m in re.finditer(r"^\s+(\w+)\s+I =\s+([\d.]+) uA", b, re.M)}
    return s


# --------------------------------------------------------------------------- report
def main():
    sim = sim_numbers()
    with ThreadPoolExecutor(max_workers=1) as pool:
        f_cmp = pool.submit(comparator_regen_sim)          # the only circuit sim; runs beside the lookups
        o = ota1_hand()
        bias = {c: beta_multiplier(corner, temp, vdd) for c, (corner, temp, vdd) in BIAS_CASES.items()}
        regen = f_cmp.result()
    ch = comparator_hand()
    clk2, clk5 = clockgen_hand(fs=2e6), clockgen_hand(fs=5e6)
    lad = ladder_hand()
    swh = switch_hand()
    b = bias_chain(bias["tt_27C_3v3"]["i_ref"], bias["tt_27C_3v3"]["i1"])
    dl = dlyd_transistor()
    l1 = ota_in_loop(dsm_net.OTA1, b)
    l2 = ota_in_loop(dsm_net.OTA2, b)
    i_total = 30e-6 + 2 * l1["i_top"] + 2 * l2["i_top"] + b["i_branches"]

    kt = K_B * 300.15
    tt = bias["tt_27C_3v3"]
    # rows: (block, quantity, hand, sim, unit, scale, kind, how)
    rows = [
        ("OTA1", "input-pair gm", o["gm1"], sim["ops"]["m1"]["gm"], "µS", 1e6, "%",
         f"gm/ID = {o['gmid1']:.1f} read off the L = 2 µm curve at 20 µA, VSB = {o['nodes']['vt']:.2f} V"),
        ("OTA1", "DC gain", o["a0_db"], sim["adc"], "dB", 1, "d",
         "gm1 · [(gm+gmb)5 ro5 (ro3 ∥ ro1)] ∥ [(gm+gmb)n5 ron5 ron3]"),
        ("OTA1", "unity-gain frequency", o["gbw"], sim["gbw"], "MHz", 1e-6, "%",
         f"gm1 / 2π(0.70 pF + {o['c_par'] * 1e15:.0f} fF of cascode drains)"),
        ("OTA1", "loop crossover (β = 0.59)", o["fc"], sim["fc"], "MHz", 1e-6, "%", "β · GBW"),
        ("OTA1", "phase margin", o["pm"], sim["pm"], "°", 1, "d",
         f"90° − {o['ph_p2']:.1f}° (fold node: gm5 / 2π·{o['c_f1'] * 1e15:.0f} fF = {o['fp2'] / 1e6:.0f} MHz) "
         f"− {o['ph_in']:.1f}° (input pair: atan(ω|Cdg|/gm1), fT = {o['f_t1'] / 1e6:.0f} MHz)"),
        ("OTA1", "slew rate (diff.)", o["sr"], sim["sr"], "V/µs", 1e-6, "%",
         f"(I_tail/2)(1/C_eff,on + 1/C_eff,off) = 20 µA (1/{o['c_eff'] * 1e12:.3f} + 1/{o['c_eff_off'] * 1e12:.3f} pF): "
         f"the off device's Cgg drops to {o['cgg_off'] * 1e15:.0f} fF"),
        ("OTA1", "output kick at the input edge", o["feedthrough"], sim["feedthrough"], "V", 1, "%",
         "−ΔVin · Cs/(Cs+Cp+Cgg+Ci∥CL) · Ci/(Ci+CL), ΔVin = 1.5 V: the wrong way, through Ci"),
        ("OTA1", "linear settling τ", o["tau"], sim["tau_step"], "ns", 1e9, "%",
         f"slow root of s² + ωp2 s + ωp2 ωc (one pole alone: {o['tau_one_pole'] * 1e9:.2f} ns); sim: fit to the tail"),
        ("OTA1", "0.1 % settling, 0.75 V step", o["t_settle"], sim["t_settle"], "ns", 1e9, "%",
         f"slew {o['slew_dist']:.2f} V (step + kick) in {o['t_slew'] * 1e9:.1f} ns, then {o['t_lin'] * 1e9:.1f} ns linear"),
        ("OTA1", "output swing (diff. peak)", o["swing"], sim["swing"], "V", 1, "%",
         "2 · min(VDD − Vdsat,p3 − Vdsat,p5 − VCM, VCM − Vdsat,n3 − Vdsat,n5); sim: gain ≥ 40 dB"),
        ("OTA1", "thermal noise in band", o["v_th"], sim["v_th"], "µV", 1e6, "%",
         f"2 · (8kT/3) / gm1 · (1 + gm,p3/gm1 + gm,n3/gm1) · 7.8 kHz with γ = 2/3; BSIM's own γ gives {o['v_th_dev'] * 1e6:.2f} µV"),
        ("OTA1", "1/f noise in band", o["v_fl"], sim["v_fl"], "µV", 1e6, "%",
         "each device's own 1/f density, referred by (gm_x/gm1)², integrated 10 Hz–7.8 kHz"),
        ("OTA1 on real bias", "tail current", l1["i_tail"], sim["tail1"], "µA", 1e6, "%",
         "the bias mirrors with each copy's own VDS (channel-length modulation)"),
        ("OTA1 on real bias", "bottom-source current", l1["i_bot"], sim["bot1"], "µA", 1e6, "%",
         "I_top − I_tail/2: the CMFB moves vbn until this holds"),
        ("CMFB", "output CM error kept per cycle", 2 / 3, sim["cm1_ratio"], "", 1, "%",
         "Cc / (Cc + Cs_cm) = 0.2 / 0.3 from charge sharing; sim: fit to the start-up transient"),
        ("CMFB", "OTA1 output CM − VCM", l1["cm_shift"], sim["cm1"] - VCM, "mV", 1e3, "dm",
         "vbn − vbn0: the gate shift the bottom sources need off their replica's VDS"),
        ("CMFB", "OTA2 output CM − VCM", l2["cm_shift"], sim["cm2"] - VCM, "mV", 1e3, "dm",
         "same, OTA2 at 1/4 width"),
        ("Comparator", "regeneration τ", ch["tau"], regen["tau"], "ps", 1e12, "%",
         f"C_node / (gm3/(1 + gm3/gds1) + gm5 − go) at the metastable point, C_node = {ch['c'] * 1e15:.1f} fF"),
        ("Clocks", "one dlyd_1 delay (rising)", clk2["d_dly_rise"], dl["rise"], "ns", 1e9, "%",
         "liberty table (cells characterised from extracted layout) vs the PDK's cell netlist"),
        ("Clocks", "non-overlap", clk2["non_overlap"], sim["no"], "ns", 1e9, "%",
         "NOR2 + 3 dlyd_1 + inv_4 from the liberty tables, 20 %/80 % TG-off points"),
        ("Clocks", "bottom-plate advance", clk2["bp"], sim["bp"], "ns", 1e9, "%", "two dlyd_1 falling delays"),
        ("Clocks", "supply current, 2 MHz", clk2["idd"], sim["idd_clk2"], "µA", 1e6, "%",
         "8 outputs × 0.3 pF × VDD × fs (no internal power)"),
        ("Clocks", "supply current, 5 MHz", clk5["idd"], sim["idd_clk5"], "µA", 1e6, "%", "same"),
        ("References", "VREFP − VREFN in operation", lad["vref"], sim["vref"], "V", 1, "%",
         f"2 V − I_dac (Z_PP + Z_NN − 2Z_PN), I_dac = Cdac · 1 V · fs = {lad['i_dac'] * 1e6:.2f} µA"),
        ("Bias", "reference current", tt["i_out"], sim["bias"]["tt_27C_3v3"], "µA", 1e6, "%",
         f"solve VGS1(I) = VGS2(I) + I·R on the device curves, R = {tt['R'] / 1e3:.2f} kΩ from the model card"),
        ("Bias", "current at 0 °C", bias["tt_0C_3v3"]["i_out"] / tt["i_out"] - 1,
         sim["bias"]["tt_0C_3v3"] / sim["bias"]["tt_27C_3v3"] - 1, "%", 100, "dp", "same solve at 0 °C"),
        ("Bias", "current at 85 °C", bias["tt_85C_3v3"]["i_out"] / tt["i_out"] - 1,
         sim["bias"]["tt_85C_3v3"] / sim["bias"]["tt_27C_3v3"] - 1, "%", 100, "dp", "same solve at 85 °C"),
        ("Bias", "current at ff, 0 °C, 3.6 V", bias["ff_0C_3v6"]["i_out"] / tt["i_out"] - 1,
         sim["bias"]["ff_0C_3v6"] / sim["bias"]["tt_27C_3v3"] - 1, "%", 100, "dp",
         "same solve, ff devices and the res_ff sheet (800 Ω/sq)"),
        ("Bias", "current at ss, 85 °C, 3.0 V", bias["ss_85C_3v0"]["i_out"] / tt["i_out"] - 1,
         sim["bias"]["ss_85C_3v0"] / sim["bias"]["tt_27C_3v3"] - 1, "%", 100, "dp",
         "same solve, ss devices and the res_ss sheet (1200 Ω/sq)"),
        ("Chip", "supply current (ideal clocks)", i_total, sim["idd"], "µA", 1e6, "%",
         "ladder 30 + OTA1 2·I_top + OTA2 2·I_top + bias branches + startup"),
    ]

    def gap(h, s_, kind, scale):
        if kind == "%":
            return f"{(s_ / h - 1) * 100:+.0f} %"
        if kind == "d":
            return f"{s_ - h:+.1f}"
        if kind == "dm":
            return f"{(s_ - h) * scale:+.1f} mV"
        return f"{(s_ - h) * scale:+.1f} pt"

    def fmt(v, scale):
        x = v * scale
        return f"{x:.3g}" if abs(x) < 100 else f"{x:.0f}"

    out = ["Hand calculations vs simulation, block by block (sim/ngspice/13_hand_calc.py)",
           "Device parameters come from single-transistor sweeps at each device's own W, L, current and",
           "terminal voltages (the gm/ID lookup); the circuit equations are written out by hand. Clock",
           "timing comes from the tt / 25 C / 3.3 V liberty file. Simulated numbers come from the results",
           "files (tt, 27 C, 3.3 V); only the comparator's regeneration sweep is new.", "",
           f"{'block':18s} {'quantity':30s} {'hand':>8s} {'sim':>8s} {'unit':5s} {'sim−hand':>9s}   hand calculation"]
    js = []
    for blk, qty, h, s_, unit, scale, kind, how in rows:
        g = gap(h, s_, kind, scale)
        out.append(f"{blk:18s} {qty:30s} {fmt(h, scale):>8s} {fmt(s_, scale):>8s} {unit:5s} {g:>9s}   {how}")
        js.append(dict(block=blk, quantity=qty, hand=h * scale, sim=s_ * scale, unit=unit, gap=g, how=how,
                       ratio=(s_ / h) if kind == "%" else None))

    dly_ratio = dl["rise"] / clk2["d_dly_rise"]
    ktc = math.sqrt(4 * kt * (0.5e-12 + 0.25e-12)) / 0.5e-12
    out += ["", "The larger gaps, and why:",
            f"  thermal noise    The hand uses the textbook γ = 2/3. BSIM's γ for these devices, read off each one's",
            f"                   own noise sweep, is {o['fl']['m1']['gamma']:.2f} / {o['fl']['mp3']['gamma']:.2f} / "
            f"{o['fl']['mn3']['gamma']:.2f} (input / top / bottom); with those the hand gives {o['v_th_dev'] * 1e6:.2f} µV.",
            "  comparator τ     The hand is the growth rate at the exact metastable point. In the transient the latch",
            "                   regenerates while its outputs are still falling toward that point and the PMOS pair is",
            "                   still turning on, so the measured slope is a little slower.",
            "  CMFB per cycle   Charge sharing between Cc and Cs_cm alone gives 2/3; the transistor-level loop keeps",
            "                   0.71 of the error each cycle. Not traced further: 7 % on a start-up transient that is",
            "                   over in 10 cycles (5 µs) does not matter.",
            "  output swing     Different criteria: the hand gives the edge of saturation, the sim where the small-",
            "                   signal gain falls below 40 dB, which is a little past it.",
            f"  clock cells      Not a hand-calculation error. The liberty file says one dlyd_1 takes "
            f"{clk2['d_dly_rise'] * 1e9:.2f} ns; the PDK's",
            f"                   spice netlist of the same cell gives {dl['rise'] * 1e9:.2f} ns ({dly_ratio:.2f}x). "
            "That netlist instantiates nfet_05v0 /",
            "                   pfet_05v0 with ad = as = pd = ps = 0, so it has no junction capacitance and no wiring.",
            f"                   Adding junction areas for a {dl['ext'] * 1e6:.1f} µm diffusion takes it to "
            f"{dl['rise_j'] * 1e9:.2f} ns; the rest is presumably",
            "                   the layout wiring the liberty characterisation includes. The liberty is what the digital",
            "                   flow signs off with, so plan for the clock generator in silicon being about",
            f"                   {1 / dly_ratio:.1f}x slower than 11_clockgen.py says: non-overlap "
            f"{clk2['non_overlap'] * 1e9:.1f} ns and bottom-plate",
            f"                   advance {clk2['bp'] * 1e9:.1f} ns at tt (sim 4.4 / 3.6 ns). Both only get safer; the cost "
            "is settling time,",
            "                   covered in PLAN.md finding 14.",
            "  clock current    C·V·f of the 0.3 pF loads only; the cells' own internal nodes draw the rest.",
            ]

    # derivation details
    n = o["nodes"]
    d = o["dev"]
    out += ["", "OTA1 bias point by hand (sizing bench: ideal 40 uA tail, 20 uA bottom):",
            f"  vcn = VGS(ncas/16, 20 uA, diode) = {o['vcn']:.3f} V   vcp = VDD - VSG(pcas/16, 20 uA, diode) = {o['vcp']:.3f} V",
            f"  cascode node b1 = vcn - VGS(MN5) = {n['vb1']:.3f} V   fold node f1 = vcp + VSG(MP5) = {n['vf1']:.3f} V   "
            f"tail node = VCM - VGS(M1) = {n['vt']:.3f} V",
            "  device   |VDS|    |VGS|   Vdsat      ID      gm   gm/ID    gm/gds     Cgg   Cdb+Cgdo   (sim op: |VDS|, gm)"]
    for k in ("m1", "mt", "mp3", "mp5", "mn5", "mn3"):
        x = d[k]
        so = sim["ops"].get(k, {})
        out.append(f"  {k:6s} {x['vds']:7.3f}  {x['vgs']:7.3f}  {x['vdsat']:6.3f}  {x['id'] * 1e6:6.1f}uA "
                   f"{x['gm'] * 1e6:6.1f}uS {x['gm'] / x['id']:6.1f}  {x['gm'] / x['gds']:8.0f}  "
                   f"{x['cgg'] * 1e15:5.0f}fF  {(x['capbd'] + x['cgdo']) * 1e15:6.1f}fF   "
                   f"({abs(so.get('vds', float('nan'))):.3f} V, {so.get('gm', float('nan')) * 1e6:.1f} uS)")
    out += [f"  R_up = {o['r_up'] / 1e6:.1f} MΩ, R_down = {o['r_dn'] / 1e6:.1f} MΩ, R_out = {o['r_out'] / 1e6:.1f} MΩ "
            f"-> A0 = {o['a0']:.0f} ({o['a0_db']:.1f} dB)",
            f"  phase: fold-node pole alone gives PM {o['pm_one_pole']:.1f}°; M1's |Cdg| = {d['m1']['cdg'] * 1e15:.0f} fF "
            f"adds {o['ph_in']:.1f}° at fc",
            f"  step bench: β = {o['beta_step']:.3f} (Cgg of M1 = {d['m1']['cgg'] * 1e15:.0f} fF on the summing node), "
            f"C_eff = {o['c_eff'] * 1e12:.3f} pF, one-pole τ = C_eff/(β gm1) = {o['tau_one_pole'] * 1e9:.2f} ns, "
            f"two-pole τ = {o['tau'] * 1e9:.2f} ns, V_lin = SR·τ = {o['v_lin']:.3f} V",
            f"  slewing: C_eff {o['c_eff'] * 1e12:.3f} pF on the side whose input device is on, {o['c_eff_off'] * 1e12:.3f} pF "
            f"on the other (both on: SR would be {o['sr_both_on'] / 1e6:.1f} V/µs)",
            f"  the input edge kicks the output {o['feedthrough']:+.3f} V (sim {sim['feedthrough']:+.3f} V), so the OTA "
            f"slews {o['slew_dist']:.2f} V for a {0.75:.2f} V step",
            f"  swing: each side saturated from {o['v_lo']:.3f} to {o['v_hi']:.3f} V",
            f"  noise: gm,p3/gm1 = {o['ratio_p']:.2f}, gm,n3/gm1 = {o['ratio_n']:.2f}; thermal floor "
            f"{math.sqrt(o['s_th']) * 1e9:.1f} nV/√Hz differential (γ = 2/3); 1/f corner {o['f_corner'] / 1e3:.0f} kHz "
            f"(sim {sim['f_corner'] / 1e3:.1f} kHz, measured against a 1–3 MHz floor)",
            "  1/f by device (gate-referred at 1 kHz, slope, input-referred in band; device γ from its white floor):"]
    names = {"m1": "M1/M2 input pair", "mp3": "MP3/MP4 top sources", "mn3": "MN3/MN4 bottom sources"}
    for k, f_ in o["fl"].items():
        so = sim["noise"].get(names[k], (float("nan"), float("nan")))
        out.append(f"    {names[k]:24s} {math.sqrt(f_['s1k']) * 1e9:6.1f} nV/√Hz  f^-{f_['alpha']:.2f}  "
                   f"{o['v_fl_parts'][k] * 1e6:5.2f} µV (sim {so[0] * 1e6:.2f})   γ {f_['gamma']:.2f}")
    out += ["", "Bias network by hand (tt): mirrors with channel-length modulation",
            f"  core: {bias['tt_27C_3v3']['i_ref'] * 1e6:.2f} uA in M2, {bias['tt_27C_3v3']['i1'] * 1e6:.2f} uA in M1 "
            f"(the MB4 copy runs at a higher VSD), gm1·R = {bias['tt_27C_3v3']['gmR']:.2f} "
            f"(square law 2(1 − 1/√K) = 1.00, weak inversion ln K = 1.39), gm/ID of MB1 = {bias['tt_27C_3v3']['gmid']:.1f}",
            f"  vbt {b['vbt']:.3f} V ({b['i_mpt'] * 1e6:.2f} uA), vbn0 {b['vbn0']:.3f} V ({b['i_mpn'] * 1e6:.2f} uA), "
            f"vbp {b['vbp']:.3f} V ({b['i_mnp'] * 1e6:.2f} uA), vcn {b['vcn']:.3f} V, vcp {b['vcp']:.3f} V",
            f"  OTA1: tail {l1['i_tail'] * 1e6:.2f} uA, top {l1['i_top'] * 1e6:.2f} uA, bottom {l1['i_bot'] * 1e6:.2f} uA, "
            f"vbn - vbn0 = {l1['cm_shift'] * 1e3:+.1f} mV",
            f"  OTA2: tail {l2['i_tail'] * 1e6:.2f} uA, top {l2['i_top'] * 1e6:.2f} uA, bottom {l2['i_bot'] * 1e6:.2f} uA, "
            f"vbn - vbn0 = {l2['cm_shift'] * 1e3:+.1f} mV",
            f"  bias branches {b['i_branches'] * 1e6:.1f} uA (startup leg {b['i_start'] * 1e6:.2f} uA)", "",
            "Bias reference over PVT by hand (output mirror at VSD = VDD - 1 V, as in 07_bias.py):",
            f"  {'case':12s} {'R':>8s} {'hand':>8s} {'sim':>8s}   {'hand Δ':>7s} {'sim Δ':>7s}"]
    h0, s0 = bias["tt_27C_3v3"]["i_out"], sim["bias"]["tt_27C_3v3"]
    for c, x in bias.items():
        out.append(f"  {c:12s} {x['R'] / 1e3:6.2f}kΩ {x['i_out'] * 1e6:6.2f}uA {sim['bias'][c] * 1e6:6.2f}uA   "
                   f"{(x['i_out'] / h0 - 1) * 100:+6.1f}% {(sim['bias'][c] / s0 - 1) * 100:+6.1f}%")
    t_hot, t_cold, t_nom = 358.15, 273.15, 300.15
    sq = lambda T: (T / t_nom) ** 1.5 / (r_poly(T - 273.15) / r_poly(27)) ** 2
    wk = lambda T: (T / t_nom) / (r_poly(T - 273.15) / r_poly(27))
    out += [f"  textbook limits: square law I ∝ 1/(µR²), µ ∝ T^-1.5: {(sq(t_cold) - 1) * 100:+.0f} % at 0 °C, "
            f"{(sq(t_hot) - 1) * 100:+.0f} % at 85 °C;",
            f"                   weak inversion I = n·UT·ln K / R: {(wk(t_cold) - 1) * 100:+.0f} % at 0 °C, "
            f"{(wk(t_hot) - 1) * 100:+.0f} % at 85 °C", "",
            "Comparator by hand, at the metastable point (clk high, inputs equal):",
            f"  outp = outn = {ch['v_out']:.3f} V, a = b = {ch['v_a']:.3f} V, tail {ch['v_t']:.3f} V, {ch['i_latch'] * 1e6:.0f} uA per side",
            f"  C_node = drains {ch['c_drain'] * 1e15:.1f} + cross-coupled gates (with Miller) {ch['c_gate'] * 1e15:.1f} "
            f"+ inverter input {ch['c_inv'] * 1e15:.1f} = {ch['c'] * 1e15:.1f} fF",
            f"  gm3 {ch['gm3'] * 1e6:.0f} uS degenerated by 1/gds1 = {ch['r_s']:.0f} Ω (÷{ch['degen']:.2f}) -> "
            f"{ch['gm_n'] * 1e6:.0f} uS; gm5 {ch['gm_p'] * 1e6:.0f} uS; go {ch['go'] * 1e6:.0f} uS -> τ = {ch['tau'] * 1e12:.1f} ps",
            f"  (ignoring the degeneration: C/(gm3 + gm5) = {ch['tau_naive'] * 1e12:.1f} ps)",
            "  simulated time to |outp − outn| = VDD/2 after the clock edge:",
            "    " + "  ".join(f"{dv * 1e6:g} µV: {t * 1e12:.0f} ps" for dv, t in zip(regen["dv"], regen["t"])),
            f"    slope over 10 µV–1 mV gives τ = {regen['tau'] * 1e12:.1f} ps; "
            f"t_dec(1 mV) − t_dec(30 µV) in comparator.txt = {(sim['t_dec_30u'] - sim['t_dec_1m']) * 1e12:.0f} ps "
            f"(hand τ·ln(1000/30) = {ch['tau'] * math.log(1000 / 30) * 1e12:.0f} ps)",
            f"  time available before the DAC switches: 245 ns = {245e-9 / regen['tau']:.0f} τ, so metastability "
            f"needs |dv| < VDD·e^-{245e-9 / regen['tau']:.0f}: never", "",
            "Clocks by hand (liberty tt_025C_3v30, 0.3 pF per output):",
            f"  dlyd_1 in a chain: {clk2['d_dly_rise'] * 1e9:.2f} ns rising, {clk2['d_dly_fall'] * 1e9:.2f} ns falling; "
            f"NOR2 {clk2['d_nor']:.2f} ns",
            f"  the same cell from the PDK's spice netlist: {dl['rise'] * 1e9:.2f} / {dl['fall'] * 1e9:.2f} ns; with junction "
            f"areas ({dl['ext'] * 1e6:.1f} µm diffusion) {dl['rise_j'] * 1e9:.2f} / {dl['fall_j'] * 1e9:.2f} ns",
            f"  non-overlap = {clk2['t_on']:.2f} ns (phi1 turns on) − {clk2['t_off']:.2f} ns (phi2d off) = "
            f"{clk2['non_overlap'] * 1e9:.2f} ns", "",
            "References by hand:",
            "  ladder " + ", ".join(f"{x / 1e3:.2f} kΩ" for x in lad["r"]) +
            f"; Z_PP = {lad['z_pp'] / 1e3:.2f} kΩ, Z_PN = {lad['z_pn'] / 1e3:.2f} kΩ",
            f"  DAC charge per cycle per node {lad['i_dac'] / 2e6 * 1e12:.2f} pC: kick {lad['kick'] * 1e3:.0f} mV on 30 pF, "
            f"recovery τ = Z_PP·C = {lad['tau'] * 1e9:.0f} ns ≈ one period. The kick is the same every cycle, so it",
            "  shifts the reference (the gain) and does not distort; with shared caps it would depend on v.", "",
            "Hand-only checks (no simulated number to compare):",
            f"  sampling switch Ron at VCM {swh['ron']:.0f} Ω (TG 2/4 µm), τ = 2·Ron·Cs1 = {swh['tau'] * 1e9:.2f} ns: "
            f"{swh['n_tau']:.0f} τ in T/2 − 2 t_no",
            f"  kT/C, both sides and both phases (the dsm_system.py convention, without its 1.5x op-amp allowance):",
            f"    √(4kT(Cs1 + Cdac1))/Cs1 = {ktc * 1e6:.0f} µV rms per sample, {ktc / math.sqrt(128) * 1e6:.1f} µV in band "
            f"(÷√OSR); OTA1's in-band noise, {o['v_tot'] * 1e6:.1f} µV, is "
            f"{20 * math.log10(ktc / math.sqrt(128) / o['v_tot']):.0f} dB below it"]
    txt = "\n".join(out)
    print(txt)
    (spice.RESULTS / "hand_calc.txt").write_text(txt + "\n")
    (spice.RESULTS / "hand_calc.json").write_text(json.dumps(dict(rows=js, regen=dict(
        dv=regen["dv"].tolist(), t=regen["t"].tolist(), tau=regen["tau"], t0=regen["t0"], tau_hand=ch["tau"])),
        indent=1))
    figure(js, regen, ch)


BIAS_CASES = {                     # the cases in 07_bias.py: (model corner, temperature, VDD)
    "tt_27C_3v3": ("typical", 27, 3.3), "ss_85C_3v0": ("ss", 85, 3.0), "ff_0C_3v6": ("ff", 0, 3.6),
    "sf_27C_3v3": ("sf", 27, 3.3), "fs_27C_3v3": ("fs", 27, 3.3), "tt_0C_3v3": ("typical", 0, 3.3),
    "tt_85C_3v3": ("typical", 85, 3.3), "tt_27C_3v0": ("typical", 27, 3.0), "tt_27C_3v6": ("typical", 27, 3.6),
}


def figure(rows, regen, ch):
    SURF, INK, INK2, GRID, BLUE, COPPER = "#fcfcfb", "#15192b", "#52514e", "#e4e3df", "#2a78d6", "#b04a22"
    fig, ax = plt.subplots(1, 2, figsize=(13.5, 6.0), facecolor=SURF, gridspec_kw=dict(width_ratios=[1.3, 1]))
    pct = [r for r in rows if r["ratio"] is not None]
    lib = lambda r: r["block"] == "Clocks" and "current" not in r["quantity"]
    y = np.arange(len(pct))[::-1]
    a = ax[0]
    a.set_facecolor(SURF)
    a.axvspan(-10, 10, color=BLUE, alpha=0.08, lw=0)
    a.axvline(0, color=INK2, lw=0.8)
    for yy, r in zip(y, pct):
        a.plot((r["ratio"] - 1) * 100, yy, "o", color=COPPER if lib(r) else BLUE, ms=7)
    a.set_yticks(y, [f"{r['block']}: {r['quantity']}" for r in pct], fontsize=8.5)
    a.set(xlabel="simulation vs hand calculation (%)", xlim=(-60, 40))
    a.set_title("Hand calculation vs simulation (shaded: ±10 %)", fontsize=11, color=INK)
    a.text(-58, y[[i for i, r in enumerate(pct) if lib(r)][-1]] - 1.1,
           "copper: liberty datasheet vs the PDK cell netlist,\nwhich has no junction capacitance (a finding)",
           fontsize=8, color=COPPER, va="top")
    b = ax[1]
    b.set_facecolor(SURF)
    dv, t = np.array(regen["dv"]), np.array(regen["t"])
    b.semilogx(dv * 1e6, t * 1e12, "o", color=BLUE, ms=7, label="simulated")
    xx = np.geomspace(dv.min(), dv.max(), 50)
    b.semilogx(xx * 1e6, (regen["t0"] - regen["tau"] * np.log(xx)) * 1e12, color=BLUE, lw=1.5,
               label=f"fit, 10 µV–1 mV: τ = {regen['tau'] * 1e12:.0f} ps")
    x0 = dv.min()
    b.semilogx(xx * 1e6, (regen["t0"] - regen["tau"] * np.log(x0) - ch["tau"] * np.log(xx / x0)) * 1e12,
               color=COPPER, lw=1.5, ls="--", label=f"hand slope: τ = {ch['tau'] * 1e12:.0f} ps")
    b.set(xlabel="comparator input |dv| (µV)", ylabel="clock edge to |outp − outn| = VDD/2 (ps)")
    b.set_title("StrongARM regeneration: slope = −τ", fontsize=11, color=INK)
    b.legend(frameon=False, fontsize=9)
    for a_ in ax:
        a_.grid(True, color=GRID, lw=0.8)
        for s_ in ("top", "right"):
            a_.spines[s_].set_visible(False)
        a_.tick_params(colors=INK2)
    fig.tight_layout()
    fig.savefig(spice.RESULTS / "hand_calc.png", dpi=140, facecolor=SURF)


if __name__ == "__main__":
    main()
