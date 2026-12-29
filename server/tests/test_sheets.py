import io

import ezdxf
import pytest
from ezdxf import bbox

from app.dxf import to_dxf
from app.sheets import SIDES, default_cut, parse_cut, project, section_frame


def house() -> dict:
    def wall(a, b):
        return {"type": "wall", "level": "L1", "start": a, "end": b, "thickness": 0.2}

    ring = [[0, 0], [10, 0], [10, 8], [0, 8]]
    return {
        "elements": {
            "L1": {"type": "level", "height": 3.0},
            "s": wall([0, 0], [10, 0]),
            "e": wall([10, 0], [10, 8]),
            "n": wall([10, 8], [0, 8]),
            "w": wall([0, 8], [0, 0]),
            "f": {"type": "slab", "level": "L1", "points": ring, "thickness": 0.25},
            "r": {"type": "roof", "level": "L1", "points": ring, "thickness": 0.25},
            "win": {"type": "window", "wall": "s", "offset": 4, "width": 1.5, "height": 1.5, "sill": 0.9},
            "d": {"type": "door", "wall": "e", "offset": 2, "width": 1, "height": 2.1},
        }
    }  # fmt: skip


def bounds(lines, layer=None):
    points = [p for name, run in lines if layer in (None, name) for p in run]
    if not points:
        return None
    u, z = zip(*points)
    return tuple(round(v, 3) for v in (min(u), min(z), max(u), max(z)))


@pytest.mark.parametrize(
    ("side", "outline", "openings"),
    [
        ("south", (-0.1, -0.25, 10.1, 3), (4, 0.9, 5.5, 2.4)),
        ("north", (-10.1, -0.25, 0.1, 3), None),  # the window is behind the north wall
        ("east", (-0.1, -0.25, 8.1, 3), (2, 0, 3, 2.1)),
        ("west", (-8.1, -0.25, 0.1, 3), None),
    ],
)
def test_elevation_coordinates(side, outline, openings):
    lines, cut = project(house(), SIDES[side])
    assert not cut
    assert bounds(lines) == outline
    assert bounds(lines, "A-ELEV-OPNG") == openings


def test_section_cuts_walls_around_the_window_and_slabs():
    lines, cut = project(house(), *section_frame(((4.75, -1), (4.75, 9))))
    assert sorted(tuple(round(v, 3) for v in p.bounds) for p in cut) == [
        (-0.1, 0, 0.1, 0.9),  # wall under the window
        (-0.1, 2.4, 0.1, 3),  # and over it
        (0, -0.25, 8, 0),
        (0, 2.75, 8, 3),
        (7.9, 0, 8.1, 3),
    ]
    assert bounds(lines, "A-GLAZ") == (0, 0.9, 0, 2.4)
    assert bounds(lines, "A-ELEV-OPNG") is None  # the east door is behind the viewer


def test_default_cut_is_across_the_middle_and_bad_cuts_are_refused():
    assert default_cut(house()["elements"]) == ((5, 0), (5, 8))
    assert parse_cut("1,2,3,4") == ((1, 2), (3, 4))
    for bad in ("1,2,3", "a,b,c,d", "1,1,1,1", "0,0,nan,1", "0,0,999,1"):
        with pytest.raises(ValueError):
            parse_cut(bad)


def test_dxf_has_three_framed_sheets_with_marks_and_dimensions():
    doc = house()
    doc["elements"]["L2"] = {"type": "level", "height": 3.0}
    data = to_dxf(doc, "Дом").decode()
    drawing = ezdxf.read(io.StringIO(data))
    assert not drawing.audit().errors
    msp = drawing.modelspace()
    texts = {t.dxf.text for t in msp.query("TEXT")}
    assert {"Южный фасад", "Западный фасад", "Разрез 1-1", "Изм.", "Дом"} <= texts
    assert {"±0.000", "+3.000", "+6.000"} <= texts
    measured = {
        t.dxf.text
        for dim in msp.query('DIMENSION[layer=="A-VIEW-DIMS"]')
        for t in dim.get_geometry_block().query("MTEXT")
    }
    assert {"3000", "6000", "10200"} <= measured
    frames = [
        bbox.extents([p]) for p in msp.query('LWPOLYLINE[layer=="A-SHEET-FRAME"]')
    ]
    assert len(frames) == 3
    for entity in msp:
        box = bbox.extents([entity])
        assert any(f.inside(box.extmin) and f.inside(box.extmax) for f in frames), (
            entity
        )


def test_empty_model_still_exports():
    drawing = ezdxf.read(io.StringIO(to_dxf({"elements": {}}).decode()))
    assert not drawing.audit().errors
