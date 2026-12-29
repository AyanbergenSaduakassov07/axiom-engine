import io

import ezdxf

from app.dxf import to_dxf


def test_dxf_has_walls_split_at_openings_and_opens_clean():
    elements = {
        "L1": {"type": "level"},
        "w": {
            "type": "wall",
            "level": "L1",
            "start": [0, 0],
            "end": [4, 0],
            "thickness": 0.2,
        },
        "d": {"type": "door", "wall": "w", "offset": 1.0, "width": 0.9},
    }
    drawing = ezdxf.read(io.StringIO(to_dxf({"elements": elements}).decode()))
    msp = drawing.modelspace()
    assert len(msp.query('LWPOLYLINE[layer=="A-WALL"]')) == 2
    assert len(msp.query('ARC[layer=="A-DOOR"]')) == 1
    assert len(msp.query('DIMENSION[layer=="A-DIMS"]')) == 1
    assert not drawing.audit().errors
