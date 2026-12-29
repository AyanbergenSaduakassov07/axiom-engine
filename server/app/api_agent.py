"""A small agent loop for any OpenAI-compatible API, limited to Axiom's tools.

Started by the app as a child process. The key arrives in AXIOM_API_KEY and is never written down.
"""

import asyncio
import json
import logging
import os
import sys
import urllib.request

from fastmcp import Client

from app.config import data_dir
from app.mcp_server import create_server
from app.providers import NoRedirect
from app.store import Store

MAX_TURNS = 12


def say_usage(input_tokens: int, output_tokens: int) -> None:
    usage = {"input_tokens": input_tokens, "output_tokens": output_tokens}
    sys.stdout.write(json.dumps({"type": "usage", "usage": usage}) + "\n")


def say(kind: str, text: str) -> None:
    sys.stdout.write(json.dumps({"axiom": kind, "text": text}) + "\n")
    sys.stdout.flush()


def chat(base_url: str, body: dict) -> dict:
    request = urllib.request.Request(
        base_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    if key := os.environ.get("AXIOM_API_KEY"):
        request.add_header("Authorization", f"Bearer {key}")
    with urllib.request.build_opener(NoRedirect).open(request, timeout=180) as response:
        return json.load(response)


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
    except (OSError, KeyError, ValueError) as exc:
        say("error", f"The API request failed: {exc}")
        sys.exit(1)
