# vague

vague gives coding agents a memory that outlives the session. Skills such as `/plan-eng` or `/dev-ship` are Markdown recipes for Claude Code. They read and write that memory through one small CLI, `vague`.

Everything stays on your machine, in `~/.vague/`. No server, no cloud.

## Quickstart

```bash
git clone https://github.com/atisben/vague.git && cd vague
task install    # installs the CLI and links the skills into Claude Code
```

Then type `/triage` in Claude Code. It reads what is on your plate and routes you to the right skill. To update later, `git pull`: skill edits are live. [Install and profiles](docs/install.md) covers requirements and several Claude profiles.

## How Memory Works

```
 ┌──────────────────┐  preamble runs   ┌───────────────────────┐  top memories   ┌──────────────────┐
 │ 1. You run a     │─────────────────▶│ 2. vague context      │────────────────▶│ 3. The agent     │
 │ skill: /dev-ship │                  │ reads the ledger      │  (≤1,500 tokens)│ works with them  │
 └──────────────────┘                  └───────────────────────┘                 └──────────────────┘
          ▲                                                                               │
          │ the next session, any agent                         learns something durable  │
          │                            ┌──────────────────────────────┐                   │
          └────────────────────────────│ 4. vague memory-log          │◀──────────────────┘
                                       │ ~/.vague/memory/ledger.jsonl │
                                       └──────────────────────────────┘
```

1. Every skill starts with a preamble, a shell block that calls `vague context`.
2. `vague context` prints the memories ranked for this project.
3. The agent starts from what earlier sessions learned, instead of rediscovering it.
4. The agent logs new facts with `vague memory-log`. `/retro` later curates the ledger.

Memory is what agents **know**. A second store, `~/.vague/activity/`, records what agents **did**: skill starts, file writes, memory reads and writes. Only you read it, through `vague ui` and `vague status`. `vague install` writes the full map to `~/.vague/README.md`.

Example: one session finds that tests only run inside Docker. It logs `tests-need-docker`. The next `/dev-ship` on that repo sees the fact in its preamble and runs the tests in Docker.

## Typical Flow

```
 1. /plan-ideation ──▶ 2. /plan-eng ──▶ 3. /dev-implement ──▶ 4. /dev-review ──▶ 5. /dev-ship ──▶ merge
    idea → design doc    architecture     build, test-first     standards + spec    tests + PR
```

Side tools: `/dev-investigate` when a bug appears, `/diagram` or `/slides` to explain the work, `/retro` after a hard session.

## Skills

<!-- skills:start -->
### Entry point
| Command | When to use |
|---|---|
| `/triage` | The front door. Triage what's on your plate and route to the right skill. |

### Planning
| Command | When to use |
|---|---|
| `/plan-eng` | Lock in architecture, data model, test strategy. |
| `/plan-ideation` | You have an idea. Validates it, challenges it, writes a design doc. Say "think bigger" on an existing plan to expand, hold, or reduce its scope. |

### Design
| Command | When to use |
|---|---|
| `/diagram` | Build a mind map or an architecture overview as a self-contained HTML diagram. |
| `/impeccable` | Design, critique, audit, or polish a web UI: a design brief kept in memory, three HTML mockups to pick from, then read-only reviewer subagents check the build. |
| `/slides` | Build an animated HTML slide deck (fixed 16:9 stage) from notes or a .pptx: pick a style from three live previews, then export to PDF. |
| `/vault-excalidraw` | Draw an architecture, flow, map or timeline as a Mermaid flowchart in a vault note, then import it into Excalidraw as editable shapes. |

### Execution
| Command | When to use |
|---|---|
| `/dev-implement` | Build a plan inline, or as a task graph of worktree subagents. |
| `/dev-investigate` | Debug systematically — root cause first. |
| `/dev-review` | Review a diff on two axes: Standards and Spec. |
| `/dev-ship` | Test, version, changelog, commit, push, PR. |

### Reflection
| Command | When to use |
|---|---|
| `/retro` | Session retrospective: fix checks, standards and skills, and curate the memory ledger. |
| `/vault` | Save, search, and export artifacts (HTML diagrams, images) to your Obsidian vault. |
| `/vault-clean` | Keep the vault current: fix frontmatter, distill shipped plans into decisions, merge duplicates, build topic hubs, archive before deleting. |

<details>
<summary>Personal skills: management and interview prep (9)</summary>

### Management
| Command | When to use |
|---|---|
| `/mgmt-log` | Log a 1:1, capture feedback or a win for a report. |
| `/mgmt-progress` | Team progress, promo readiness, review status. |
| `/mgmt-review` | Run a performance review for a report. |
| `/mgmt-setup` | Set up your team, import a career ladder, add team members. |

### Interview prep
| Command | When to use |
|---|---|
| `/iv-kickoff` | Start interview coaching — profile, resume analysis, cadence. |
| `/iv-practice` | Drills and mock interviews with scoring. |
| `/iv-progress` | Trends, calibration, readiness verdict. |
| `/iv-research` | Research a company, decode a JD, score the fit. |
| `/iv-stories` | Build and drill your STAR storybank. |

</details>

<!-- skills:end -->

## Everyday Commands

```bash
vague ui                         # local web UI: live runs, history, usage graph
vague status                     # every project: branches and plans in flight
vague memory-search docker       # find a memory by words
task sync                        # relink skills after adding or renaming one
```

[CLI reference](docs/cli.md) lists every command.

## Learn More

| Doc | What it covers |
|---|---|
| [Install and profiles](docs/install.md) | Requirements, updates, several Claude profiles, the `CLAUDE.md` block |
| [CLI reference](docs/cli.md) | Every command and the four memory kinds |
| [Architecture](docs/architecture.md) | State directory, data model, skill lifecycle |
| [Skill authoring](docs/skill-authoring.md) | How to write a new skill |
| [Telemetry](docs/telemetry.md) | What is logged locally, what never is, how to turn it off |

## Credits

- [gstack](https://github.com/garrytan/gstack): skills that use bash commands to keep persistent project checkpoints.
- [karpathy's wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f): a local wiki of persistent files that serves as a brain for LLM work.
- [get shit done](https://github.com/gsd-build/get-shit-done): a light meta-prompting, context engineering and spec-driven development system.
- [pbakaus/impeccable](https://github.com/pbakaus/impeccable): `/impeccable` and its two reviewer agents are adapted from it under Apache-2.0 (see `vague/assets/skills/impeccable/NOTICE.md`).
- Felix Rieseberg's "deeper, not bigger" prompt:

<details>
<summary>The prompt</summary>

> I want a deeper version of this task, not a bigger one. Before rewriting it: (1) say what a top professional in this field would do here that I'm not asking for; (2) name the rawest material they would start from instead of what has already been digested for me; (3) name the specific methods and tools they would use; (4) say what, other than you or me, would show the result is right. Then rewrite my prompt to ask for exactly that

</details>
