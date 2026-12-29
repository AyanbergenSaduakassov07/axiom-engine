"""A small agent loop for any OpenAI-compatible API, limited to Axiom's tools.

Started by the app as a child process. The key arrives in AXIOM_API_KEY and is never written down.
"""

import asyncio
import http.client
import json
import logging
import os
import sys
import urllib.request
from collections.abc import Iterable

from fastmcp import Client

from app.config import data_dir
from app.mcp_server import create_server
from app.providers import NoRedirect
from app.store import Store

MAX_TURNS = 12


def emit(event: dict) -> None:
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def say_usage(input_tokens: int, output_tokens: int) -> None:
    usage = {"input_tokens": input_tokens, "output_tokens": output_tokens}
    emit({"type": "usage", "usage": usage})


def say(kind: str, text: str) -> None:
    emit({"axiom": kind, "text": text})


def assemble(lines: Iterable[bytes]) -> dict:
    """One answer from an SSE stream, saying each piece of text as it comes."""
    text: list[str] = []
    calls: dict[int, dict] = {}
    usage, ended = {}, False
    for raw in lines:
        line = raw.decode().strip()
        if not line.startswith("data:"):
            continue
        data = line.removeprefix("data:").strip()
        if data == "[DONE]":
            ended = True
            break
        chunk = json.loads(data)
        if "error" in chunk:
            raise ValueError(chunk["error"])
        usage = chunk.get("usage") or usage
        for choice in chunk.get("choices") or []:
            ended = ended or bool(choice.get("finish_reason"))
            delta = choice.get("delta") or {}
            if piece := delta.get("content"):
                text.append(piece)
                emit({"type": "delta", "text": piece})
            for part in delta.get("tool_calls") or []:
                # some APIs send no index, only a new id for each call
                new = len(calls) if part.get("id") else max(len(calls) - 1, 0)
                index = part.get("index", new)
                call = calls.setdefault(
                    index,
                    {"type": "function", "function": {"name": "", "arguments": ""}},
                )
                call |= {
                    k: v
                    for k, v in part.items()
                    if k not in ("index", "function") and v
                }
                for key, value in (part.get("function") or {}).items():
                    if key == "arguments":
                        call["function"][key] += value or ""
                    elif value:
                        call["function"][key] = value
    if not ended:  # half a tool call must never run
        raise ValueError("the reply was cut off")
    message = {"role": "assistant", "content": "".join(text) or None}
    if calls:
        message["tool_calls"] = list(calls.values())
    return {"choices": [{"message": message}], "usage": usage}


def chat(base_url: str, body: dict) -> dict:
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(
            body | {"stream": True, "stream_options": {"include_usage": True}}
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    if key := os.environ.get("AXIOM_API_KEY"):
        request.add_header("Authorization", f"Bearer {key}")
    with urllib.request.build_opener(NoRedirect).open(request, timeout=180) as response:
        if response.headers.get_content_type() == "text/event-stream":
            return assemble(response)
        return json.load(response)  # an API that ignores "stream"


async def run(base_url: str, model: str, effort: str, prompt: str) -> None:
    server = create_server(Store(data_dir()))
    async with Client(server) as client:
        tools = [
            {"type": "function", "function": {
                "name": t.name, "description": t.description, "parameters": t.input_schema}}
            for t in await client.list_tools()
        ]  # fmt: skip
        messages = [
            {"role": "system", "content": server.instructions or ""},
            {"role": "user", "content": prompt},
        ]
        for _ in range(MAX_TURNS):
            body = {"model": model, "messages": messages, "tools": tools}
            if effort:
                body["reasoning_effort"] = effort
            answer = await asyncio.to_thread(chat, base_url, body)
            used = answer.get("usage") or {}
            say_usage(used.get("prompt_tokens", 0), used.get("completion_tokens", 0))
            message = answer["choices"][0]["message"]
            messages.append(message)
            if message.get("content"):
                say("agent", message["content"])
            if not message.get("tool_calls"):
                say("done", "Finished.")
                return
            for call in message["tool_calls"]:
                name = call["function"]["name"]
                say("tool", name)
                try:
                    arguments = json.loads(call["function"]["arguments"] or "{}")
                    result = await client.call_tool(name, arguments)
                    reply = json.dumps(result.structured_content, ensure_ascii=False)
                except Exception as exc:  # noqa: BLE001 - the model gets the error and may retry
                    reply = f"error: {exc}"
                    say("error", reply)
                messages.append(
                    {"role": "tool", "tool_call_id": call["id"], "content": reply}
                )
        say("error", "Stopped after too many steps.")


if __name__ == "__main__":
    logging.disable(logging.WARNING)  # library notices would show up as agent errors
    try:
        asyncio.run(run(sys.argv[1], sys.argv[2], sys.argv[3], sys.stdin.read()))
    except (OSError, KeyError, ValueError, http.client.HTTPException) as exc:
        say("error", f"The API request failed: {exc}")
        sys.exit(1)
