import asyncio

from fastapi.testclient import TestClient
from fastmcp import Client

from app.main import create_app
from app.mcp_server import create_server
from app.store import Store


def test_agent_proposes_and_only_the_token_holder_approves(tmp_path):
    store = Store(tmp_path)
    pid = store.create_project("House")
    ops = [
        {"op": "level.create", "id": "L1"},
        {"op": "wall.create", "id": "a", "level": "L1", "start": [0, 0], "end": [4, 0]},
    ]

    async def agent():
        async with Client(create_server(store)) as client:
            tools = {t.name for t in await client.list_tools()}
            made = await client.call_tool(
                "propose_change", {"project_id": pid, "base": 0, "operations": ops}
            )
            return tools, made.data

    tools, made = asyncio.run(agent())
    assert tools == {
        "list_projects",
        "model_query",
        "propose_change",
        "proposal_status",
        "check_proposal",
        "draft_start",
        "draft_stage",
        "draft_submit",
    }

    http = TestClient(create_app(store, "secret"))
    url = f"/api/proposals/{made['proposal_id']}/approve"
    body = {"digest": store.proposal(made["proposal_id"])["digest"]}
    assert http.post(url, json=body).status_code == 401
    assert (
        http.post(url, json=body, headers={"x-axiom-token": "wrong"}).status_code == 401
    )
    assert store.project(pid)["head"] == 0
    assert (
        http.post(url, json=body, headers={"x-axiom-token": "secret"}).status_code
        == 200
    )
    assert store.project(pid)["head"] == 1
    assert (
        http.get("/api/projects", headers={"host": "evil.example"}).status_code == 400
    )
