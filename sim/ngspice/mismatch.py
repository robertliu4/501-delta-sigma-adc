"""Device mismatch for Monte Carlo runs (PLAN.md §6, §9 stage 8).

The GF180 PDK models mismatch only through its wrapper subcircuits (sm141064.ngspice, `.lib fets_mm`,
included by every corner): `X... nfet_03v3 w= l= m= par=` adds
    delvto = agauss(0, 0.7071 par_vth / sqrt(Leff Weff), 1)   (Pelgrom, per device)
    mulu0  = 1 - agauss(0, 0.7071 par_k / sqrt(Leff Weff), 1)
with Leff = l - par_l and Weff = par (w - par_w), but only when sw_stat_mismatch = 1
(design.ngspice sets it to 0). A plain `M... nfet_03v3` uses the binned model directly and has no
mismatch, which is how every simulation so far was written.

to_mismatch() rewrites a netlist's 3.3 V MOSFET lines as wrapper calls. A multi-finger device (m = N)
gets par = N, so its Pelgrom area is the whole device's; the wrapper then draws one value for all
fingers, which has the right statistics for the device. `.options seed=N` sets the draw.
"""
import re

import spice

_MOS = re.compile(r"^M(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(nfet_03v3|pfet_03v3)\s+(.*)$", re.I)


def pdk_coefficients():
    """par_vth (V um), par_k (um), par_l, par_w (m) of the 3.3 V wrappers, read from the model file."""
    text = (spice.NGSPICE_DIR / "sm141064.ngspice").read_text()
    out = {}
    for kind in ("nfet_03v3", "pfet_03v3"):
        a = text.index(f".subckt {kind} ")
        block = text[a:text.index(".ends", a)]
        out[kind] = {k: float(re.search(rf"\.param {k}=([-\d.eE+]+)", block)[1])
                     for k in ("par_vth", "par_k", "par_l", "par_w")}
    return out


def sigma(kind, w_um, l_um, m=1):
    """One device's sigma of Vth (V) and of its current factor (relative), as the wrapper draws them."""
    c = pdk_coefficients()["nfet_03v3" if kind == "n" else "pfet_03v3"]
    leff = l_um * 1e-6 - c["par_l"]
    weff = m * (w_um * 1e-6 - c["par_w"])
    root = (leff * weff) ** 0.5
    return 0.7071 * c["par_vth"] * 1e-6 / root, 0.7071 * c["par_k"] * 1e-6 / root


def to_mismatch(netlist, only=None):
    """Rewrite 3.3 V MOSFET instance lines as mismatch-wrapper calls.
    only: None for every device, else a set of (subckt, device) names in lower case, e.g.
    {("comp", "m1"), ("comp", "m2")}; the subckt is "" at the top level."""
    out, sub = [], ""
    for line in netlist.splitlines():
        low = line.strip().lower()
        if low.startswith(".subckt"):
            sub = low.split()[1]
        elif low.startswith(".ends"):
            sub = ""
        m = _MOS.match(line.strip())
        if m and (only is None or (sub, ("m" + m[1]).lower()) in only):
            name, d, g, s, b, model, rest = m.groups()
            params = dict(p.split("=", 1) for p in rest.split())
            params = {k.lower(): v for k, v in params.items()}
            mult = params.pop("m", "1")
            ps = " ".join(f"{k}={v}" for k, v in params.items())
            line = f"XM{name} {d} {g} {s} {b} {model} {ps} m={mult} par={mult}"
        out.append(line)
    return "\n".join(out)


def header(seed):
    """Lines that switch the wrappers' mismatch on and set the draw (after the model includes)."""
    return f".param sw_stat_mismatch=1\n.options seed={seed}"
