"""HTTP API for the human. Every /api call needs the token that only this process and the browser hold."""

import json
import secrets
import shlex
import signal
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.checks import check
from app.config import data_dir
from app.dxf import to_dxf
from app.importer import MAX_BYTES, propose_import
from app.providers import api_models, catalog
from app.quantities import to_csv
from app.quota import quota
from app.runner import AgentRun, Connection, QueuedTask
from app.sheets import parse_cut
from app.store import Refused, Store
from app.wall_types import WALL_TYPES, thickness

WEB = Path(__file__).resolve().parents[2] / "web" / "dist"


class NewProject(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class Approval(BaseModel):
    digest: str


class Undo(BaseModel):
    head: int


class Prompt(Connection):
    project_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    prompt: str = Field(min_length=1, max_length=4000)


class RunTask(Connection):
    project_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    index: int
    max_tasks: int = Field(default=0, ge=0, le=1000)  # 0: no cap
    max_tokens: int = Field(default=0, ge=0)


class EditPlan(Connection):
    project_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    done: int
    tasks: list[QueuedTask] = Field(max_length=10)


class Edit(BaseModel):
    base: int
    operations: list[dict] = Field(min_length=1, max_length=500)


def create_app(store: Store, token: str) -> FastAPI:
    def human(x_axiom_token: Annotated[str, Header()] = "") -> str:
        if not secrets.compare_digest(x_axiom_token.encode(), token.encode()):
            raise HTTPException(401, "open the link printed by the server")
        return "human"

    Human = Annotated[str, Depends(human)]
    api = APIRouter(prefix="/api", dependencies=[Depends(human)])

    @api.get("/connect")
    def connect() -> dict:
        server = Path(__file__).resolve().parents[1]
        run = f"uv run --directory {shlex.quote(str(server))} python -m app.mcp_server"
        data = str(data_dir())
        config = {
            "command": "uv",
            "args": [
                "run",
                "--directory",
                str(server),
                "python",
                "-m",
                "app.mcp_server",
            ],
            "env": {"AXIOM_DATA_DIR": data},
        }
        return {
            "command": f"claude mcp add axiom -e AXIOM_DATA_DIR={shlex.quote(data)} -- {run}",
            "json": json.dumps({"mcpServers": {"axiom": config}}, indent=2),
        }

    @api.get("/wall-types")
    def wall_types() -> list[dict]:
        return [
            {"id": k, "name": name, "thickness": thickness(k)}
            for k, (name, _) in WALL_TYPES.items()
        ]

    @api.get("/projects")
    def projects() -> list[dict]:
        return store.projects()

    @api.post("/projects")
    def create_project(body: NewProject) -> dict:
        return {"id": store.create_project(body.name)}

    @api.get("/projects/{project_id}")
    def project(project_id: str) -> dict:
        return store.project(project_id)

    @api.get("/projects/{project_id}/ifc")
    def ifc(project_id: str) -> Response:
        try:
            data = store.export_ifc(project_id)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return Response(data, media_type="application/x-step")

    @api.post("/projects/{project_id}/redo")
    def redo(project_id: str, body: Undo, user: Human) -> dict:
        return {"head": store.redo(project_id, body.head, user)}

    @api.get("/projects/{project_id}/dxf")
    def dxf(project_id: str, cut: str | None = None) -> Response:
        """`cut` is the section line x1,y1,x2,y2 in metres; default across the middle."""
        try:
            line = parse_cut(cut) if cut else None
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        p = store.project(project_id)
        return Response(to_dxf(p["model"], p["name"], line), media_type="image/vnd.dxf")

    @api.post("/projects/{project_id}/import/{fmt}")
    async def import_file(
        project_id: str, fmt: str, request: Request, user: Human
    ) -> dict:
        """The raw file is the body; it only ever makes a proposal. No file name is taken."""
        data = bytearray()
        async for chunk in request.stream():
            data += chunk
            if len(data) > MAX_BYTES:
                raise HTTPException(
                    413, f"the file is larger than {MAX_BYTES // 1024 // 1024} MB"
                )
        return await run_in_threadpool(
            propose_import, store, project_id, fmt, bytes(data), user
        )

    @api.get("/projects/{project_id}/csv")
    def csv_schedule(project_id: str) -> Response:
        p = store.project(project_id)
        data = to_csv(p["name"], p["head"], p["model"])
        return Response(data, media_type="text/csv")

    @api.post("/projects/{project_id}/edit")
    def edit(project_id: str, body: Edit, user: Human) -> dict:
        """The human draws directly: same checks and log as an agent proposal, approved at once."""
        try:
            p = store.propose(
                project_id, body.base, body.operations, user, "drawn by hand"
            )
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return store.approve(p["id"], p["digest"], user)

    @api.post("/projects/{project_id}/undo")
    def undo(project_id: str, body: Undo, user: Human) -> dict:
        return {"head": store.undo(project_id, body.head, user)}

    @api.get("/proposals/{proposal_id}/checks")
    def checks(proposal_id: str, use: str) -> dict:
        try:
            return check(store.proposal_ifc(proposal_id), use)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @api.post("/proposals/{proposal_id}/approve")
    def approve(proposal_id: str, body: Approval, user: Human) -> dict:
        return store.approve(proposal_id, body.digest, user)

    @api.post("/proposals/{proposal_id}/reject")
    def reject(proposal_id: str, user: Human) -> dict:
        return store.reject(proposal_id, user)

    @api.post("/proposals/{proposal_id}/rebase")
    def rebase(proposal_id: str, user: Human) -> dict:
        return store.rebase(proposal_id, user)

    @api.get("/projects/{project_id}/events")
    def events(project_id: str) -> dict:
        return {"events": store.events(project_id), "broken_at": store.verify_events()}

    agent = AgentRun(store.path.parent)

    @api.get("/agent")
    def agent_state() -> dict:
        return agent.state()

    @api.post("/agent")
    def agent_start(body: Prompt) -> dict:
        store.project(body.project_id)
        try:
            agent.start(body.project_id, body.prompt, body)
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

    @api.post("/agent/plan")
    def agent_plan(body: Prompt) -> dict:
        store.project(body.project_id)
        try:
            agent.make_plan(body.project_id, body.prompt, body)
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

    @api.post("/agent/task")
    def agent_task(body: RunTask) -> dict:
        proposals = store.project(body.project_id)["proposals"]
        if any(p["state"] == "AWAITING_APPROVAL" for p in proposals):
            raise HTTPException(409, "approve or reject the waiting proposal first")
        try:
            agent.run_task(
                body.project_id, body.index, body, body.max_tasks, body.max_tokens
            )
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

    @api.post("/agent/plan/edit")
    def agent_plan_edit(body: EditPlan) -> dict:
        tasks = [t.model_dump() for t in body.tasks]
        try:
            agent.edit_plan(body.project_id, body.done, tasks, body)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

    @api.post("/agent/models")
    def agent_models(body: Connection) -> dict:
        try:
            return {"models": api_models(body.base_url, body.api_key)}
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise HTTPException(409, f"could not list models: {exc}") from exc

    @api.post("/agent/refresh")
    def agent_refresh() -> dict:
        catalog.cache_clear()
        return agent.state()

    @api.post("/agent/retry")
    def agent_retry() -> dict:
        agent.retry()
        return agent.state()

    @api.get("/agent/quota")
    def agent_quota(fresh: bool = False) -> dict:
        return quota(fresh)

    @api.post("/agent/reset")
    def agent_reset() -> dict:
        try:
            agent.reset()
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

    @api.post("/agent/cancel")
    def agent_cancel() -> dict:
        agent.cancel()
        return agent.state()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        agent.cancel()  # agents run in their own process group, so Ctrl-C misses them

    app = FastAPI(
        title="Axiom Agents", docs_url=None, redoc_url=None, lifespan=lifespan
    )
    app.include_router(api)

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        where = [".".join(str(p) for p in e["loc"]) for e in exc.errors()]
        return JSONResponse(
            {"detail": f"invalid request: {', '.join(where)}"}, status_code=422
        )

    @app.middleware("http")
    async def fresh_page(request: Request, call_next):
        """Asset names change on every build, so the page itself must not be cached."""
        response = await call_next(request)
        if request.url.path in ("/", "/index.html"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # blocks DNS-rebinding pages from reaching the loopback server
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )

    @app.exception_handler(Refused)
    def refused(_: Request, exc: Refused) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=409)

    if WEB.is_dir():
        app.mount("/", StaticFiles(directory=WEB, html=True))
    return app


def main() -> None:
    import uvicorn

    token = secrets.token_urlsafe(32)
    if hasattr(signal, "SIGHUP"):  # a closed terminal must also stop the agent
        signal.signal(signal.SIGHUP, lambda *_: signal.raise_signal(signal.SIGTERM))
    # printed, never written to disk
    print(f"Open http://127.0.0.1:8765/#token={token}", flush=True)
    uvicorn.run(
        create_app(Store(data_dir()), token),
        host="127.0.0.1",
        port=8765,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
