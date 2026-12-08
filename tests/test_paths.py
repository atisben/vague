"""Tests for vague.paths: where state lives and how a state file is replaced."""

import json

from vague.paths import activity_dir, atomic_write, ledger_path, migrate_layout, vague_home


def test_vague_home_uses_env_var(tmp_path, monkeypatch):
    monkeypatch.setenv("VAGUE_HOME", str(tmp_path))
    assert vague_home() == tmp_path


def test_vague_home_defaults_to_home_dot_vague(monkeypatch):
    monkeypatch.delenv("VAGUE_HOME", raising=False)
    assert vague_home().name == ".vague"


def test_vague_home_empty_env_var_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("VAGUE_HOME", "")
    assert vague_home().name == ".vague"


def test_vague_home_expands_tilde(monkeypatch):
    monkeypatch.setenv("VAGUE_HOME", "~/.custom-vague")
    assert "~" not in str(vague_home())
    assert vague_home().name == ".custom-vague"


def test_atomic_write_creates_parents_and_leaves_no_temp_file(tmp_path):
    target = tmp_path / "nested" / "settings.json"
    atomic_write(path=target, text="first")
    atomic_write(path=target, text="second")
    assert target.read_text() == "second"
    assert [p.name for p in target.parent.iterdir()] == ["settings.json"]


# --- State layout: memory/ for agents, activity/ for the human -------------------------------


def _jsonl(*rows):
    return "".join(json.dumps(row) + "\n" for row in rows)


def test_ledger_path_lives_in_memory_folder(vague_home):
    assert ledger_path() == vague_home / "memory" / "ledger.jsonl"


def test_activity_dir_lives_beside_memory_folder(vague_home):
    assert activity_dir() == vague_home / "activity"


def test_migrate_layout_on_fresh_home_creates_nothing(vague_home):
    migrate_layout()
    assert sorted(p.name for p in vague_home.iterdir()) == []


def test_migrate_layout_moves_old_ledger_and_event_months(vague_home):
    (vague_home / "memory.jsonl").write_text(_jsonl({"ts": "2026-11-01T00:00:00Z", "key": "a"}))
    (vague_home / "events").mkdir()
    (vague_home / "events" / "2026-11.jsonl").write_text(_jsonl({"ts": "2026-11-02T00:00:00Z", "event": "x"}))

    migrate_layout()

    assert not (vague_home / "memory.jsonl").exists()
    assert not (vague_home / "events").exists()
    assert '"key": "a"' in (vague_home / "memory" / "ledger.jsonl").read_text()
    assert '"event": "x"' in (vague_home / "activity" / "2026-11.jsonl").read_text()


def test_migrate_layout_twice_is_a_noop(vague_home):
    (vague_home / "memory.jsonl").write_text(_jsonl({"ts": "2026-11-01T00:00:00Z", "key": "a"}))
    migrate_layout()
    before = (vague_home / "memory" / "ledger.jsonl").read_text()
    migrate_layout()
    assert (vague_home / "memory" / "ledger.jsonl").read_text() == before


def test_migrate_layout_merges_both_copies_by_timestamp(vague_home):
    # An older checkout of vague can recreate the old files after the move: keep every line, oldest first,
    # so the ledger fold (latest line wins) still sees the newest value last.
    (vague_home / "memory").mkdir()
    (vague_home / "memory" / "ledger.jsonl").write_text(_jsonl(
        {"ts": "2026-11-01T00:00:00Z", "key": "a", "v": 1}, {"ts": "2026-11-03T00:00:00Z", "key": "a", "v": 3}))
    (vague_home / "memory.jsonl").write_text(_jsonl({"ts": "2026-11-02T00:00:00+00:00", "key": "a", "v": 2}))
    (vague_home / "events").mkdir()
    (vague_home / "events" / "2026-11.jsonl").write_text(_jsonl({"ts": "2026-11-05T00:00:00Z", "n": 2}))
    (vague_home / "activity").mkdir()
    (vague_home / "activity" / "2026-11.jsonl").write_text(_jsonl({"ts": "2026-11-04T00:00:00Z", "n": 1}))

    migrate_layout()

    ledger = [json.loads(line)["v"] for line in (vague_home / "memory" / "ledger.jsonl").read_text().splitlines()]
    month = [json.loads(line)["n"] for line in (vague_home / "activity" / "2026-11.jsonl").read_text().splitlines()]
    assert ledger == [1, 2, 3]
    assert month == [1, 2]
    assert not (vague_home / "memory.jsonl").exists()
    assert not (vague_home / "events").exists()


def test_migrate_layout_keeps_unparseable_lines(vague_home):
    (vague_home / "memory").mkdir()
    (vague_home / "memory" / "ledger.jsonl").write_text(_jsonl({"ts": "2026-11-01T00:00:00Z", "key": "a"}))
    (vague_home / "memory.jsonl").write_text("torn line\n")
    migrate_layout()
    assert "torn line" in (vague_home / "memory" / "ledger.jsonl").read_text()


def test_migrate_layout_leaves_other_files_in_events_dir(vague_home):
    (vague_home / "events").mkdir()
    (vague_home / "events" / "notes.txt").write_text("not a month file")
    migrate_layout()
    assert (vague_home / "events" / "notes.txt").exists()


def test_path_getters_migrate_once_per_home(vague_home):
    ledger_path()
    # A file the old layout names, appearing later in the same process, is left for the next process to move.
    (vague_home / "memory.jsonl").write_text(_jsonl({"ts": "2026-11-01T00:00:00Z", "key": "late"}))
    ledger_path()
    activity_dir()
    assert (vague_home / "memory.jsonl").exists()


def test_path_getters_migrate_a_new_home(vague_home, tmp_path, monkeypatch):
    ledger_path()
    other = tmp_path / "other-home"
    other.mkdir()
    (other / "memory.jsonl").write_text(_jsonl({"ts": "2026-11-01T00:00:00Z", "key": "a"}))
    monkeypatch.setenv("VAGUE_HOME", str(other))
    assert ledger_path().exists()
    assert not (other / "memory.jsonl").exists()
