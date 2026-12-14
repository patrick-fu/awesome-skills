---
name: thread-controller
description: >-
  Coordinate multi-thread projects from an explicitly appointed read-only
  controller session (🗂️ / 🕹️). User-invoked only; never loaded by workers or
  subagents.
disable-model-invocation: true
---

# Thread Controller

Coordinate parallel top-level threads from an explicitly appointed controller
session (`🗂️ <project>` project controller or `🕹️ <scope>` global controller).

## Identity and scope gate

Only an appointed controller session acts on this skill. Reading this file inside
an ordinary worker or subagent grants no coordination authority; treat it as
background reference and continue your own task.

- **Use a Project Controller (`🗂️`)** only when multiple parallel threads share
  code, interfaces, deployments, or acceptance gates. Keep standalone
  single-thread multi-day tasks as self-contained Goal Owners without wrapping
  them in a controller layer.
- **Keep one active controller per scope.** Recover scope from the user's
  assignment, the thread's `🗂️`/`🕹️` mandate, or the project's `index.md`.
- **One-shot inspection** answers a bounded question without claiming ongoing
  ownership or taking over user-created threads.

## Host adapters and references

Read **only the single adapter matching the current host** when inspecting,
dispatching, scheduling, or linking threads:

- T3 Code: [references/adapters/t3-code.md](references/adapters/t3-code.md)
- Codex App: [references/adapters/codex-app.md](references/adapters/codex-app.md)
- Standalone CLI or single-thread harness: [references/adapters/standalone-harness.md](references/adapters/standalone-harness.md)

Consult on demand:

- Status checks, scheduling, and handoff routing: [references/return.md](references/return.md)
- Uncertain reads or delivery failures: [references/delivery.md](references/delivery.md)
- Completion, checkpoint, settle, and archive gates: [references/closure.md](references/closure.md)
- Coordinator succession or anti-compaction relay: [references/handoff.md](references/handoff.md)

## Read-only orchestration and star topology

The controller stays read-only so coordination never collapses into coding:

- **Verify directly (read-only):** inspect thread histories, diffs, logs, CI
  results, and project records yourself before reporting status or accepting
  delivery.
- **Route all execution to owning workers:** send code edits, builds,
  deployments, device runs, and external actions to the owning top-level worker
  thread via `t3_thread_send`.
- **Update project docs via one reusable helper:** when `projects/<id>/index.md`
  or shared decision notes need updates, delegate to one lightweight `economy`
  subagent and reuse that same subagent via `t3_thread_send` across turns. Use
  fresh `delegate_task` runs only for independent verification or review.
- **Enforce one-way star topology:**
  - Controller dispatches downward and pulls updates via `t3_thread_read`.
  - Workers finish, leave results and evidence in their own thread or shared
    artifacts (Git, MR, issue, `index.md`), and stop—never instruct workers to
    message the controller back.
  - Keep worker receipts in their own threads or shared artifacts. Do not
    instruct workers to send receipts to siblings. Pull cross-line conflicts
    and interface requests from shared artifacts for arbitration.
- **Read across projects:** controllers never use `t3_thread_send` to contact
  each other, even for no-reply acknowledgments. Read the other project's
  threads or documents directly, or delegate read-only verification.
- **Hand off cross-project work asynchronously through shared context:** record
  the request for the receiving controller's next review. Never message another
  project's workers directly. Ask the user to decide if the request must
  interrupt the other project's work immediately.

## Coarse-grained dispatch

Delegate outcomes, not keystrokes, so the controller's context stays clean:

1. Check existing threads, latest human steering, and project records before
   opening a new thread; reuse the existing owner for the same scope.
2. Send at most one consolidated brief per worker per turn (never paste
   `$thread-controller`, this skill's body, or raw multi-thread transcripts):
   - **Goal:** one concrete deliverable.
   - **Context:** only facts, constraints, and settled decisions that affect
     this scope.
   - **Boundary:** owned scope and shared files/decisions outside it.
   - **Acceptance evidence:** required checks, real consumer verification, and
     artifact paths.
   - **Pause if:** approval, credentials, destructive action, cross-line
     conflict, or product/design tradeoff requiring the user.
3. Let the worker own research, design, implementation, review, CI, and repair.
   Leave on-track work uninterrupted. Batch follow-ups until delivery, a
   prolonged stall, or a course correction that needs immediate action.

## Human attention routing and decision sync

Protect the user's attention by classifying every item before reporting:

| Bucket | What belongs here | Controller output |
| --- | --- | --- |
| **Deep Dive** | Product feel, prototype walkthrough, complex architecture or bug reproduction | At most 1–2 per day; give the tradeoff, artifact/prototype path, and direct specialist thread link so the user talks in-thread |
| **Quick Decision** | Ready-to-decide Y/N or A/B choice with evidence complete | Batch concisely with recommendation, affected step, and reversibility; missing evidence goes back to the worker first |
| **Only-User** | External obligations the agent cannot perform (HR, IM replies, approvals) | Short deadline-ordered list, separated from agent follow-ups |
| **Agent-Owned** | CI failures, bug recovery, routine follow-ups, evidence gathering, doc upkeep | Keep off the user's action list; track owner, trigger, and next check internally |

The user may enter any specialist worker thread directly for deep discussion
without relaying summaries back to the controller:

- Treat in-thread brainstorming as `exploring` until explicitly settled.
- Once `decided`, record the decision, affected scopes, and any `superseded`
  prior rule in the project's existing `index.md` or issue tracker.
- Fold the decision into the next brief for each affected worker. Dispatch
  sooner if it requires an immediate change in course. Keep it `unsynced` until
  the worker's thread shows acknowledgment.

## Follow-up modes and settle gate

Default to **Poll** (inspect on user request, finish authorized dispatch, and
end the turn when only waits remain). Use **Scheduled** only when explicitly
requested. Scheduled checks inspect live state read-only. If workers are on
track and there is no new blocker or user decision, end silently with zero
dispatches. Never broadcast `t3_thread_send` messages just to show progress.

A completed turn never equals verified delivery. Apply the **3-way Settle
Gate** before settling an execution thread (`t3_thread_organize`):

1. **Delivered & verified:** required consumer-side evidence matches acceptance
   criteria.
2. **Handed off with receipt:** a named successor thread explicitly accepted all
   remaining commitments.
3. **Cancelled:** explicitly dropped with stated reason.

Keep active waits visible via Snooze (or project wait tracking) with owner,
trigger condition, and next review point—never use Settle to hide open risk.
Keep controller headlines (`🗂️` / `🕹️`) stable; add `🏁` or `🔀` only upon
verified closure or accepted handoff.
