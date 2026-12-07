# Practice

Each entry exists because a real deliverable got corrected; each states the
target behaviour directly.

1. **One accent, placed.** At most one highlight per card, three per section,
   one focal accent per screen — on the phrase that carries the verdict.
2. **Expand on click.** The whole card toggles (`aria-expanded`); a second
   click closes it; hover leaves layout untouched.
3. **One problem, one card — never nested.** Related facts and their
   explanation live together in one `.pvl-card`. Because the card already
   carries a hand-drawn border, divide internal regions with whitespace, thin
   or dashed rules, or a soft tinted band rather than nesting cards inside
   cards.
4. **Edit, then layer.** Merge duplicates, compress sentences, draw relations;
   then put genuinely secondary material behind a fold (`.pvl-fold`), an
   expand, or the density toggle — and keep it clean when opened.
5. **Real constraints, stated once.** Conditions and impact, in plain words.
6. **Meaningful objects and stamps only.** Attach emoji to real nodes, roles,
   files, tools, and incidents (headings and stamps may carry one); reserve
   `.pvl-badge` for semantic status stamps and omit fake `"LIVE"` dots or
   meaningless decorative pills.
7. **Type floors and aligned numerals.** Continuous reading >= 14px; mono
   labels >= 10.5px; scan surfaces and in-device rows declare
   `<html data-dense="true">` for 10.5–13px sans, and gain weight rather than
   lose size when they must carry weight. Enable
   `font-variant-numeric: tabular-nums` on all numeric metrics.
8. **390px holds.** Grids collapse to one column, tables scroll inside their
   card, notes stay inside the canvas, and `.pvl-camera` resets cleanly to
   identity.
9. **Pencil ink, paper shadows.** Ink `#2a2a2a` (paper `#202723`); shadows stay
   small hard offsets or soft paper lifts; colour stays inside the semantic
   kit.
10. **Display and reading roles.** Use HanziPen SC for titles and takeaways
    and LXGW WenKai for body and annotations. Use system sans inside device
    frames and on dense scan surfaces, and mono for precise objects.
11. **Motion reveals argument state.** When explaining state shifts, causal
    flow, or before/after deltas, prefer in-place motion over walls of static
    3-column boxes — load [motion/css-beats.md](motion/css-beats.md) for
    zero-JS CSS beats or
    [motion/interactive-stage.md](motion/interactive-stage.md) for a stateless
    `seek(t)` stage. Enter from `scale(.95)` (never `scale(0)`), declare
    transitioned properties explicitly (never `transition: all` or idle bobbing
    loops), keep ordinary reading pages zero-JS, and stay strictly inside the
    paper-ink whiteboard hand (no dark neon, glassmorphism, or SVG Gooey).
12. **White first.** True white is the default canvas; paper and dot arrive
    with the content that asks for them.
13. **Hand-made marks, never decorative chrome.** Place two or more hand-made
    marks on the page (scribble, tape, sticky note, rough card, band highlight,
    pencil annotation), one of them on the first screen. Omit reflexive
    `ALL CAPS` kickers above headings—keep `.pvl-kicker` strictly for real page
    metadata.
14. **Dials set once, kept.** Set the options the content signals justify
    (`03-composition.md`) and hold them for the whole page; pages with
    different dials still read as the same hand.
15. **Pencil lines frame asides.** Rough cards, stamps, notes and dashed folds
    carry the framing role without stacking bordered containers inside one
    another.
