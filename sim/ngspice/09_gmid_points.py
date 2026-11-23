"""OTA1 devices on their gm/ID curves (PLAN.md §3.2, presentation item 4).

Sweeps gm/ID against current density ID/W for every length OTA1 uses (typical, 27 C,
|VDS| = 1.65 V), then marks each device's tt operating point on its curve. The sizes come from
dsm_net.OTA1, and the currents and gm/ID from the op-point table in results/ota_fc.txt
(run 08_ota_fc.py first). A dot that lands on its curve means the sizing did what the chart says.
Output: results/gmid_points.png
"""
import re

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import spice
import dsm_net

W_SWEEP = 10e-6
VDS = 1.65

SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
COL = {0.5: "#2a78d6", 1.0: "#eb6834", 2.0: "#1baf7a", 4.0: "#eda100", 8.0: "#e87ba4"}

# (op-point name in ota_fc.txt, dsm_net.OTA1 key, label, kind, label position in data coords)
DEVICES = [
    ("m1", "inp", "M1/M2 input pair", "n", (0.9, 18.6)),
    ("mt", "tail", "MT tail", "n", (15, 6.0)),
    ("mn5", "ncas", "MN5/MN6 cascodes", "n", (15, 10.6)),
    ("mn3", "nbot", "MN3/MN4 bottom sources", "n", (2.2e-3, 6.6)),
    ("mp3", "ptop", "MP3/MP4 top sources", "p", (2.2e-3, 6.6)),
    ("mp5", "pcas", "MP5/MP6 cascodes", "p", (4, 10.6)),
]


def op_points():
    """{device: (Id uA, gm/ID)} from the tt operating-point table in ota_fc.txt."""
    text = (spice.RESULTS / "ota_fc.txt").read_text()
    pat = re.compile(r"^\s+(\w+)\s+Vds .*?Id\s+([+-][\d.]+) uA .*?gm/Id\s+([\d.]+)", re.M)
    return {m[1]: (abs(float(m[2])), float(m[3])) for m in pat.finditer(text)}


def sweep(kind, L):
    tag = f"gmid_points_{kind}_L{L:.2f}".replace(".", "p")
    if kind == "n":
        dev, bias, cmd, probe = (f"M1 d g 0 0 nfet_03v3 W={W_SWEEP} L={L}u", f"VD d 0 {VDS}\nVG g 0 0",
                                 "dc VG 0 3.3 0.002", "-i(VD)")
    else:
        dev, bias, cmd, probe = (f"M1 d g 0 0 pfet_03v3 W={W_SWEEP} L={L}u", f"VD d 0 {-VDS}\nVG g 0 0",
                                 "dc VG 0 -3.3 -0.002", "i(VD)")
    deck = f"""* {tag}
{spice.models('typical', mim=False, res=False)}
{bias}
{dev}
.control
{cmd}
wrdata {tag}.txt {probe}
.endc
.end
"""
    spice.run(tag, deck)
    d = spice.wrdata(f"{tag}.txt")
    vgs, i = np.abs(d[:, 0]), np.abs(d[:, 1])
    gm = np.gradient(i, vgs)
    ok = i > 1e-12
    return i[ok] / W_SWEEP, gm[ok] / i[ok]          # A/m == uA/um, 1/V


def main():
    ops = op_points()
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "text.color": INK})
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True, facecolor=SURF)
    for ax, kind, title in zip(axes, "np", ("NMOS (nfet_03v3)", "PMOS (pfet_03v3)")):
        devs = [d for d in DEVICES if d[3] == kind]
        ax.set_facecolor(SURF)
        for L in sorted({dsm_net.OTA1[key][1] for _, key, _, _, _ in devs}):
            jd, gmid = sweep(kind, L)
            m = (jd > 1e-3) & (jd < 200)
            ax.semilogx(jd[m], gmid[m], color=COL[L], lw=2, label=f"L = {L:g} µm")
        for op, key, name, _, pos in devs:
            w, L, nf = dsm_net.OTA1[key]
            wt = w * nf
            idu, gmid = ops[op]
            j = idu / wt
            ax.plot(j, gmid, "o", ms=9, color=COL[L], mec=SURF, mew=2, zorder=5)
            ax.annotate(f"{name}\nL {L:g} µm, W {wt:g} µm, {idu:.0f} µA\ngm/ID {gmid:g} at {j:.2f} µA/µm",
                        (j, gmid), xytext=pos, textcoords="data", fontsize=8.5, color=INK,
                        ha="left", va="bottom", bbox=dict(boxstyle="round,pad=0.25", fc=SURF, ec="none"),
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8, shrinkA=0, shrinkB=5), zorder=6)
        for y, txt in ((22, "weak inversion"), (12, "moderate"), (4, "strong inversion")):
            ax.text(1.2e-3, y, txt, color=INK2, fontsize=8.5, style="italic")
        ax.set(xlim=(1e-3, 200), ylim=(0, 28), xlabel="current density |ID| / W  (µA/µm)", title=title)
        ax.grid(True, which="major", color=GRID, lw=0.8)
        ax.tick_params(length=3)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.legend(frameon=False, fontsize=9, loc="upper right", labelcolor=INK2)
    axes[0].set_ylabel("gm / ID  (1/V)")
    fig.suptitle("OTA1 devices on their gm/ID curves (typical, 27 °C, |VDS| = 1.65 V sweep; "
                 "dots = tt operating point from ota_fc.txt)", color=INK, fontsize=11.5)
    fig.tight_layout()
    spice.RESULTS.mkdir(exist_ok=True)
    out = spice.RESULTS / "gmid_points.png"
    fig.savefig(out, dpi=140, facecolor=SURF)
    for op, key, name, _, _ in DEVICES:
        w, L, nf = dsm_net.OTA1[key]
        idu, gmid = ops[op]
        print(f"{name:24s} L {L:4g} um  W {w * nf:5.1f} um  Id {idu:5.1f} uA  "
              f"J {idu / (w * nf):5.2f} uA/um  gm/ID {gmid:4.1f}")
    print(out)


if __name__ == "__main__":
    main()
