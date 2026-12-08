"""Where vague keeps its state, and how a state file is replaced safely.

The state splits by reader:

    $VAGUE_HOME/memory/ledger.jsonl    what agents know: the skill preamble and memory-search read it
    $VAGUE_HOME/activity/YYYY-MM.jsonl what agents did: only `vague ui` and `vague status` read it
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

# Paths relative to $VAGUE_HOME. Events name the ledger by LEDGER, so an event never holds a machine path.
LEDGER = "memory/ledger.jsonl"
ACTIVITY = "activity"
# The layout before the memory/activity split, moved by migrate_layout().
_OLD_LEDGER = "memory.jsonl"
_OLD_ACTIVITY = "events"
# The homes already migrated by this process. A getter runs on every read and write, so it moves files only once.
_migrated: set[Path] = set()


def vague_home() -> Path:
    """$VAGUE_HOME, or ~/.vague when it is unset or empty."""
    return Path(os.environ.get("VAGUE_HOME") or "~/.vague").expanduser()


def ledger_path() -> Path:
    """The memory ledger. Moves the old layout first, so no reader or writer sees a half-migrated home."""
    return _migrated_home() / LEDGER


def activity_dir() -> Path:
    """The folder of monthly activity logs. Moves the old layout first, like ledger_path()."""
    return _migrated_home() / ACTIVITY


def _migrated_home() -> Path:
    home = vague_home()
    if home not in _migrated:
        migrate_layout()
        _migrated.add(home)
    return home


def atomic_write(path: Path, text: str) -> None:
    """Write via a per-process temp file and rename, so a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def migrate_layout() -> None:
    """Move `memory.jsonl` to `memory/ledger.jsonl` and `events/*.jsonl` to `activity/`. Never raises.

    When both copies exist (an older checkout of vague recreated the old files), their lines are merged
    oldest first, so the ledger fold, where the latest line wins, still ends on the newest value.
    """
    home = vague_home()
    try:
        _move(old=home / _OLD_LEDGER, new=home / LEDGER)
        old_dir = home / _OLD_ACTIVITY
        if old_dir.is_dir():
            for month in sorted(old_dir.glob("*.jsonl")):
                _move(old=month, new=home / ACTIVITY / month.name)
            if not any(old_dir.iterdir()):
                old_dir.rmdir()
    except OSError as e:
        # Imported here: vague.log reads vague_home() from this module.
        from vague.log import get_logger

        get_logger().warning("could not move vague state to the memory/activity layout: %s", e)


def _move(old: Path, new: Path) -> None:
    if not old.is_file():
        return
    new.parent.mkdir(parents=True, exist_ok=True)
    if not new.exists():
        try:
            os.rename(src=old, dst=new)
            return
        except FileNotFoundError:
            # Another vague process moved it first.
            return
    lines = [*_lines(path=new), *_lines(path=old)]
    lines.sort(key=_line_ts)
    atomic_write(path=new, text="".join(f"{line}\n" for line in lines))
    old.unlink(missing_ok=True)


def _lines(path: Path) -> list[str]:
    return [line for line in path.read_bytes().decode("utf-8", errors="replace").splitlines() if line.strip()]


def _line_ts(line: str) -> datetime:
    """The line's `ts`, or the earliest moment for a line without one, so it keeps its place at the top."""
    try:
        moment = datetime.fromisoformat(str(json.loads(line)["ts"]))
    except (ValueError, KeyError, TypeError):
        return datetime.min.replace(tzinfo=UTC)
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)
