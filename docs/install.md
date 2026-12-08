# Install and Profiles

This page covers setup beyond the README Quickstart: requirements, updates, several Claude profiles, and what `vague install` writes.

## Requirements

- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) and [Task](https://taskfile.dev) (for `task install`)
- `git`
- `gh` CLI (optional, for PR creation in `/dev-ship`)
- Claude Code
- An Obsidian vault (optional, for `/vault*` skills and doc notes): `~/Obsidian`, or set `VAGUE_VAULT`

## Install and Update

```bash
git clone https://github.com/atisben/vague.git && cd vague
task install           # editable uv tool install + vague install (every Claude profile found on disk)
```

`task install` installs vague in editable mode, so skills link straight into this repo. Edits to a `SKILL.md` or a template are live at once. Live skills follow the checked-out branch.

Run `task sync` (`vague install`) after you add or rename a skill, or change its `Trigger:` line. Rerun `task install` only when Python dependencies change.

## Several Claude Profiles

If you run more than one Claude Code profile, such as a work account and a personal one, declare them once. `vague install` then keeps every profile in sync.

```bash
# ~/.vague/config.env
VAGUE_CLAUDE_DIRS=~/.claude-work:~/.claude-personal
```

`VAGUE_CLAUDE_DIRS` as a real environment variable overrides the file. With neither set, vague falls back to `CLAUDE_CONFIG_DIR`, then to `~/.claude`.

Each directory becomes its own runtime key, so you can target one or all:

```bash
vague install                            # every detected runtime
vague install --runtime claude           # every configured Claude profile
vague install --runtime claude:work      # just that one
```

> **Careful where a profile lives.** Claude Code reads `CLAUDE_CONFIG_DIR`, but it *also* scans every parent directory of your project for `CLAUDE.md` and `.claude/CLAUDE.md`. A profile at `~/.claude` therefore loads into every session run from anywhere under `~`, whichever profile you selected. Name both profiles explicitly, `~/.claude-work` and `~/.claude-personal`, to keep them isolated.

## What vague Writes Into CLAUDE.md

Each Claude profile's `CLAUDE.md` gets the same public block:

```
<!-- vague:start -->
vague/assets/claude/guidelines.md   ← shared guidelines, shipped with the package
generated skill routing table       ← built from assets/skills/*/SKILL.md
<!-- vague:end -->
```

`vague install` rewrites only the region between `<!-- vague:start -->` and `<!-- vague:end -->`. Personal or per-profile content goes in that profile's own `CLAUDE.md`, *outside* the markers. Install leaves it byte-for-byte untouched. `vague uninstall` removes the marked region and keeps the rest of the file.

Install also links the skills, the reviewer agents (into each profile's `agents/` directory) and the hooks.
