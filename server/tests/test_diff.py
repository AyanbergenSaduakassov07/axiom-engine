from app.model import apply, diff


def test_a_level_that_changes_place_is_reported_as_changed():
    doc = apply(
        {"elements": {}}, [{"op": "level.create", "id": i} for i in ("L1", "L2")]
    )
    swapped = apply(
        doc, [{"op": "element.delete", "id": "L1"}, {"op": "level.create", "id": "L1"}]
    )
    assert diff(doc, swapped)["changed"] == ["L1", "L2"]
