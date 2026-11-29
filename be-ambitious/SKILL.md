---
name: be-ambitious
description: >-
  Rewrite a task with expert depth and order-of-magnitude targets, hard
  invariants, and falsifiable proof bars; use when explicitly invoked.
disable-model-invocation: true
---

# Be Ambitious

Turn a tame or surface-level request into a deeper, order-of-magnitude more ambitious version of the same task. Do not edit files or start executing—return only the structured analysis and the rewritten prompt, then stop for approval.

## Input & Grounding

The task is whatever follows the invocation. If nothing follows, use the user's most recent request in this conversation; if there is none, ask for the task in one line and stop.

When working inside a codebase or project, briefly inspect the relevant files, benchmarks, git history, or test suite first so the upgraded baseline, sources, and targets are grounded in real artifacts and real numbers.

## Core Rules

- **Push depth and magnitude on the same axis; never add scope.** Escalate rigor, speed, simplicity, coverage, reliability, or cost—do not bolt on unrelated features or side quests.
- **Extreme target, ironclad invariant.** Pair every aggressive target with a non-negotiable guardrail so the executing agent cannot cheat by dropping edge cases or breaking callers.
- **Concrete and falsifiable, never vague.** Ban fluff ("world-class", "dramatically improve"). Use named tools, real files, concrete numbers (`10x`, `100x`, `50%` deleted, `0` remaining), universal quantifiers (`every`, `all`), or executable checks.
- **Skip forced escalation when it does not fit.** If the task is open-ended research or genuinely requires a minimal conservative patch, say so and apply only the Depth and Verification steps rather than inventing a fake 100x goal.

## Analysis Before Rewriting

Name the field or engineering surface first, then answer concisely and concretely across three sections:

### Depth (Expert Standard)

1. **What a top professional would do that wasn't asked for** — The 2–3 moves that separate expert work from competent work here (e.g., stating the decision served, checking base rates, profiling before optimizing, writing the counter-argument).
2. **The rawest primary material** — Start from raw sources instead of digested summaries: code and logs, not the bug summary; dataset, not the chart; git history, not recollections; methods section, not the abstract. Name exact paths or locations when known.
3. **Specific methods and tools** — Named techniques, libraries, profilers, fuzzers, commands, or frameworks, and why each fits. If you do not know the field well enough, say so instead of inventing tools.

### Scale (Order-of-Magnitude Lever)

4. **The tame ceiling & lever** — State the modest local-minimum tweak the current request invites, then pick the sharpest escalation mode (or combine two when they reinforce each other) with a specific new target:
   - **10x–100x leap** — Push a measurable metric (latency, throughput, memory, build time, bundle size, cost, token usage) far past tuning range.
   - **Radical subtraction** — Delete 50%+ of code, config, dependencies, or workflow steps while preserving every required behavior.
   - **Total systematization** — Sweep the entire history or surface (every past bug in git log into property tests, every endpoint, every config flag).
   - **Exhaustive proof or counterexample** — Extract implicit invariants and formally verify them, fuzz them, or surface concrete counterexamples.

### Guardrails & Verification

5. **The hard invariant** — What must remain strictly true so optimization or deletion cannot cut corners. For aggressive speedups or deletions where test coverage is thin, require building a benchmark or characterization test net first before changing the implementation.
6. **The proof bar & honest floor** — An external, observable check (other than the user or the model) with explicit pass/fail criteria. Also define the **honest floor**: if the full 10x–100x target hits a real physical, algorithmic, or architectural wall, state what reproducible evidence proves the true ceiling so the agent stops with a verified win instead of faking it.

## Rewrite

Write the upgraded prompt in a single fenced block ready to copy or run, in the user's voice. It must include:

- The raw starting material and baseline to measure from
- The concrete methods/tools and order-of-magnitude target (when applicable)
- The hard invariant (including test-net-first if coverage is missing)
- The external verification bar and honest-floor ceiling proof requirement
- An instruction to prototype any choice an experiment can settle and recommend an option based on observed evidence, while leaving product or preference choices for the user to decide

Stop after the rewrite. Offer in one line to run it now; do not start executing unless the user says so.
