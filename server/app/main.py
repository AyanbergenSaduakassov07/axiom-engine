"""HTTP API for the human. Every /api call needs the token that only this process and the browser hold."""

import secrets
import shlex
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.checks import check
from app.config import data_dir
from app.runner import AgentRun
from app.store import Refused, Store

WEB = Path(__file__).resolve().parents[2] / "web" / "dist"


class NewProject(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class Approval(BaseModel):
    digest: str


class Undo(BaseModel):
    head: int


class Prompt(BaseModel):
    project_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    prompt: str = Field(min_length=1, max_length=4000)
    model: str = "sonnet"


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
        return {"command": f"claude mcp add axiom -- {run}"}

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

    agent = AgentRun(store.path.parent)

    @api.get("/agent")
    def agent_state() -> dict:
        return agent.state()

    @api.post("/agent")
    def agent_start(body: Prompt) -> dict:
        store.project(body.project_id)
        try:
            agent.start(body.project_id, body.prompt, body.model)
        except (ValueError, OSError) as exc:
            raise HTTPException(409, str(exc)) from exc
        return agent.state()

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

    app = FastAPI(title="Axiom Agents", docs_url=None, redoc_url=None)
    app.include_router(api)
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
