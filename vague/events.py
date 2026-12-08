"""The activity log: what agents did, for the person to review in `vague ui` and `vague status`.

One JSON line per event in $VAGUE_HOME/activity/YYYY-MM.jsonl. Agents never read it for context.
Only facts about vague usage are recorded: which skill started, which file a Write or Edit
touched after a skill started in the session, and which memories a vague command served
or wrote. Deriving which context belonged to which skill is
the reader's job, by ordering events per session.

Privacy: the hook logs the path of a file written during a skill, and nothing
else about it. File contents, reads, search patterns, Bash commands, prompt
text beyond a leading `/name`, and tool output stay unlogged. A write in a
session where no skill started is not logged at all. Nothing leaves the machine.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import typer
from pydantic import BaseModel

from vague import jsonl
from vague.config import get_config, load_config
from vague.git import GitContext, get_git_context, get_repo_slug
from vague.hooks import edited_file
from vague.log import get_logger
from vague.paths import LEDGER, activity_dir, ledger_path

_SLASH_RE = re.compile(r"^/([a-z0-9][a-z0-9:_-]*)")

def _normalize_path(path: str, cwd: str) -> str:
    """Absolute, symlink-resolved path.

    Git reports symlink-resolved roots (/private/var on macOS) while a state
    path may say /var, so only a resolved path can be prefix-matched against `root`.
    """
    return os.path.realpath(os.path.join(cwd, path) if cwd else path)


EventName = Literal["skill_start", "file_write", "memory_read", "memory_write"]
MEMORY_READ: EventName = "memory_read"
MEMORY_WRITE: EventName = "memory_write"


class Event(BaseModel):
    ts: datetime
    session: str
    event: EventName
    cwd: str
    repo: str
    branch: str
    root: str
    main_root: str
    is_worktree: bool
    runtime: str
    agent_id: str | None = None
    skill: str | None = None
    source: Literal["tool", "slash"] | None = None
    path: str | None = None
    command: str | None = None
    # `scope/key` names of the memories served or written. Names, never memory text.
    ids: list[str] | None = None


def events_path(now: datetime | None = None) -> Path:
    """Monthly file, so no single log grows without bound."""
    moment = now or datetime.now(UTC)
    return activity_dir() / f"{moment:%Y-%m}.jsonl"


def _runtime() -> str:
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(config_dir).name if config_dir else "claude"


def _session_skill(session_id: str, now: datetime | None = None) -> str | None:
    """The last skill started in this session, from the current month file only.

    A skill sends no end signal, so the latest start owns every later write. A session
    that crosses a month boundary loses attribution: reading one file keeps the hook cheap.
    """
    skill = None
    for row in jsonl.read(path=events_path(now=now)):
        if row.get("session") == session_id and row.get("event") == "skill_start":
            skill = row.get("skill") or skill
    return skill if isinstance(skill, str) else None


def _classify(payload: dict[str, Any], now: datetime | None = None) -> dict[str, Any] | None:
    """Event-specific fields of a hook payload, or None when it records no vague usage."""
    hook = payload.get("hook_event_name")

    if hook == "UserPromptSubmit":
        prompt = payload.get("prompt")
        match = _SLASH_RE.match(prompt) if isinstance(prompt, str) else None
        if match:
            return {"event": "skill_start", "skill": match.group(1), "source": "slash"}
        return None

    if hook != "PostToolUse":
        return None
    tool, tool_input = payload.get("tool_name"), payload.get("tool_input")

    if tool == "Skill":
        tool_response = payload.get("tool_response")
        skill = tool_input.get("skill") if isinstance(tool_input, dict) else None
        failed = isinstance(tool_response, dict) and tool_response.get("success") is False
        if isinstance(skill, str) and skill and not failed:
            return {"event": "skill_start", "skill": skill, "source": "tool"}

    path = edited_file(payload=payload)
    if path is not None:
        skill = _session_skill(session_id=str(payload.get("session_id") or "unknown"), now=now)
        if skill:
            return {"event": "file_write", "skill": skill, "path": str(path)}

    return None


def _base_event(payload: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Fields every hook event shares: when, which session, and where in git it happened."""
    cwd = str(payload.get("cwd") or "")
    agent_id = payload.get("agent_id")
    git = get_git_context(cwd=Path(cwd) if cwd else None)
    return {
        "ts": now or datetime.now(UTC),
        "session": str(payload.get("session_id") or "unknown"),
        "cwd": cwd,
        "repo": get_repo_slug(context=git),
        "branch": git.branch,
        "root": str(git.root),
        "main_root": str(git.main_root),
        "is_worktree": git.is_worktree,
        "runtime": _runtime(),
        "agent_id": agent_id if isinstance(agent_id, str) else None,
    }


def parse_hook_payload(payload: dict[str, Any], now: datetime | None = None) -> Event | None:
    """Turn a hook payload into an Event, or None when it records no vague usage.

    A payload yields at most one event, so a single value says "nothing to
    record" more plainly than an empty list.
    """
    # Classify first: the git lookup spawns processes, and most payloads record nothing.
    fields = _classify(payload=payload, now=now)
    if fields is None:
        return None
    return Event(**_base_event(payload=payload, now=now), **fields)


def append_event(event: Event) -> None:
    """Append one line without a lock: concurrent hooks never interleave (see jsonl.append)."""
    jsonl.append(path=events_path(now=event.ts), line=event.model_dump_json(exclude_none=True))


# State of the current `vague` process. begin_command() resets it, so a
# CliRunner test that invokes several commands in one process sees each fresh.
_current_command: str | None = None
_git_cache: tuple[GitContext, str] | None = None
_logged: set[str] = set()


def begin_command(command: str | None) -> None:
    """Name the running vague subcommand and reset per-command state."""
    global _current_command, _git_cache
    _current_command = command
    _git_cache = None
    _logged.clear()


def _telemetry_off() -> bool:
    return load_config().get("telemetry") == "off"


def _git_for_cwd() -> tuple[GitContext, str]:
    """Git context and repo slug, computed once per command.

    One command can touch several state files, and each lookup spawns git
    processes. Within one command the answer cannot change.
    """
    global _git_cache
    if _git_cache is None:
        git = get_git_context()
        _git_cache = (git, get_repo_slug(context=git))
    return _git_cache


def log_memory_access(kind: Literal["read", "write"], ids: list[str], command: str | None = None) -> None:
    """Record that a vague command read or wrote the memory ledger. Never raises, never prints.

    This is the only line from memory into activity, and it carries `scope/key` names, never memory text.
    Outside Claude Code (no session id) the session is "unknown": other agents
    and terminal runs still use memory, and the usage graph needs those reads too.
    `log-event` is excluded so the hook never logs itself.
    """
    try:
        session = os.environ.get("CLAUDE_CODE_SESSION_ID") or "unknown"
        command = command or _current_command
        if not command or command == "log-event":
            return
        # A read of a missing ledger pulled no memory into the skill.
        if kind == "read" and not ledger_path().exists():
            return
        if _telemetry_off() or kind in _logged:
            return
        _logged.add(kind)
        git, repo = _git_for_cwd()
        append_event(Event(
            ts=datetime.now(UTC),
            session=session,
            event=MEMORY_READ if kind == "read" else MEMORY_WRITE,
            cwd=os.getcwd(),
            repo=repo,
            branch=git.branch,
            root=str(git.root),
            main_root=str(git.main_root),
            is_worktree=git.is_worktree,
            runtime=_runtime(),
            path=LEDGER,
            command=command,
            ids=ids,
        ))
    except Exception as e:
        get_logger().warning("memory event failed: %s", e)


def read_events() -> list[dict]:
    """Every parseable event row across the monthly files, oldest file first, in today's vocabulary."""
    months = sorted(activity_dir().glob("*.jsonl"))
    rows = (_upgrade_legacy_row(row=row) for path in months for row in jsonl.read(path=path))
    return [row for row in rows if row is not None]


def _upgrade_legacy_row(row: dict) -> dict | None:
    """Rename a row logged before the memory/activity split, so no reader needs to know the old names.

    `context_*` rows named either the memory ledger (any older ledger file included) or config.env.
    Config access is no longer logged, so those rows are dropped.
    """
    if row.get("event") not in ("context_read", "context_write"):
        return row
    path = str(row.get("path") or "")
    if os.path.basename(path) == "config.env":
        return None
    event = MEMORY_READ if row["event"] == "context_read" else MEMORY_WRITE
    return {**row, "event": event, "path": LEDGER if path == "memory.jsonl" else path}


def event_ts(value: object) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _bundled_skills_root() -> Path:
    """Resolved directory of the skills shipped in this repo. Tests patch it to a tmp dir."""
    from vague.skill_rules import default_repo_root
    return (default_repo_root() / "vague" / "assets" / "skills").resolve()


def _edited_skill_dir(payload: dict[str, Any]) -> Path | None:
    """The bundled skill a Write/Edit touched, or None.

    Only dirs under the bundled root qualify: a hook must not run the rules on any
    SKILL.md the user happens to edit elsewhere on disk.
    """
    resolved = edited_file(payload=payload)
    root = _bundled_skills_root()
    if resolved is None or not resolved.is_relative_to(root):
        return None

    from vague.skill_rules import skill_dir_for
    skill_dir = skill_dir_for(path=resolved)
    if skill_dir is None or skill_dir == root or not skill_dir.is_relative_to(root):
        return None
    return skill_dir


def cmd_log_event() -> None:
    """Read hook JSON on stdin, append an event, and check edited bundled skills.

    Runs on every Skill tool call, Write, Edit and prompt, so it never prints to stdout
    and exits 0 on any failure: a broken log must not slow or break the user's session.
    The one exception is a skill check with findings: exit 2 sends stderr back to Claude.
    """
    payload: dict[str, Any] | None = None
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            get_logger().warning("log-event: payload is not a JSON object")
            return
        payload = parsed

        if get_config().telemetry != "off":
            event = parse_hook_payload(payload=payload)
            if event is not None:
                append_event(event=event)
    except Exception as e:
        get_logger().warning("log-event failed: %s", e)

    if payload is None:
        return

    findings: list[str] = []
    skill_dir: Path | None = None
    try:
        skill_dir = _edited_skill_dir(payload=payload)
        if skill_dir is not None:
            from vague import skill_rules
            findings = skill_rules.check_skill(skill_dir=skill_dir)
    except Exception as e:
        get_logger().warning("log-event skill check failed: %s", e)
        return

    # Exit outside the try blocks so `except Exception` cannot swallow it.
    if findings and skill_dir is not None:
        print(f"vague skill-check: {len(findings)} finding(s) in {skill_dir.name}", file=sys.stderr)
        for finding in findings:
            print(finding, file=sys.stderr)
        raise typer.Exit(code=2)
