"""Generate IFC4 from a model document, keeping each element's GlobalId stable across revisions."""

import logging
import uuid
from typing import Any

import ifcopenshell.guid
import ifcopenshell.validate

from app.authoring import Building


def to_ifc(project_id: str, name: str, doc: dict[str, Any]) -> Building:
    elements = doc["elements"]
    levels = [(k, v) for k, v in elements.items() if v["type"] == "level"]
    if not levels:
        raise ValueError("the model has no level yet")
    building = Building(name, [v["height"] for _, v in levels])
    for index, (level_id, _) in enumerate(levels):
        here = [(k, v) for k, v in elements.items() if v.get("level") == level_id]
        walls = {k for k, v in here if v["type"] == "wall"}
        openings = [(k, v) for k, v in elements.items() if v.get("wall") in walls]
        for eid, el in here + openings:
            building.add(index, [_spec(eid, el)])

    def stable(entity: Any, key: str) -> None:
        value = uuid.uuid5(uuid.NAMESPACE_URL, f"axiom:{project_id}:{key}")
        entity.GlobalId = ifcopenshell.guid.compress(value.hex)

    for ifc_class in ("IfcProject", "IfcSite", "IfcBuilding"):
        stable(building.model.by_type(ifc_class)[0], f"/{ifc_class}")
    for storey, (level_id, level) in zip(building.storeys, levels, strict=True):
        storey.entity.Name = level.get("name") or level_id
        stable(storey.entity, level_id)
    for product in building.model.by_type("IfcElement") + building.model.by_type(
        "IfcSpace"
    ):
        if product.Name in elements:
            stable(product, product.Name)
            label = elements[product.Name].get("name")
            if label and not product.is_a("IfcSpace"):
                product.Description = label
    return building


def _spec(eid: str, el: dict[str, Any]) -> dict[str, Any]:
    kind = el["type"]
    if kind == "wall":
        spec = {
            "type": "wall",
            "id": eid,
            "from": el["start"],
            "to": el["end"],
            "name": eid,
        }
        return spec | {k: el[k] for k in ("thickness", "height", "external") if k in el}
    if kind in ("door", "window"):
        spec = {"type": kind, "host": el["wall"], "name": eid}
        return spec | {
            k: el[k]
            for k in ("offset", "width", "height", "sill", "fire_rating")
            if k in el
        }
    if kind == "column":
        spec = {"type": "column", "name": eid, "x": el["at"][0], "y": el["at"][1]}
        return spec | {k: el[k] for k in ("width", "depth", "height") if k in el}
    if kind == "space":
        return {
            "type": "space",
            "name": eid,
            "long_name": el["name"],
            "points": el["points"],
        }
    return {
        "type": kind,
        "name": eid,
        "points": el["points"],
        "thickness": el["thickness"],
    }


def schema_errors(building: Building) -> list[str]:
    log = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(building.model, log)
    errors = [str(s.get("message", s)) for s in log.statements]
    if errors:
        logging.getLogger(__name__).warning("IFC validation: %s", errors[:3])
    return errors
