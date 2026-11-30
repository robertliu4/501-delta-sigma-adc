"""Render a GDS cell to PNG with the PDK's layer colours (KLayout LayoutView, headless).
    ../.venv/bin/python render.py out/ota1.gds ota1 out/ota1.png [width_px]"""
import sys
from pathlib import Path
import klayout.lay as lay

LYP = (Path.home() / ".ciel/ciel/gf180mcu/versions/e8daeda73ca8f5814dbc0b11d1d05802251a3750"
       / "gf180mcuD/libs.tech/klayout/tech/gf180mcu.lyp")


def render(gds, top, png, width=1600, hide=("pr_bndry",)):
    v = lay.LayoutView()
    v.load_layout(str(gds), True)
    v.load_layer_props(str(LYP))
    v.max_hier()
    # hide the PR boundary (0/0): its hatch covers the whole tile
    it = v.begin_layers()
    while not it.at_end():
        lp = it.current()
        if lp.source_layer == 0 and lp.source_datatype == 0:
            lp.visible = False
        it.next()
    cv = v.active_cellview()
    cv.cell_name = top
    v.zoom_fit()
    v.set_config("background-color", "#ffffff")
    v.set_config("grid-visible", "false")
    v.set_config("text-visible", "false")
    b = cv.cell.dbbox()
    h = int(width * b.height() / max(b.width(), 1e-9))
    v.save_image(str(png), width, max(h, 50))
    return png


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1600)
