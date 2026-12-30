import asyncio

import pytest
from fastapi.testclient import TestClient
from fastmcp import Client
from fastmcp.exceptions import ToolError

from app.main import create_app
from app.mcp_server import create_server
from app.store import Store

LEVEL = {"op": "level.create", "id": "L1"}
WALL = {"op": "wall.create", "id": "a", "level": "L1", "start": [0, 0], "end": [4, 0]}


def test_draft_batches_submit_one_proposal_for_human_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("AXIOM_RUN_ID", "test-run")
    store = Store(tmp_path)
    project_id = store.create_project("House")

    async def agent():
        async with Client(create_server(store)) as client:
            start = await client.call_tool(
                "draft_start", {"project_id": project_id, "base": 0}
            )
            assert start.data["base"] == 0
            assert start.data["elements"] == {}
            draft = {"draft_id": start.data["draft_id"]}
            first = await client.call_tool(
                "draft_stage", draft | {"operations": [LEVEL]}
            )
            assert set(first.data["elements"]) == {"L1"}
            second = await client.call_tool(
                "draft_stage", draft | {"operations": [WALL]}
            )
            assert set(second.data["elements"]) == {"L1", "a"}
            live = await client.call_tool("model_query", {"project_id": project_id})
            assert live.data == {"head": 0, "elements": {}}
            assert store.project(project_id)["proposals"] == []
            submitted, retried = await asyncio.gather(
                client.call_tool("draft_submit", draft | {"note": "Plan"}),
                client.call_tool("draft_submit", draft | {"note": "Plan"}),
            )
            assert retried.data == submitted.data
            return submitted.data

    submitted = asyncio.run(agent())
    proposal = store.proposal(submitted["proposal_id"])
    assert submitted["state"] == "AWAITING_APPROVAL"
    assert submitted["base"] == proposal["base"] == 0
    assert submitted["digest"] == proposal["digest"]
    assert proposal["operations"] == [LEVEL, WALL]
    assert proposal["note"] == "Plan"
    assert proposal["author"] == "agent"
    assert store.run_proposals("test-run") == [proposal]

    http = TestClient(create_app(store, "secret"))
    url = f"/api/proposals/{proposal['id']}/approve"
    headers = {"x-axiom-token": "secret"}
    assert http.post(url, json={"digest": "wrong"}, headers=headers).status_code != 200
    assert store.project(project_id)["head"] == 0
    body = {"digest": submitted["digest"]}
    assert http.post(url, json=body).status_code == 401
    assert http.post(url, json=body, headers=headers).status_code == 200
    applied = store.project(project_id)
    assert applied["head"] == 1
    assert applied["model"] == proposal["result"]


def test_draft_is_private_and_rejected_batch_is_atomic(tmp_path):
    store = Store(tmp_path)
    project_id = store.create_project("House")

    async def agent():
        async with Client(create_server(store)) as client:
            start = await client.call_tool(
                "draft_start", {"project_id": project_id, "base": 0}
            )
            draft = {"draft_id": start.data["draft_id"]}
            async with Client(create_server(store)) as other:
                with pytest.raises(ToolError):
                    await other.call_tool(
                        "draft_stage", draft | {"operations": [LEVEL]}
                    )
                with pytest.raises(ToolError):
                    await other.call_tool("draft_submit", draft)
            with pytest.raises(ToolError, match="invalid operation"):
                await client.call_tool(
                    "draft_stage",
                    draft | {"operations": [LEVEL, {"op": "arbitrary.execute"}]},
                )
            staged = await client.call_tool(
                "draft_stage", draft | {"operations": [LEVEL]}
            )
            assert set(staged.data["elements"]) == {"L1"}
            submitted = await client.call_tool("draft_submit", draft)
            assert store.proposal(submitted.data["proposal_id"])["operations"] == [
                LEVEL
            ]

    asyncio.run(agent())


def test_submit_refuses_a_draft_when_live_revision_has_advanced(tmp_path):
    store = Store(tmp_path)
    project_id = store.create_project("House")

    async def agent():
        async with Client(create_server(store)) as client:
            start = await client.call_tool(
                "draft_start", {"project_id": project_id, "base": 0}
            )
            draft = {"draft_id": start.data["draft_id"]}
            await client.call_tool("draft_stage", draft | {"operations": [LEVEL]})
            other = store.propose(
                project_id, 0, [{"op": "level.create", "id": "other"}], "human"
            )
            store.approve(other["id"], other["digest"], "human")
            with pytest.raises(ToolError, match="STALE"):
                await client.call_tool("draft_submit", draft)
            project = store.project(project_id)
            assert project["head"] == 1
            assert set(project["model"]["elements"]) == {"other"}
            assert [p["id"] for p in project["proposals"]] == [other["id"]]

    asyncio.run(agent())


def test_proposal_status_shows_server_set_author_base_and_digest(tmp_path):
    store = Store(tmp_path)
    project_id = store.create_project("House")

    async def agent():
        async with Client(create_server(store)) as client:
            args = {"project_id": project_id, "base": 0, "operations": [LEVEL]}
            with pytest.raises(ToolError):
                await client.call_tool("propose_change", args | {"author": "human"})
            made = await client.call_tool("propose_change", args)
            return await client.call_tool(
                "proposal_status", {"proposal_id": made.data["proposal_id"]}
            )

    status = asyncio.run(agent()).data
    proposal = store.project(project_id)["proposals"][0]
    assert status["author"] == "agent"
    assert status["base"] == 0
    assert status["digest"] == proposal["digest"]
