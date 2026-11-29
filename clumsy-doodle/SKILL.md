---
name: clumsy-doodle
description: >-
  Zero-dependency procedural MS Paint, toddler-crayon, and pencil-sketch doodle
  renderer (no image model). Trigger when explicitly requested for clumsy
  illustrations, transparent character stickers, memes, photo-to-doodle
  redraws, or hand-drawn UI sketches (小孩丑画风, 手残涂鸦, 铅笔速写,
  Scribblification) as PNG, static SVG embeds, HTML, or embeddable JS.
disable-model-invocation: true
---

# Clumsy Doodle

Generate deliberately clumsy MS Paint doodles, transparent character stickers,
toddler crayon drawings, and semi-realistic hand-drawn pencil sketches
**without calling any image-generation model** and **without external
packages**. The LLM provides semantic understanding and geometry in a
declarative JSON spec; `scripts/render_doodle.py` (pure Python 3 standard
library) renders jagged pixels, shaky mouse lines, overflowing scribble fills,
dry wax-crayon textures, or tapered graphite pencil cross-hatching.

## Orthogonal Dials (+ Shortcut Presets)

Mix two main dials and an optional color switch to cover everything from 2-year-old
chaos to readable hand-drawn UI/device mockups:

| Dial | Values | Controls |
|---|---|---|
| `--fidelity` | `toddler` · `clumsy` (default) · `sketch` | Abstraction, jitter/slop, and canvas precision (`240px` pixelated vs `440px` clean sketch) |
| `--medium` | `mspaint` (default) · `pencil` · `crayon` | Brush texture & paper (hard white pixels, graphite paper + hatching, warm grainy wax crayon) |
| `--color` | `full` (default) · `accent` · `mono` | Full color, monochrome graphite + `accent: true` highlights only, or pure grayscale |

Rule of thumb for dialing & mixing mediums by content:
- **UI / structural diagrams / readable text**: Default to `--fidelity sketch --medium pencil` (e.g. `440×340` with `roundRect`, `solidRoundRect`, and `hatchRect`). Give surrounding characters or joke callouts `jitterScale: 1.8` for mixed-precision comedic contrast.
- **Moody / comic scenes**: Use `crayon` (`--medium crayon`) for warm, grainy, playful scene sketches.
- **Punchy character reactions / memes / portraits / pets**: Use `clumsy + mspaint` (default) or `toddler` for maximum naive charm.
- **Embedded transparent character stickers**: Use `preset: "neat-rough"` + `medium: "mspaint"` + `bg: "transparent"` on a `180–260px` internal grid (`25–45 ops`) so the figure stays unmistakable while keeping authentic MS Paint jagged pixel soul.
- **Mix styles across a document by content role** when appropriate (e.g., pencil for architecture, crayon for pain-point comics, MS Paint for character reactions) instead of forcing every figure into one narrow look.

Shortcut `--preset` names remain supported: `clumsy`, `messy`, `crayon`,
`cursed`, `neat-rough`, `pencil-sketch` (`sketch + pencil + accent`).

## Sticker Mode, Anti-Templating & Delivery Platforms

When combining doodles with structured diagrams, technical docs, slides, or
explainer videos:

1. **Separate structure from comedy — and never treat characters as corner badges**:
   - Keep multi-column architecture, arrows, and Chinese/Unicode labels in clean
     static HTML/SVG layout, and reserve `clumsy-doodle` for focused character
     or prop art.
   - **Characters MUST participate in the scene's action/narrative** (pointing,
     pulling cables, holding props, blocking a wall, reacting to a chart).
     **NEVER** stamp a tiny transparent character mechanically into the
     top-right corner of every card like a repetitive watermark.
   - **Shared visual grammar ≠ cloned layout template**: Across a multi-figure
     article or handbook, keep brush texture and palette cohesive, but **design
     every figure's composition from scratch for its specific content**.
2. **Use native transparency — never strip white pixels**:
   - Set `"bg": "transparent"` (or pass `--transparent`). Both RGBA8 PNG and
     HTML5 Canvas preserve interior pure `#ffffff` (eye whites, chef hats,
     shirts, pillows, speech bubbles) 100% opaque.
   - Never hack global white-removal (`r > 246 && g > 246 && b > 246`), which
     punches transparent holes inside characters.
3. **Character canvas floor & opaque base layering**:
   - Keep character sticker internal grids at **`180–260px`** (shrink visually
     with CSS/SVG `width` + `image-rendering: pixelated`). Tiny grids (`~110px`)
     magnify absolute pixel jitter and collapse faces into noise.
   - Author **`25–45 ops`** per character with clear silhouette, asymmetric eyes,
     hands/posture, and one unmistakable prop.
   - Lay opaque bases first (`solidEllipse`, `solidPoly`, `solidRoundRect`),
     then layer jagged `fill*` coloring and shaky outlines on top so facial
     features never look muddy.
4. **Pick the right delivery path for the host platform**:
   - **No-JS static platforms (Confluence, Markdown, static SVG attachments)**:
     Render transparent stickers as RGBA8 PNG (`--transparent -o sticker.png`)
     and embed them inside an outer static SVG/HTML diagram (`<image>` with
     `image-rendering: pixelated`) while the outer SVG renders crisp CJK text,
     arrows, and cards. See `references/dsl.md` for the complete SVG + CJK
     recipe.
   - **Interactive HTML pages / embeds**: Use `--embed` / `--embed --declarative`
     with a single shared `--runtime-js` (`window.ClumsyDoodle`, ~18.6 KB)
     instead of hand-coding custom canvas renderers inside every HTML file.
   - **Narrated video / motion explainers**: Export static transparent PNG
     characters and doodle sticky-note cards (letting spoken narration stay
     plain/conversational while doodle note cards hold exact specs); drive
     camera moves, pacing, and captions from the external video timeline.
   - **Icon / small-target exploration**: Always inspect both the large draft
     and the actual rendered target pixel size so fine details and grid/ruler
     accents don't collapse when scaled down.

## Workflows

### 1. Text / Concept / Sticker / Multi-Figure Set
1. Pick the right mode:
   - Standalone comedic doodle: `clumsy + mspaint` (`240×240`, 15–35 `ops`).
   - Transparent character sticker for a card/article/SVG: `neat-rough + mspaint`
     with `"bg": "transparent"` (`180–260px`, 25–45 `ops`, see
     `assets/examples/chef-sticker-transparent.json`).
   - Readable UI/device sketch: `sketch + pencil + accent` (`440×340`, 35–80 `ops`).
2. Author the JSON spec following `references/dsl.md`, layering back-to-front:
   **shadows/background → solid bases (`solid*`) → scribble fills/hatching → outlines → eyes/labels/accents**.
3. **Benchmark-first workflow for multi-figure sets (≥3 illustrations)**:
   - When the user wants to explore style direction first, render **the same
     subject in 2–4 distinct styles** side-by-side so they can pick the vibe.
   - Before batch-producing a full set, render and preview **at least 2
     benchmark samples with distinct compositions** (e.g., 1 process/structure
     diagram + 1 contrast/reaction comic) so the user confirms both style AND
     non-templated layout variety.
   - **Persist approved benchmark assets** (JSON spec, rendered PNG, and
     composite preview) in a stable task directory before fanning out parallel
     workers so every branch references the exact same proportions, stroke
     weights, and palette instead of drifting from text-only descriptions.
4. Render with `scripts/render_doodle.py` and visually inspect the actual output
   at target display width before delivering.

### 2. Photo to Doodle (Multimodal Vision + Procedural Brush)
1. Read `references/photo-to-doodle.md` first.
2. Inspect the photo and extract **4–6 unmistakable identity anchors** (glasses,
   hair silhouette, fur patches, outfit color, iconic prop/background) plus an
   optional kid-style naive embellishment.
3. Translate anchors into a layered JSON spec (`clumsy + mspaint` for viral
   "Scribblification" contrast, or `sketch + pencil` for a cleaner hand-drawn
   portrait sketch).
4. Render, inspect side-by-side against the source photo, and iterate 1–2 rounds
   until recognizability and comedic contrast land.

## Critique & Tuning Guardrails (Never Over-Correct Away from the Soul)

- **User says "too ugly / too abstract / unrecognizable" (`过丑 / 看不出人样 / 太抽象`)**:
  - **NEVER** abandon `mspaint` to switch to clean smooth vector `<svg>`
    illustrations or an image-generation model — that over-corrects and kills
    the skill's soul.
  - **DO**: Stay on `medium: "mspaint"`, raise the internal grid to
    **`200–260px`**, shift to `preset: "neat-rough"` (preserves jagged pixels
    and playful slop without scrambling anatomy), lay opaque `solidEllipse` /
    `solidPoly` bases under white/skin areas, and complete `25–45 ops` of clear
    anatomy, recognizable human/robot silhouettes, eyes, and props.
- **User says "repetitive / templated / corner stamp" (`千篇一律 / 套模板 / 全贴右上角`)**:
  - **DO**: Keep the approved stroke/palette, throw away the repeated layout
    skeleton, and redesign each figure's spatial structure around its specific
    story with characters actively interacting inside the scene.
- **User says "too messy / too much animation" (`太乱 / 动太多`)**:
  - **NEVER** animate the doodle with rapid seed-reroll "line boil" timers
    (`setInterval`), auto-cycling multi-scene hard cuts, or **idle bobbing /
    breathing loops on static text bubbles or badges**.
  - **DO**: Keep the doodle canvas, speech bubbles, and static icons **100%
    static**; limit slow CSS/SMIL micro-motion (`4s–7s`) strictly to 1–2
    peripheral elements expressing real flow or physical motion (dashed flow
    arrows, rising steam/smoke, floating `Zzz`, path draw).

## Rendering CLI (Zero Third-Party Dependencies)

Requires only `python3` (standard library: `zlib`, `struct`, `json`, `math`, `html`).
Positional `spec.json` and `-o out.png` are preferred; `--spec` / `--in` and
`--out` aliases are also accepted.

```bash
# Default comedic MS Paint PNG (4x nearest-neighbor -> 960x960 RGB)
python3 scripts/render_doodle.py spec.json -o out.png

# Transparent MS Paint character sticker (RGBA8 PNG, preserves interior white)
python3 scripts/render_doodle.py spec.json -o sticker.png --preset neat-rough --transparent

# Semi-realistic pencil sketch with single-color accents
python3 scripts/render_doodle.py spec.json -o out.png --fidelity sketch --medium pencil --color accent

# Standalone interactive HTML canvas (full Unicode/CJK text + reroll + PNG download)
python3 scripts/render_doodle.py spec.json -o out.png --html out.html

# Chromeless embeddable HTML snippet (immediate render or declarative mountAll)
python3 scripts/render_doodle.py spec.json --transparent --embed sticker.html --canvas-id chefCanvas
python3 scripts/render_doodle.py spec.json --transparent --embed sticker.html --declarative --no-runtime --canvas-id chefCanvas

# Export reusable JS runtime once for multi-sticker pages (window.ClumsyDoodle, ~18.6 KB)
python3 scripts/render_doodle.py --runtime-js clumsy-doodle-runtime.js
```

Note on text labels:
- PNG mode uses a built-in zero-dependency 5×7 pixel bitmap font for ASCII
  English, numbers, and punctuation (`LOOP!!`, `ERR 500`, `IT'S FINE`).
- For Chinese/Unicode text inside drawings, either emit `--html` / `--embed`
  (native browser Canvas renders CJK cleanly) or keep the PNG sticker text-free
  / minimal-word and let the outer HTML/SVG layer render CJK labels.

## Self-Check Before Delivering

- **Readability at real size**: Can you recognize the subject, facial expression,
  props, and text in under 1 second at the **actual rendered container width**
  (including **`390px` mobile width** for articles/docs and target pixel size for
  icons)? Keep in-canvas text to 2–6 short words and move longer prose outside.
- **Soul preserved**: For MS Paint requests, do jagged pixels, slight asymmetry,
  and playful hand-drawn charm remain visible (not over-smoothed into clean SVG)?
- **Non-templated composition**: In a multi-figure set, does each figure have a
  distinct layout with characters acting inside the scene (not corner stamps)?
- **Transparency integrity**: On transparent stickers, are outer corners `alpha=0`
  while interior white areas (eyes, hats, shirts, bubbles) remain `alpha=255`?
- **Visual verification**: Did you inspect the actual rendered PNG/SVG/HTML
  output before showing it to the user?

## Where Things Live

- `scripts/render_doodle.py` — self-contained Python 3 stdlib PNG (RGB8/RGBA8),
  HTML, chromeless `--embed` (`--declarative`), and `--runtime-js` renderer.
- `references/dsl.md` — full JSON schema, 16 drawing ops, dials, and delivery
  recipes (static SVG + RGBA PNG, multi-canvas HTML, mixed-precision UI).
- `references/photo-to-doodle.md` — multimodal anchor distillation and critique loop.
- `assets/examples/` — runnable JSON specimens (`sam-helicopter.json`,
  `db-on-fire.json`, `toddler-cat.json`, `agent-loop-zh.json`,
  `phone-alert-sketch.json`, `chef-sticker-transparent.json`),
  `assets/showcase.webp`, and `assets/showcase.zh-CN.webp`.
