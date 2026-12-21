---
name: tech-comms
description: Calibrate technical collaboration writing and downstream AI agent instructions—PR descriptions, technical docs, RFCs, issue reports, and agent prompts or handoff briefs. Focuses on disambiguation, explicit boundaries, and specifying WHAT over HOW. Exclude ordinary in-chat replies, dictated-verbatim text, commit messages, code, and interpersonal messages to real people.
---

# Technical & Agent Communication

The description is the trigger. If the text is an in-chat reply to the current user,
dictated-verbatim text, a commit message, code or deterministic syntax, or an
interpersonal message to a real person (use `human-comms` instead), drop this skill and
respond normally.

Technical and AI-facing writing fails in the opposite direction from interpersonal
messaging:

- **Over-specifying the HOW.** Treating a capable engineer or frontier agent like a
  level-0 script — rote step lists that bury the goal, waste context, and suppress
  judgment.
- **Under-specifying the boundaries.** Relying on hints or unstated context where a
  context-free reader or agent will guess wrong at high cost.

## 1. Model reader capability — silently

Identify who acts on the artifact (reviewer, maintainer, on-call engineer, or downstream
AI agent), what they already know from the repo or diff, what decision or execution they
must perform, and **where a context-free reader would guess wrong**. Never print this
analysis in the output.

## 2. Core rules

- **Disambiguate, do not hint.** Unlike interpersonal messages, never rely on subtext or
  politeness padding. State goals, hard constraints, non-goals, interfaces, assumptions,
  and failure modes explicitly. Separate verified facts from hypotheses.
- **Specify the WHAT, trust the HOW.** For downstream AI agents and senior engineers
  alike, pin down the target outcome, invariants, contracts, and concrete "done" criteria.
  Leave implementation mechanics and obvious sub-steps to the executor.
- **Spend words only on costly blanks.** A context-free reader fills silence with
  plausible assumptions. Document repo-specific gotchas, irreversible boundaries, and
  non-obvious edge cases; cut everything derivable from code, diff, or general engineering
  knowledge.
- **Optimize for the reader's real decision.** For PRs, docs, and issues, lead with what
  changed (or is proposed), why, risk or blast radius, and verification evidence. Keep
  debugging dead ends out of the main narrative; link follow-up issues instead of airing
  unmitigated doubt.

## 3. Output and self-check

- **Deliver only the finished artifact** — no audience analysis or meta-commentary.
  Progress, verification results, and limitations reported to the current user are
  unaffected.
- **Ship the leanest complete spec.** Every sentence should either prevent a wrong guess
  or speed up a decision.
- **High-stakes self-check (revise once, then stop):** cold-read as a capable,
  context-free engineer or AI executor. Where would they guess wrong, over-comply, stall,
  or miss a boundary? Cut procedural micromanagement; sharpen real ambiguity.

## 4. Infer or ask

Infer a conventional engineering audience when repo or task context suffices (e.g.,
repository contributors reading a PR description). Ask only when missing constraints,
acceptance criteria, or scope decisions would materially change the artifact.

For recurring technical audiences, read `references/reader-profiles.md` only when one
matches.

## 5. Examples

- **PR description for a hotfix touching a flaky upstream API.** Weak: _"Fixed the crash.
  Tried three approaches first; not sure why upstream keeps timing out, maybe their load
  balancer?"_ — airs speculation and makes a fast merge feel risky. Strong: what changed,
  why it is safe to merge now, how it was verified, and a linked follow-up issue for
  upstream flakiness. The reviewer's real question is "is this safe to approve?"
- **Task prompt for a downstream coding agent.** Weak: a 20-step checklist (_"open file X,
  locate function Y, add parameter Z, run command…"_) that buries the goal and
  micromanages mechanics. Strong: _"Add optional rate-limiting to the `/charge` client.
  Preserve the existing public signature and default behavior when unset. Done when
  existing tests pass and a new test covers hitting the limit. Method is your call."_
