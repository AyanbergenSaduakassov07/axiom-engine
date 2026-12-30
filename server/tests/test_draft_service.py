from pathlib import Path

from pytest import MonkeyPatch

from app import model
from app.drafts import Drafts
from app.store import Store


def test_preview_mutations_do_not_enter_draft(tmp_path: Path) -> None:
    store = Store(tmp_path)
    drafts = Drafts(store, None)
    started = drafts.start(store.create_project("House"), 0)
    draft_id = started["draft_id"]

    started["elements"]["injected"] = {"type": "level", "height": 2}
    staged = drafts.stage(draft_id, [{"op": "level.create", "id": "L1", "height": 3}])
    assert set(staged["elements"]) == {"L1"}

    staged["elements"]["L1"]["height"] = 2
    updated = drafts.stage(draft_id, [{"op": "level.create", "id": "L2"}])
    assert updated["elements"]["L1"]["height"] == 3


def test_batch_history_uses_the_same_snapshot_as_the_preview(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    store = Store(tmp_path)
    drafts = Drafts(store, None)
    draft_id = drafts.start(store.create_project("House"), 0)["draft_id"]
    operations = [{"op": "level.create", "id": "L1", "height": 3}]
    apply = model.apply

    def change_caller_batch(doc: dict, batch: list[dict]) -> dict:
        updated = apply(doc, batch)
        operations[0]["height"] = 4
        return updated

    with monkeypatch.context() as patch:
        patch.setattr(model, "apply", change_caller_batch)
        preview = drafts.stage(draft_id, operations)

    proposal = drafts.submit(draft_id, "")
    assert proposal["result"]["elements"] == preview["elements"]
