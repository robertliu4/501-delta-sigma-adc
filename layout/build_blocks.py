"""Build every block layout, run the PDK DRC and LVS on each, and write a summary.

    ../.venv/bin/python build_blocks.py [block ...]

GDS, LVS reference netlists and reports go to layout/out/ (regenerated, not in git);
the summary and pictures go to layout/results/.
"""
import sys
import time
from pathlib import Path

import blocks
import render
import verify
from lay import Lib

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RES = HERE / "results"


def build(name):
    lib = Lib()
    c, ref = getattr(blocks, name)(lib)
    gds = lib.write(OUT / f"{name}.gds", c)
    (OUT / f"{name}.spice").write_text(ref)
    b = c.bbox()
    render.render(gds, name, RES / f"{name}.png", 1600)
    drc = verify.drc(gds, name, quiet=True)
    ok, _ = verify.lvs(gds, name, OUT / f"{name}.spice")
    return dict(name=name, w=b.width() / 1000, h=b.height() / 1000, drc=sum(drc.values()),
                drc_rules=drc, lvs=ok)


def main(names):
    OUT.mkdir(exist_ok=True)
    RES.mkdir(exist_ok=True)
    rows = []
    for n in names:
        t = time.time()
        r = build(n)
        rows.append(r)
        print(f"{n:8s} {r['w']:6.1f} x {r['h']:6.1f} um   DRC {r['drc']:3d}   LVS {'clean' if r['lvs'] else 'FAIL'}"
              f"   ({time.time() - t:.0f} s)", flush=True)
    if set(names) == set(blocks.BLOCKS):
        lines = ["Block layouts: PDK KLayout DRC (all decks except density) and LVS against dsm_net.py",
                 "(open_pdks e8daeda, the precheck's version). Regenerate: ../.venv/bin/python build_blocks.py",
                 "", f"{'block':8s} {'size (um)':>16s}   DRC   LVS"]
        for r in rows:
            lines.append(f"{r['name']:8s} {r['w']:7.1f} x {r['h']:6.1f}   {r['drc']:3d}   {'clean' if r['lvs'] else 'FAIL'}")
        (RES / "blocks.txt").write_text("\n".join(lines) + "\n")
    return rows


if __name__ == "__main__":
    main(sys.argv[1:] or list(blocks.BLOCKS))
