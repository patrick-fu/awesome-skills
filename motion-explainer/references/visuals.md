# Visual Direction & Style Purity

Design every frame so the viewer *sees the causal mechanism move* instead of
scanning boxed slides. Pick the visual system that fits the subject and user
taste and enforce offline style purity.

## Choose a Visual System for the Subject

Treat visual direction as a deliberate first decision—paper-and-ink whiteboard
is only the built-in zero-config fallback, never a mandatory default. State the
selected system in the pre-build confirmation snapshot:

| Visual system | Best fit | Core palette & surface cues |
| --- | --- | --- |
| **Dark UI slice** | Developer tools, agent loops, APIs, terminal/code architecture | Charcoal/slate canvas (`#0d1117` / `#111418`), `1px` hairlines, crisp monospace + sans, selective glowing semantic accent (cyan/amber/emerald), cropped UI/trace surfaces |
| **Swiss editorial typography** | Principles, tradeoffs, mental models, essays, positioning | High-contrast grid (crisp off-white or black), bold grotesque/editorial display type, one decisive accent color, generous negative space |
| **Warm science / editorial illustration** | Physics, math, distributed systems, biology, spatial reasoning | Soft cream/sand canvas, muted cobalt/terracotta/sage tones, organic curves, physical metaphors and measured diagrams |
| **Paper & ink whiteboard** *(fallback)* | Quick concept sketches, analogies, teaching walkthroughs | Paper `#f8f7f2` + 24 px dot grid (`#20272312`), ink `#202723`, highlighter `#ffe066`, path blue `#1769c2`, rough borders, tape strips, sparse semantic stickers |

## Offline Rendering & Anti-Slop Purity

These guardrails apply across every visual system:

- **One primary focus at a time**: keep accent colors purposeful; reserve red
  for real errors, drops, or risks.
- **One idea per scene, low text density**: never pack multi-sentence cards
  onto the stage. Show objects, geometry, and short labels; let narration carry
  the explanation.
- **Offline fonts only**: headless rendering blocks all network traffic. Either
  inline `/* motion-explainer-fonts */` (bundled `LXGW WenKai Lite` Latin + CJK
  subsets, SIL OFL 1.1) or use verified local system fonts (`PingFang SC`,
  `SF Pro`, `SF Mono`, `Helvetica Neue`, `Georgia`, etc.) and verify glyph
  coverage in rendered frames.
- **Frame purity & numeric discipline**: open straight on the headline or
  mechanism—omit reflexive `ALL CAPS` eyebrow kickers, non-interactive
  decorative pills, nested cards-inside-cards, decorative `01/02` prefixes when
  sequence is not real, and fake `"LIVE"` badges. Render numbers with
  `font-variant-numeric: tabular-nums` instead of adding a third font family.
- **Intentional palette & image negative space**: never default reflexively to
  off-topic beige or generic AI purple. Over full-bleed visuals or
  illustrations, reserve clean negative space that meets contrast directly
  instead of covering the frame in a muddy dark scrim.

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

1. Does the visual system fit the subject, and does every scene match its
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
