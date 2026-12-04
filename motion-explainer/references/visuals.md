# Visual Direction & Style Purity

Design every frame so the viewer *sees the causal mechanism move* instead of
scanning boxed slides. The default house visual language is the **Paper-Ink
Engineering Stage**—a bright, tactile, human-annotated stage powered by bespoke
compositions and deterministic motion. It is independent of the bundled fixed
layout template (`assets/player.html` is only the zero-config layout fallback,
not the limit of the visual style).

## Default House Visual System: Paper-Ink Engineering Stage

Use this system by default whenever the user has not requested another style.
State the chosen paper surface dial and any embedded UI/code slice treatment in
the pre-build confirmation snapshot.

### One Hand, Three Paper Surfaces

Pick the canvas dial per video (or per scene arc) to fit pacing and reading
comfort:

| Surface dial | Best fit | Canvas tokens |
| --- | --- | --- |
| **Warm paper** *(default)* | Multi-scene mechanism explainers, system design, technical principles | Paper `#f8f7f2`, primary ink `#202723` |
| **Dotted paper** | Step-by-step walkthroughs, state evolution, annotated sketches | Paper `#f8f7f2` + 24 px dot grid (`#20272312`), primary ink `#202723` |
| **True white** | Short punchy explainers, bold verdicts, high-contrast comparisons | White `#ffffff`, primary ink `#2a2a2a` |

### Real UI & Code Slices Inside Paper

Explaining developer tools, agent loops, APIs, CLI output, or code architecture
does **not** mean switching to a full-screen dark canvas:

- Keep the outer stage bright and human-annotated so viewers read structure and
  cause-and-effect effortlessly on desktop, mobile, or embedded players.
- Render actual terminal snippets, logs, code editors, or real app UI as
  **localized dark or system-UI slices** (for example `#1e2328` code panels or
  crisp device frames) embedded on the paper stage, with ink arrows, marker
  highlights, and handwritten callouts explaining them from the outside.

### Ink, Semantic Color & Focal Discipline

- **Pencil-line craft**: primary ink in three alpha tiers (`85% / 40% / 15%`),
  `1.5–2 px` strokes, subtle hard-offset (`3–5 px`) or soft paper-lift shadows.
  Never add dark neon glows, glassmorphism, or muddy dark scrims on paper
  stages.
- **One primary focus at a time**: color acts as a semantic label in the
  argument, never as decoration:
  - **Highlighter yellow (`#ffe066`)**: active focus and the phrase carrying
    the verdict.
  - **Pen blue (`#1769c2`)**: data flow, control paths, and active connectors.
  - **Green (`#2b8a3e`)**: verified pass, healthy state, or cache hit.
  - **Red (`#e03131`)**: reserved strictly for real errors, blocks, drops, or
    risks.

### Three-Voice Offline Typography

Headless rendering blocks all network traffic; use offline fonts only:

- **Handwritten reading voice** (`"HanziPen SC", "Hannotate SC",
  "Motion Hand", "Kaiti SC", "PingFang SC", sans-serif`): uses macOS
  `HanziPen SC` / `Hannotate SC` first for natural pen-on-paper mixed CJK/Latin
  lettering, falling back cleanly to bundled `LXGW WenKai Lite` (`Motion Hand`,
  inlined via `/* motion-explainer-fonts */`, SIL OFL 1.1) on Linux/Windows or
  hosts without system handwriting fonts. Use for verdict titles, hand-annotated
  callouts, diagram labels, and word-synced captions.
- **Monospace precision voice** (`SF Mono`, `SFMono-Regular`, `Consolas` with
  `font-variant-numeric: tabular-nums`): code, file paths, versions, logs, and
  rolling numeric metrics.
- **Neutral system sans** (`PingFang SC`, `SF Pro`, `Helvetica Neue`): only
  inside realistic embedded device/UI slices or dense scan rows.
- Verify glyph coverage in rendered frames whenever using scripts outside
  bundled Latin + CJK subsets.

### Tactile Marks, Semantic Objects & Paper-Ink Motion

- **Purposeful hand-made marks**: highlighter sweeps, dashed connectors, rough
  or clean cards, masking tape, sticky-note asides, and semantic emoji bound to
  concrete actors (`📨 Request`, `📦 Cache`, `🗄️ Database`, `🔒 Lock`). When a
  metaphor benefits from a transparent hand-drawn character or doodle, make the
  character participate in the scene's action (pointing, blocking, pulling
  cables)—never stamp it mechanically as a corner watermark.
- **Paper-ink motion execution**: author motion natively in HTML, SVG, Canvas,
  and CSS (see [Motion Inspiration](motion/choreography.md) for optional ideas).
  Keep every motion inside the paper-and-ink material world—ink beams, clean
  paper clips, tactile springs, Magic Move spatial handoffs—never glowing cyber beams or
  SVG Gooey on technical diagrams.

## Opt-in Alternative Visual Systems

Switch away from the default Paper-Ink Engineering Stage **only** when the user
explicitly asks for another aesthetic, or when the video's subject is
predominantly a real dark-mode product/terminal walkthrough. State the reason
explicitly in the pre-build confirmation snapshot:

| Alternative system *(opt-in)* | When to switch | Core palette & surface cues |
| --- | --- | --- |
| **Swiss editorial typography** | User asks for crisp editorial minimalism, essays, or brand positioning | High-contrast grid (crisp off-white or pure black), bold grotesque/editorial display type, one decisive accent color, generous negative space |
| **Warm science / editorial illustration** | Physics, math, biology, or spatial metaphors requesting illustrated plates | Soft cream/sand canvas, muted cobalt/terracotta/sage tones, organic curves, measured physical diagrams |
| **Dark UI slice** | User explicitly requests dark mode, or the entire piece zooms through real dark IDE/terminal/observability UI | Charcoal/slate canvas (`#0d1117` / `#111418`), `1px` hairlines, crisp monospace + sans, selective semantic accent (cyan/amber/emerald), cropped UI/trace surfaces |

## Universal Purity Guardrails

These guardrails apply across both the default Paper-Ink Engineering Stage and
any opt-in alternative:

- **One idea per scene, low text density**: never pack multi-sentence cards
  onto the stage. Write verdict or question headlines, show geometry and short
  labels, and let narration carry the explanation.
- **Frame purity & numeric discipline**: open straight on the headline or
  mechanism—omit reflexive `ALL CAPS` eyebrow kickers, non-interactive
  decorative pills, nested cards-inside-cards, decorative `01/02` prefixes when
  sequence is not real, and fake `"LIVE"` badges. Render numbers with
  `font-variant-numeric: tabular-nums` instead of adding a third font family.
- **Direct contrast over imagery**: never fall back to generic AI purple glows.
  Over full-bleed visuals or illustrations, reserve clean negative space that
  meets contrast directly instead of covering the frame in a muddy dark scrim.

## Entity-Color & Symbol Contract

Assign each recurring actor, module, or state an accent and a semantic symbol
before staging the scenes. Reuse those bindings across the video. Keep an
entity recognizable through camera moves, handoffs, and translated labels.

## Negative-Space Brand Mark Discipline

Place optional brand marks in available negative space. Move or hide them on
dense frames and inspect transitions for collisions with diagrams and captions.

## Watching & Listening Self-Check

Before delivery, inspect real frames extracted from `video.mp4` at normal
viewing size (not just `audit()`):

1. Does the frame honor the chosen visual direction (default Paper-Ink
   Engineering Stage unless opted out), with each scene staged around its
   causal mechanism instead of repeating uniform equal-width boxes?
2. Is the current question or takeaway readable in one glance with low text
   density?
3. Do visual transitions, camera moves, and keyword accents land cleanly on the
   spoken words?
4. Do all fonts render cleanly offline, and do visual elements stay clear of
   the caption safe zone?
5. Does reverse seeking restore the exact earlier frame state?
6. Is narration loudness balanced, pacing natural, and free of clipped words or
   jarring cross-beat shifts?
7. Do English brand and model names such as Claude, T3 Code, and Codex sound
   right in context? Check acronyms and CJK polyphones too, such as 重 in
   重新 (chóng) and 重要 (zhòng). Revise the
   [pronunciation map](storyboard.md#pronunciation-map) and listen to the
   affected beats again.
