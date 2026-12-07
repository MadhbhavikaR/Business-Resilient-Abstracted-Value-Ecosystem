"""Shared setup for Copilot add-on tests.

The add-on ``src/`` root and the repo ``src/`` root (for ``brave_agents_sdk``
and ``brave_core_sdk``) are added to ``sys.path``.
"""

import sys
from collections.abc import Callable
from pathlib import Path

import pytest

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _EXTENSION_ROOT.parents[1]

for _entry in (_EXTENSION_ROOT / "src", _REPO_ROOT / "src"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

# Speaks just enough of ``copilot --acp`` for the adapter tests.
# FAKE_MODE: ok | permission | hang | ignore_cancel | question | bad_question.
# ignore_cancel hangs only on prompts that end with HANG and ignores their cancel.
# FAKE_LOG records requests, one JSON string per prompt.
_FAKE_ACP_SERVER = """\
import json, os, sys

MODE = os.environ.get("FAKE_MODE", "ok")
LOG = os.environ.get("FAKE_LOG")
QUESTION_BLOCK = '```brave-question\\n{"id": "q1", "question": "Pick one", "choices": ["a", "b"]}\\n```'
BAD_QUESTION_BLOCK = '```brave-question\\nnot json\\n```'
MODELS = [
    {"modelId": "auto", "name": "Auto"},
    {"modelId": "auto", "name": "Auto (duplicate)"},
    {"modelId": "claude-sonnet-5.5", "name": "Claude Sonnet 5.5"},
    {"modelId": "claude-haiku-5.5", "name": "Claude Haiku 5.5"},
]
MODES = [
    {"id": "https://agentclientprotocol.com/protocol/session-modes#agent", "name": "Agent",
     "description": "Default agent mode"},
    {"id": "https://agentclientprotocol.com/protocol/session-modes#plan", "name": "Plan",
     "description": "Plan mode"},
    {"id": "https://agentclientprotocol.com/protocol/session-modes#autopilot", "name": "Autopilot",
     "description": "Autonomous mode (experimental)"},
]
state = {"model": "claude-sonnet-5.5", "sessions": 0, "prompt_id": None, "session_id": None}
server_waiting = {}
next_server_id = [1000]


def log(line):
    if LOG:
        with open(LOG, "a", encoding="utf-8") as handle:
            handle.write(line + "\\n")


def send(message):
    sys.stdout.write(json.dumps(message) + "\\n")
    sys.stdout.flush()


def update(session_id, payload):
    send({"jsonrpc": "2.0", "method": "session/update",
          "params": {"sessionId": session_id, "update": payload}})


def finish(prompt_id, stop_reason):
    send({"jsonrpc": "2.0", "id": prompt_id, "result": {"stopReason": stop_reason}})
    state["prompt_id"] = None


def handle_prompt(request_id, params):
    session_id = params["sessionId"]
    text = params["prompt"][0]["text"]
    log("prompt " + json.dumps(text))
    state["prompt_id"] = request_id
    if MODE == "ok" or (MODE == "ignore_cancel" and not text.rstrip().endswith("HANG")):
        chunk = {"type": "text", "text": "thinking"}
        update(session_id, {"sessionUpdate": "agent_thought_chunk", "content": chunk})
        update(session_id, {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "T"}})
        finish(request_id, "end_turn")
    elif MODE in ("question", "bad_question"):
        if "Answer to question q1: " in text:
            reply = "final"
        elif MODE == "question":
            reply = QUESTION_BLOCK
        else:
            reply = BAD_QUESTION_BLOCK
        update(
            session_id,
            {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": reply}},
        )
        finish(request_id, "end_turn")
    elif MODE == "permission":
        server_id = next_server_id[0]
        next_server_id[0] += 1
        server_waiting[server_id] = request_id
        send({"jsonrpc": "2.0", "id": server_id, "method": "session/request_permission", "params": {
            "sessionId": session_id,
            "toolCall": {"toolCallId": "t1", "title": "Run ls", "kind": "execute", "status": "pending",
                         "rawInput": {"command": "ls -la"}},
            "options": [{"optionId": "allow_once", "kind": "allow_once", "name": "Allow"},
                        {"optionId": "allow_always", "kind": "allow_always", "name": "Always allow"},
                        {"optionId": "reject_once", "kind": "reject_once", "name": "Reject"},
                        {"optionId": "reject_always", "kind": "reject_always", "name": "Always reject"}],
        }})


def handle_permission_answer(server_id, message):
    prompt_id = server_waiting.pop(server_id)
    option = message["result"]["outcome"]["optionId"]
    session_id = state["session_id"]
    status = "completed" if option.startswith("allow") else "failed"
    update(session_id, {"sessionUpdate": "tool_call_update", "toolCallId": "t1", "status": status})
    chunk = {"type": "text", "text": "option " + option}
    update(session_id, {"sessionUpdate": "agent_message_chunk", "content": chunk})
    finish(prompt_id, "end_turn")


def handle_request(message):
    method = message["method"]
    params = message.get("params") or {}
    if method == "initialize":
        result = {"protocolVersion": 1, "agentCapabilities": {}}
        send({"jsonrpc": "2.0", "id": message["id"], "result": result})
    elif method == "session/new":
        state["sessions"] += 1
        state["session_id"] = "s%d" % state["sessions"]
        log("session/new " + params["cwd"])
        log("mcp_servers " + json.dumps(params.get("mcpServers", [])))
        send({"jsonrpc": "2.0", "id": message["id"], "result": {
            "sessionId": state["session_id"],
            "configOptions": [{"id": "reasoning_effort", "options": [{"value": "low"}, {"value": "high"}]}],
            "models": {"availableModels": MODELS, "currentModelId": "claude-sonnet-5.5"},
            "modes": {"availableModes": MODES, "currentModeId": MODES[0]["id"]},
        }})
    elif method == "session/set_mode":
        log("set_mode " + params["modeId"].split("#")[-1])
        send({"jsonrpc": "2.0", "id": message["id"], "result": {}})
    elif method == "session/set_model":
        state["model"] = params["modelId"]
        log("set_model " + params["modelId"])
        send({"jsonrpc": "2.0", "id": message["id"], "result": {}})
    elif method == "session/set_config_option":
        log("set_config_option " + params["value"])
        send({"jsonrpc": "2.0", "id": message["id"], "result": {}})
    elif method == "session/prompt":
        handle_prompt(message["id"], params)


def handle_notification(message):
    if message["method"] == "session/cancel" and state["prompt_id"] is not None and MODE != "ignore_cancel":
        finish(state["prompt_id"], "cancelled")


for raw in sys.stdin:
    message = json.loads(raw)
    if "method" in message and "id" in message:
        handle_request(message)
    elif "method" in message:
        handle_notification(message)
    elif message.get("id") in server_waiting:
        handle_permission_answer(message["id"], message)
"""


@pytest.fixture(autouse=True)
def brave_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point ``BRAVE_HOME`` at a temporary folder so tests never write to the real home."""
    home = tmp_path / "brave-home"
    monkeypatch.setenv("BRAVE_HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def stop_fake_copilot_processes(monkeypatch: pytest.MonkeyPatch):
    """Stop every fake ACP process started by one test."""
    from brave_harness_copilot.brave_harness_copilot_acp_adapter import CopilotAcpAdapter

    clients = []
    start_client = CopilotAcpAdapter._start_client

    def track_client(adapter):
        client = start_client(adapter)
        clients.append(client)
        return client

    monkeypatch.setattr(CopilotAcpAdapter, "_start_client", track_client)
    yield
    for client in reversed(clients):
        client.stop()


@pytest.fixture
def fake_copilot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], str]:
    """Return a factory. It writes an executable fake ``copilot --acp`` for a mode and returns its path.

    Each request the fake receives is appended to ``tmp_path / "requests.log"``.
    """
    log_path = tmp_path / "requests.log"
    monkeypatch.setenv("FAKE_LOG", str(log_path))

    def make(mode: str) -> str:
        monkeypatch.setenv("FAKE_MODE", mode)
        path = tmp_path / "copilot"
        path.write_text(f"#!{sys.executable}\n" + _FAKE_ACP_SERVER, encoding="utf-8")
        path.chmod(0o755)
        return str(path)

    return make
