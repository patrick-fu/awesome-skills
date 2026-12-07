# Awesome Skills

[![skills.sh](https://skills.sh/b/patrick-fu/awesome-skills)](https://skills.sh/patrick-fu/awesome-skills)

**[中文说明](README.zh-CN.md)**

My personal collection of agent skills for coding, planning, knowledge capture,
transcription, slides, multi-agent work, and day-to-day setup.

This is not a warehouse of every Skill I could install. It is the smaller set I
actually reach for: useful enough to earn a place, compact enough to browse. 🧰

## 🚀 Install the collection

```bash
npx skills add patrick-fu/awesome-skills -g
```

Update later:

```bash
npx skills update -g
```

## 🧩 Install one Skill

```bash
npx skills add patrick-fu/awesome-skills -g -s <skill-name>
```

`frontend-harness-slides`, `parallel-goal-workflows`, and `llm-wiki-capture`
also have standalone repositories, linked from their entries below. Installing
one of them from its standalone repository in the same global scope replaces
the matching Skill; it does not create a second copy.

## ✨ Skills

### 🎨 Slides and visual delivery

#### 🎞️ [`frontend-harness-slides`](./frontend-harness-slides/README.md)

![Frontend Harness Slides showcase](./frontend-harness-slides/assets/showcase.webp)

Build HTML slide decks with a frontend harness: stable scene URLs, a registry,
a fixed stage, tests, visual checks, and verified delivery. Repeated edits stay
manageable instead of quietly breaking earlier slides.

Use it when a deck needs to look good, feel alive, and ship online, as a PDF or
static export, or in all three forms.

> 🖥️ Live demo: explore the
> [dynamic Workbench Demo](https://frontend-harness-slides-workbench.vercel.app/).
> The styles show the range; the real win is harness-backed iteration instead
> of fragile single-file HTML.

📦 Standalone repository: [`patrick-fu/frontend-harness-slides`](https://github.com/patrick-fu/frontend-harness-slides)

#### 🖌️ [`paper-ink-style`](./paper-ink-style/SKILL.md)

![Paper Ink Style showcase](./paper-ink-style/assets/showcase.webp)

My personal visual style for HTML: a paper-and-pencil canvas with rough
pencil-line cards, marker highlights, sticky notes and tape, and hand-annotated
diagrams.

Load it whenever a page, report, explainer, workbench, or deck should use this
style.

#### 🎬 [`motion-explainer`](./motion-explainer/SKILL.md)

![Motion Explainer showcase](./motion-explainer/assets/showcase.webp)

Turn concepts, code changes, or supplied material into narrated animated
explainer videos (`video.mp4`) backed by editable storyboards, progressive
reveals, word-synced captions, and built-in paper-whiteboard visuals.

Self-contained with no dependency on other skills: guides setup for Doubao
Seed-TTS 2.0 (recommended for best voice quality and cross-beat continuity),
supports an optional offline Apple Silicon MLX runtime (`Qwen3-TTS 1.7B` +
`Qwen3-ForcedAligner 0.6B`), zero-key online `edge-tts`, or supplied audio.
Matches explicit or conversation language and aligns on model, layout, story,
and language before spending synthesis or render time.

MIT covers this skill's own code and templates. Bundled LXGW WenKai Lite fonts
(SIL OFL 1.1), optional Qwen3 models (Apache-2.0), and online speech services
keep their own licenses and terms; see [`NOTICE.md`](./motion-explainer/NOTICE.md).

#### 🖍️ [`clumsy-doodle`](./clumsy-doodle/SKILL.md)

![Clumsy Doodle showcase](./clumsy-doodle/assets/showcase.webp)

Turn ideas, UI/device metaphors, or reference photos into deliberately clumsy
MS Paint doodles, toddler crayon drawings, or semi-realistic pencil sketches
without calling an image-generation model. The agent distills the subject into
a declarative JSON spec; a bundled renderer combines two orthogonal dials —
`fidelity` (`toddler` / `clumsy` / `sketch`) × `medium` (`mspaint` / `pencil` /
`crayon`) plus `color` (`full` / `accent` / `mono`) — to output crisp PNGs or
standalone HTML.

Use it for "Scribblification"-style photo redraws, reaction memes, concept
cartoons, or readable hand-drawn phone/window sketches with comedic annotations.
Self-contained with zero third-party dependencies — requires only
standard-library Python 3 (built-in pixel font for ASCII PNG labels; `--html`
supports full Unicode/CJK text and interactive seed rerolls).

### 🧠 Knowledge and memory

#### 🗂️ [`llm-wiki-capture`](./llm-wiki-capture/README.md)

![LLM Wiki Capture workflow](./llm-wiki-capture/assets/showcase.webp)

Turn reusable session lessons and external sources into a maintained LLM Wiki,
with source evidence, canonical concepts, and linked navigation. Capture,
ingest, audit an existing Wiki, or bootstrap a new one through an explicit request.

The Wiki can own a Git repository or live inside a shared context repository.
Its content rules stay local to the Wiki; commits and synchronization follow the
containing repository's protocol.

📦 Standalone repository: [`patrick-fu/llm-wiki-capture`](https://github.com/patrick-fu/llm-wiki-capture)

#### 🗞️ [`x-twitter-reader`](./x-twitter-reader/SKILL.md)

![X Twitter Reader extraction flow](./x-twitter-reader/assets/showcase.webp)

Retrieve X/Twitter posts, reply threads, long-form Articles, metadata, links,
and media before summarizing, translating, quoting, or archiving them. Source
acquisition stays faithful; downstream transformation happens afterward.

Use it when an X page requires login, exposes only a preview, or simply is not
a reliable source of the complete content.

Requires `uv` and Python 3.10+. Its pinned `twitter-cli` dependency may reuse a
local X session after approval; the Jina fallback is opt-in.

#### 🧭 [`work-context`](./work-context/SKILL.md)

![Work Context hub routing](./work-context/assets/showcase.webp)

Set up one starting repository for work across projects, agents, and harnesses.
Enter through the same project, or start from any repository and follow its local
routing to shared context. A task spanning several repositories keeps one place
for its goal, current decisions, sources, and recovery point. The context can
also contain an LLM Wiki for reusable knowledge.

The skill initializes or adjusts the environment, using the user's chosen names
and paths. It puts routing and daily rules in global and context-level
`AGENTS.md` files. Ordinary work then follows those local rules, and the skill
can retire until the setup changes. It works on its own; `git-task-workspace`
can add task code and artifact storage, and an explicit `llm-wiki-capture`
request can initialize or maintain the Wiki.

### ✍️ Communication and writing

#### 🔎 [`explain`](./explain/SKILL.md)

Re-explain a topic, walk through code or design, visualize a difficult
relationship, recover a named task, or draft PR/MR text, issue replies, and
QA notes. It follows the requested language and preserves consequential facts
and uncertainty.

Orientation, delivery, and visual guidance load only when the request needs
them. Routine implementation and its completion summary stay in their existing
workflow. Invoke `$explain` explicitly or let the model select it for a matching
request.

#### 🧹 [`deslop`](./deslop/README.md)

![Deslop editorial redline comparison](./deslop/assets/showcase.webp)

Review or rewrite Chinese, English, and mixed-language prose to remove
formulaic AI patterns while preserving facts, intent, stance, register, and the
author's voice.

Use it on existing text that sounds templated or over-produced—not as a generic
trigger for every writing task.

#### 🧼 [`clean-technical-writing`](./clean-technical-writing/SKILL.md)

![Clean Technical Writing three-rule comparison](./clean-technical-writing/assets/showcase.webp)

Keep research reports, postmortems, explanatory HTML pages, public technical
articles, and prompt descriptions neutral, direct, and single-layered across any
language.

Enforces subject-first facts without targeted phrasing, plain preconditions
without defensive hedging or jargon, and self-sufficient headings and labels
without explanatory subtitles.

### 🤖 Agent orchestration

#### 🧩 [`parallel-goal-workflows`](./parallel-goal-workflows/README.md)

![Parallel Goal Workflows overview](./parallel-goal-workflows/assets/showcase.webp)

Give each top-level goal one Goal Owner and a clean, task-local brief. The Owner
handles execution, focused helpers when useful, review, repair, verification,
and the final report without flooding the main conversation.

Use it for audits, complex research, repair loops, or any task where independent
checks matter.

📦 Standalone repository: [`patrick-fu/parallel-goal-workflows`](https://github.com/patrick-fu/parallel-goal-workflows)

#### 🎯 [`long-task-control`](./long-task-control/SKILL.md)

![Long Task Control course correction](./long-task-control/assets/showcase.webp)

Run an adversarial control loop over a long task: at each phase boundary a
Design Challenger and Drift Watchdog test ROI, scope creep, and drift against
the original intent. It preserves verified work, retires activity that no
longer serves the goal, and resumes only where new acceptance evidence appears.

Use it when a task is genuinely drifting—not merely because it is long.

#### 🧭 [`attention-frontier`](./attention-frontier/SKILL.md)

![Attention Frontier workbench preview](./attention-frontier/assets/showcase.webp)

Keep a personal follow-up workbench across parallel projects and agent
conversations. Reconcile pending decisions, reviews, and coordination against
current evidence, then order them by business priority while keeping the full
unfinished queue accessible. Explain each matter's main goal, background, and
live branches, then recommend what to do next with a short prompt ready to send
to its owning conversation.

Use it to reduce manual status checks and context recovery. The default HTML
workbench stays current; notifications briefly describe meaningful changes.
It guides the agent without requiring a particular platform or renderer, with
optional Codex App guidance.

Invoke explicitly with `$attention-frontier` in the chat designated to maintain
the workbench; scheduled continuation follows that chat's agreed task.

### 🎛️ Sessions and threads

#### ⏰ [`codex-async-followup`](./codex-async-followup/SKILL.md)

![Codex Async Follow-up wakeup timeline](./codex-async-followup/assets/showcase.webp)

Keep the main agent from spending tokens repeatedly checking work that is still
running. After dispatching a subagent or starting a background build, test, or
external job, Codex can fall into a loop of status checks with no new information.
This skill replaces those empty checks with a scheduled return to the same task.

The mechanism is small: schedule a one-time wakeup, end the turn, and continue
from the existing conversation when it fires. The wakeup prompt is just `continue`.
If the work needs more time, schedule another check; when the follow-up is no longer
needed, remove it. There is no separate checkpoint document to maintain.

The aim is to reduce wasted polling and token consumption while ensuring the main
agent comes back to finish the work. It can be invoked automatically by the model
and applies specifically to Codex App's scheduled wakeups. Local follow-ups require
the computer and app to remain running.

#### 🎛️ [`thread-controller`](./thread-controller/SKILL.md)

![Thread Controller control plane](./thread-controller/assets/showcase.webp)

Turn a top-level thread or session into a host-neutral controller across T3 Code,
Codex App, and standalone CLI harnesses: one user entry point backed by a thin
control plane. It keeps goals, authorization, owners, dependencies, waits, and
reporting cadence in the control index (or an external task ledger), routes work
across models and environments, and handles evidence verification, settling, and
handoff while workers own execution.

#### 🏷️ [`thread-naming`](./thread-naming/SKILL.md)

![Thread Naming before and after](./thread-naming/assets/showcase.webp)

Maintain concise lifecycle titles for user-visible top-level threads and
sessions across agent hosts, keeping active work, next gate, waits, checkpoints,
handoffs, and completion visible at a glance. Expressive action emojis pair with
fixed attention and closure markers so a finished turn is never mistaken for a
completed task.

### 🧑‍💻 External coding agents

![External coding agents shared protocol](./assets/coding-agents-showcase.webp)

These five coding-agent guides share one workflow: preserve the selected CLI
wrapper, discover current model and reasoning controls, monitor semantic output,
respect permissions and sandboxes, and verify diffs and tests from the host.
Each guide triggers only when its CLI is explicitly selected as the executor.

#### 🟣 [`claude-code-coding-agent`](./claude-code-coding-agent/SKILL.md)

Run Claude Code CLI as the explicitly selected external coding executor. It
preserves the supplied wrapper, discovers current options from the CLI, and
monitors long-running work through verbose streaming JSON.

#### 🟢 [`codex-coding-agent`](./codex-coding-agent/SKILL.md)

Run Codex CLI as the explicitly selected external coding executor. It uses
`codex exec --json` with an explicit read-only sandbox for review or a
workspace-write sandbox for approved implementation.

#### 🔵 [`cursor-coding-agent`](./cursor-coding-agent/SKILL.md)

Run Cursor CLI as the explicitly selected external coding executor. Because the
generic `agent` launcher can point to another product, the workflow verifies its
identity before trusting it.

#### ⚡ [`grok-coding-agent`](./grok-coding-agent/SKILL.md)

Run Grok Build CLI as the explicitly selected external coding executor. It
treats approval policy and sandbox access as separate controls and chooses the
appropriate read-only or workspace sandbox explicitly.

#### 🛰️ [`antigravity-coding-agent`](./antigravity-coding-agent/SKILL.md)

Run Google Antigravity CLI (`agy`) as the explicitly selected external coding
executor. It preserves the supplied wrapper, discovers current options from the
CLI, and monitors long-running work through semantic streaming JSON, with
account OAuth and API-key modes.

### 🧭 Thinking and planning

#### 💡 [`brainstorm`](./brainstorm/SKILL.md)

Expand an idea or open problem into a possibility map spanning genuinely
different dimensions before deciding where to go deeper.

Use it while the solution space is still open and breadth is more valuable than
an early verdict.

#### 🗺️ [`explore-and-plan`](./explore-and-plan/SKILL.md)

Turn a mostly chosen direction into an executable plan: surface blocking
decisions, map affected areas, order steps by dependency, and tie verification
to each outcome.

Use it when the direction is settled enough that an implementer should not have
to rediscover the intent.

#### 🎓 [`faster-learning-coach`](./faster-learning-coach/SKILL.md)

![Faster Learning Coach active loop](./faster-learning-coach/assets/showcase.webp)

Teach through short, active learning loops built around practice, teach-back,
and review instead of defaulting to a long explanation. Each loop adapts to the
learner's goal, current evidence, and available time.

Use it when the goal is understanding and retention, not merely receiving an
answer.

#### 🚀 [`be-ambitious`](./be-ambitious/SKILL.md)

![Be Ambitious showcase](./be-ambitious/assets/showcase.webp)

Redesign a task or plan to expert standards while preserving its original goal.
Aim for an order-of-magnitude gain or radical simplification. Test the contracts
that must hold before making cuts, and stop at the best result the evidence
supports when a real limit is reached.

Use only when explicitly invoked as `be-ambitious` or “be ambitious.” It delivers
a concrete redesign with proposed changes and a way to verify them.

Inspired by [Lauren Tan (@poteto)](https://x.com/poteto/status/2126754224843473374),
[Dan McAteer (@daniel_mac8)](https://github.com/DannyMac180/skills), and Felix Rieseberg.

### 🛠️ Engineering workflow

#### 🧪 [`tdd`](./tdd/SKILL.md)

Write and maintain tests around real requirements, covering everyday development,
bug regressions, and red-green-refactor cycles. Choose the right test level for
each change and build on the project's existing tools to check key behavior.

Use it when adding features, fixing bugs, or refining a test suite to keep useful,
reliable feedback close to the code.

#### 🔦 [`debugging`](./debugging/SKILL.md)

Trace difficult bugs and performance regressions from symptoms to root causes.
Combine reproduction, targeted instrumentation, capture analysis, and
flaky-failure investigation, then verify repairs against the original scenario.

Use it when static inspection stalls, attempted fixes fail, or runtime
evidence needs interpretation.

#### 🛠️ [`build-verifier`](./build-verifier/SKILL.md)

![Build Verifier reusable project skill](./build-verifier/assets/showcase.webp)

Turn a project's build commands, feature paths, and acceptance checks into a
reusable `verify-<app>` skill. A fresh agent can run the checks, retain results,
and keep the verification workflow in step with the project.

Use it for products that need repeated acceptance checks, keeping practical
verification knowledge beside the code for development, regressions, and handoffs.

#### 🔄 [`review-and-improve`](./review-and-improve/SKILL.md)

![Review and Improve three-lens retrospective](./review-and-improve/assets/showcase.webp)

Review agent sessions, code changes, and execution results through three
independent lenses: judgement, tooling, and counterexamples. Find concrete
improvements to workflows, checks, and instructions.

Invoke it after a complex task or when similar problems recur to turn experience
into reusable tools and guidance for future work.

#### 🔬 [`reverse-engineer`](./reverse-engineer/SKILL.md)

![Reverse Engineer three-layer workflow](./reverse-engineer/assets/showcase.webp)

Reverse-engineer shipped software in three escalating layers: native Unix
tools for fast recon, the REA CLI for structured Evidence, and Ghidra
pseudocode for function-level analysis. Zero MCP, zero hard-coded subcommands,
zero version lock-in.

Use it when source is absent.

#### 📝 [`generate-commit-message`](./generate-commit-message/SKILL.md)

Draft a concise English commit message with a sentence-case subject, no
conventional prefix, and optional bullets for the important changes.

Use it when the change is ready but the copy-ready commit message is not.

#### 🗂️ [`git-task-workspace`](./git-task-workspace/SKILL.md)

![Git Task Workspace layout](./git-task-workspace/assets/showcase.webp)

Set up a shared source pool and a workspace directory for each task. Start with
the repositories needed now and add linked worktrees as dependencies emerge.
The same task directory holds downloaded packages, screenshots, recordings,
research, and E2E evidence across sessions, until the task is cleaned up.

The skill initializes or adjusts the layout and writes daily operations into
global, source, and workspace `AGENTS.md` files: create, expand, recover, preserve,
and clean up. Names and paths follow the user's choices. Durable context can
stay in an existing issue or notes area, or in a `work-context` environment;
workspace artifacts remain local, normally outside Git.

### 🏠 Personal setup

#### 🔄 [`home-config-sync`](./home-config-sync/SKILL.md)

![Home Config Sync bare-repo guardrails](./home-config-sync/assets/showcase.webp)

Maintain a personal `~/.dotfiles` bare-repository workflow: first-time setup,
new-machine deployment, safe pulls and merges, and pushes. Its work tree is the
whole home directory, so the guardrails are part of the feature.

Use it when dotfiles should be versioned without letting a convenience script
treat the home directory casually.

#### 🗂️ [`local-file-organizer`](./local-file-organizer/SKILL.md)

![Local File Organizer reversible ledger](./local-file-organizer/assets/showcase.webp)

Inventory cluttered directories file by file, classify content by its real use,
and build a reversible ledger before moving, renaming, or deduplicating anything.

Use it when a directory needs a safe, explainable reorganization rather than a
blind cleanup.

### 🎧 Audio and media

#### 🎙️ [`audio-transcription`](./audio-transcription/SKILL.md)

![Audio Transcription offline dual-engine workflow](./audio-transcription/assets/showcase.webp)

Transcribe local audio and video files with two independent local engines:
Qwen3-ASR for speech recognition and MOSS for diarized transcription. The
default flow is fully offline, keeps each model's result separate for
cross-checking, and never uploads your media.

Requires macOS on Apple Silicon (arm64). First use downloads pinned, versioned
models into an app-managed runtime; transcription itself makes no network
calls. An optional Doubao (Volcengine) worker transcribes through the cloud,
but only after you explicitly ask for online or upload-based transcription,
and it uploads a converted copy of the media.

Use it when you explicitly ask an agent to transcribe or extract a transcript
from a local audio or video file. When the agent reports `SETUP_REQUIRED`,
approve the one-time local runtime setup yourself.

MIT covers this skill's own code. Third-party models and the Doubao API keep
their own licenses and terms; see [`NOTICE.md`](./audio-transcription/NOTICE.md).

## 📄 License

MIT. See [`LICENSE`](./LICENSE). A nested `LICENSE` or third-party notice takes
precedence for the files it covers.
