---
name: clumsy-doodle
description: >-
  Draw procedural MS Paint, toddler-crayon, and pencil-sketch doodles without
  an image model — clumsy illustrations, transparent character stickers, memes,
  photo-to-doodle redraws, or hand-drawn UI sketches (小孩丑画风, 手残涂鸦,
  铅笔速写, Scribblification) as PNG, static SVG, HTML, or embeddable JS.
---

# Clumsy Doodle

Draw deliberately shaky MS Paint doodles, wax crayon scenes, and graphite
sketches from layered JSON using Python 3 and its standard library. Read
[the DSL reference](references/dsl.md) for drawing operations, typography,
and integration recipes. Use [the photo guide](references/photo-to-doodle.md)
when redrawing a reference image.

## Choose a style

| Dial | Values | Controls |
|---|---|---|
| `fidelity` | `toddler`, `clumsy` (default), `sketch` | Abstraction and stroke precision |
| `medium` | `mspaint` (default), `pencil`, `crayon` | Brush texture and paper |
| `color` | `full` (default), `accent`, `mono` | Color throughout, color only on ops with `accent: true`, or grayscale |

Use the default style for punchy character reactions. Try `crayon` for warm,
grainy scenes, `neat-rough` for recognizable transparent stickers, or
`pencil-sketch` for readable UI and device sketches. Lower `jitterScale` on
device frames and raise it on surrounding characters for comedic contrast.

## Compose and render

1. Size the logical canvas for the composition: `500×500` works well for a
   single character or transparent sticker, while multi-panel banners or wide
   diagrams should set larger logical `width`/`height` (for example `1000×420`)
   rather than shrinking text into a tiny canvas. Default `scale: 2` performs
   **true supersampled rasterization** (strokes and fonts render natively at
   `scale×`, producing a crisp `1000×1000` PNG from `500×500`), and the browser
   Canvas runtime automatically renders at `max(scale, devicePixelRatio)`. Set
   `"pixelated": true` (`--pixelated`) only when retro blocky pixel art is
   explicitly wanted.
2. Draw concrete scenes, actions, and visual metaphors instead of cramming
   prose into PPT-like boxes. Layer background and shadows, opaque `solid*`
   bases, scribble fills or hatching, outlines, and finally facial features and
   labels. For a sticker, use `bg: "transparent"` or `--transparent` to
   preserve opaque whites in eyes, hats, or shirts. Give the character a pose
   or prop tied to the content.
3. Set `fontSize` in logical pixels (keep readable labels `>= 14–16px`; avoid
   tiny sub-12px text inside small canvases). Labels default to `24` and
   bubbles to `20`. Sketch text under 18px uses bundled WenKai Lite. Larger
   sketch text and the clumsy, toddler, and crayon defaults use HanziPen SC W5.
   Set `role: "title"` or `role: "body"` to choose the face regardless of size.
   The DSL reference covers overrides and platform fallbacks.
4. For a set of figures, render two distinct compositions first. Keep the
   chosen brush and palette across the set and let each scene's action guide
   its layout. For large batches (`> 8` figures), split into parallel groups of
   6–8 and verify each figure at target canvas size rather than generating
   dozens in one pass.
5. Inspect at the actual display size. Check legibility, recognizable
   silhouettes, and opaque interiors on transparent stickers. For a photo
   redraw, compare the source and output side by side.

Run the script by absolute path from your working directory (avoid `cd` into the
installed skill directory):

```bash
SKILL_DIR=/path/to/clumsy-doodle
# PNG
python3 "$SKILL_DIR/scripts/render_doodle.py" spec.json -o doodle.png

# Transparent sticker
python3 "$SKILL_DIR/scripts/render_doodle.py" "$SKILL_DIR/assets/examples/chef-sticker-transparent.json" --transparent -o sticker.png

# Standalone HTML canvas with seed reroll and PNG download
python3 "$SKILL_DIR/scripts/render_doodle.py" spec.json --html doodle.html

# Declarative embed using a shared runtime
python3 "$SKILL_DIR/scripts/render_doodle.py" --runtime-js clumsy-doodle-runtime.js
python3 "$SKILL_DIR/scripts/render_doodle.py" spec.json --embed doodle.html --declarative --no-runtime
```

For static hosts, embed transparent PNG artwork in SVG or HTML and use the
host layout for complex diagrams. For motion explainers, keep labels still
and animate the elements that communicate movement, such as steam or flow
arrows. See the [delivery recipes](references/dsl.md#delivery-recipes) for
static SVG and shared Canvas integration.

Runnable examples include the [bilingual agent loop](assets/examples/agent-loop-zh.json),
[pencil phone sketch](assets/examples/phone-alert-sketch.json), and
[transparent chef sticker](assets/examples/chef-sticker-transparent.json).
