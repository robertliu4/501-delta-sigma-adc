"""Post-layout checks (PLAN.md §9 stage 11): the extracted integrators against the schematic ones.

Extraction: layout/extract.py (Magic, gf180mcuD, flat, coupling caps >= 0.01 fF) of
layout/out/int1.gds and int2.gds -> layout/out/pex/int*.spice. The extracted subcircuits keep
the schematic's node names (vinp, outp1, i1sp, ph1d, ...), so they drop into dsm_net's decks.

  1. caps      MOM values from the extraction (no PDK model), the ratios that set the loop
               (a1 = Cs1/Ci1, a2 = Cs2/Ci2, Cdac/Cs), and the parasitics on the summing nodes.
  2. settle    The comparator is replaced by a q that toggles every cycle, so v alternates and
               x1 steps by 0.5 V each phi2. x1(t) through phi2 for schematic vs extracted, at
               2 MHz and 5 MHz (tt): step size (= DAC weight) and settling error.
  3. loop      The transistor-level modulator (10_modulator.py's deck, ideal clock phases) with
               both integrators replaced by their extractions and the decap set to the 8.3 pF
               that was drawn; SNDR vs the schematic runs in results/modulator.txt.
Outputs: results/postlayout.txt, .json, .png.  Run: ../../.venv/bin/python 15_postlayout.py
  [--extract] [--settle] [--loop [corners...]] [--report]   (no flag: everything)
"""
import importlib.util
import json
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

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
LAYOUT = REPO / "layout"
PEX = LAYOUT / "out" / "pex"
RES = HERE.parent / "results"
sys.path.insert(0, str(LAYOUT))
_spec = importlib.util.spec_from_file_location("mod10", HERE / "10_modulator.py")
mod10 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod10)

DECAP_DRAWN = 8.29e-12      # refs: 3 x cap_nmos_03v3_b units, as LVS extracts them


# ------------------------------------------------------------------------------------------------
# 1. extraction and caps

def do_extract():
    import extract
    for b in ("int1", "int2"):
        extract.extract(LAYOUT / "out" / f"{b}.gds", b)


def subckt_ports(i):
    text = (PEX / f"int{i}.spice").read_text().replace("\n+", " ")
    line = next(l for l in text.splitlines() if l.startswith(".subckt"))
    return line.split()[2:]


def caps_table():
    import extract
    rows = {}
    for i in (1, 2):
        _, caps = extract.read_spice(PEX / f"int{i}.spice")
        C = lambda a, b: extract.cap_between(caps, a, b)
        for s in ("p", "n"):
            o = f"out{s}{i}"
            d = dict(cs=C(f"i{i}t{s}", f"i{i}b{s}"), cdac=C(f"i{i}d{s}", f"i{i}b{s}"),
                     ci=C(f"i{i}s{s}", o), cc=C(o, f"i{i}vbn"), ccs=C(f"i{i}m{s}t", f"i{i}m{s}b"))
            sm = f"i{i}s{s}"
            # everything on the summing node except Ci itself: wiring and plate parasitics
            d["cp_sum"] = sum(v for k, v in caps.items() if sm in k) - d["ci"]
            d["cp_bp"] = sum(v for k, v in caps.items() if f"i{i}b{s}" in k) - d["cs"] - d["cdac"]
            rows[f"int{i}{s}"] = d
    return rows


# ------------------------------------------------------------------------------------------------
# decks

def pex_subckt(i):
    """The extracted subcircuit, ready for a deck: Magic's closing .end removed, and a 1 TOhm
    path to vss on every node that only has capacitors on it (the floating dummy poly beside
    the input pair), which would otherwise make the DC matrix singular."""
    text = re.sub(r"(?mi)^\.end\s*$", "", (PEX / f"int{i}.spice").read_text())
    joined = text.replace("\n+", " ")
    dev_nodes, cap_nodes = set(), set()
    for line in joined.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0][0] in "Xx":
            dev_nodes.update(t[1:5])
        elif t[0][0] in "Cc":
            cap_nodes.update(t[1:3])
    ports = set(subckt_ports(i))
    floating = sorted(cap_nodes - dev_nodes - ports)
    extra = "".join(f"RFL{k} {n} vss 1e12\n" for k, n in enumerate(floating))
    return re.sub(r"(?mi)^\.ends", extra + ".ends", text, count=1)


def patched_integrator(extracted):
    """dsm_net.integrator replacement: an instance of the extracted subcircuit (whose ports
    already carry the deck's node names), or the schematic text."""
    orig = dsm_net.integrator

    def f(i, inp, inn, outp, outn, cs, ci, cc, ccs, ota, cm_phase):
        if not extracted:
            return orig(i, inp, inn, outp, outn, cs, ci, cc, ccs, ota, cm_phase)
        ports = subckt_ports(i)
        return f"XINT{i} {' '.join(ports)} int{i}\n"
    return f


import threading
_DECK_LOCK = threading.Lock()


def deck_for(*args, **kw):
    """Builds decks one at a time: it swaps dsm_net functions, and the runs are threaded."""
    with _DECK_LOCK:
        return _deck_for(*args, **kw)


def _deck_for(corner, ncycles, amp, fbin, nfft, fs, extracted, tag, tstep, probes=(), q_toggle=False):
    orig_int, orig_decap = dsm_net.integrator, dsm_net.DECAP
    dsm_net.integrator = patched_integrator(extracted)
    dsm_net.DECAP = DECAP_DRAWN if extracted else orig_decap
    try:
        deck = dsm_net.modulator(corner, ncycles, amp, fbin, nfft, fs=fs, reset_cycles=mod10.RESET,
                                 probes=probes, tag=tag, tstep=tstep)
    finally:
        dsm_net.integrator, dsm_net.DECAP = orig_int, orig_decap
    if extracted:
        subs = "".join(pex_subckt(i) for i in (1, 2))
        deck = deck.replace("VDD vdd 0", subs + "\nVDD vdd 0", 1)
    if q_toggle:
        T = 1 / fs
        vdd = spice.CORNERS[corner][2]
        deck = re.sub(r"(?m)^XCMP .*$", "", deck)
        deck = re.sub(r"(?m)^\.ic .*$", "", deck)
        # q changes mid-phi1 (where the comparator would) and holds through phi2d
        deck = deck.replace("VDD vdd 0", f"VQ q 0 PULSE(0 {vdd} {T / 4} 1n 1n {T - 2e-9} {2 * T})\n"
                            f"VQB qb 0 PULSE({vdd} 0 {T / 4} 1n 1n {T - 2e-9} {2 * T})\nVDD vdd 0", 1)
    return deck


# ------------------------------------------------------------------------------------------------
# 2. settling

def settle(fs, extracted, corner="tt_27C_3v3", ncyc=14):
    tag = f"pl_settle_{'x' if extracted else 's'}_{int(fs / 1e6)}M"
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    deck = deck_for(corner, ncyc, 0.0, 1, 8192, fs, extracted, tag, tstep=0.5e-9, q_toggle=True)
    # keep ngspice's own time points: its interpolated output left gaps at this fine grid
    deck = deck.replace(" interp\n", "\n").replace(" 0 2n\n", " 0 0.5n\n")
    t0 = time.time()
    spice.run(tag, deck, timeout=3600)
    d = spice.wrdata(f"{tag}.txt")
    return dict(t=d[:, 0], x1=d[:, 3], x2=d[:, 5], wall=time.time() - t0)


def settle_metrics(r, fs):
    """Per phi2 (cycles after reset): x1 just before phi2 (start), at the end of phi2d
    (final), and |x1 - final| at fractions of the phase."""
    T = 1 / fs
    t, x1 = r["t"], r["x1"]
    out = []
    for n in range(mod10.RESET + 4, int(t[-1] / T) - 1):
        t_on = n * T + T / 2 + dsm_net.T_EDGE                 # phi2 rises
        t_off = t_on + T / 2 - dsm_net.T_NO - dsm_net.T_EDGE  # phi2d falls (sampling instant)
        start = np.interp(t_on - 1e-9, t, x1)
        final = np.interp(t_off - 0.5e-9, t, x1)
        errs = {f: abs(np.interp(t_on + f * (t_off - t_on), t, x1) - final) for f in (0.25, 0.5, 0.75, 0.9)}
        out.append(dict(n=n, start=start, final=final, step=final - start, errs=errs))
    return out


# ------------------------------------------------------------------------------------------------
# 3. loop

def loop_corner(corner, extracted, nfft):
    tag = f"pl_loop_{'x' if extracted else 's'}_{corner}"
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    mod10.NFFT = nfft
    ncyc = nfft + mod10.DISCARD + 1
    deck = deck_for(corner, ncyc, mod10.AMP, mod10.FBIN, nfft, mod10.FS, extracted, tag, mod10.TSTEP)
    t0 = time.time()
    spice.run(tag, deck, timeout=8 * 3600)
    d = spice.wrdata(f"{tag}.txt")
    t = d[:, 0]
    vdd = spice.CORNERS[corner][2]
    start = mod10.RESET + mod10.DISCARD + 1
    ts = np.arange(start, start + nfft) * mod10.T + 450e-9
    q = np.interp(ts, t, d[:, 1])
    x1 = np.interp(ts, t, d[:, 3])
    x2 = np.interp(ts, t, d[:, 5])
    bits = np.where(q > vdd / 2, 1.0, -1.0)
    sndr, hd, spec, _ = mod10.spectrum(bits)
    return dict(corner=corner, extracted=extracted, sndr=float(sndr), hd={k: float(v) for k, v in hd.items()},
                x1max=float(np.max(np.abs(x1))), x2max=float(np.max(np.abs(x2))),
                ones=float((bits > 0).mean()), wall=time.time() - t0, spec=spec.tolist())


def clocks_pex(corner, f=2e6, ncyc=4, load=0.3e-12):
    """The extracted standard-cell row (layout/out/pex/digital.spice: wiring, junction and pin
    capacitance included) with 11_clockgen.py's loads and measurements."""
    _spec11 = importlib.util.spec_from_file_location("mod11", HERE / "11_clockgen.py")
    mod11 = importlib.util.module_from_spec(_spec11)
    _spec11.loader.exec_module(mod11)
    model, temp, vdd = spice.CORNERS[corner]
    T = 1 / f
    tag = f"pl_clk_{corner}_{f / 1e6:.0f}"
    sigs = ["ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b"]
    text = re.sub(r"(?mi)^\.end\s*$", "", (PEX / "digital.spice").read_text())
    ports = next(l for l in text.replace("\n+", " ").splitlines() if l.startswith(".subckt")).split()[2:]
    conn = {"q": "vss", "rst_n": "vdd"}
    deck = f"""* extracted clock generator {tag}
{spice.models(model, mim=False, res=False, stdcells=False)}
.temp {temp}
{text}
VDD vdd 0 {vdd}
VSS vss 0 0
VCLK clk 0 PULSE(0 {vdd} {T / 4} 2n 2n {T / 2 - 2e-9} {T})
XDIG {' '.join(conn.get(p, p) for p in ports)} digital
{chr(10).join(f"C{x} {x} 0 {load}" for x in sigs)}
.control
tran 0.05n {(ncyc + 1) * T} 0 0.05n
wrdata {tag}.txt {" ".join(f"v({x})" for x in sigs)} i(VDD)
.endc
.end
"""
    (spice.OUT / f"{tag}.txt").unlink(missing_ok=True)
    spice.run(tag, deck)
    d = spice.wrdata(f"{tag}.txt")
    t = d[:, 0]
    v = {x: d[:, 2 * i + 1] for i, x in enumerate(sigs)}
    lo, mid, hi = 0.2 * vdd, 0.5 * vdd, 0.8 * vdd
    late = lambda a: a[a > T]
    E = mod11.edges

    def gap(off_ph, on_ph):
        off_n, off_p = late(E(t, v[off_ph], lo, False)), late(E(t, v[off_ph + "_b"], hi, True))
        on_n, on_p = late(E(t, v[on_ph], lo, True)), late(E(t, v[on_ph + "_b"], hi, False))
        g = [a - off[off < a][-1] for on, off in ((on_n, off_n), (on_p, off_p)) for a in on if (off < a).any()]
        return min(g) if g else float("nan")

    def bp(early, late_ph):
        e, l = late(E(t, v[early], mid, False)), late(E(t, v[late_ph], mid, False))
        return min(l[l > x][0] - x for x in e if (l > x).any())
    r1, f1 = late(E(t, v["ph1"], mid, True)), late(E(t, v["ph1d"], mid, False))
    width = [x - r1[r1 < x][-1] for x in f1 if (r1 < x).any()]
    return dict(corner=corner, f=f, no12=gap("ph1d", "ph2"), no21=gap("ph2d", "ph1"), bp1=bp("ph1", "ph1d"),
                bp2=bp("ph2", "ph2d"), idd=float(-np.mean(d[:, 2 * len(sigs) + 1][t > T])),
                width=float(np.median(width)) if width else float("nan"))


CLOCK_NETS = ("ph1", "ph1_b", "ph1d", "ph1d_b", "ph2", "ph2_b", "ph2d", "ph2d_b", "dacp", "dacp_b",
              "dacn", "dacn_b", "rst", "rst_b")
SENSITIVE = ("i1sp", "i1sn", "i1bp", "i1bn", "vinp", "vinn", "outp1", "outn1", "i2sp", "i2sn",
             "vrefp", "vrefn", "vcm")


def coupling():
    """Full-tile extraction (gds/), keeping the blocks' labels except the OTAs': the capacitance
    from each sensitive net to every clock/DAC/reset line, in aF."""
    import extract
    p = extract.extract(REPO / "gds" / "tt_um_robertliu4_dsm.gds", "tt_um_robertliu4_dsm",
                        strip=lambda n: n.startswith("ota"))
    devs, caps = extract.read_spice(p)
    out = {}
    for n in SENSITIVE:
        per = {c: caps.get(frozenset((n, c)), 0.0) * 1e18 for c in CLOCK_NETS}
        out[n] = dict(total=sum(per.values()), top=sorted(((v, c) for c, v in per.items() if v > 0), reverse=True)[:3])
    return dict(devices=len(devs), nets=out)


def main():
    args = sys.argv[1:]
    every = not any(a.startswith("--") for a in args)
    store = RES / "postlayout.json"
    data = json.loads(store.read_text()) if store.exists() else {}
    if every or "--extract" in args:
        do_extract()
    if every or "--extract" in args or "--report" in args or "caps" not in data:
        data["caps"] = caps_table()
    if every or "--clocks" in args:
        import extract
        extract.extract(LAYOUT / "out" / "digital.gds", "digital", strip=lambda n: True)
        with ThreadPoolExecutor(max_workers=5) as pool:
            data["clocks"] = list(pool.map(clocks_pex, list(spice.CORNERS)))
            data["clocks5"] = list(pool.map(lambda c: clocks_pex(c, 5e6), ["tt_27C_3v3", "ss_85C_3v0"]))
    if every or "--coupling" in args:
        data["coupling"] = coupling()
    if every or "--settle" in args:
        jobs = [(fs, x) for fs in (2e6, 5e6) for x in (False, True)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            res = list(pool.map(lambda j: settle(*j), jobs))
        data["settle"] = {}
        for (fs, x), r in zip(jobs, res):
            key = f"{int(fs / 1e6)}MHz_{'extracted' if x else 'schematic'}"
            data["settle"][key] = dict(metrics=settle_metrics(r, fs), wall=r["wall"],
                                       t=r["t"][::4].tolist(), x1=r["x1"][::4].tolist())
            print(key, f"{r['wall'] / 60:.1f} min")
    if every or "--loop" in args:
        corners = [a for a in args if a in spice.CORNERS] or ["tt_27C_3v3", "ss_85C_3v0", "ff_0C_3v6"]
        nfft = 8192
        with ThreadPoolExecutor(max_workers=len(corners)) as pool:
            res = list(pool.map(lambda c: loop_corner(c, True, nfft), corners))
        data.setdefault("loop", {})
        for r in res:
            data["loop"][r["corner"]] = r
            print(r["corner"], f"SNDR {r['sndr']:.1f} dB, {r['wall'] / 60:.0f} min")
    store.write_text(json.dumps(data))
    report(data)


def report(data):
    lines = ["Post-layout checks (sim/ngspice/15_postlayout.py): Magic extraction of the integrators",
             "(layout/extract.py: flat, gf180mcuD tech, coupling caps >= 0.01 fF) against the schematic.", ""]
    c = data["caps"]
    lines += ["1. MOM capacitors (fF) and loop ratios. The PDK has no MOM model; Magic is the reference.",
              f"   {'':7s} {'Cs':>7s} {'Cdac':>7s} {'Ci':>7s} {'Cc':>6s} {'Ccs':>6s}   {'Cs/Ci':>6s} {'Cdac/Cs':>7s}"
              f" {'Cp sum':>7s} {'Cp bot':>7s}"]
    tgt = {1: (500, 250, 1000, 200, 100), 2: (100, 50, 200, 50, 25)}
    for k, d in c.items():
        lines.append(f"   {k:7s} {d['cs'] * 1e15:7.1f} {d['cdac'] * 1e15:7.1f} {d['ci'] * 1e15:7.1f} "
                     f"{d['cc'] * 1e15:6.1f} {d['ccs'] * 1e15:6.1f}   {d['cs'] / d['ci']:6.4f} "
                     f"{d['cdac'] / d['cs']:7.4f} {d['cp_sum'] * 1e15:7.1f} {d['cp_bp'] * 1e15:7.1f}")
    for i in (1, 2):
        t = tgt[i]
        lines.append(f"   int{i} target {t[0]:5d} {t[1]:7d} {t[2]:7d} {t[3]:6d} {t[4]:6d}   {t[0] / t[2]:6.4f} {t[1] / t[0]:7.4f}")
    lines += ["   Cp sum: everything on the summing node except Ci (wiring, switch and plate parasitics;",
              "   the OTA's gate capacitance is in the device models, not here). Cp bot: the same for the",
              "   bottom-plate node, minus Cs and Cdac.", ""]
    if "settle" in data:
        lines += ["2. Integrator 1 settling, tt: q toggles every cycle, so x1 steps by about 0.5 V each phi2.",
                  "   step = x1 change over phi2 (the DAC weight); err(f) = |x1 - final| at fraction f of phi2."]
        for key, s in data["settle"].items():
            m = s["metrics"][-4:]
            step = np.mean([abs(r["step"]) for r in m])
            e = {float(f): np.mean([r["errs"][f] for r in m]) for f in m[0]["errs"]}
            lines.append(f"   {key:22s} step {step * 1e3:7.1f} mV   err 25% {e[0.25] * 1e3:7.2f}  50% {e[0.5] * 1e3:6.2f}"
                         f"  75% {e[0.75] * 1e3:6.3f}  90% {e[0.9] * 1e3:6.3f} mV")
        lines.append("")
    if data.get("loop"):
        base = {}
        for l in (RES / "modulator.txt").read_text().splitlines():
            m = re.match(r"(\w+_\w+_\w+)\s+([\d.]+)\s+([\d.]+)", l)
            if m and m.group(1) in spice.CORNERS:
                base[m.group(1)] = float(m.group(2))
        lines += ["3. Loop with both integrators extracted (ideal clock phases, 8,192 bits, -6 dBFS, no noise):",
                  f"   {'corner':12s} {'SNDR':>6s} {'SNDR':>6s} {'schem':>6s} {'near-DC':>8s} {'HD3':>7s} {'|x1|max':>8s} {'|x2|max':>8s} {'ones':>6s} {'min':>5s}",
                  f"   {'':12s} {'skip0':>6s} {'skip01':>6s} {'skip0':>6s} {'dBc':>8s}"]
        for k, r in data["loop"].items():
            sp = np.array(r["spec"])
            sig = sp[mod10.FBIN - 3:mod10.FBIN + 4].sum()
            bw = len(sp) * 2 // (2 * mod10.OSR) if len(sp) > 100 else 32
            bw = 8192 // (2 * mod10.OSR)
            s01 = 10 * np.log10(sig / (sp[2:bw].sum() - sig))
            ndc = 10 * np.log10(sp[0] / sig)
            r["sndr01"] = float(s01)
            lines.append(f"   {k:12s} {r['sndr']:6.1f} {s01:6.1f} {base.get(k, float('nan')):6.1f} {ndc:8.1f} {r['hd']['3']:7.1f} "
                         f"{r['x1max']:8.3f} {r['x2max']:8.3f} {r['ones']:6.3f} {r['wall'] / 60:5.0f}")
        lines += ["   schem: the same run with the schematic integrators (results/modulator.txt, bin 0 skipped).",
                  "   skip01: bins 0-1 left out as the test plan specifies (finding 15). The extracted loop has a",
                  "   component below ~250 Hz (near-DC = Hann bin 0 vs the tone) although the bitstream's mean is",
                  "   zero to 1e-4: a slow wander, not an offset. Possibly the floating dummy poly beside the input",
                  "   pair, which the deck ties to vss through 1 TOhm (a millisecond time constant); not traced.", ""]
    if "coupling" in data:
        cp = data["coupling"]["nets"]
        lines += ["4. Whole tile extracted (gds/, %d devices): capacitance from each sensitive net to the" % data["coupling"]["devices"],
                  "   14 clock, DAC and reset lines (aF), and the three largest."]
        for n, r in cp.items():
            lines.append(f"   {n:6s} {r['total']:7.0f}   " + ", ".join(f"{c} {v:.0f}" for v, c in r["top"]))
        lines += ["   The pairs (i1sp/i1sn, i1bp/i1bn, i2sp/i2sn, vrefp/vrefn) match to the aF: the coupling is",
                  "   common mode. vinp/vinn and outp1/outn1 differ, but those are driven nodes, and the DAC lines",
                  "   are static when int2 samples outp1 (end of phi1d).", ""]
    if "clocks" in data:
        base = {}
        for l in (RES / "clockgen.txt").read_text().splitlines():
            t = l.split()
            if len(t) > 6 and t[0] in spice.CORNERS and t[1] == "2":
                base[t[0]] = [float(x) for x in t[2:6]]
        lines += ["5. Clock generator extracted (the standard-cell row with its wiring and junction capacitance),",
                  "   2 MHz, 0.3 pF per output, as 11_clockgen.py. ns, schematic run in brackets (clockgen.txt).",
                  f"   {'corner':12s} {'no 1->2':>14s} {'no 2->1':>14s} {'bp ph1':>14s} {'bp ph2':>14s} {'IDD uA':>7s}"]
        for r in data["clocks"]:
            b = base.get(r["corner"], [float("nan")] * 4)
            vals = (r["no12"], r["no21"], r["bp1"], r["bp2"])
            lines.append(f"   {r['corner']:12s} " + " ".join(f"{v * 1e9:6.2f} ({bb:5.2f})" for v, bb in zip(vals, b))
                         + f" {r['idd'] * 1e6:7.1f}")
        for r in data.get("clocks5", []):
            lines.append(f"   5 MHz {r['corner']:12s} phi1 rise to phi1d fall {r['width'] * 1e9:5.1f} ns "
                         f"(the time OTA1 has to settle; it needs 49 ns at ss)")
        lines.append("")
    (RES / "postlayout.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    figure(data)


def figure(data):
    if "settle" not in data:
        return
    fig, axes = plt.subplots(1, 3 if data.get("loop") else 2, figsize=(15, 4.2))
    for ax, f in zip(axes, ("2MHz", "5MHz")):
        T = 1 / (2e6 if f == "2MHz" else 5e6)
        for kind, col in (("schematic", "C0"), ("extracted", "C3")):
            s = data["settle"][f"{f}_{kind}"]
            t, x1 = np.array(s["t"]), np.array(s["x1"])
            n = s["metrics"][-2]["n"]
            t0 = n * T + T / 2
            m = (t > t0 - 0.05 * T) & (t < t0 + T / 2)
            ax.plot((t[m] - t0) * 1e9, x1[m], color=col, label=kind)
        ax.axvline((T / 2 - dsm_net.T_NO) * 1e9, color="gray", ls=":", lw=1)
        ax.set(xlabel="time into phi2 (ns)", ylabel="x1 (V)", title=f"int1 output step at {f}, tt")
        ax.legend(frameon=False)
        ax.grid(alpha=0.3)
    if data.get("loop"):
        ax = axes[2]
        base = {}
        for l in (RES / "modulator.txt").read_text().splitlines():
            m = re.match(r"(\w+_\w+_\w+)\s+([\d.]+)", l)
            if m and m.group(1) in spice.CORNERS:
                base[m.group(1)] = float(m.group(2))
        ks = list(data["loop"])
        x = np.arange(len(ks))
        ax.bar(x - 0.2, [base.get(k, 0) for k in ks], 0.4, label="schematic", color="C0")
        ax.bar(x + 0.2, [data["loop"][k].get("sndr01", data["loop"][k]["sndr"]) for k in ks], 0.4,
               label="extracted (DC bins 0-1 skipped)", color="C3")
        ax.set_xticks(x, [k.split("_")[0] for k in ks])
        ax.set(ylabel="SNDR (dB), no noise", ylim=(70, 90), title="Loop, -6 dBFS, 8,192 bits")
        ax.legend(frameon=False, loc="lower right")
        ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(RES / "postlayout.png", dpi=110)


if __name__ == "__main__":
    main()
