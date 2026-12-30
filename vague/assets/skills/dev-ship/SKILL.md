---
name: dev-ship
version: 1.1.0
category: Execution
summary: Test, version, changelog, commit, push, PR.
description: |
  Ship workflow: run tests, review diff, bump VERSION, update CHANGELOG,
  commit, push, then open a short draft PR or update the open one. Never push directly to
  the base branch.
  Trigger: "ship", "deploy", "push to main", "create a PR", "merge and push".
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - AskUserQuestion
---

## Preamble

```bash
eval "$(vague context --shell --skill dev-ship)"
```

**Proactive invocation:** When the user says code is ready, asks about deploying, wants to push, or asks to create a PR — invoke this skill rather than doing it ad-hoc.

---

## Step 1: Detect Context

```bash
eval "$(vague context --shell --skill dev-ship)"
VAGUE_HOME="${VAGUE_HOME:-$HOME/.vague}"
# Detect platform
which gh 2>/dev/null && echo "PLATFORM: github" || echo "PLATFORM: unknown"
which glab 2>/dev/null && echo "PLATFORM: gitlab" || true
# Current branch
BRANCH=$(git branch --show-current 2>/dev/null || echo "unknown")
echo "BRANCH: $BRANCH"
# Open PR of this branch, if any
gh pr list --head "$BRANCH" --state open --json number,url,baseRefName,isDraft
# Base branch: the open PR's base, else the repo's default branch
BASE=$(gh pr list --head "$BRANCH" --state open --json baseRefName -q '.[0].baseRefName // empty' 2>/dev/null)
[ -n "$BASE" ] || BASE=$(gh repo view --json defaultBranchRef -q .defaultBranchRef.name 2>/dev/null)
[ -n "$BASE" ] || BASE=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##')
echo "BASE: ${BASE:=main}"
# Diff summary
git diff origin/$BASE --stat 2>/dev/null || echo "NO_DIFF"
# Find the engineering plans (doc pointers to vault notes), newest first
vague memory-search --kind doc --skill plan-eng || echo "PLAN: NONE"
```

Each line prints as `scope/key  [skill]  text  (files: <path>)`. The plan for this branch has the key `eng-plan-<branch>`, with every `/` in the branch replaced by `-`. Take the path of that line, or of the newest line when no key matches. Call it `$PLAN_FILE`: it is a vault note.

**If `$PLAN_FILE` exists, read it now.** Use it for context throughout: commit messages, PR description, and the review checklist should reference the plan's goals and test strategy.

If on the base branch, ask: "You're on `$BASE`. Should I create a feature branch first?"

**If there is no diff but pending designs exist:** Tell the user: "No code changes yet, but I found a pending plan: [filename]. Run `/dev-implement` to build it first." Stop there: this skill lands code, it does not write it.

---

## Step 2: Merge Base Branch

```bash
git fetch origin $BASE
git merge origin/$BASE --no-edit 2>/dev/null || echo "MERGE_CONFLICTS"
```

If merge conflicts exist, STOP. Resolve them with the user before proceeding.

---

## Step 3: Run Tests

Detect and run the project's test suite:
```bash
# Detect test runner from CLAUDE.md or project files
[ -f CLAUDE.md ] && grep -A2 "## Testing" CLAUDE.md || true
[ -f package.json ] && cat package.json | grep -E '"test"' || true
[ -f Gemfile ] && echo "RUNTIME: ruby" || true
```

Run the tests:
```bash
# Run the detected test command (from CLAUDE.md or auto-detected)
```

**If tests fail:**
- Identify which tests are failing
- Determine if the failure is pre-existing or introduced by this branch
- Pre-existing: add to TODOS and continue
- Introduced: STOP. Fix before shipping.

**If tests were skipped,** report how many and why. A skipped test is not a passed one.

---

## Step 4: Review the Diff

```bash
git diff origin/$BASE
```

Read the full diff. Check for:
- Accidentally committed debug code, console.log, TODO comments
- Hardcoded secrets or credentials
- Obvious logic errors visible in the diff
- Files that shouldn't be committed (.env, large binaries)

Fix any issues found before proceeding.

---

## Step 5: Bump VERSION (if applicable)

```bash
[ -f VERSION ] && cat VERSION || echo "NO_VERSION_FILE"
[ -f package.json ] && grep '"version"' package.json || true
```

If a version file exists, ask:
> "Current version: [X]. Bump to: [patch/minor/major]?"
> A) Patch (bug fixes)   B) Minor (new features)   C) Major (breaking changes)   D) Skip

Apply the bump.

---

## Step 6: Update CHANGELOG

```bash
[ -f CHANGELOG.md ] && head -30 CHANGELOG.md || echo "NO_CHANGELOG"
```

If CHANGELOG exists, prepend a new entry:
```markdown
## [version] - YYYY-MM-DD

### Added
- [new features]

### Fixed
- [bug fixes]

### Changed
- [changes to existing behavior]
```

---

## Step 7: Commit

List what changed, including untracked files:

```bash
git status --short
```

Stage only the files that belong to this change, by path. Never use `git add -A` or `git add .`: they also pick up data, models, and local config.

```bash
git add -- <path> <path>
git diff --cached --stat
```

- Unstage a file that was already staged but does not belong: `git restore --staged -- <path>`.
- Tell the user which files you left out. Ask only when you cannot tell whether a file belongs.
- When the diff holds unrelated changes, make one commit per change.

Ask for commit message confirmation via AskUserQuestion if the auto-generated message is unclear.

Auto-generate a commit message:
- `feat: [description]` for new features
- `fix: [description]` for bug fixes
- `chore: [description]` for maintenance
- `docs: [description]` for documentation

```bash
git commit -m "[type]: [description]"
```

---

## Step 8: Push, then Open or Update the PR

```bash
git push -u origin "$BRANCH"
```

**Write the title and description.** Use the first of these that exists:

1. The repo's own PR skill, such as `write-pr` in `.claude/skills/`. Follow it.
2. The repo's PR template: `git ls-files | grep -i pull_request_template`. Fill it in, briefly.
3. Neither: two to four lines that say what changed and why. Add how to verify it only when that is not obvious.

Do not list the changed files: the diff shows them. Write the description to a temporary file, so that quotes and backticks survive.

**If Step 1 found no open PR**, create a draft:

```bash
gh pr create --draft --base "$BASE" --head "$BRANCH" --title "[type]: [description]" --body-file <file>
```

**If Step 1 found an open PR**, the push already updated its code. Read its description with `gh pr view <number> --json title,body`. When it no longer matches the change, edit only the lines that are wrong, and keep what the user wrote:

```bash
gh pr edit <number> --body-file <file>
```

Leave its draft or ready status as it is.

---

## Step 9: Update Plan

If `$PLAN_FILE` exists, update that vault note with Edit:
- Mark completed items in `# Next Actions` (check the `/dev-ship` checkbox)
- Add a `## Shipped` section just above `# Next Actions`:

```markdown
## Shipped

**Date:** [ISO date]
**PR:** [PR URL]
**Branch:** $BRANCH
```

---

## Step 10: Log Learnings

Log a pitfall that shipping hit, such as a CI quirk or a hook that aborts silently.

---

## Handoff

> "Draft PR opened: [URL] (or: PR updated: [URL]). Next: `/dev-review` for a Standards and Spec review, `/code-review` for a pre-landing bug hunt, or ask a teammate to review."
