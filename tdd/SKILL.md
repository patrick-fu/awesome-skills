---
name: tdd
description: >-
  Prune low-value unit tests, write minimal regression guards for critical
  invariants, and push routine verification to end-to-end paths; run
  test-first loops when requested. Not for skill or prompt evaluations.
disable-model-invocation: true
---

# TDD

Default to end-to-end or real-boundary verification for routine behavior;
passing unit tests alone do not establish acceptance. Keep unit tests minimal:
prune redundant or low-value tests first, and add new unit tests only as
focused regression guards for critical, easily-broken core logic that
end-to-end checks cannot cheaply cover. Match the request: test pruning,
targeted regression work, or a requested test-first loop. A tests-only request
keeps production changes outside its scope.

## Contract

Read the relevant public surface, callers, existing tests and repository
conventions. Identify the caller-visible contract, critical invariants and
cheapest real boundary that exercises them. Reuse accepted decisions; resolve
only real contract ambiguity. Keep production APIs product-driven without
speculative defensive wrappers or test-only hooks.

## Minimum

Default to zero new unit tests. Reuse existing checks and end-to-end
verification first. Only add minimal unit tests (typically 1-2 focused cases)
for core logic where a silent regression is likely and end-to-end verification
is too coarse or slow. Never add unit tests for glue code, thin wrappers,
wiring, or coverage targets. Behavior-preserving refactors need no new unit
tests. Prefer one readable test per distinct failure risk, and delete
redundant, tautological, constant-pinned, or mock-heavy tests without losing
distinct protection.

## Mode

- **Tests:** exercise the subject with concrete inputs and independent expected
  outcomes. Choose the smallest realistic setup and true external boundary.
- **TDD / regression:** read [Test-first](references/test-first.md) for the
  red → green loop, failing-before evidence and after-fix sensitivity checks.
- **Quality:** also read [Test quality](references/test-quality.md) before
  writing async tests or boundary doubles, and when pruning tests or evaluating
  suspect assertions, constants or overlapping coverage.

## Proof

A useful test distinguishes a relevant defect while accepting equivalent
implementations. Observe returned values, public state, persistence, events or
boundary interactions when those interactions are the contract. Use real
mechanisms or small faithful fakes where their behavior matters.

**Tautological tests considered harmful.** A result compared with itself has
no independent oracle; obtain expectations from the contract or a worked
example. Copying an algorithm can share its bug but is not necessarily a
strictly tautological assertion.

Internal constant, prompt-string or source-shape pins usually protect no
behavior; exercise the mechanism instead. Independently specified public
values and absence of forbidden effects can be real contracts.

**Async tests require bounds and failure cleanup.** Bound waits for events,
conditions and task completion with a timeout so a broken subject fails rather
than hangs. In cleanup, cancel and await owned tasks and release timers,
listeners and shared state even when an assertion or awaited operation fails.

## Evidence

Run focused checks and the relevant suite. Report actual commands, results,
pruned tests and coverage gaps (including whether end-to-end verification ran).
Distinguish reproduction of the original bug, sensitivity to a mutation, and
passing-after evidence. Missing required automated tests or execution remain
pending; an alternative check does not waive the request.
