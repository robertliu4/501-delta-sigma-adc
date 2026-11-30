"""Monte Carlo with device mismatch (PLAN.md §6, §9 stage 8), at tt / 27 C / 3.3 V.

Mismatch comes from the PDK's own wrapper subcircuits (mismatch.py): every 3.3 V MOSFET gets a
Pelgrom-scaled Vth and current-factor draw. Each block result is set against a hand estimate from
the same Pelgrom coefficients.

  python3 14_monte_carlo.py            block level: comparator offset (with a split by device pair),
                                       OTA1/OTA2 input offset, bias reference and mirror currents,
                                       the CM shift the SC CMFB will produce; a PDK sanity check
  python3 14_monte_carlo.py --loop-report   re-analyse the saved loop runs without simulating
  python3 14_monte_carlo.py --report   rewrite the report from monte_carlo.json (after --loop finishes)
  python3 14_monte_carlo.py --extend   run comparator sets missing from monte_carlo.json, refresh the hand numbers
  python3 14_monte_carlo.py --loop     the transistor-level loop (dsm_net.modulator, ideal clock
                                       phases, 4,096 bits at -6 dBFS): one nominal run and NSEED
                                       mismatch draws, 5 at a time (about 45 min)
Outputs: results/monte_carlo.txt, .json, .png; results/monte_carlo_loop.txt, .json
"""
import importlib.util
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import spice
import dsm_net
import mismatch

VDD, VCM = 3.3, 1.65
HERE = Path(__file__).resolve().parent


def _module(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# =========================================================================== loop
NSEED_LOOP = 8
NFFT_LOOP = 4096


def _mod10():
    mod = _module("10_modulator.py", "mod10")
    mod.NFFT = NFFT_LOOP
    mod.FBIN = max(3, (NFFT_LOOP // (2 * mod.OSR)) // 4 | 1)
    return mod


def loop_run(seed):
    """One transistor-level loop run; seed 0 is the nominal netlist (no mismatch)."""
    mod = _mod10()
    tag = f"mc_loop_{seed}"
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    probes = ["@m.xi1ota.xmt.m0[id]", "@m.xi2ota.xmt.m0[id]", "@m.xbias.xmb1.m0[id]"] if seed else \
             ["@m.xi1ota.mt[id]", "@m.xi2ota.mt[id]", "@m.xbias.mb1[id]"]
    deck = dsm_net.modulator("tt_27C_3v3", mod.NFFT + mod.DISCARD + 1, mod.AMP, mod.FBIN, mod.NFFT,
                             fs=mod.FS, reset_cycles=mod.RESET, probes=probes, tag=tag, tstep=mod.TSTEP)
    if seed:
        deck = mismatch.to_mismatch(deck.replace(".options method=gear", mismatch.header(seed) +
                                                 "\n.options method=gear"))
    t0 = time.time()
    spice.run(tag, deck, timeout=4 * 3600)
    return loop_analyse(seed, (time.time() - t0) / 60)


def loop_analyse(seed, minutes=float("nan")):
    """SNDR from the saved run. With a Hann window, a DC offset fills FFT bins 0 and 1, so the SNDR
    here skips both (an ADC's offset is specified on its own, not as noise). sndr_dc keeps bin 1, as
    10_modulator.py does (it skips only bin 0, which is fine for a circuit with no offset)."""
    mod = _mod10()
    d = spice.wrdata(f"mc_loop_{seed}.txt")
    t = d[:, 0]
    names = mod.BASE + ["tail1", "tail2", "iref"]
    col = {n: d[:, 2 * i + 1] for i, n in enumerate(names)}
    start = mod.RESET + mod.DISCARD + 1
    ts = np.arange(start, start + mod.NFFT) * mod.T + 450e-9
    s = {k: np.interp(ts, t, col[k]) for k in col}
    bits = np.where(s["q"] > VDD / 2, 1.0, -1.0)
    w = np.hanning(mod.NFFT)
    x = np.fft.rfft(bits * w)
    sp = np.abs(x) ** 2
    bw, f = mod.NFFT // (2 * mod.OSR), mod.FBIN
    sig = sp[f - 3:f + 4].sum()
    sndr = 10 * math.log10(sig / (sp[2:bw].sum() - sig))
    sndr_dc = 10 * math.log10(sig / (sp[1:bw].sum() - sig))
    hd3 = 10 * math.log10(sp[3 * f - 3:3 * f + 4].sum() / sig)
    p_sig = (mod.AMP / math.sqrt(2)) ** 2
    cs1 = dsm_net.CAPS["cs1"]
    ktc = 1.5 * 4 * mod.KT * (cs1 + cs1 / dsm_net.SPREAD) / cs1 ** 2 / mod.OSR
    tot = 10 * math.log10(p_sig / (p_sig / 10 ** (sndr / 10) + ktc))
    steady = t > start * mod.T
    return dict(seed=seed, sndr=float(sndr), sndr_ktc=float(tot), sndr_dc=float(sndr_dc), hd3=float(hd3),
                dc=float(x[0].real / w.sum()), x1max=float(np.abs(s["x1"]).max()), x2max=float(np.abs(s["x2"]).max()),
                cm1=float(s["cm1"].mean()), cm2=float(s["cm2"].mean()),
                tail1=float(np.mean(np.abs(col["tail1"][steady]))), tail2=float(np.mean(np.abs(col["tail2"][steady]))),
                iref=float(np.mean(np.abs(col["iref"][steady]))), idd=float(-np.mean(col["idd"][steady])),
                minutes=minutes)


def loop_main(rerun=True):
    seeds = [0] + list(range(1, NSEED_LOOP + 1))
    if rerun:
        with ThreadPoolExecutor(max_workers=5) as pool:
            res = list(pool.map(loop_run, seeds))
    else:                                   # re-analyse the saved runs (out/mc_loop_N.txt)
        old = {r["seed"]: r.get("minutes", float("nan"))
               for r in json.loads((spice.RESULTS / "monte_carlo_loop.json").read_text())}
        res = [loop_analyse(sd_, old.get(sd_, float("nan"))) for sd_ in seeds]
    (spice.RESULTS / "monte_carlo_loop.json").write_text(json.dumps(res, indent=1))
    out = [f"Transistor-level loop with device mismatch (14_monte_carlo.py --loop): tt, {NFFT_LOOP} bits, -6 dBFS,",
           "ideal clock phases and ladder, no transient noise. Seed 0 is the nominal netlist.",
           "SNDR skips FFT bins 0-1, where a Hann window puts a DC offset; 'with DC' counts bin 1 (as",
           "10_modulator.py does). DC offset from the windowed bin 0, in V at the input (full scale ±1 V diff).", "",
           f"{'seed':>4s} {'SNDR':>6s} {'+kT/C':>6s} {'with DC':>8s} {'HD3':>6s} {'DC offset':>10s} {'|x1|max':>8s} "
           f"{'|x2|max':>8s} {'CM1':>7s} {'CM2':>7s} {'tail1':>6s} {'tail2':>6s} {'Iref':>6s} {'IDD':>5s} {'min':>5s}",
           f"{'':>4s} {'dB':>6s} {'dB':>6s} {'dB':>8s} {'dBc':>6s} {'mV':>10s} {'V':>8s} {'V':>8s} {'V':>7s} {'V':>7s} "
           f"{'uA':>6s} {'uA':>6s} {'uA':>6s} {'uA':>5s}"]
    for r in res:
        out.append(f"{r['seed']:4d} {r['sndr']:6.1f} {r['sndr_ktc']:6.1f} {r['sndr_dc']:8.1f} {r['hd3']:6.1f} "
                   f"{r['dc'] * 1e3:+10.2f} {r['x1max']:8.3f} {r['x2max']:8.3f} {r['cm1']:7.4f} {r['cm2']:7.4f} "
                   f"{r['tail1'] * 1e6:6.1f} {r['tail2'] * 1e6:6.1f} {r['iref'] * 1e6:6.2f} {r['idd'] * 1e6:5.0f} "
                   f"{r['minutes']:5.1f}")
    mc = [r for r in res if r["seed"]]
    n0 = res[0]
    sn = np.array([r["sndr_ktc"] for r in mc])
    out += ["", f"Mismatch draws: SNDR with kT/C {sn.min():.1f} to {sn.max():.1f} dB (nominal {n0['sndr_ktc']:.1f}); "
            f"bitstream alone {min(r['sndr'] for r in mc):.1f} to {max(r['sndr'] for r in mc):.1f} dB "
            f"(nominal {n0['sndr']:.1f}).",
            f"DC offset σ {np.std([r['dc'] for r in mc], ddof=1) * 1e3:.2f} mV over {len(mc)} draws "
            f"(OTA1's input offset alone: 0.71 mV in the block Monte Carlo).",
            f"Counting the DC offset as in-band error (bin 1) gives {min(r['sndr_dc'] for r in mc):.1f} to "
            f"{max(r['sndr_dc'] for r in mc):.1f} dB: a 1-2 mV offset sits only 50-60 dB below a -6 dBFS tone.",
            "Measure silicon the same way: skip the DC bins, and report the offset separately."]
    txt = "\n".join(out)
    print(txt)
    (spice.RESULTS / "monte_carlo_loop.txt").write_text(txt + "\n")


# =========================================================================== block level
N_COMP, N_COMP_PART, N_DC = 120, 40, 300
T_CMP, VR, N_RAMP = 20e-9, 0.06, 240          # comparator clock, ramp span (+-V), cycles per ramp


def pdk_check(n=200):
    """The wrappers draw what their Pelgrom coefficients say: n instances of one 10/2 um device each
    for NMOS and PMOS, sigma of Vth across them against mismatch.sigma()."""
    out = {}
    for kind, model in (("n", "nfet_03v3"), ("p", "pfet_03v3")):
        sgn = 1 if kind == "n" else -1
        inst = "\n".join(f"XD{i} d g 0 0 {model} w=10u l=2u" for i in range(n))
        lets = "\n".join(f"let v{i} = @m.xd{i}.m0[vth]" for i in range(n))
        deck = f"""* pdk mismatch check {kind}
{spice.models('typical', mim=False, res=False)}
{mismatch.header(11)}
VD d 0 {sgn * 1.65}
VG g 0 {sgn * 1.65}
{inst}
.control
op
{lets}
print {" ".join(f"v{i}" for i in range(n))}
.endc
.end
"""
        v = spice.meas(spice.run(f"mc_pdk_{kind}", deck))
        vth = np.array([v[f"v{i}"] for i in range(n)])
        out[kind] = dict(sim=float(np.std(vth, ddof=1)), hand=mismatch.sigma(kind, 10, 2)[0], n=n)
    return out


COMP_SETS = {"all": None,
             "input pair M1/M2": {("comp", "m1"), ("comp", "m2")},
             "latch NMOS M3/M4": {("comp", "m3"), ("comp", "m4")},
             "latch PMOS M5/M6": {("comp", "m5"), ("comp", "m6")},
             "matched inverters": {("invs", "mn"), ("invs", "mp")},
             "tail, precharge, NOR latch": {("comp", d) for d in ("mt", "m7", "m8", "m9", "m10")} |
                                           {("nor2", d) for d in ("mn1", "mn2", "mp1", "mp2")}}


def comp_offset(args):
    """Input-referred offset and hysteresis of the comparator for one draw: dv ramps up from -VR to
    +VR over N_RAMP cycles and back down; the decision flips once each way."""
    set_name, seed = args
    tag = "mc_comp_" + re.sub(r"\W+", "_", set_name) + f"_{seed}"
    t_up, t_end = N_RAMP * T_CMP, 2 * N_RAMP * T_CMP
    nets = mismatch.to_mismatch(dsm_net.subckts(), COMP_SETS[set_name])
    deck = f"""* comparator offset {tag}
{spice.models('typical', mim=False, res=False)}
{mismatch.header(seed)}
.temp 27
{nets}
VDD vdd 0 {VDD}
VSS vss 0 0
VCK ck 0 PULSE(0 {VDD} {T_CMP / 2} 0.1n 0.1n {T_CMP / 2 - 0.1e-9} {T_CMP})
VDV dv 0 PWL(0 {-VR} {t_up} {VR} {t_end} {-VR})
BP inp 0 V={{{VCM} + v(dv)/2}}
BN inn 0 V={{{VCM} - v(dv)/2}}
XC inp inn ck q qb vdd vss comp
.ic v(q)=0 v(qb)={VDD}
.options reltol=1e-5 vntol=1e-9 abstol=1e-14
.control
tran 0.1n {t_end} 0 0.2n
wrdata {tag}.txt v(q) v(dv)
.endc
.end
"""
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    spice.run(tag, deck)
    d = spice.wrdata(f"{tag}.txt")
    t, q = d[:, 0], d[:, 1]
    k = np.arange(2 * N_RAMP)
    qs = np.interp(k * T_CMP + 0.9 * T_CMP, t, q) > VDD / 2
    dvs = np.interp(k * T_CMP + T_CMP / 2, t, d[:, 3])
    up, dn = qs[:N_RAMP], qs[N_RAMP:]
    i_up = int(np.argmax(up))                       # first 1 on the way up
    i_dn = int(np.argmax(~dn)) + N_RAMP             # first 0 on the way down
    ok = up.any() and (~up[:1]).all() and (~dn).any()
    v_up = 0.5 * (dvs[i_up - 1] + dvs[i_up]) if ok else np.nan
    v_dn = 0.5 * (dvs[i_dn - 1] + dvs[i_dn]) if ok else np.nan
    return dict(set=set_name, seed=seed, offset=0.5 * (v_up + v_dn), hyst=v_up - v_dn)


def dc_bench(seed):
    """Bias network, OTA1 and OTA2 at DC with mismatch. Each OTA is in unity differential feedback
    (so its output difference is its input-referred offset) with an ideal CMFB holding its output CM
    at VCM; the gate voltage vbn that takes, minus the replica's vbn0, is the output CM shift the real
    switched-cap CMFB will give (it holds vbn0 - VCM across Cc)."""
    nets = dsm_net.subckts()
    if seed:
        nets = mismatch.to_mismatch(nets)
    dv = (lambda inst, d: f"@m.{inst}.xm{d[1:]}.m0") if seed else (lambda inst, d: f"@m.{inst}.{d}")
    probes = {"iref": dv("xbias", "mb1"), "iref2": dv("xbias", "mb2"), "tail1": dv("xo1", "mt"),
              "tail2": dv("xo2", "mt"), "top1": dv("xo1", "mp3"), "bot1": dv("xo1", "mn3")}
    lets = "\n".join(f"let {k}_id = abs({v}[id])\nlet {k}_gm = {v}[gm]\nlet {k}_gmb = {v}[gmbs]"
                     for k, v in probes.items())
    ota = lambda i, name: f"""XO{i} i{i}p i{i}n o{i}p o{i}n vbn{i} vbt vbp vcp vcn vdd vss {name}
E{i}P i{i}p vcm o{i}n o{i}p 0.5
E{i}N i{i}n vcm o{i}p o{i}n 0.5
B{i}CM c{i} 0 V={{(v(o{i}p)+v(o{i}n))/2}}
E{i}CM vbn{i} vbn0 c{i} vcm 30"""
    deck = f"""* dc mismatch bench seed {seed}
{spice.models('typical', mim=False, res=True)}
{mismatch.header(seed) if seed else ""}
.temp 27
{nets}
VDD vdd 0 {VDD}
VSS vss 0 0
VCM vcm 0 {VCM}
XBIAS vdd vss vbt vbp vcp vcn vbn0 bias
{ota(1, "ota1")}
{ota(2, "ota2")}
.nodeset v(o1p)={VCM} v(o1n)={VCM} v(o2p)={VCM} v(o2n)={VCM}
.control
op
{lets}
let vos1 = v(o1p) - v(o1n)
let vos2 = v(o2p) - v(o2n)
let dcm1 = v(vbn1) - v(vbn0)
let dcm2 = v(vbn2) - v(vbn0)
print vos1 vos2 dcm1 dcm2 {" ".join(f"{k}_id {k}_gm {k}_gmb" for k in probes)}
.endc
.end
"""
    v = spice.meas(spice.run(f"mc_dc_{seed}", deck))
    return {k: v.get(k, np.nan) for k in ["vos1", "vos2", "dcm1", "dcm2"] +
            [f"{k}_{q}" for k in probes for q in ("id", "gm", "gmb")]}


def mirror_sigma(gm_over_i, *devs):
    """Relative sigma of a current copy between devices (kind, w, l, m) at the same VGS:
    (gm/I)^2 (sigma_vth_a^2 + sigma_vth_b^2) + sigma_beta_a^2 + sigma_beta_b^2."""
    sv = sum(mismatch.sigma(*d)[0] ** 2 for d in devs)
    sb = sum(mismatch.sigma(*d)[1] ** 2 for d in devs)
    return math.sqrt(gm_over_i ** 2 * sv + sb)


def hand(nom):
    """Pelgrom hand estimates. Small-signal ratios (gm/I of each device) come from the nominal
    operating point; the mismatch sigmas from the PDK's coefficients."""
    o1, o2 = dsm_net.OTA1, dsm_net.OTA2
    sg = mismatch.sigma
    h = {}
    # comparator input pair: Vth and current factor (Vov/2 dbeta/beta at the start of evaluation)
    sv, sb = sg("n", 4, 0.5)
    vov = VCM - 0.64                              # VGS - Vth at the start of evaluation (tail node ~0)
    h["comp_pair"] = math.sqrt(2) * math.sqrt(sv ** 2 + (vov / 2 * sb) ** 2)
    h["comp_pairs_raw"] = {name: math.sqrt(2) * sg(kind, w, l)[0] for name, (kind, w, l) in
                           {"input pair M1/M2": ("n", 4, 0.5), "latch NMOS M3/M4": ("n", 2, 0.28),
                            "latch PMOS M5/M6": ("p", 2, 0.28)}.items()}
    # OTA offsets: every pair referred to the input by its gm ratio; current-factor terms by I/gm1
    def ota(sz, scale):
        gm1 = nom["m1_gm"] * scale
        terms = []
        for key, kind, gm, i in (("inp", "n", nom["m1_gm"] * scale, 20e-6 * scale),
                                 ("ptop", "p", nom["top1_gm"] * scale, 40e-6 * scale),
                                 ("nbot", "n", nom["bot1_gm"] * scale, 20e-6 * scale)):
            w, l, m = sz[key]
            sv_, sb_ = sg(kind, w, l, m)
            terms.append(2 * (gm / gm1) ** 2 * sv_ ** 2 + 2 * (i / gm1) ** 2 * sb_ ** 2)
        return math.sqrt(sum(terms))
    h["vos1"], h["vos2"] = ota(o1, 1.0), ota(o2, 0.25)
    # Beta multiplier. MB1/MB2 (M1, M2) with R under M2; MB3 (PMOS diode, carries I2) copies into MB4
    # (carries I1 = I2 (1 + eps)). The loop condition VGS1(I1) - VGS2(I2) - I2 R = 0 is moved by each
    # device's error; its slope in I2 is f' = 1/gm1 - 1/gm2 - (gmb2/gm2) R - R (M2's source rises with I2,
    # so its body effect adds to the degeneration). Then dI2 = -(error)/f'.
    R = 8.089e3
    i, g1, g2, gb2 = nom["iref_id"], nom["iref_gm"], nom["iref2_gm"], nom["iref2_gmb"]
    fp = 1 / g1 - 1 / g2 - gb2 / g2 * R - R
    s1, b1 = sg("n", 10, 2, 1)
    s2, b2 = sg("n", 10, 2, 4)
    # one PMOS 20/2 or NMOS 10/2 bias device's copy error, as a relative current (Vth via gm/I, and beta)
    t_p = nom["gmi_p"] ** 2 * sg("p", 20, 2, 1)[0] ** 2 + sg("p", 20, 2, 1)[1] ** 2
    t_n = nom["gmi_n"] ** 2 * s1 ** 2 + b1 ** 2
    core = (s1 ** 2 + s2 ** 2 + (i / g1 * b1) ** 2 + (i / g2 * b2) ** 2) / (fp * i) ** 2
    c2 = -1 / (g1 * fp)                      # eps -> dI2/I: MB4's extra current lifts VGS1 by eps I/gm1
    h["f_prime"] = fp
    h["iref2"] = math.sqrt(c2 ** 2 * 2 * t_p + core)
    h["iref"] = math.sqrt((c2 + 1) ** 2 * 2 * t_p + core)          # MB1 carries I1 = I2 + eps I
    # Tails: MPT copies MB3 (which also feeds MB4, so MB3's error is counted once, with weight c2 + 1),
    # then MRT -> MT (NMOS, 4x).
    w, l, m = o1["tail"]
    e_t1 = mirror_sigma(nom["tail1_gm"] / nom["tail1_id"], ("n", w * m / 4, l, 1), ("n", w, l, m))
    w2, l2, m2 = o2["tail"]
    e_t2 = mirror_sigma(nom["tail2_gm"] / nom["tail2_id"], ("n", w * m / 4, l, 1), ("n", w2, l2, m2))
    pmos = t_p * ((c2 + 1) ** 2 + c2 ** 2 + 1)
    h["tail1"] = math.sqrt(pmos + core + e_t1 ** 2)
    h["tail2"] = math.sqrt(pmos + core + e_t2 ** 2)
    # CM shift. The bottom sources must carry I_top - I_tail/2 (40 - 20 uA a side); the replica MRN sets
    # vbn0 at 10 uA, i.e. 20 uA in MN3's terms. The reference core's own error cancels (40 - 20 - 20),
    # and so does MB3's (it feeds MB4 -> I_top, MPT -> I_tail and MPN -> replica with weights 40, 20, 20).
    # What is left: MB4, MPT, MPN; MB1 and MNP (the top-source chain); MRP -> MP3/MP4; MRT -> MT.
    gn = nom["bot1_gm"]
    e_p34 = mirror_sigma(nom["top1_gm"] / nom["top1_id"], ("p", o1["ptop"][0] * 0.875, 4, 2), ("p", *o1["ptop"]))
    di2 = ((40e-6) ** 2 * t_p + 2 * (20e-6) ** 2 * t_p + (40e-6) ** 2 * (2 * t_n + e_p34 ** 2 / 2)
           + (20e-6 * e_t1) ** 2)
    sv_bot = sg("n", *o1["nbot"])[0] / math.sqrt(2)
    sv_rep = sg("n", o1["nbot"][0], o1["nbot"][1], 1)[0]
    h["dcm1"] = math.sqrt(di2 / gn ** 2 + sv_bot ** 2 + sv_rep ** 2)
    return h


def block_main():
    t0 = time.time()
    pdk = pdk_check()
    nom = dc_bench(0)
    # gm/I of the bias mirror devices at the nominal point (PMOS 20/2 and NMOS 10/2 at ~10 uA)
    mod13 = _module("13_hand_calc.py", "hc13")
    nom["gmi_p"] = mod13.dev("p", 20.0, 2.0, 1, i=nom["iref_id"], diode=True)["gm"] / nom["iref_id"]
    nom["gmi_n"] = nom["iref_gm"] / nom["iref_id"]
    nom["m1_gm"] = spice_ota_gm("m1")
    h = hand(nom)
    jobs = [("all", s) for s in range(1, N_COMP + 1)] + \
           [(k, 1000 + s) for k in list(COMP_SETS)[1:] for s in range(N_COMP_PART)]
    with ThreadPoolExecutor(max_workers=5) as pool:
        comp = list(pool.map(comp_offset, jobs))
        dc = list(pool.map(dc_bench, range(1, N_DC + 1)))
    res = dict(pdk=pdk, nom=nom, hand=h, comp=comp, dc=dc)
    (spice.RESULTS / "monte_carlo.json").write_text(json.dumps(res, indent=1, default=float))
    report(res, time.time() - t0)


def spice_ota_gm(dev):
    """Input-pair gm at the tt op point, from 08_ota_fc.py's results (the ideal-bias sizing bench)."""
    text = (spice.RESULTS / "ota_fc.txt").read_text()
    return float(re.search(rf"^\s+{dev}\s+Vds.*?gm\s+([\d.]+) uS", text, re.M)[1]) * 1e-6


def stats(x):
    x = np.asarray([v for v in x if np.isfinite(v)])
    return float(np.mean(x)), float(np.std(x, ddof=1)), len(x)


def report(res, wall=None):
    h, nom, pdk = res["hand"], res["nom"], res["pdk"]
    comp = {k: [r["offset"] for r in res["comp"] if r["set"] == k] for k in COMP_SETS}
    hyst = [abs(r["hyst"]) for r in res["comp"]]
    dc = {k: [r[k] for r in res["dc"]] for k in res["dc"][0]}
    rel = lambda k: [v / nom[k] - 1 for v in dc[k]]
    loop_path = spice.RESULTS / "monte_carlo_loop.json"
    loop = json.loads(loop_path.read_text()) if loop_path.exists() else None

    def row(name, hand_s, x, unit, scale, note):
        m, sd, n = stats(x)
        hs = f"{hand_s * scale:8.2f}" if hand_s is not None else f"{'':8s}"
        return (f"{name:34s} {hs} {m * scale:+8.2f} {sd * scale:8.2f} {3 * sd * scale:8.2f} {unit:3s} {n:4d}   {note}")

    out = ["Monte Carlo with device mismatch (sim/ngspice/14_monte_carlo.py): tt, 27 C, 3.3 V",
           "Mismatch from the PDK's wrapper subcircuits (mismatch.py): every 3.3 V MOSFET gets a Pelgrom-scaled",
           "Vth and current-factor draw (A_vt = 7.15 / 6.66 mV um, A_beta = 0.70 / 0.28 % um, NMOS / PMOS).",
           "Hand = Pelgrom from the same coefficients, with each device's gm/I from the nominal operating point.",
           "",
           f"PDK check: sigma(Vth) of {pdk['n']['n']} NMOS 10/2 um = {pdk['n']['sim'] * 1e3:.2f} mV (Pelgrom "
           f"{pdk['n']['hand'] * 1e3:.2f}); PMOS {pdk['p']['sim'] * 1e3:.2f} mV ({pdk['p']['hand'] * 1e3:.2f}). "
           f"Sampling uncertainty ±{100 / math.sqrt(2 * pdk['n']['n']):.0f} %.",
           "",
           f"{'quantity':34s} {'hand σ':>8s} {'mean':>8s} {'σ':>8s} {'3σ':>8s} {'':3s} {'n':>4s}   what it means",
           row("comparator offset, all devices", None, comp["all"], "mV", 1e3,
               "spec < 50 mV; the loop shrugs off 300 mV (dsm_system (4))"),
           row("  only the input pair M1/M2", h["comp_pair"], comp["input pair M1/M2"], "mV", 1e3,
               f"Vth ({h['comp_pairs_raw']['input pair M1/M2'] * 1e3:.1f} mV) and current factor at Vov/2"),
           row("  only the latch NMOS M3/M4", None, comp["latch NMOS M3/M4"], "mV", 1e3,
               f"raw pair σ {h['comp_pairs_raw']['latch NMOS M3/M4'] * 1e3:.1f} mV, so referred to the input "
               f"÷{h['comp_pairs_raw']['latch NMOS M3/M4'] / stats(comp['latch NMOS M3/M4'])[1]:.1f}"),
           row("  only the latch PMOS M5/M6", None, comp["latch PMOS M5/M6"], "mV", 1e3,
               f"raw pair σ {h['comp_pairs_raw']['latch PMOS M5/M6'] * 1e3:.1f} mV, so referred to the input "
               f"÷{h['comp_pairs_raw']['latch PMOS M5/M6'] / stats(comp['latch PMOS M5/M6'])[1]:.1f}"),
           row("  only the matched inverters", None, comp["matched inverters"], "mV", 1e3,
               "XB1/XB2: negligible, although they are only 0.5 and 1 um wide"),
           row("  only tail, precharge, NOR latch", None, comp["tail, precharge, NOR latch"], "mV", 1e3, ""),
           f"{'  the five parts, root-sum-square':34s} {'':8s} {'':8s} "
           f"{math.sqrt(sum(stats(comp[k])[1] ** 2 for k in list(COMP_SETS)[1:])) * 1e3:8.2f}",
           f"{'comparator hysteresis':34s} {'':8s} {'':8s} {'':8s} {'':8s} {'mV':3s} {len(hyst):4d}   "
           f"largest |up - down| {max(hyst) * 1e3:.2f} mV over every draw (0.5 mV steps)",
           row("OTA1 input offset", h["vos1"], dc["vos1"], "mV", 1e3,
               "the ADC's DC offset (full scale ±1 V)"),
           row("OTA2 input offset", h["vos2"], dc["vos2"], "mV", 1e3,
               "shifts x2, like comparator offset: free"),
           row("bias reference current", h["iref"], rel("iref_id"), "%", 100,
               f"nominal {nom['iref_id'] * 1e6:.2f} uA"),
           row("OTA1 tail current", h["tail1"], rel("tail1_id"), "%", 100,
               "slew rate (53 V/µs, 30 needed) and GBW scale with it"),
           row("OTA2 tail current", h["tail2"], rel("tail2_id"), "%", 100, ""),
           row("OTA1 output CM shift (vbn - vbn0)", h["dcm1"], dc["dcm1"], "mV", 1e3,
               "spec ±50 mV; the SC CMFB holds the output CM at VCM + this"),
           row("OTA2 output CM shift (vbn - vbn0)", None, dc["dcm2"], "mV", 1e3, "OTA2 at 1/4 width"),
           ""]
    se = lambda k: stats(comp[k])[1] / math.sqrt(2 * (len(comp[k]) - 1))
    parts = [k for k in COMP_SETS if k != "all"]
    rss = math.sqrt(sum(stats(comp[k])[1] ** 2 for k in parts))
    rss_se = math.sqrt(sum((stats(comp[k])[1] * se(k)) ** 2 for k in parts)) / rss
    out += [f"Sampling uncertainty of a σ is about σ/√(2n): ±{100 / math.sqrt(2 * 119):.0f} % at n = 120, "
            f"±{100 / math.sqrt(2 * 39):.0f} % at n = 40, ±{100 / math.sqrt(2 * 299):.0f} % at n = 300.",
            f"Comparator: all devices {stats(comp['all'])[1] * 1e3:.2f} ± {se('all') * 1e3:.2f} mV; its parts add to "
            f"{rss * 1e3:.2f} ± {rss_se * 1e3:.2f} mV. Hand (input pair, plus the latch pairs as simulated): "
            f"{math.sqrt(h['comp_pair'] ** 2 + stats(comp['latch NMOS M3/M4'])[1] ** 2 + stats(comp['latch PMOS M5/M6'])[1] ** 2) * 1e3:.2f} mV.",
            f"Beta multiplier: f' = {h['f_prime'] / 1e3:.2f} kΩ (1/gm1 - 1/gm2 - (gmb2/gm2) R - R); M2's body effect is "
            f"{nom['iref2_gmb'] / nom['iref2_gm'] * 8.089:.2f} kΩ of it."]
    worst = max(abs(v) for v in comp["all"])
    out += [f"Comparator: the largest of {len(comp['all'])} draws is {worst * 1e3:.1f} mV, "
            f"{300e-3 / worst:.0f}x inside what the loop tolerates.",
            f"OTA1 offset becomes the ADC's DC offset: σ {stats(dc['vos1'])[1] * 1e3:.2f} mV = "
            f"{20 * math.log10(stats(dc['vos1'])[1] / 1.0):.0f} dBFS."]
    if loop:
        nomr = [r for r in loop if r["seed"] == 0][0]
        mc = [r for r in loop if r["seed"]]
        out += ["", f"Transistor-level loop with mismatch ({len(mc)} draws, 4,096 bits, -6 dBFS; monte_carlo_loop.txt):",
                f"  SNDR with kT/C {min(r['sndr_ktc'] for r in mc):.1f} to {max(r['sndr_ktc'] for r in mc):.1f} dB "
                f"(nominal {nomr['sndr_ktc']:.1f}); bitstream SNDR {min(r['sndr'] for r in mc):.1f} to "
                f"{max(r['sndr'] for r in mc):.1f} dB (nominal {nomr['sndr']:.1f})",
                f"  DC offset σ {np.std([r['dc'] for r in mc], ddof=1) * 1e3:.2f} mV (±{100 / math.sqrt(2 * (len(mc) - 1)):.0f} % "
                f"at n = {len(mc)}). Hand: OTA1's offset sits on the summing node in the transfer phase, where Cs",
                f"  and the DAC cap both see it, so it reaches the input as (Cs + Cdac)/Cs × {stats(dc['vos1'])[1] * 1e3:.2f} = "
                f"{1.5 * stats(dc['vos1'])[1] * 1e3:.2f} mV.",
                f"  Output CM1 {min(r['cm1'] for r in mc):.3f} to {max(r['cm1'] for r in mc):.3f} V, "
                f"CM2 {min(r['cm2'] for r in mc):.3f} to {max(r['cm2'] for r in mc):.3f} V.",
                f"  Counting the offset as in-band error (FFT bin 1 under the Hann window) would give "
                f"{min(r['sndr_dc'] for r in mc):.1f} to {max(r['sndr_dc'] for r in mc):.1f} dB: see monte_carlo_loop.txt.",
                f"  |x1| max {max(r['x1max'] for r in mc):.3f} V, |x2| max {max(r['x2max'] for r in mc):.3f} V"]
    if wall:
        out += ["", f"run time {wall / 60:.1f} min"]
    txt = "\n".join(out)
    print(txt)
    (spice.RESULTS / "monte_carlo.txt").write_text(txt + "\n")
    figure(res, comp, dc, loop)


def figure(res, comp, dc, loop):
    SURF, INK, INK2, GRID, BLUE, COPPER, MUTE = "#fcfcfb", "#15192b", "#52514e", "#e4e3df", "#2a78d6", "#b04a22", "#8a8f9c"
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.8), facecolor=SURF)
    a = ax[0]
    x = np.array(comp["all"]) * 1e3
    a.hist(x, bins=np.arange(-30, 30.5, 2), color=BLUE, alpha=0.85)
    sd = np.std(x, ddof=1)
    xx = np.linspace(-30, 30, 200)
    a.plot(xx, len(x) * 2 / (sd * math.sqrt(2 * math.pi)) * np.exp(-xx ** 2 / (2 * sd ** 2)), color=INK, lw=1.5)
    a.set(xlabel="comparator offset (mV)", ylabel="draws", title=f"Comparator: σ = {sd:.1f} mV ({len(x)} draws)")
    a = ax[1]
    for k, c, lab in (("vos1", BLUE, "OTA1"), ("vos2", COPPER, "OTA2")):
        v = np.array(dc[k]) * 1e3
        a.hist(v, bins=np.arange(-6, 6.25, 0.4), color=c, alpha=0.6, label=f"{lab}: σ = {np.std(v, ddof=1):.2f} mV")
    a.set(xlabel="input-referred offset (mV)", title=f"OTA offsets ({len(dc['vos1'])} draws)")
    a.legend(frameon=False, fontsize=9)
    a = ax[2]
    if loop:
        mc = [r for r in loop if r["seed"]]
        nomr = [r for r in loop if r["seed"] == 0][0]
        a.plot([r["dc"] * 1e3 for r in mc], [r["sndr_ktc"] for r in mc], "o", color=BLUE, ms=8,
               label="mismatch draws (DC bins skipped)")
        a.plot([nomr["dc"] * 1e3], [nomr["sndr_ktc"]], "s", color=INK, ms=8, label="nominal")
        a.axhline(75, color=COPPER, ls="--", lw=1)
        a.text(a.get_xlim()[0], 75.4, " 75 dB target", color=COPPER, fontsize=9)
        a.set(xlabel="ADC DC offset (mV)", ylabel="SNDR with kT/C (dB)", ylim=(70, 86),
              title="Transistor-level loop with mismatch")
        a.legend(frameon=False, fontsize=9, loc="lower right")
    else:
        v = np.array(dc["dcm1"]) * 1e3
        a.hist(v, bins=30, color=BLUE)
        a.set(xlabel="OTA1 output CM shift (mV)", title="CM shift the SC CMFB will give")
    for a in ax:
        a.set_facecolor(SURF)
        a.grid(True, color=GRID, lw=0.8)
        for s_ in ("top", "right"):
            a.spines[s_].set_visible(False)
    fig.tight_layout()
    fig.savefig(spice.RESULTS / "monte_carlo.png", dpi=140, facecolor=SURF)


if __name__ == "__main__":
    if "--loop" in sys.argv:
        loop_main()
    elif "--loop-report" in sys.argv:
        loop_main(rerun=False)
    elif "--report" in sys.argv or "--extend" in sys.argv:
        res = json.loads((spice.RESULTS / "monte_carlo.json").read_text())
        if "--extend" in sys.argv:
            done = {r["set"] for r in res["comp"]}
            jobs = [(k, 1000 + s_) for k in COMP_SETS if k not in done for s_ in range(N_COMP_PART)]
            with ThreadPoolExecutor(max_workers=5) as pool:
                res["comp"] += list(pool.map(comp_offset, jobs))
            nom = dc_bench(0)
            nom.update({k: res["nom"][k] for k in ("gmi_p", "gmi_n", "m1_gm")})
            res["nom"], res["hand"] = nom, hand(nom)
            (spice.RESULTS / "monte_carlo.json").write_text(json.dumps(res, indent=1, default=float))
        report(res)
    else:
        block_main()
