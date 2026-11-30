"""DRC and LVS for layout blocks, with the PDK's own KLayout decks run inside IIC-OSIC-TOOLS.

The decks come from open_pdks e8daeda (the version the Tiny Tapeout precheck uses), mounted from
the local ciel cache; the image only supplies KLayout. Reports land in layout/out/.

    ../.venv/bin/python verify.py drc out/test.gds TOP
    ../.venv/bin/python verify.py lvs out/test.gds TOP ref.spice
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / "out"
PDK_HASH = "e8daeda73ca8f5814dbc0b11d1d05802251a3750"
PDK = Path.home() / ".ciel" / "ciel" / "gf180mcu" / "versions" / PDK_HASH
IMAGE = "hpretl/iic-osic-tools:latest"
TECH = "/pdk/gf180mcuD/libs.tech/klayout/tech"


def _docker(cmd):
    full = ["docker", "run", "--rm", "-v", f"{REPO}:/work", "-v", f"{PDK}:/pdk:ro",
            "-w", "/work/layout", IMAGE, "--skip", "bash", "-c", cmd]
    r = subprocess.run(full, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def _in(path):
    return "/work/" + str(Path(path).resolve().relative_to(REPO))


def drc(gds, top, decks="all,-density", quiet=False):
    """Run the PDK DRC deck on one cell. Returns {rule: count} of violations."""
    OUT.mkdir(exist_ok=True)
    rep = OUT / f"{top}_drc.lyrdb"
    if rep.exists():
        rep.unlink()
    code, log = _docker(f"klayout -b -r {TECH}/drc/gf180mcu.drc -rd input={_in(gds)} "
                        f"-rd report={_in(rep)} -rd topcell={top} -rd run_mode=deep "
                        f"-rd decks={decks} -rd threads=4")
    if not rep.exists():
        print(log[-3000:])
        raise RuntimeError("DRC did not produce a report")
    counts = drc_counts(rep)
    if not quiet:
        print(f"DRC {top}: {sum(counts.values())} violations"
              + "".join(f"\n  {k}: {v}" for k, v in sorted(counts.items())))
    return counts


def drc_counts(rep, where=False):
    import klayout.rdb as rdb
    r = rdb.ReportDatabase("")
    r.load(str(rep))
    counts = {}
    locs = {}
    for cat in r.each_category():
        n = cat.num_items()
        if n:
            counts[cat.name()] = n
            if where:
                items = []
                for it in r.each_item_per_category(cat.rdb_id()):
                    for v in it.each_value():
                        items.append(str(v)[:160])
                        break
                locs[cat.name()] = items[:6]
    return (counts, locs) if where else counts


def lvs(gds, top, netlist, sub="vss"):
    """Run the PDK LVS deck. Returns (match: bool, log tail)."""
    OUT.mkdir(exist_ok=True)
    run_dir = OUT / f"lvs_{top}"
    run_dir.mkdir(exist_ok=True)
    code, log = _docker(f"cd {TECH}/lvs && python3 run_lvs.py --layout={_in(gds)} "
                        f"--netlist={_in(netlist)} --variant=D --topcell={top} "
                        f"--run_dir={_in(run_dir)} --lvs_sub={sub} --combine")
    ok = bool(re.search(r"Congratulations|netlists match|LVS.*clean|matched", log, re.I)) and \
        not re.search(r"don't match|do not match|mismatch|ERROR", log, re.I)
    (run_dir / "log.txt").write_text(log)
    return ok, log


def lvs_report(lvsdb, limit=40):
    """Print what didn't match in a KLayout .lvsdb: circuits, nets, devices, pins."""
    import klayout.db as kdb
    l = kdb.LayoutVsSchematic()
    l.read(str(lvsdb))
    xref = l.xref()
    out = []
    for cp in xref.each_circuit_pair():
        a, b = cp.first(), cp.second()
        st = cp.status()
        name = (a.name if a else "-") + " / " + (b.name if b else "-")
        out.append(f"circuit {name}: {st}")
        if str(st) in ("Match",):
            continue
        n = 0
        for np in xref.each_net_pair(cp):
            if str(np.status()) != "Match":
                la = np.first().expanded_name() if np.first() else "-"
                lb = np.second().expanded_name() if np.second() else "-"
                out.append(f"  net {la} <-> {lb}: {np.status()}")
                n += 1
                if n > limit:
                    break
        for dp in xref.each_device_pair(cp):
            if str(dp.status()) != "Match":
                da = dp.first().expanded_name() if dp.first() else "-"
                db_ = dp.second().expanded_name() if dp.second() else "-"
                out.append(f"  device {da} <-> {db_}: {dp.status()}")
        for pp in xref.each_pin_pair(cp):
            if str(pp.status()) != "Match":
                pa = pp.first().expanded_name() if pp.first() else "-"
                pb = pp.second().expanded_name() if pp.second() else "-"
                out.append(f"  pin {pa} <-> {pb}: {pp.status()}")
    print("\n".join(out[:300]))


if __name__ == "__main__":
    what, gds, top = sys.argv[1:4]
    if what == "drc":
        drc(gds, top)
    else:
        ok, log = lvs(gds, top, sys.argv[4])
        print(log[-4000:])
        print("LVS", "CLEAN" if ok else "FAILED")
