import os
import time

from fakes import use, wait

from app import runner
from app.runner import AgentRun, Connection

# ignores TERM, as does the child it starts
STUBBORN = """
import os, signal, subprocess, sys, time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
child = subprocess.Popen([sys.executable, "-c",
    "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"])
open(sys.argv[2] + "/pids.tmp", "w").write(f"{os.getpid()} {child.pid}")
os.rename(sys.argv[2] + "/pids.tmp", sys.argv[2] + "/pids")
time.sleep(60)
"""


def started(store, monkeypatch):
    use(monkeypatch, store.path.parent, STUBBORN)
    monkeypatch.setattr(runner, "GRACE", 0.5)
    run = AgentRun(store.path.parent)
    run.start(store.create_project("H"), "x", Connection())
    file = store.path.parent / "pids"
    for _ in range(500):
        if file.exists():
            return run, [int(p) for p in file.read_text().split()]
        time.sleep(0.01)
    raise AssertionError("the fake agent did not start")


def gone(pids):
    for _ in range(1000):
        left = []
        for pid in pids:
            try:
                os.kill(pid, 0)
                left.append(pid)
            except ProcessLookupError:
                pass
        if not left:
            return True
        time.sleep(0.01)
    return False


def test_cancel_kills_an_agent_that_ignores_term(store, monkeypatch):
    run, pids = started(store, monkeypatch)
    run.cancel()
    assert gone(pids)
    wait(run)


def test_a_run_ends_at_the_time_limit(store, monkeypatch):
    monkeypatch.setattr(runner, "TIME_LIMIT", 2)
    run, pids = started(store, monkeypatch)
    assert gone(pids)
    wait(run)
    assert any("Time limit" in line["text"] for line in run.lines)


def test_a_chat_resumes_after_a_restart(store, monkeypatch):
    session = "12345678-1234-1234-1234-123456789012"
    script = f'print(\'{{"type": "system", "session_id": "{session}"}}\')'
    calls = use(monkeypatch, store.path.parent, script)
    pid = store.create_project("H")
    first = AgentRun(store.path.parent)
    first.start(pid, "a", Connection())
    wait(first)
    again = AgentRun(store.path.parent)
    assert again.cwd == first.cwd
    again.start(pid, "b", Connection())
    wait(again)
    assert calls[-1][3] == session
