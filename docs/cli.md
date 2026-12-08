# CLI Reference

Skills call most of these commands themselves. The README lists the few you run by hand.

## Dashboards

```bash
vague status [--json]                   # cross-project dashboard: branches, in-flight plans
vague ui [--port 8765] [--no-open]      # local web UI, tabs Live, History, Graph and How it works
```

## Memory

```bash
vague context --shell --skill dev-ship  # eval-able SLUG=/BRANCH=/... + the MEMORY block
vague memory-log <key> "<text>" --files a,b --skill dev-ship  # log a learning (--global: every repo)
vague memory-log <key> "<issue → fix>" --about dev-ship       # log feedback about a skill
vague memory-log <key> "<note>" --scratch --skill dev-implement  # leave a note for other agents (hidden after 7 days)
vague memory-log <key> "<summary>" --doc --files <abs path> --skill plan-eng  # point at a document a skill wrote
vague memory-log <key> --status forgotten                     # hide a memory
vague memory-search [words...]          # memories containing every word (no words: all), newest first
vague memory-search --scope all         # every scope; also --scope global or --scope <project>
vague memory-search --kind doc --skill plan-eng  # filter by kind (learning|observation|note|doc) and skill
```

Each memory has a `scope` (a project slug or `global`), a `key` and a kind. Re-logging a key supersedes it. Nothing is rewritten in place. [Architecture](architecture.md#data-model) describes the data model.

| Kind | What it holds | Lifetime |
|---|---|---|
| `learning` | A durable fact | Forever |
| `observation` | Feedback about a skill (`--about`) | Until `/retro` actions it |
| `note` | A working note for other agents (`--scratch`) | Hidden after 7 days |
| `doc` | A pointer to a document a skill wrote (`--doc`) | Forever |

## Skills and Checks

```bash
vague skill-check [paths...]            # check skills against the rules (no path: every skill + README/CLAUDE.md)
vague skill-list [--validate]           # list the bundled skills
vague design-check <paths...>           # scan UI files for 8 AI-design tells (/impeccable runs it as a hook)
vague vault-scan [--json] [--similar <words>]  # inventory the Obsidian vault for /vault-clean (read-only)
```

## Setup

```bash
vague config-get telemetry              # read config value
vague config-set telemetry off          # write config value
vague install --runtime claude:work     # install/sync one Claude profile
vague uninstall [--runtime ...]         # remove skills, agents, hooks and the CLAUDE.md block
vague log-event                         # hook entry point (reads hook JSON on stdin), not for manual use
```
