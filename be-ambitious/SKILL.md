---
name: be-ambitious
description: >-
  Redesign a task or plan to expert standards while preserving its goal. Use
  only when explicitly invoked as be-ambitious or "be ambitious"; skip ordinary
  redesigns, negated requests, and discussions of this skill.
---

# Be Ambitious

Replace an incremental plan with an expert-grade redesign for the **same goal**,
grounded in primary evidence (code, logs, benchmarks, tests, history).

## The Redesign

Lead with the redesigned approach itself and scale detail to the problem.

1. **Ceiling and lever.** Name the limit of the current approach and pick the
   strongest lever for the same goal. Aim for a 10×–100× gain against a measured
   baseline, a 50%+ reduction in code, layers, or steps, a systematic redesign
   across the whole relevant surface, or an exhaustive proof or counterexample.
   For open-ended research or a genuinely minimal fix, focus on expert depth
   and verification.
2. **Concrete design.** Present the architecture, cuts, or method using named
   tools and primary artifacts. Propose a small prototype for technical choices
   that measurements can settle. Surface product and preference choices for the
   user.
3. **Hard invariants.** State the behavioral contracts that must hold. Before
   cutting, recover the original design purpose from primary evidence and
   preserve it. Establish a baseline or characterization tests if coverage is
   thin.
4. **Proof and Honest Floor.** Define an externally observable pass/fail check.
   If the target hits a physical, algorithmic, or architectural limit, prove
   the measured ceiling with reproducible evidence, keep the invariants intact,
   and stop there.

## Before Acting

Present the redesign and ask in one sentence for approval of any pending changes
to production code or high-impact actions (major deletions, rewrites, migrations,
external writes). Carry out read-only research or delegation already requested
in the same turn, with the concrete targets, invariants, and Honest Floor.
