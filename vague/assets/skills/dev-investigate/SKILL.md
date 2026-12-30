---
name: dev-investigate
version: 1.1.0
category: Execution
summary: Debug systematically — root cause first.
description: |
  Systematic debugging of any problem: a code bug, a failed job, a wrong number, an alert.
  Five steps: read, reproduce, test the likely causes, prove the root cause, then fix or explain.
  Iron Law: no fixes without root cause.
  Trigger: "debug this", "fix this bug", "why is this broken", "root cause analysis".
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - AskUserQuestion
  - WebSearch
---

## Preamble

```bash
eval "$(vague context --shell --skill dev-investigate)"
```

**Proactive invocation:** When the user reports errors, stack traces, unexpected behavior, or "it was working yesterday" — invoke this skill rather than debugging ad-hoc.

---

## IRON LAW

**Never apply a fix without a confirmed root cause.** A fix without root cause is a guess. Guesses create new bugs.

---

## What this skill does

```
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
 │ 1. Read what │──▶│ 2. Reproduce │──▶│ 3. Test the  │──▶│ 4. Prove the │──▶│ 5. Fix, or   │
 │ you have     │   │ the problem  │   │ likely causes│   │ root cause   │   │ explain      │
 └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
                                              ▲                  │
                                              └── not proven ────┘
```

---

## Step 1: Read What You Have

Read everything the user gave: the message, stack trace, alert, link, or screenshot. Then look for what is already known:

```bash
# Seen before? Use 2-3 words from the error or the affected module
vague memory-search <words> 2>/dev/null || true
# Recent changes
git log --oneline -10 2>/dev/null
```

If a memory matches, tell the user: "We've seen something related before: [insight]."

Fill in these four facts from the evidence:

1. What exactly happens, and what should happen instead?
2. Where and when does it happen?
3. When did it last work?
4. What changed since then?

Find the missing facts yourself in the code, the logs, the git history, or the data. **Ask the user only for a fact that you cannot find and that changes where you look.** Ask all such questions at once.

**Check access before you start.** Name the tools and logins this problem needs, such as the project's test environment, a database, or a cloud account. Try each one with a cheap read-only call. If a login has expired, stop and give the user the exact command to run.

---

## Step 2: Reproduce the Problem

See the problem yourself before you explain it. Use the cheapest way that shows the same symptom:

| The problem is… | Reproduce it by… |
|---|---|
| An error or a wrong behaviour in code | Running the failing test or command, or writing the smallest one that fails |
| A failed job or pipeline | Reading the log of the failed run, then running that one step alone if it is safe |
| A wrong or surprising number, or an alert | Recomputing that exact number, with the same filters and dates |

Never reproduce by writing to production. If you cannot reproduce the problem, say so, and treat every later conclusion as suspected, not proven.

---

## Step 3: Test the Likely Causes

Start at the point of failure and trace backwards: where did this value come from, what transformed it, and where was it last correct?

```
[entry point] → [transform A] → [transform B] → [FAILURE POINT] ← start here, go left
```

In a stack trace, start at the last line of the project's own code, not the library's. Compare a case that fails with one that works: another environment, user, date, or segment.

List the plausible causes, at most three, most likely first:

```
CAUSE A: [what you think is wrong]
  For:     [evidence that supports it]
  Against: [evidence that contradicts it]
  Test:    [the cheapest check that would prove it wrong]
```

Test the most likely one straight away. Ask the user first only when a test is slow, costly, or risky. If the test rules the cause out, move to the next one. Remove any debugging code you added.

---

## Step 4: Prove the Root Cause

A cause is proven when both of these hold:

- It explains the whole symptom: its size, its timing, and the cases that still work.
- Removing it makes the symptom disappear, in a test, a rerun, or a recomputed number.

If either one fails, go back to Step 3. If you run out of causes to test, report what you ruled out, what you still suspect, and the evidence that would settle it. Do not fix anything.

---

## Step 5: Fix, or Explain

**The cause is a bug in code you can change:**

1. Write a test that fails because of the bug.
2. Write the smallest fix that addresses the root cause.
3. Run the new test, then the full suite.
4. Search for the same mistake elsewhere in the repo. Report what you find.
5. Explain: "This fixes [root cause] by [mechanism]."

**The cause is anything else**, such as unusual data, a setting, an outage, or expected behaviour:

1. Lead with the verdict in one sentence: a real problem, an expected change, or a false alarm.
2. Explain the cause in a few plain lines, with the actual values.
3. Give one short check the user can run themselves, and its result. For data, this is one simple query. When a few records cause the problem, include the ids that people outside the database use, such as the external id of a payment.
4. Propose a next step if one is needed, such as a new threshold. Do not apply it without the user's approval.

---

## Log the Learning

Log a proven root cause that could come back:

```bash
vague memory-log <kebab-key> "Root cause: [mechanism]. Fix: [what changed, or none]. Watch for: [where else it can appear]." --files <path/to/file> --skill dev-investigate
```

---

## Handoff

After a code fix:

> "Root cause confirmed and fixed. Regression test added. Run `/code-review` before landing, or `/dev-ship` if the fix is small and self-contained."

After an explanation:

> "Verdict: [verdict]. Cause: [cause]. You can check it with the [query or command] above."
