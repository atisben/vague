# ~/.vague

`vague install` writes this file. Edits are overwritten on the next install.

This folder holds two stores. Each one has its own reader:

```
 skill runs ──writes a fact──▶ memory/ledger.jsonl ──preamble──▶ the next agent reads it
     │
     └──logs what it did────▶ activity/YYYY-MM.jsonl ─────────▶ you read it in vague ui
```

## What goes where

| Path | Holds | Read by | Written by |
|---|---|---|---|
| `memory/ledger.jsonl` | What agents **know**: facts, working notes, skill feedback, document pointers | Agents, through the skill preamble and `vague memory-search` | `vague memory-log` |
| `activity/YYYY-MM.jsonl` | What agents **did**: skill starts, file writes, memory reads and writes | You, through `vague ui` and `vague status` | The `vague log-event` hook and vague itself |
| `config.env` | Settings: the Claude profiles to sync, telemetry on or off | vague itself | `vague config-set` |
| `team/`, `interview/` | State for the `mgmt-*` and `iv-*` skills | Those skills | Those skills |

## The one crossing

Memory never reads activity. Activity records memory use in one direction only:

- `memory_read`: a command served memories to an agent. The line holds their `scope/key` names.
- `memory_write`: `vague memory-log` wrote a memory. The line holds its `scope/key` name.

Neither line holds memory text. Agents never read `activity/`. The one exception is the summary table that `vague status` prints, which `/triage` uses.

## Rules

- Never edit `memory/ledger.jsonl` by hand. Use `vague memory-log`.
- `vague config-set telemetry off` stops writes to `activity/`. Memory keeps working.
