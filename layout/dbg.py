"""Debug helper: list the shapes (flattened) of given layers near a point.
    ../.venv/bin/python dbg.py out/ota1.gds ota1 x y [layers...]   (um)"""
import sys
import klayout.db as db
from lay import LAYER
gds, top, x, y = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
layers = sys.argv[5:] or ["m1", "m2", "m3", "v1", "v2"]
ly = db.Layout(); ly.read(gds)
c = ly.cell(top)
win = db.Box(int((x - 1.5) * 1000), int((y - 1.5) * 1000), int((x + 1.5) * 1000), int((y + 1.5) * 1000))
for name in layers:
    li = ly.layer(db.LayerInfo(*LAYER[name]))
    it = c.begin_shapes_rec_overlapping(li, win)
    while not it.at_end():
        b = it.shape().bbox().transformed(it.trans())
        print(f"{name:4s} {b.left/1000:9.3f} {b.bottom/1000:9.3f} {b.right/1000:9.3f} {b.top/1000:9.3f}  w={b.width()/1000:.3f} h={b.height()/1000:.3f}  [{it.cell().name}]")
        it.next()
