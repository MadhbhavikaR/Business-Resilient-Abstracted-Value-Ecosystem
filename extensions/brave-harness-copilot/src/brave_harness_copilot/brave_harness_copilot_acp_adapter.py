"""Adapter for the GitHub Copilot CLI over the Agent Client Protocol (``--acp``)."""

from __future__ import annotations

import dataclasses
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from brave_harness_copilot import brave_harness_copilot_question_protocol as question_protocol
from brave_harness_copilot.brave_harness_copilot_acp_client import (
    PROTOCOL_VERSION,
    CopilotAcpClient,
    PendingResponse,
)
from brave_harness_copilot.brave_harness_copilot_handoff_store import CopilotHandoffStore
from brave_harness_copilot.brave_harness_copilot_model_cache import MODEL_CACHE_FILE, CopilotModelCache
from brave_harness_copilot.brave_harness_copilot_preference_store import (
    CopilotPreferenceStore,
    brave_home_file,
)
from brave_agents_sdk.cancel_signal import CancelSignal
from brave_agents_sdk.command_resolver import CommandResolver
from brave_agents_sdk.harness_adapter import EventCallback, HarnessAdapter, QuestionCallback
from brave_agents_sdk.harness_approval_store import HarnessApprovalStore
from brave_agents_sdk.harness_capabilities import HarnessCapabilities
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_event import HarnessEvent
from brave_agents_sdk.harness_event_kind import HarnessEventKind
from brave_agents_sdk.harness_mcp_server import HarnessMcpServer
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_protocol_error import HarnessProtocolError
from brave_agents_sdk.harness_request import HarnessRequest
from brave_agents_sdk.harness_status import HarnessStatus

logger = logging.getLogger(__name__)

COPILOT_HARNESS_NAME = "copilot"
REASONING_EFFORT_CONFIG_ID = "reasoning_effort"
PERMISSION_METHOD = "session/request_permission"
PERMISSION_APPROVE = "approve"
PERMISSION_APPROVE_ALWAYS = "approve_always"
PERMISSION_DENY = "deny"
PERMISSION_CHOICES = (PERMISSION_APPROVE, PERMISSION_APPROVE_ALWAYS, PERMISSION_DENY)
PERMISSION_CHOICES_ONCE = (PERMISSION_APPROVE, PERMISSION_DENY)
INIT_TIMEOUT_SECONDS = 30.0
REQUEST_TIMEOUT_SECONDS = 60.0
POLL_SECONDS = 0.2
MAX_QUESTION_ROUNDS = 5
STOP_WAIT_SECONDS = 10.0
MODEL_CACHE_TTL_SECONDS = 3600.0


class _ActiveRun:
    """State of the prompt round that runs now. One round runs at a time.

    A stopped round keeps ``stopped`` set. Its late answers and permissions are dropped.
    """

    def __init__(
        self,
        on_event: EventCallback,
        on_question: QuestionCallback | None,
        allow_all_tools: bool,
        prompt: str,
    ) -> None:
        self.on_event = on_event
        self.on_question = on_question
        self.allow_all_tools = allow_all_tools
        self.prompt = prompt
        self.answer_parts: list[str] = []
        self.tool_titles: dict[str, str] = {}
        self.stopped = False

    def emit(self, kind: HarnessEventKind, text: str) -> None:
        self.on_event(HarnessEvent(kind=kind, text=text))


class CopilotAcpAdapter(HarnessAdapter):
    """Runs prompts through one persistent ``copilot --acp`` session.

    The process and the session live as long as this adapter. Memory of earlier
    prompts stays in the session. A new working directory starts a new session.
    A stop sends ``session/cancel`` and returns at once. The process keeps running.
    The next prompt waits ``stop_wait_seconds`` for the stopped prompt to end. When it
    does not end, the adapter writes a handoff file, ends the process, and the next
    prompt starts a new session with the handoff.

    Args:
        resolver: Finds the copilot executable on PATH.
        executable: Command name or path of the Copilot CLI.
        handoff_retention_days: Handoff files older than this many days are deleted
            when a new handoff is written.
        stop_wait_seconds: Seconds the next prompt waits for a stopped prompt to end.
    """

    def __init__(
        self,
        resolver: CommandResolver,
        executable: str = "copilot",
        handoff_retention_days: int = 30,
        stop_wait_seconds: float = STOP_WAIT_SECONDS,
        model_cache_ttl_seconds: float = MODEL_CACHE_TTL_SECONDS,
    ) -> None:
        self._resolver = resolver
        self._executable = executable
        self._handoff_retention_days = handoff_retention_days
        self._stop_wait_seconds = stop_wait_seconds
        self._lock = threading.RLock()
        self._client: CopilotAcpClient | None = None
        self._session_id: str | None = None
        self._cwd: str | None = None
        self._mcp_servers: tuple[HarnessMcpServer, ...] = ()
        self._session_mcp_servers: tuple[HarnessMcpServer, ...] | None = None
        self._efforts: tuple[str, ...] = ()
        self._model: str | None = None
        self._effort: str | None = None
        self._modes: dict[str, dict[str, str]] = {}
        self._mode: str | None = None
        self._preferences = CopilotPreferenceStore()
        self._preferences_loaded = False
        self._model_cache = CopilotModelCache(
            brave_home_file(MODEL_CACHE_FILE), ttl_seconds=model_cache_ttl_seconds
        )
        self._approvals = HarnessApprovalStore()
        self._run: _ActiveRun | None = None
        self._stopped: PendingResponse | None = None
        self._stopped_run: _ActiveRun | None = None
        self._turns: list[tuple[str, str]] = []
        self._handoff: str | None = None
        self._handoff_key = uuid.uuid4().hex[:12]

    @property
    def name(self) -> str:
        """Return the harness identifier."""
        return COPILOT_HARNESS_NAME

    @property
    def capabilities(self) -> HarnessCapabilities:
        """Return the Copilot feature flags."""
        return HarnessCapabilities(streaming=True, cancel=True, tool_calls=True, mcp_servers=True)

    def list_models(self) -> tuple[dict[str, str], ...]:
        """Return the model cards that the Copilot session offers.

        Returns the cached list while it is fresh. Otherwise starts the session when it is
        not running yet, waits for a running prompt to end, and saves the list to the cache.
        """
        with self._lock:
            cached = self._model_cache.cached_models()
            if cached is not None:
                return cached
            self._ensure_session(self._cwd or os.getcwd())
            cards = tuple(dict(card) for card in self._models.values())
            self._model_cache.save_models(cards)
            return cards

    def set_model(self, model: str) -> None:
        """Make ``model`` the model for later prompts.

        Raises:
            HarnessError: When the model is not in the model list of Copilot.
        """
        with self._lock:
            self._ensure_session(self._cwd or os.getcwd())
            self._apply_model(model)
            self._preferences.save("model", model)

    def list_modes(self) -> tuple[dict[str, str], ...]:
        """Return the session modes that Copilot offers. Each card has ``id``, ``name``, and ``description``.

        Starts the session when it is not running yet. The choice lasts for this TUI session only.
        """
        with self._lock:
            self._ensure_session(self._cwd or os.getcwd())
            return tuple(dict(card) for card in self._modes.values())

    def current_mode(self) -> str:
        """Return the session mode in use, or an empty string when the session has none."""
        with self._lock:
            self._ensure_session(self._cwd or os.getcwd())
            return self._mode or ""

    def set_mode(self, mode_id: str) -> None:
        """Make ``mode_id`` the session mode for later prompts.

        Raises:
            HarnessError: When Copilot does not offer the mode.
        """
        with self._lock:
            self._ensure_session(self._cwd or os.getcwd())
            if mode_id not in self._modes:
                choices = ", ".join(self._modes) or "none"
                raise HarnessError(f"unknown copilot mode {mode_id}. fix: choose one of: {choices}.")
            self._require_client().request(
                "session/set_mode",
                {"sessionId": self._session_id, "modeId": mode_id},
                REQUEST_TIMEOUT_SECONDS,
            )
            self._mode = mode_id

    def list_efforts(self) -> tuple[str, ...]:
        """Return the reasoning effort levels of the selected model.

        Copilot accepts an effort only for some models. A model that rejects the
        chosen level makes ``set_effort`` raise the Copilot error. The levels come from
        the cache while they are fresh.
        """
        with self._lock:
            model = self._selected_model()
            if model:
                cached = self._model_cache.cached_efforts(model)
                if cached is not None:
                    return cached
            self._ensure_session(self._cwd or os.getcwd())
            if self._model:
                self._model_cache.save_efforts(self._model, self._efforts)
            return self._efforts

    def current_selection(self) -> dict[str, str]:
        """Return the model and reasoning effort that later prompts use.

        Before the session starts, return the stored choice without starting Copilot.
        A stored value that the cache shows as not offered is returned as empty.
        """
        with self._lock:
            if self._session_id is None:
                return self._stored_selection()
            return {"model": self._model or "", "effort": self._effort or ""}

    def set_effort(self, effort: str) -> None:
        """Make ``effort`` the reasoning effort for later prompts.

        Raises:
            HarnessError: When the effort is not listed, or Copilot rejects it for the model.
        """
        with self._lock:
            self._ensure_session(self._cwd or os.getcwd())
            if effort not in self._efforts:
                choices = ", ".join(self._efforts) or "none"
                raise HarnessError(
                    f"unknown copilot reasoning effort {effort}. fix: choose one of: {choices}."
                )
            self._send_effort(effort)
            self._effort = effort
            self._preferences.save("effort", effort)

    def close(self) -> None:
        """Stop the persistent Copilot process and release its session resources."""
        with self._lock:
            self._drop_client()
            self._stopped = None
            self._stopped_run = None
            self._run = None

    def invoke(
        self,
        request: HarnessRequest,
        cancel_signal: CancelSignal,
        on_event: EventCallback,
        on_question: QuestionCallback | None = None,
    ) -> HarnessOutcome:
        """Run one prompt in the persistent session. Answer each question the model asks.

        Raises:
            HarnessUnavailableError: When the Copilot CLI cannot start.
        """
        with self._lock:
            cwd = str(request.working_directory or os.getcwd())
            prompt = request.prompt
            try:
                waited = self._await_stopped_prompt(cancel_signal)
                if waited is not None:
                    return waited
                self._mcp_servers = request.mcp_servers
                self._ensure_session(cwd)
                if self._handoff is not None:
                    prompt = f"{self._handoff}\n\nNew request:\n{prompt}"
                    self._handoff = None
                if request.model and request.model != self._model:
                    self._apply_model(request.model)
                for _ in range(MAX_QUESTION_ROUNDS):
                    if cancel_signal.is_cancelled:
                        return HarnessOutcome(
                            status=HarnessStatus.CANCELLED, error_message="stopped by the caller."
                        )
                    run = _ActiveRun(on_event, on_question, request.allow_all_tools, prompt)
                    self._run = run
                    round_request = dataclasses.replace(
                        request, prompt=question_protocol.with_protocol(prompt)
                    )
                    outcome = self._prompt(round_request, cancel_signal, run)
                    if outcome.status is not HarnessStatus.COMPLETED:
                        return outcome
                    question = question_protocol.parse_question(outcome.text)
                    if question is None:
                        self._turns.append((request.prompt, outcome.text))
                        return outcome
                    if on_question is None:
                        return HarnessOutcome(
                            status=HarnessStatus.FAILED,
                            error_message="copilot asked a question but no answer channel is set. "
                            "fix: start the prompt from the TUI.",
                        )
                    question_id, question, choices = question
                    try:
                        answer = on_question(
                            HarnessEvent(kind=HarnessEventKind.QUESTION, text=question, choices=choices)
                        )
                    except RuntimeError as exc:
                        return HarnessOutcome(status=HarnessStatus.FAILED, error_message=str(exc))
                    prompt = question_protocol.answer_text(question_id, answer)
                return HarnessOutcome(
                    status=HarnessStatus.FAILED,
                    error_message=f"copilot asked more than {MAX_QUESTION_ROUNDS} questions for one prompt. "
                    "fix: narrow the prompt.",
                )
            except (HarnessError, TimeoutError) as exc:
                return HarnessOutcome(status=HarnessStatus.FAILED, error_message=str(exc))
            finally:
                self._run = None

    def _await_stopped_prompt(self, cancel_signal: CancelSignal) -> HarnessOutcome | None:
        """Wait until the stopped prompt ends. Return an outcome when the caller stops the wait.

        The stopped prompt ends when Copilot answers ``session/cancel``, or when the
        process exits. When it does not end within ``STOP_WAIT_SECONDS``, the process
        is ended with a handoff, and the next prompt starts a new session.
        """
        if self._stopped is None:
            return None
        deadline = time.monotonic() + self._stop_wait_seconds
        while not self._stopped.done:
            if cancel_signal.is_cancelled:
                return HarnessOutcome(
                    status=HarnessStatus.CANCELLED,
                    error_message="stopped by the caller while the stopped prompt was still ending.",
                )
            if time.monotonic() >= deadline:
                self._restart_with_handoff()
                return None
            time.sleep(POLL_SECONDS)
        self._stopped = None
        self._stopped_run = None
        return None

    def _restart_with_handoff(self) -> None:
        """End the stuck process and keep a handoff for the next session.

        Raises:
            HarnessError: When the handoff file cannot be written. The process is then kept.
        """
        run = self._stopped_run
        interrupted = run.prompt if run is not None else ""
        partial = "".join(run.answer_parts) if run is not None else ""
        text = _handoff_text(self._turns, interrupted, partial)
        path = self._handoff_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        except OSError as exc:
            raise HarnessError(
                f"the Copilot CLI did not end the stopped prompt within {self._stop_wait_seconds:g} s, "
                f"and the handoff could not be written to {path}: {exc}. fix: check the folder permissions."
            ) from exc
        CopilotHandoffStore(path.parent, self._handoff_retention_days).prune()
        self._drop_client()
        self._stopped = None
        self._stopped_run = None
        self._handoff = text

    def _handoff_path(self) -> Path:
        home = os.environ.get("BRAVE_HOME") or str(Path.home() / ".brave")
        return Path(home) / "handoffs" / f"copilot-{self._handoff_key}.md"

    def _prompt(
        self, request: HarnessRequest, cancel_signal: CancelSignal, run: _ActiveRun
    ) -> HarnessOutcome:
        client = self._require_client()
        pending = client.send_request(
            "session/prompt",
            {"sessionId": self._session_id, "prompt": [{"type": "text", "text": request.prompt}]},
        )
        deadline = time.monotonic() + request.timeout_seconds
        while True:
            try:
                result = pending.wait(POLL_SECONDS)
                break
            except TimeoutError:
                pass
            if cancel_signal.is_cancelled:
                stop_status = HarnessStatus.CANCELLED
            elif time.monotonic() >= deadline:
                stop_status = HarnessStatus.TIMED_OUT
            else:
                continue
            client.notify("session/cancel", {"sessionId": self._session_id})
            run.stopped = True
            self._stopped = pending
            self._stopped_run = run
            if stop_status is HarnessStatus.CANCELLED:
                message = "stopped by the caller."
            else:
                message = f"timed out after {request.timeout_seconds:g} s."
            return HarnessOutcome(status=stop_status, error_message=message)
        stop_reason = result.get("stopReason")
        if stop_reason == "end_turn":
            return HarnessOutcome(status=HarnessStatus.COMPLETED, text="".join(run.answer_parts))
        if stop_reason == "cancelled":
            return HarnessOutcome(
                status=HarnessStatus.CANCELLED, error_message="cancelled by the Copilot CLI"
            )
        return HarnessOutcome(status=HarnessStatus.FAILED, error_message=f"Copilot stopped: {stop_reason}")

    def _ensure_session(self, cwd: str) -> None:
        client = self._client
        if client is None or not client.alive:
            self._drop_client()
            client = self._start_client()
        same_session = self._cwd == cwd and self._session_mcp_servers == self._mcp_servers
        if self._session_id is not None and same_session:
            return
        result = client.request(
            "session/new",
            {"cwd": cwd, "mcpServers": [_acp_mcp_server(server) for server in self._mcp_servers]},
            REQUEST_TIMEOUT_SECONDS,
        )
        self._session_id = str(result["sessionId"])
        self._cwd = cwd
        self._session_mcp_servers = self._mcp_servers
        models = result.get("models") or {}
        self._models = _model_cards(result.get("configOptions") or [], models.get("availableModels") or [])
        self._efforts = _effort_values(result.get("configOptions") or [])
        current = models.get("currentModelId")
        modes = result.get("modes") or {}
        self._modes = _mode_cards(modes.get("availableModes") or [])
        current_mode = modes.get("currentModeId")
        if self._mode is None:
            self._mode = current_mode
        elif self._mode != current_mode and self._mode in self._modes:
            client.request(
                "session/set_mode",
                {"sessionId": self._session_id, "modeId": self._mode},
                REQUEST_TIMEOUT_SECONDS,
            )
        self._load_preferences()
        if self._model is None:
            self._model = current
        elif self._model != current:
            client.request(
                "session/set_model",
                {"sessionId": self._session_id, "modelId": self._model},
                REQUEST_TIMEOUT_SECONDS,
            )
        if self._effort is not None:
            self._apply_effort_from_preferences()

    def _selected_model(self) -> str | None:
        """Return the model that later prompts use. Before the session starts, return the stored model."""
        if self._session_id is None:
            return self._preferences.load().get("model") or None
        return self._model

    def _stored_selection(self) -> dict[str, str]:
        """Return the stored model and effort. Drop the ones that the cache shows as not offered."""
        stored = self._preferences.load()
        model = stored.get("model", "")
        effort = stored.get("effort", "")
        cards = self._model_cache.cached_models()
        if cards is not None and model and model not in {str(card.get("id")) for card in cards}:
            logger.warning(
                "copilot model %s from the preferences is not in the model list; showing no model. "
                "fix: run /harness:model to choose again.",
                model,
            )
            return {"model": "", "effort": ""}
        levels = self._model_cache.cached_efforts(model) if model else None
        if levels is not None and effort and effort not in levels:
            logger.warning(
                "copilot reasoning effort %s from the preferences is not offered for model %s; "
                "showing no effort. fix: run /harness:model to choose again.",
                effort,
                model,
            )
            effort = ""
        return {"model": model, "effort": effort}

    def _load_preferences(self) -> None:
        """Adopt the stored model and effort once per adapter. Ignore values that Copilot does not offer."""
        if self._preferences_loaded:
            return
        self._preferences_loaded = True
        stored = self._preferences.load()
        model = stored.get("model")
        if model is not None:
            if model in self._models:
                self._model = model
            else:
                logger.warning(
                    "copilot model %s from the preferences is not offered; using the Copilot default. "
                    "fix: run /harness:model to choose again.",
                    model,
                )
        self._effort = stored.get("effort")

    def _apply_effort_from_preferences(self) -> None:
        if self._effort not in self._efforts:
            logger.warning(
                "copilot reasoning effort %s from the preferences is not offered for model %s; "
                "using the Copilot default. fix: run /harness:model to choose again.",
                self._effort,
                self._model,
            )
            return
        try:
            self._send_effort(self._effort)
        except (HarnessError, TimeoutError) as exc:
            logger.warning(
                "copilot rejected or did not answer the stored reasoning effort %s for model %s: %s. "
                "fix: run /harness:model to choose again.",
                self._effort,
                self._model,
                exc,
            )

    def _send_effort(self, effort: str) -> None:
        self._require_client().request(
            "session/set_config_option",
            {"sessionId": self._session_id, "configId": REASONING_EFFORT_CONFIG_ID, "value": effort},
            REQUEST_TIMEOUT_SECONDS,
        )

    def _start_client(self) -> CopilotAcpClient:
        client = CopilotAcpClient(self._resolver.resolve(self._executable))
        client.set_notification_handler(self._on_notification)
        client.set_server_request_handler(self._on_server_request)
        client.start()
        client.request(
            "initialize",
            {"protocolVersion": PROTOCOL_VERSION, "clientCapabilities": {}},
            INIT_TIMEOUT_SECONDS,
        )
        self._client = client
        return client

    def _require_client(self) -> CopilotAcpClient:
        if self._client is None:
            raise HarnessProtocolError("copilot ACP process is not running. fix: retry the prompt.")
        return self._client

    def _drop_client(self) -> None:
        if self._client is not None:
            self._client.stop()
        self._client = None
        self._session_id = None
        self._cwd = None

    def _apply_model(self, model: str) -> None:
        if model not in self._models:
            choices = ", ".join(self._models) or "none"
            raise HarnessError(f"unknown copilot model {model}. fix: choose one of: {choices}.")
        if self._session_id is None:
            raise HarnessError("copilot session is not running. fix: retry the prompt.")
        if model != self._model:
            self._require_client().request(
                "session/set_model",
                {"sessionId": self._session_id, "modelId": model},
                REQUEST_TIMEOUT_SECONDS,
            )
        self._model = model

    def _on_notification(self, method: str, params: dict[str, Any]) -> None:
        run = self._run
        if method != "session/update" or run is None or run.stopped:
            return
        if params.get("sessionId") != self._session_id:
            return
        update = params.get("update") or {}
        kind = update.get("sessionUpdate")
        if kind == "agent_message_chunk":
            text = _chunk_text(update)
            if text:
                run.answer_parts.append(text)
                run.emit(HarnessEventKind.TEXT_DELTA, text)
        elif kind == "agent_thought_chunk":
            text = _chunk_text(update)
            if text:
                run.emit(HarnessEventKind.THINKING, text)
        elif kind == "tool_call":
            title = str(update.get("title") or "tool call")
            run.tool_titles[str(update.get("toolCallId"))] = title
            run.emit(HarnessEventKind.TOOL, f"start: {title}")
        elif kind == "tool_call_update" and update.get("status") in ("completed", "failed"):
            title = run.tool_titles.get(str(update.get("toolCallId")), "tool call")
            run.emit(HarnessEventKind.TOOL, f"{update['status']}: {title}")

    def _on_server_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if method != PERMISSION_METHOD:
            raise KeyError(method)
        run = self._run
        options = params.get("options") or []
        if run is None:
            return _outcome(_option_id(options, ("reject_once", "reject_always")))
        return _outcome(_decide_permission(run, params, options, self._approvals))


def _decide_permission(
    run: _ActiveRun,
    params: dict[str, Any],
    options: list[dict[str, Any]],
    approvals: HarnessApprovalStore,
) -> str:
    """Pick the option id for a permission request.

    Allows at once when the user saved an "always" approval for the tool title.
    Denies when the answer is missing or the prompt was stopped.
    """
    allow_id = _option_id(options, ("allow_once", "allow_always"))
    reject_id = _option_id(options, ("reject_once", "reject_always"))
    tool = params.get("toolCall") or {}
    description = _describe_tool(tool)
    if run.stopped:
        return reject_id
    if run.allow_all_tools:
        return allow_id
    try:
        saved = approvals.is_approved(COPILOT_HARNESS_NAME, _tool_title(tool))
    except HarnessError as exc:
        logger.warning("copilot saved approvals cannot be read: %s", exc)
        run.emit(HarnessEventKind.TOOL, f"denied, saved approvals cannot be read: {exc}")
        return reject_id
    if saved:
        run.emit(HarnessEventKind.TOOL, f"approved, saved approval: {description}")
        return allow_id
    if run.on_question is None:
        run.emit(HarnessEventKind.TOOL, f"denied, no answer channel: {description}")
        return reject_id
    offers_always = any(option.get("kind") == "allow_always" for option in options)
    choices = PERMISSION_CHOICES if offers_always else PERMISSION_CHOICES_ONCE
    event = HarnessEvent(kind=HarnessEventKind.PERMISSION, text=description, choices=choices)
    try:
        answer = run.on_question(event)
    except Exception as exc:
        logger.warning("copilot permission was not answered: %s", exc)
        run.emit(HarnessEventKind.TOOL, f"denied, no answer: {exc}")
        return reject_id
    if run.stopped:
        return reject_id
    if answer == PERMISSION_APPROVE:
        run.emit(HarnessEventKind.TOOL, f"approved: {description}")
        return allow_id
    if answer == PERMISSION_APPROVE_ALWAYS and offers_always:
        return _approve_always(run, approvals, options, _tool_title(tool), description)
    run.emit(HarnessEventKind.TOOL, f"denied: {description}")
    return reject_id


def _approve_always(
    run: _ActiveRun,
    approvals: HarnessApprovalStore,
    options: list[dict[str, Any]],
    title: str,
    description: str,
) -> str:
    """Save the "always" approval and allow this call. A save failure allows this call only."""
    always_id = _option_id(options, ("allow_always",))
    try:
        approvals.add(COPILOT_HARNESS_NAME, title)
    except HarnessError as exc:
        logger.warning("copilot approval was not saved: %s", exc)
        run.emit(HarnessEventKind.TOOL, f"approved once, not saved: {exc}\n{description}")
        return _option_id(options, ("allow_once", "allow_always"))
    run.emit(HarnessEventKind.TOOL, f"approved always: {description}")
    return always_id


def _outcome(option_id: str) -> dict[str, Any]:
    return {"outcome": {"outcome": "selected", "optionId": option_id}}


def _option_id(options: list[dict[str, Any]], kinds: tuple[str, ...]) -> str:
    for kind in kinds:
        for option in options:
            if option.get("kind") == kind:
                return str(option["optionId"])
    raise HarnessProtocolError(f"permission request has no option of kind {', '.join(kinds)}.")


def _tool_title(tool: dict[str, Any]) -> str:
    return str(tool.get("title") or "tool call")


def _describe_tool(tool: dict[str, Any]) -> str:
    lines = [f"Tool: {_tool_title(tool)}"]
    raw = tool.get("rawInput") or {}
    command = raw.get("command")
    if isinstance(command, list):
        command = " ".join(str(part) for part in command)
    if command:
        lines.append(f"Command: {command}")
    file_name = raw.get("fileName") or raw.get("path")
    if file_name:
        lines.append(f"File: {file_name}")
    return "\n".join(lines)


def _chunk_text(update: dict[str, Any]) -> str:
    content = update.get("content") or {}
    if content.get("type") != "text":
        return ""
    return str(content.get("text", ""))


def _config_options(config_options: list[dict[str, Any]], config_id: str) -> list[dict[str, Any]]:
    for option in config_options:
        if option.get("id") == config_id:
            return list(option.get("options") or [])
    return []


def _effort_values(config_options: list[dict[str, Any]]) -> tuple[str, ...]:
    return tuple(
        str(option["value"]) for option in _config_options(config_options, REASONING_EFFORT_CONFIG_ID)
    )


def _mode_cards(available: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    """Return mode id to card. Duplicate ids are dropped, first one wins."""
    cards: dict[str, dict[str, str]] = {}
    for item in available:
        mode_id = item.get("id")
        if not mode_id or str(mode_id) in cards:
            continue
        cards[str(mode_id)] = {
            "id": str(mode_id),
            "name": str(item.get("name", mode_id)),
            "description": str(item.get("description") or ""),
        }
    return cards


def _acp_mcp_server(server: HarnessMcpServer) -> dict[str, Any]:
    """Return one stdio MCP server in the ACP ``session/new`` shape."""
    return {
        "name": server.name,
        "command": server.command,
        "args": list(server.args),
        "env": [{"name": name, "value": value} for name, value in server.env.items()],
    }


def _model_cards(
    config_options: list[dict[str, Any]], available: list[dict[str, Any]]
) -> dict[str, dict[str, str]]:
    """Return model id to card. The model options of the session carry the usage and the cost.

    Falls back to the available models when the session has no model option.
    Duplicate ids are dropped, first one wins.
    """
    options = _config_options(config_options, "model")
    source = options or available
    cards: dict[str, dict[str, str]] = {}
    for item in source:
        model_id = item.get("value") if options else item.get("modelId")
        if not model_id or str(model_id) in cards:
            continue
        meta = item.get("_meta") or {}
        cards[str(model_id)] = {
            "id": str(model_id),
            "name": str(item.get("name", model_id)),
            "description": str(item.get("description") or ""),
            "usage": str(meta.get("copilotUsage") or ""),
        }
    return cards


def _handoff_text(turns: list[tuple[str, str]], interrupted: str, partial: str) -> str:
    """Return the handoff markdown that the next Copilot session receives first."""
    lines = [
        "# Handoff from an ended Copilot session",
        "",
        "The earlier Copilot process was ended. Continue the work from this summary.",
        "",
    ]
    for number, (user_text, answer) in enumerate(turns, start=1):
        lines += [f"## Completed turn {number}", "", "User:", user_text, "", "Answer:", answer, ""]
    lines += [
        "## Interrupted prompt",
        "",
        interrupted,
        "",
        "## Partial answer before the stop",
        "",
        partial or "(none)",
        "",
    ]
    return "\n".join(lines)
