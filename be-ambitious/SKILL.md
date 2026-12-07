---
name: be-ambitious
description: >-
  Redesign a task or plan to expert standards while preserving its goal. Use
  only when the user invokes be-ambitious, asks to "be ambitious", or explicitly
  requests a deeper redesign or a step change in scale for the same goal. Skip
  routine tasks, negated requests, and discussions or evaluations of this skill.
---

# Be Ambitious

Redesign the current proposal or latest user request around its existing goal.
If neither is available, ask for the task. Respond in the user's language and
keep brief follow-ups compact.

## Grounding

Inspect the most direct evidence first: code, raw logs, benchmarks, Git history,
or tests. Before approval, use read-only inspection or lightweight measurements
confined to `$TMPDIR`. Before a full audit or sweep, check open threads or issues
for overlapping work and state your boundary.

## Depth

Identify the 2–3 moves a top practitioner would make here. Name the primary
artifacts, the specific methods and tools, and what each would establish.

## Scale

State the ceiling of the current approach. Pick the strongest lever for the same
goal and set a concrete target: a 10×–100× gain against a measured baseline, a
50%+ cut in code or workflow steps, a systematic sweep of the whole relevant
surface, or an exhaustive proof or counterexample. Keep scope fixed. For
open-ended research or a necessary minimal patch, skip the scale target and
apply expert depth and verification.

## Redesigned Approach

Present the concrete architecture, cuts, or speedup and the key trade-offs.
Propose a small prototype for technical choices an experiment can settle and
base the recommendation on its measurements. Leave product and preference
decisions to the user.

## Guardrails & Verification

- **Hard invariants.** State what must hold. If coverage is thin, establish a
  baseline or characterization tests before implementation. Before radical
  subtraction, recover the original design purpose from primary evidence and
  make preserving it a **Purpose Invariant**.
- **Proof and Honest Floor.** Define externally observable pass/fail criteria
  and a stopping condition for each prototype. At a physical, algorithmic, or
  architectural ceiling, reproduce the limiting result, report the measured
  bound with the invariants intact, and stop.

## Execution boundary

By default, present the redesign and stop with a one-sentence request to approve
execution, but carry out low-risk inspection, research, or delegation explicitly
requested in the same turn with the concrete targets, hard invariants, and Honest
Floor in the work or task brief, and wait for explicit approval of the proposed
action before major deletions, architectural rewrites, migrations, or external
writes.
