"""System-level (z-domain) analysis of the 2nd-order 1-bit loop (PLAN.md §2, §6).

dsm_model.py sets the op-amp and kT/C specs. This script checks the linear z-domain theory
against the bit-true loop, and sets the remaining system-level tolerances:

  1) linear theory vs simulation: NTF/STF, noise gain, and the comparator's measured gain
  2) SQNR vs input level and vs OSR, theory vs simulation (1st order too)
  3) capacitor-ratio sensitivity: a1 (Ci1), b2/a2 (Cdac2 vs Cs2), a2 (Ci2), input vs DAC weight
  4) comparator offset, hysteresis and noise, referred to x2
  5) DC inputs: in-band idle tones, ideal and with the chip's own kT/C noise as dither
  6) error budget at -6 dBFS: each error alone, the power sum, all at once, and transistor level

Linear model (delaying integrators I = z^-1 / (1 - z^-1), comparator = gain k plus error E):
    X1 = I (a1u U - a1 V)     X2 = I (a2 X1 - b2 V)     V = k X2 + E
    V = STF U + NTF E,  NTF = (1 - z^-1)^2 / D,  STF = k a1u a2 z^-2 / D
    D(z) = 1 + (k b2 - 2) z^-1 + (1 - k b2 + k a1 a2) z^-2
The design point k b2 = 2, a1 = 1/2 (b2 = a2) gives D = 1: NTF = (1 - z^-1)^2, STF = z^-2.
A 1-bit comparator has no fixed gain, so section 1 measures it: the least-squares gain
k = <v x2> / <x2^2> and the error power <(v - k x2)^2>.

Units: Vref = 1 V differential, so x1, x2 and the comparator errors are in volts differential.
SQNR is power-averaged over 16 tone frequencies between BW/6 and BW/2.5: one tone scatters by
about +-1 dB, because the quantisation noise is chaotic.

Outputs: results/dsm_system.txt, results/dsm_system.json (the curves, for slides),
         results/dsm_ntf.png, dsm_theory.png, dsm_tolerance.png, dsm_dc.png, dsm_budget.png
Run:  ../.venv/bin/python dsm_system.py        (about 2 min)
"""
import json
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import dsm_model as dm
from dsm_model import N, KT, Mod, sndr

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SIM_RESULTS = HERE.parent / "sim" / "results"
OSR = 128
AMP = 0.5                                  # -6 dBFS, the level everything is tested at
CS1, CDAC1 = 0.5e-12, 0.25e-12
KTC_FACTOR = 1.5                           # +50 % on the kT/C power, for op-amp noise
SIGMA_KTC = np.sqrt(KTC_FACTOR * 4 * KT * (CS1 + CDAC1) / CS1 ** 2)   # per sample, V diff, input-referred
HANN = np.hanning(N)


def tones(bw, n=16):
    return np.unique(np.linspace(bw / 6, bw / 2.5, n).astype(int) | 1)


def pavg(db):
    """Power average of SQNRs in dB (the mean of the noise powers, not of the dB values)."""
    return -10 * np.log10(np.mean(10 ** (-np.asarray(db) / 10)))


def loop(u, a1=0.5, a2=0.5, a1u=None, b2=None, vos=0.0, hyst=0.0, cnoise=0.0, order=2, seed=7):
    """Bit-true loop with ideal integrators. The comparator decides sign(x2 - vos + hyst*v_prev + noise).
    Returns the bitstream v and the states x1, x2 seen at each decision."""
    a1u = a1 if a1u is None else a1u
    b2 = a2 if b2 is None else b2
    n = len(u)
    ul = np.asarray(u, float).tolist()
    nz = np.random.default_rng(seed).normal(0.0, cnoise, n).tolist() if cnoise else [0.0] * n
    v, s1, s2 = [0.0] * n, [0.0] * n, [0.0] * n
    x1 = x2 = 0.0
    q = 1.0
    if order == 1:
        for i in range(n):
            q = 1.0 if x1 - vos + hyst * q + nz[i] >= 0 else -1.0
            v[i], s1[i] = q, x1
            x1 += ul[i] - q
    else:
        for i in range(n):
            q = 1.0 if x2 - vos + hyst * q + nz[i] >= 0 else -1.0
            v[i], s1[i], s2[i] = q, x1, x2
            x1, x2 = x1 + a1u * ul[i] - a1 * q, x2 + a2 * x1 - b2 * q
    return np.array(v), np.array(s1), np.array(s2)


def sine(amp, fbin):
    return amp * np.sin(2 * np.pi * fbin * np.arange(N) / N)


def measure(amp=AMP, osr=OSR, order=2, **kw):
    """Sine-input statistics over 16 tones: SQNR (power average), comparator LS gain and error power,
    swings, and the tone gain (output tone amplitude / input amplitude)."""
    bw = N // (2 * osr)
    sq, kk, ee, gain = [], [], [], []
    x1m = x2m = x2r = 0.0
    for fb in tones(bw):
        v, x1, x2 = loop(sine(amp, fb), order=order, **kw)
        s, spec = sndr(v, fb, osr)
        x = x1 if order == 1 else x2
        k = (v @ x) / (x @ x)
        sq.append(s)
        kk.append(k)
        ee.append(np.mean((v - k * x) ** 2))
        ref = np.abs(np.fft.rfft(sine(1.0, fb) * HANN)) ** 2
        gain.append(np.sqrt(spec[fb - 3:fb + 4].sum() / ref[fb - 3:fb + 4].sum()) / amp)
        x1m, x2m = max(x1m, np.abs(x1).max()), max(x2m, np.abs(x2).max())
        x2r = max(x2r, x2.std())
    return dict(sqnr=pavg(sq), k=float(np.mean(kk)), e2=float(np.mean(ee)), x1max=x1m, x2max=x2m,
                x2rms=x2r, gain=float(np.mean(gain)), spread=float(np.ptp(sq)))


# ---------------------------------------------------------------- linear theory
def ntf(w, k=None, a1=0.5, a2=0.5, b2=None, order=2):
    """NTF on the unit circle for comparator gain k (default: the design point k b2 = 2, or k = 1 for 1st order)."""
    z1 = np.exp(-1j * w)
    if order == 1:
        k = 1.0 if k is None else k
        return (1 - z1) / (1 + (k - 1) * z1)
    b2 = a2 if b2 is None else b2
    k = 2 / b2 if k is None else k
    return (1 - z1) ** 2 / (1 + (k * b2 - 2) * z1 + (1 - k * b2 + k * a1 * a2) * z1 ** 2)


def stf(w, k=None, a1=0.5, a2=0.5, b2=None):
    z1 = np.exp(-1j * w)
    b2 = a2 if b2 is None else b2
    k = 2 / b2 if k is None else k
    return k * a1 * a2 * z1 ** 2 / (1 + (k * b2 - 2) * z1 + (1 - k * b2 + k * a1 * a2) * z1 ** 2)


def noise_gain(osr, **kw):
    """(1/pi) * integral_0^{pi/OSR} |NTF|^2 dw: the in-band fraction of a white error's power."""
    w = np.linspace(0, np.pi / osr, 20001)
    return np.trapezoid(np.abs(ntf(w, **kw)) ** 2, w) / np.pi


def sqnr_theory(amp, e2, osr=OSR, **kw):
    return 10 * np.log10(amp ** 2 / 2 / (e2 * noise_gain(osr, **kw)))


# ---------------------------------------------------------------- DC inputs
_ref = np.abs(np.fft.rfft(sine(1.0, 101) * HANN)) ** 2
P_FS = _ref[98:105].sum()                  # full-scale sine, same window and 7-bin sum


def dc_metrics(u0, dither=0.0, seed=11):
    """In-band noise + tones and the largest in-band tone (3-bin sum), both in dBFS, for a DC input."""
    u = np.full(N, float(u0))
    if dither:
        u = u + np.random.default_rng(seed).normal(0.0, dither, N)
    v, x1, _ = loop(u)
    bw = N // (2 * OSR)
    s = np.abs(np.fft.rfft((v - v.mean()) * HANN)) ** 2
    s3 = s[2:bw - 1] + s[3:bw] + s[4:bw + 1]
    floor = 1e-30
    return (10 * np.log10(s[3:bw].sum() / P_FS + floor), 10 * np.log10(s3.max() / P_FS + floor),
            float(v.mean() - u0), float(np.abs(x1).max()))


# ---------------------------------------------------------------- op-amp model runs (dsm_model)
def model_sq(m, amp=AMP):
    bw = N // (2 * m.osr)
    return pavg([sndr(dm.simulate(m, amp, fbin=int(fb))[0], int(fb), m.osr)[0] for fb in tones(bw)])


def transistor_results():
    """SNDR and SNDR + kT/C per corner from the transistor-level summaries."""
    out = {}
    for name in ("modulator.txt", "modulator_clkgen.txt"):
        p = SIM_RESULTS / name
        if p.exists():
            rows = re.findall(r"^(\w+_\w+C_\w+)\s+([\d.]+)\s+([\d.]+)", p.read_text(), re.M)
            out[name] = {c: (float(a), float(b)) for c, a, b in rows}
    return out


def to_noise(db):
    return 10 ** (-db / 10)


def to_db(n):
    return -10 * np.log10(n)


def main():
    RESULTS.mkdir(exist_ok=True)
    data = {}
    out = ["System-level analysis of the 2nd-order 1-bit Boser-Wooley loop (model/dsm_system.py)",
           f"N = {N}, OSR {OSR}, Hann window; SQNR power-averaged over 16 tones (BW/6 .. BW/2.5); "
           f"-6 dBFS = {AMP} Vref peak; a1 = a2 = 0.5", ""]

    # 1) theory vs simulation at -6 dBFS
    v, x1, x2 = loop(sine(AMP, int(tones(N // 256)[8])))
    e_nom = v - 4 * x2                                      # E defined with the design gain k = 2/a2
    resid = v[2:] - (sine(AMP, int(tones(N // 256)[8]))[:-2] + e_nom[2:] - 2 * e_nom[1:-1] + e_nom[:-2])
    ng_nom = noise_gain(OSR)
    W = np.pi / OSR
    ng_exact = (6 * W - 8 * np.sin(W) + np.sin(2 * W)) / np.pi
    base = measure()
    th_nom = sqnr_theory(AMP, 1 / 3)
    th_ls = sqnr_theory(AMP, base["e2"], k=base["k"])
    ng_ls = noise_gain(OSR, k=base["k"])
    out += ["1) linear theory vs the bit-true loop, -6 dBFS",
            f"   identity check: with E = v - (2/a2) x2, v[n] = u[n-2] + E[n] - 2E[n-1] + E[n-2] holds to "
            f"{np.abs(resid).max():.1e} (the z-domain algebra is exact; only the statistics of E are assumed)",
            f"   in-band noise gain of (1 - z^-1)^2: {ng_nom:.4e} (closed form {ng_exact:.4e}; ~ pi^4 / (5 OSR^5) = "
            f"{np.pi ** 4 / (5 * OSR ** 5):.4e})",
            f"   textbook theory (k a2 = 2, white E with Delta^2/12 = 1/3):   SQNR {th_nom:5.1f} dB",
            f"   bit-true simulation:                                          SQNR {base['sqnr']:5.1f} dB "
            f"(16 tones span {base['spread']:.1f} dB)",
            f"   measured comparator gain: k a2 = {base['k'] * 0.5:.2f} (design point 2.00, i.e. "
            f"{base['k'] * 0.5 / 2:.2f} of nominal); error power {base['e2']:.3f} (vs 1/3)",
            f"   with the measured k, D(1) = k a1 a2 = {base['k'] * 0.25:.2f}: in-band NTF power "
            f"{10 * np.log10(ng_ls / ng_nom):+.1f} dB; error power {10 * np.log10(base['e2'] * 3):+.1f} dB",
            f"   theory with the measured gain and error power:                SQNR {th_ls:5.1f} dB "
            f"({round(th_ls, 1) - round(base['sqnr'], 1):+.1f} dB from the simulation)",
            f"   with E defined at the design gain instead, its power is {e_nom.var():.3f} and it is correlated with "
            f"the input, so the textbook 1/3 does not apply either way",
            f"   |NTF| at the band edge {20 * np.log10(abs(ntf(W))):.1f} dB; out of band |NTF(fs/2)| = "
            f"{abs(ntf(np.pi)):.1f} ({20 * np.log10(abs(ntf(np.pi))):.0f} dB) at the design gain, "
            f"{abs(ntf(np.pi, k=base['k'])):.2f} at the measured gain", ""]
    data["base"] = base
    data["theory"] = dict(nominal=th_nom, measured=th_ls, k_a2=base["k"] * 0.5)

    # 2) vs input level and vs OSR
    amps_db = np.array([-60, -40, -30, -20, -15, -10, -8, -6, -5, -4, -3, -2, -1.5, -1])
    rows = []
    out.append("2) SQNR vs input (OSR 128): simulation, textbook theory, theory with the measured gain")
    out.append("   input    sim   textbook  measured-k   k a2   error power   |x1|max  |x2|max")
    for a in amps_db:
        r = measure(10 ** (a / 20))
        t1 = sqnr_theory(10 ** (a / 20), 1 / 3)
        t2 = sqnr_theory(10 ** (a / 20), r["e2"], k=r["k"])
        rows.append((a, r["sqnr"], t1, t2, r["k"] * 0.5, r["e2"], r["x1max"], r["x2max"]))
        out.append(f"   {a:5.1f}  {r['sqnr']:5.1f}   {t1:6.1f}     {t2:6.1f}     {r['k'] * 0.5:5.2f}    {r['e2']:.3f}"
                   f"       {r['x1max']:.2f}     {r['x2max']:.2f}")
    data["vs_amp"] = [dict(zip(("dbfs", "sim", "textbook", "measured", "k_a2", "e2", "x1max", "x2max"), map(float, r)))
                      for r in rows]
    out.append("   The measured-gain theory is within 1.5 dB of the simulation from -60 to -4 dBFS. The textbook line")
    out.append("   is 1-3 dB high at low levels and 3.4 dB high at -6 dBFS, because the gain falls as the input grows;")
    out.append("   above -4 dBFS it misses the overload altogether. |x2| passes 1.6 V only above -3 dBFS.")

    out.append("\n   SQNR vs OSR at -6 dBFS (OSR 128 is the design)")
    out.append("   OSR  order   sim   textbook  measured-k")
    vs_osr = []
    for order in (2, 1):
        for osr in (32, 64, 128, 256):
            r = measure(osr=osr, order=order)
            t1 = sqnr_theory(AMP, 1 / 3, osr=osr, order=order)
            t2 = sqnr_theory(AMP, r["e2"], osr=osr, k=r["k"], order=order)
            vs_osr.append(dict(osr=osr, order=order, sim=r["sqnr"], textbook=t1, measured=t2, k=r["k"]))
            out.append(f"   {osr:3d}    {order}   {r['sqnr']:5.1f}   {t1:6.1f}     {t2:6.1f}")
    s2 = [d["sim"] for d in vs_osr if d["order"] == 2]
    s1 = [d["sim"] for d in vs_osr if d["order"] == 1]
    out.append(f"   slope: 2nd order {np.mean(np.diff(s2)):.1f} dB per doubling (theory 15.1), 1st order "
               f"{np.mean(np.diff(s1)):.1f} (theory 9.0); 1st-order measured k = "
               f"{np.mean([d['k'] for d in vs_osr if d['order'] == 1]):.2f} (design 1)")
    data["vs_osr"] = vs_osr

    # 3) capacitor ratios
    errs = [-20, -10, -5, 0, 5, 10, 20]
    cases = {
        "a1 (Ci1 vs Cs1 and Cdac1)": lambda e: dict(a1=0.5 * (1 + e)),
        "b2/a2 (Cdac2 vs Cs2)": lambda e: dict(b2=0.5 * (1 + e)),
        "input/DAC weight (Cs1 vs 2 Cdac1)": lambda e: dict(a1u=0.5 * (1 + e)),
    }
    out.append("\n3) capacitor-ratio errors: SQNR at -6 and -2 dBFS, swing at -2 dBFS (worst case for the op-amp)")
    out.append("   case                                 error   SQNR -6   theory -6   k a1 a2   SQNR -2   |x1|max -2   tone gain")
    ratio = {}
    for name, f in cases.items():
        ratio[name] = []
        for e in errs:
            kw = f(e / 100)
            r6 = measure(**kw)
            r2 = measure(10 ** (-2 / 20), **kw)
            th = sqnr_theory(AMP * r6["gain"], r6["e2"], k=r6["k"], a1=kw.get("a1", 0.5), b2=kw.get("b2"))
            d1 = r6["k"] * kw.get("a1", 0.5) * 0.5
            ratio[name].append(dict(err=e, sq6=r6["sqnr"], th6=th, d1=d1, sq2=r2["sqnr"], x1max2=r2["x1max"],
                                    gain=r6["gain"]))
            out.append(f"   {name:36s} {e:+4d} %   {r6['sqnr']:6.1f}    {th:6.1f}      {d1:5.3f}    {r2['sqnr']:6.1f}      "
                       f"{r2['x1max']:5.2f}       {r6['gain']:.3f}")
    # a2 with b2 (Ci2): the bitstream should not change at all
    u = sine(AMP, int(tones(N // 256)[8]))
    v0, _, x20 = loop(u)
    diffs = []
    for e in (-0.2, 0.2):
        v_, _, x2_ = loop(u, a2=0.5 * (1 + e))
        diffs.append((e, int(np.sum(v_ != v0)), np.abs(x2_).max() / np.abs(x20).max()))
    out.append("   a2 with b2 (Ci2): " + "; ".join(f"{e * 100:+.0f} %: {d} of {N} bits differ, x2 scales x{s:.2f}"
                                               for e, d, s in diffs))
    out.append("   (a2 only scales x2: the comparator sees its sign. It sets OTA2's swing and how big the comparator's")
    out.append("   own errors are next to x2, section 4.)")
    worst10 = min(min(d["sq6"] for d in ratio[n] if abs(d["err"]) <= 10) for n in list(cases)[:2])
    out.append(f"   worst SQNR at -6 dBFS for a +-10 % error in a1 or b2/a2: {worst10:.1f} dB "
               f"({worst10 - base['sqnr']:+.1f} dB vs nominal {base['sqnr']:.1f} dB)")
    out.append("   Why so flat: the comparator gain moves against a1 (k a1 a2 = D(1) stays near 0.63), so the in-band")
    out.append("   NTF barely changes. What a +10 % a1 does cost is swing: |x1| at -2 dBFS goes from 1.65 to 1.88 V,")
    out.append("   past the +-1.6 V OTA1 was checked over. A gain error (input vs DAC weight) moves the overload point.")
    data["ratio"] = ratio
    data["ratio_worst10"] = worst10

    # 4) comparator
    out.append(f"\n4) comparator errors referred to x2 (x2 rms {base['x2rms'] * 1e3:.0f} mV, max {base['x2max'] * 1e3:.0f} mV "
               f"at -6 dBFS), SQNR at -6 dBFS")
    comp = {}
    for name, key, vals in (("offset", "vos", [0, 1, 3, 10, 30, 100, 300]),
                            ("hysteresis", "hyst", [0, 1, 3, 10, 20, 30, 50, 100]),
                            ("noise (rms)", "cnoise", [0, 1, 3, 10, 30, 100])):
        comp[name] = [dict(mv=mv, sq=measure(**{key: mv * 1e-3})["sqnr"]) for mv in vals]
        out.append(f"   {name:12s} " + "  ".join(f"{d['mv']:>3d} mV {d['sq']:5.1f}" for d in comp[name]))
    h = {d["mv"]: d["sq"] for d in comp["hysteresis"]}
    out.append(f"   Offset only shifts x2 by vos: x2 - vos obeys the same recursion, so it is a different initial")
    out.append(f"   state and costs nothing (it does use OTA2 swing). Noise is shaped like E. Hysteresis is not:")
    out.append(f"   the first comparator's 20-50 mV (NAND latch, PLAN §3.5) costs {h[20] - h[0]:+.1f} to {h[50] - h[0]:+.1f} dB;")
    out.append(f"   the fixed one resolves 30 uV, which costs nothing measurable.")
    data["comp"] = comp

    # 5) DC inputs
    pos = np.concatenate([np.logspace(-5, -2, 13), np.arange(0.005, 0.951, 0.005)])
    us = np.concatenate([-pos[::-1], [0.0], pos])
    dc = {"u": us.tolist(), "ideal": [], "ktc": []}
    for u0 in us:
        dc["ideal"].append(dc_metrics(u0))
        dc["ktc"].append(dc_metrics(u0, SIGMA_KTC))
    ideal = np.array(dc["ideal"])
    ktc = np.array(dc["ktc"])
    sine_floor = -20 * np.log10(1 / AMP) - base["sqnr"]
    out.append(f"\n5) DC inputs from -0.95 to +0.95 Vref ({len(us)} levels), in-band tones (3-bin) and noise in dBFS")
    out.append(f"   reference: the -6 dBFS sine leaves {sine_floor:.1f} dBFS of in-band noise; kT/C alone is "
               f"{10 * np.log10(SIGMA_KTC ** 2 / OSR / 0.5):.1f} dBFS "
               f"({SIGMA_KTC * 1e6:.0f} uV rms per sample, Cs1 + Cdac1, +50 % op-amp)")
    for lab, arr in (("ideal", ideal), ("with kT/C dither", ktc)):
        i = int(np.argmax(arr[:, 1]))
        inner = np.abs(us) <= 0.5
        j = int(np.argmax(np.where(inner, arr[:, 1], -999)))
        out.append(f"   {lab:17s} worst tone {arr[i, 1]:6.1f} dBFS at u = {us[i]:+.4f}; within +-0.5 Vref "
                   f"{arr[j, 1]:6.1f} dBFS at {us[j]:+.4f}; levels above -90 dBFS: {int(np.sum(arr[:, 1] > -90))}")
    bad = us[ktc[:, 1] > -90]
    out.append("   levels still above -90 dBFS with kT/C: " + ", ".join(f"{x:+.4g}" for x in bad))
    for u0 in (0.0, 0.25, -0.25):
        k = int(np.argmin(np.abs(us - u0)))
        out.append(f"   u = {u0:+.2f} (PLAN §6 check): ideal tone {ideal[k, 1]:7.1f} dBFS, noise {ideal[k, 0]:7.1f}; "
                   f"with kT/C tone {ktc[k, 1]:6.1f}, noise {ktc[k, 0]:6.1f}")
    out.append(f"   DC transfer: |mean(v) - u| <= {np.abs(ideal[:, 2]).max():.1e} over the sweep (the integrator residue / N)")
    out.append("   The ideal loop is periodic at most DC levels (no in-band content) but has in-band idle tones at some.")
    out.append("   The chip's own kT/C noise breaks most of them up (that is what the silicon will show); the ones left")
    out.append("   are near-zero inputs (the tone frequency scales with u) and near +-0.8 Vref, close to overload.")
    data["dc"] = dc
    data["dc_sine_floor"] = sine_floor

    # 6) error budget
    beta = 0.47                                            # phi2 with Cdac connected (PLAN §3.6)
    q = Mod(beta=beta)
    n_q = to_noise(model_sq(q))
    ktc_db = 10 * np.log10(AMP ** 2 / 2 / (SIGMA_KTC ** 2 / OSR))
    floor = dict(gain=100.0, gbw=6e6, sr=30e6)             # OTA1 spec floor (PLAN §2)
    built = dict(gain=10 ** (66 / 20), gbw=54e6, sr=53e6)  # OTA1 first pass, worst corner (ota_fc.txt)
    tr = transistor_results()
    rows = []

    def cost(m):
        return max(to_noise(model_sq(m)) - n_q, 0.0)

    rows.append(("quantisation, ideal loop", to_db(n_q), to_db(n_q), "bit-true model"))
    rows.append(("kT/C of Cs1 + Cdac1, +50 % op-amp noise", ktc_db, ktc_db,
                 "4kT(Cs1+Cdac1)/Cs1^2 x 1.5 / OSR; OTA1's own 6.5 uV is 11 % of the kT/C power"))
    c_floor, c_built = cost(replace(q, gain=floor["gain"])), cost(replace(q, gain=built["gain"]))
    rows.append(("OTA1 DC gain (40 dB floor / 66 dB built)", to_db(c_floor) if c_floor else np.inf,
                 to_db(c_built) if c_built else np.inf, "leaky integrator, dsm_model"))
    c_floor = cost(replace(q, gbw=floor["gbw"], sr=floor["sr"]))
    c_built = cost(replace(q, gbw=built["gbw"], sr=built["sr"]))
    rows.append(("OTA1 settling at 2 MHz (6 MHz, 30 V/us / 54 MHz, 53 V/us)", to_db(c_floor) if c_floor else np.inf,
                 to_db(c_built) if c_built else np.inf, f"single pole + slew, beta {beta}"))
    c_ratio = max(to_noise(worst10) - to_noise(base["sqnr"]), 0.0)
    rows.append(("capacitor ratios +-10 % (a1, b2/a2)", to_db(c_ratio) if c_ratio else np.inf, np.inf,
                 "section 3; built: MOM unit arrays, extraction must confirm"))
    c_comp = max(to_noise({d["mv"]: d["sq"] for d in comp["hysteresis"]}[1]) - to_noise(base["sqnr"]), 0.0)
    rows.append(("comparator (1 mV hysteresis / 30 uV)", to_db(c_comp) if c_comp else np.inf, np.inf, "section 4"))
    rows.append(("reference loading (separate DAC caps)", 104.0, 104.0, "HD3 <= -104 dBc, ref_loading.txt"))
    jit = -20 * np.log10(2 * np.pi * (2e6 / (2 * OSR)) * 1e-9) + 10 * np.log10(OSR)
    rows.append(("clock jitter, 1 ns rms, tone at the band edge", jit, jit, "-20 log(2 pi f sigma) + 10 log OSR"))
    tot_floor = to_db(sum(to_noise(r[1]) for r in rows))
    tot_built = to_db(sum(to_noise(r[2]) for r in rows))
    excess = KTC_FACTOR * (CS1 + CDAC1) / CS1               # dsm_model's excess factor for the same kT/C
    all_floor = model_sq(replace(q, cs=CS1, excess=excess, a1=0.55, **floor))
    all_built = model_sq(replace(q, cs=CS1, excess=excess, **built))
    f5 = model_sq(replace(q, fs=5e6, cs=CS1, excess=excess, a1=0.55, **floor))
    b5 = model_sq(replace(q, fs=5e6, cs=CS1, excess=excess, **built))

    def fmt(x):
        return "   --  " if np.isinf(x) else f"{x:6.1f} "

    out.append(f"\n6) error budget at -6 dBFS, fs 2 MHz: each error alone, as an SNR (dB); spec floor vs built")
    out.append(f"   {'source':58s} floor    built   basis")
    for name, a, b, basis in rows:
        out.append(f"   {name:58s} {fmt(a)}  {fmt(b)}  {basis}")
    out.append(f"   {'power sum':58s} {tot_floor:6.1f}   {tot_built:6.1f}")
    out.append(f"   {'model, all at once (the floor run also has a1 +10 %)':58s} {all_floor:6.1f}   {all_built:6.1f}")
    out.append(f"   {'  same at fs = 5 MHz':58s} {f5:6.1f}   {b5:6.1f}")
    clk = tr.get("modulator_clkgen.txt", {})
    cor = tr.get("modulator.txt", {})
    if clk:
        out.append(f"   transistor level, standard-cell clocks, tt: SNDR {clk['tt_27C_3v3'][0]:.1f} dB, "
                   f"{clk['tt_27C_3v3'][1]:.1f} dB with kT/C")
    if cor:
        lo, hi = min(b for _, b in cor.values()), max(b for _, b in cor.values())
        out.append(f"   transistor level, ideal clock phases, 5 corners: {lo:.1f}-{hi:.1f} dB with kT/C")
    out.append("   '--' = below the model's resolution (< 0.1 dB); for the capacitor ratios, unknown until extraction."
             "\n   Quantisation and kT/C set the result. At the spec floor")
    out.append("   the op-amp gain and a 10 % ratio error each cost under 1 dB; as built, nothing else is measurable.")
    out.append("   The power sum and the all-at-once run differ by the +-0.5 dB scatter of the quantisation noise.")
    data["budget"] = dict(rows=[dict(name=r[0], floor=None if np.isinf(r[1]) else float(r[1]),
                                     built=None if np.isinf(r[2]) else float(r[2]), basis=r[3]) for r in rows],
                          sum_floor=tot_floor, sum_built=tot_built, all_floor=all_floor, all_built=all_built,
                          fs5_floor=f5, fs5_built=b5,
                          transistor_tt_clkgen=clk.get("tt_27C_3v3"), transistor_corners=cor)

    txt = "\n".join(out)
    print(txt)
    (RESULTS / "dsm_system.txt").write_text(txt + "\n")
    (RESULTS / "dsm_system.json").write_text(json.dumps(data, indent=1, default=float))
    figures(data, base)


def figures(data, base):
    # NTF / STF
    f = np.logspace(-4, np.log10(0.5), 800)
    w = 2 * np.pi * f
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.semilogx(f * 2e6, 20 * np.log10(np.abs(ntf(w))), lw=1.6, label="NTF, design gain: (1 - z^-1)^2")
    ax.semilogx(f * 2e6, 20 * np.log10(np.abs(ntf(w, k=base["k"]))), "--", lw=1.4,
                label=f"NTF, measured gain (k a2 = {base['k'] * 0.5:.2f})")
    ax.semilogx(f * 2e6, 20 * np.log10(np.abs(stf(w))), color="k", lw=1.2, label="STF, design gain: z^-2")
    ax.semilogx(f * 2e6, 20 * np.log10(np.abs(stf(w, k=base["k"]))), "k:", lw=1.2, label="STF, measured gain")
    ax.axvline(2e6 / (2 * OSR), color="g", ls=":", label="band edge, 7.8 kHz")
    ax.set(xlabel="frequency at fs = 2 MHz (Hz)", ylabel="magnitude (dB)", ylim=(-110, 20),
           title="Noise and signal transfer functions")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(RESULTS / "dsm_ntf.png", dpi=130)

    # theory vs simulation
    va = data["vs_amp"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
    a = np.array([d["dbfs"] for d in va])
    ax[0].plot(a, [d["textbook"] for d in va], "k--", lw=1, label="textbook: k a2 = 2, E power 1/3")
    ax[0].plot(a, [d["measured"] for d in va], "-", color="C1", lw=1.4, label="theory with the measured k and E")
    ax[0].plot(a, [d["sim"] for d in va], "o", color="C0", label="bit-true simulation")
    ax[0].set(xlabel="input (dBFS)", ylabel="SQNR (dB)", ylim=(20, 100), title="SQNR vs input, OSR 128")
    ax[0].legend(fontsize=8, loc="upper left")
    vo = data["vs_osr"]
    osrs = np.array([32, 64, 128, 256])
    for order, c in ((2, "C0"), (1, "C2")):
        d = [x for x in vo if x["order"] == order]
        ax[1].semilogx(osrs, [x["textbook"] for x in d], "--", color=c, lw=1, base=2)
        ax[1].semilogx(osrs, [x["measured"] for x in d], "-", color=c, lw=1.4, base=2)
        ax[1].semilogx(osrs, [x["sim"] for x in d], "o", color=c, base=2, label=f"order {order}: simulation")
    ax[1].plot([], [], "k--", lw=1, label="textbook")
    ax[1].plot([], [], "k-", lw=1.4, label="measured k and E")
    ax[1].set(xlabel="OSR", ylabel="SQNR (dB)", title="SQNR vs OSR at -6 dBFS", xticks=osrs, xticklabels=osrs)
    ax[1].legend(fontsize=8)
    for x in ax:
        x.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(RESULTS / "dsm_theory.png", dpi=130)

    # tolerances
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
    for name, d in data["ratio"].items():
        ax[0].plot([x["err"] for x in d], [x["sq6"] for x in d], "o-", label=name)
    ax[0].axhline(data["base"]["sqnr"] - 1, color="k", ls=":", lw=0.8, label="nominal - 1 dB")
    ax[0].set(xlabel="ratio error (%)", ylabel="SQNR at -6 dBFS (dB)", ylim=(75, 90), title="Capacitor ratios")
    ax[0].legend(fontsize=7, loc="lower center")
    for name, d in data["comp"].items():
        mv = np.array([x["mv"] for x in d], float)
        ax[1].semilogx(np.where(mv == 0, 0.3, mv), [x["sq"] for x in d], "o-", label=name)
    ax[1].axvspan(20, 50, color="C3", alpha=0.12, label="first comparator's hysteresis")
    ax[1].axvline(data["base"]["x2rms"] * 1e3, color="k", ls=":", lw=0.8, label="x2 rms")
    ax[1].set(xlabel="comparator error at x2 (mV; 0 plotted at 0.3)", ylabel="SQNR at -6 dBFS (dB)", ylim=(60, 90),
              title="Comparator")
    ax[1].legend(fontsize=7, loc="lower left")
    for x in ax:
        x.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(RESULTS / "dsm_tolerance.png", dpi=130)

    # DC inputs
    dc = data["dc"]
    u = np.array(dc["u"])
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(u, np.clip([x[1] for x in dc["ideal"]], -140, None), ".", ms=3, label="ideal loop")
    ax.plot(u, [x[1] for x in dc["ktc"]], ".", ms=3, label="with the chip's kT/C noise")
    ax.axhline(-90, color="C3", ls="--", lw=1, label="PLAN criterion, -90 dBFS")
    ax.set(xlabel="DC input (x Vref)", ylabel="largest in-band tone (dBFS)", ylim=(-142, -60),
           title="Idle tones for DC inputs (ideal-loop points at -140 have no in-band content)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper center")
    fig.tight_layout()
    fig.savefig(RESULTS / "dsm_dc.png", dpi=130)

    # budget: where the in-band noise comes from
    b = data["budget"]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    cols = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    for y, key, total in ((1, "floor", b["sum_floor"]), (0, "built", b["sum_built"])):
        powers = [to_noise(r[key]) if r[key] else 0.0 for r in b["rows"]]
        share = np.array(powers) / sum(powers) * 100
        left = 0.0
        for i, (r, sh) in enumerate(zip(b["rows"], share)):
            ax.barh(y, sh, left=left, color=cols[i % len(cols)], edgecolor="white",
                    label=r["name"] if y == 1 else None)
            if sh >= 4:
                ax.text(left + sh / 2, y, f"{sh:.0f} %", ha="center", va="center", color="white", fontsize=9)
            left += sh
        ax.text(101, y, f"{total:.1f} dB", va="center", fontsize=10)
    ax.set_yticks([1, 0], ["spec floor", "as built"])
    ax.set(xlim=(0, 112), xlabel="share of the in-band noise power at -6 dBFS (%)",
           title="Error budget: where the noise comes from (sources under 1 % are too thin to see)")
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=3, frameon=False)
    fig.tight_layout()
    fig.savefig(RESULTS / "dsm_budget.png", dpi=130)


if __name__ == "__main__":
    main()
