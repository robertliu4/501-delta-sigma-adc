"""Parasitic extraction with Magic (gf180mcuD tech) in IIC-OSIC-TOOLS (PLAN.md §6, post-layout).

Magic forms devices only from layers inside one cell, and the transistor rows here keep their
implants and wells in the parent cell, so the layout is flattened with KLayout first. The
result is a flat ngspice netlist: PDK devices (nfet_03v3, ppolyf_u_1k, cap_nmos_03v3_b, ...)
plus every coupling and substrate capacitance Magic finds, which is where the MOM caps' values
come from (the PDK has no MOM model).

    ../.venv/bin/python extract.py out/int1.gds int1      -> out/pex/int1.spice
"""
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import klayout.db as db

from verify import REPO, PDK, IMAGE

HERE = Path(__file__).resolve().parent
PEX = HERE / "out" / "pex"


def flatten(gds, top, out, strip=None):
    """strip(cell_name) -> True to drop that subcell's labels before flattening (default: every
    subcell's), so names from inside a block (the OTA's inp/outn) don't compete with the
    names the parent gives the same nets."""
    ly = db.Layout()
    ly.read(str(gds))
    c = ly.cell(top)
    for cc in ly.each_cell():
        if cc.cell_index() != c.cell_index() and (strip is None or strip(cc.name)):
            for li in ly.layer_indexes():
                if ly.get_info(li).datatype == 10:
                    cc.shapes(li).clear()
    c.flatten(-1, True)
    opts = db.SaveLayoutOptions()
    opts.select_cell(c.cell_index())
    ly.write(str(out), opts)
    return out


def extract(gds, top, cthresh=0.01, strip=None):
    """Flat Magic extraction; returns the path of the .spice (coupling caps >= cthresh fF)."""
    PEX.mkdir(parents=True, exist_ok=True)
    flat = flatten(gds, top, PEX / f"{top}_flat.gds", strip)
    tcl = PEX / f"x_{top}.tcl"
    tcl.write_text(f"""gds read /work/{flat.relative_to(REPO)}
load {top}
select top cell
extract path /work/{PEX.relative_to(REPO)}
extract do aliases
extract all
ext2spice lvs
ext2spice cthresh {cthresh}
ext2spice hierarchy off
ext2spice subcircuit top on
ext2spice -p /work/{PEX.relative_to(REPO)} -o /work/{PEX.relative_to(REPO)}/{top}.spice
quit -noprompt
""")
    r = subprocess.run(["docker", "run", "--rm", "-v", f"{REPO}:/work", "-v", f"{PDK}:/pdk:ro",
                        "-e", "PDK_ROOT=/pdk", "-e", "PDK=gf180mcuD",
                        "-w", f"/work/{PEX.relative_to(REPO)}", IMAGE, "--skip", "bash", "-c",
                        f"magic -dnull -noconsole -rcfile /pdk/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc "
                        f"{tcl.name}"], capture_output=True, text=True)
    out = PEX / f"{top}.spice"
    (PEX / f"{top}.log").write_text(r.stdout + r.stderr)
    if not out.exists():
        raise RuntimeError(f"Magic produced no netlist; see {PEX / (top + '.log')}")
    return out


def read_spice(path):
    """(devices, caps) from a Magic netlist: caps as {frozenset(a, b): farads}, joined + lines."""
    text = path.read_text().replace("\n+", " ")
    caps = defaultdict(float)
    devs = []
    for line in text.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0][0] in "Cc" and len(t) >= 4:
            v = t[3]
            m = re.match(r"([-\d.eE+]+)([fpnu]?)", v)
            val = float(m.group(1)) * {"": 1, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6}[m.group(2)]
            caps[frozenset((t[1], t[2]))] += val
        elif t[0][0] in "XxMm":
            devs.append(t)
    return devs, caps


def cap_between(caps, a, b):
    return caps.get(frozenset((a, b)), 0.0)


if __name__ == "__main__":
    p = extract(sys.argv[1], sys.argv[2])
    devs, caps = read_spice(p)
    print(p, len(devs), "devices,", len(caps), "capacitor pairs")
