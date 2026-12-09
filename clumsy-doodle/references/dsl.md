# Clumsy Doodle JSON DSL

Every doodle is a plain JSON object rendered by `scripts/render_doodle.py` into
a crisp PNG (RGB8 or RGBA8), a standalone interactive HTML5 Canvas, a chromeless
`--embed` snippet (imperative or `--declarative`), or via the reusable
`--runtime-js` browser library (`window.ClumsyDoodle`).

CLI shorthand: positional `spec.json` and `-o out.png` are standard; `--spec` /
`--in` (for `spec`) and `--out` (for `-o`) are also accepted as aliases.

## Top-Level Fields

```json
{
  "width": 500,
  "height": 500,
  "scale": 2,
  "preset": "neat-rough",
  "medium": "mspaint",
  "bg": "transparent",
  "seed": 42,
  "ops": []
}
```

- `width` and `height` set the logical canvas in pixels and each default to
  `500` at every fidelity. Use `500×500` for single stickers/characters, and
  raise `width`/`height` directly (e.g. `1000×420` or `1200×640`) for wide
  banners or multi-part scenes so logical `fontSize` stays `>= 14–16px`.
- `scale` sets the integer supersampling factor for CLI PNG output, the HTML
  download button, and the minimum browser Canvas backing scale. It defaults to
  `2`, rendering strokes and fonts natively at `1000×1000` from a `500×500`
  canvas (use `scale: 3` for extra-crisp Retina/print output). Browser Canvas
  uses `min(4, max(scale, ceil(devicePixelRatio)))` automatically.
- `pixelated`: optional boolean (default `false`; CLI `--pixelated`). When
  `true`, renders at 1× logical pixels and uses nearest-neighbor upscaling plus
  CSS `image-rendering: pixelated` for intentional retro pixel art.
- `fidelity`: `"toddler"` | `"clumsy"` (default) | `"sketch"`.
- `medium`: `"mspaint"` (default) | `"pencil"` | `"crayon"`.
- `color`: `"full"` (default) | `"accent"` (grayscale except ops with `"accent": true`) | `"mono"` (pure grayscale).
- `preset`: optional shortcut (`"clumsy"`, `"messy"`, `"crayon"`, `"cursed"`, `"neat-rough"`, `"pencil-sketch"`). Explicit `fidelity` / `medium` / `color` override preset values.
- `seed`: deterministic integer PRNG seed.
- `bg`: optional background hex override, or `"transparent"` (alias: `"transparent": true`) for RGBA8 PNG / transparent Canvas stickers that keep interior `#ffffff` 100% solid opaque.
- Optional fine-tuning overrides: top-level `jitter`, `slop`, `spacing`, `wobble`, `overshoot`, `step`.

## Per-Op Common Modifiers

Any drawing op accepts:
- `color`: hex (`#rrggbb`, `#rgb`) or basic color name.
- `accent`: `true` keeps this op in vivid color when `color: "accent"` is active.
- `alpha`: `0.0–1.0` opacity blending (especially nice for `pencil` shading and `solid*` card tints).
- `jitterScale`: local jitter/overshoot multiplier (e.g., `0.6` on a phone frame for clean edges, `1.8` on a frantic stick figure next to it for comedic contrast).
- `double`: `true` retraces an outline twice like an uncertain mouse/pencil fix.

## Drawing Operations (`ops`)

Ops execute in strict array order (back-to-front painter's algorithm).

### 1. Solid Bases, Fills & Pencil Hatching
- **`solidRoundRect`**: `{ "op": "solidRoundRect", "x": 46, "y": 18, "w": 196, "h": 292, "r": 26, "color": "#ffffff", "alpha": 1.0 }`
  - Clean flat opaque/tinted base under hand-drawn outlines (ideal for phone screens, window bars, chat bubbles, buttons).
- **`solidEllipse`**: `{ "op": "solidEllipse", "cx": 76, "cy": 88, "rx": 28, "ry": 29, "color": "#ffe4c4", "alpha": 1.0 }`
  - Opaque elliptical base — essential on transparent stickers for faces, eye whites (`#ffffff`), plates, and hats before layering `fillEllipse` scribbles and black outlines.
- **`solidPoly`**: `{ "op": "solidPoly", "points": [[46,118],[108,118],[116,186],[38,186]], "color": "#ffffff", "alpha": 1.0 }`
  - Opaque polygon base for clothing, aprons, roofs, and props on transparent stickers.
- **`fillRect`** / **`hatchRect`**: `{ "op": "hatchRect", "x": 56, "y": 28, "w": 196, "h": 292, "color": "#666666", "angle": -0.72, "spacing": 6.5, "cross": false, "alpha": 0.45 }`
  - `fill*` uses continuous back-and-forth zigzag scribbles; `hatch*` lifts the pen between parallel strokes (set `"cross": true` for cross-hatching).
- **`fillEllipse`** / **`hatchEllipse`**: `{ "op": "fillEllipse", "cx": 120, "cy": 100, "rx": 40, "ry": 35, "color": "#fff1c1" }`
- **`fillPoly`** / **`hatchPoly`**: `{ "op": "hatchPoly", "points": [[40,80],[70,30],[100,80]], "color": "#555555", "cross": true }`

### 2. Outlines, Curves & Connectors
- **`line`**: `{ "op": "line", "points": [[20,20],[100,25],[140,80]], "color": "#111111", "size": 2 }`
- **`curve`**: `{ "op": "curve", "points": [[126,96],[116,38],[164,76]], "steps": 18, "size": 2.4 }`
  - Quadratic (3 points) or cubic (4 points) Bezier curve rendered through the shaky brush — great for cat ears, eyebrows, smirks, hair arcs, swooping arrows, and steam.
- **`rect`**: `{ "op": "rect", "x": 40, "y": 50, "w": 80, "h": 60, "size": 2.5 }`
- **`roundRect`**: `{ "op": "roundRect", "x": 46, "y": 18, "w": 196, "h": 292, "r": 26, "size": 2.4, "double": true, "jitterScale": 0.65 }`
- **`ellipse`**: `{ "op": "ellipse", "cx": 120, "cy": 100, "rx": 40, "ry": 35, "start": 0, "end": 6.4, "wobble": 0.12 }`
- **`arrow`**: `{ "op": "arrow", "points": [[40,120],[120,100],[190,125]], "head": 10, "size": 2.5 }`
- **`dot`**: `{ "op": "dot", "x": 105, "y": 96, "size": 5, "color": "#111111" }`

### 3. Text Labels & Speech Bubbles
- **`label`** anchors a single line of text at `x`, `y` (top of the ink). Set
  `align` to `"left"` (default), `"center"`, or `"right"`.
  `{ "op": "label", "x": 70, "y": 61, "text": "你好, world!", "fontSize": 22 }`
- **`bubble`** centers the text horizontally and vertically. Set `textColor`
  to override the stroke color. Transparent canvases use an opaque bubble base.
  `{ "op": "bubble", "x": 140, "y": 16, "w": 160, "h": 50, "tail": [132, 62], "text": "没问题 OK" }`

Both ops take `fontSize` in logical canvas pixels. The defaults are `24` for
labels and `20` for bubbles. Bubbles center the measured ink bounds on both
axes. Leave room around the text when sizing the bubble.

- For `fidelity: "sketch"`, use **HanziPen SC W5** at 18px and above and
  **WenKai Lite** below 18px. Clumsy, toddler, and the crayon preset default
  to HanziPen SC W5 at all sizes.
- Set `role: "title"` for HanziPen SC W5 or `role: "body"` for WenKai Lite at
  any size. An explicit `font` overrides the role. `mono: true` overrides
  both with `Menlo-Bold` on macOS or `ui-monospace,Menlo,monospace` in HTML.
- `font` accepts `wenkai`, `hanzipen`, `hannotate`, `wawati`, `lingwai`,
  `kaiti`, `chalkboard`, `noteworthy`, and `marker`, an installed PostScript
  name, or a `.ttf` / `.otf` path. The CLI resolves local paths from its
  working directory and bundles them into HTML and embeds. Raw specs passed
  to the browser runtime must use browser-loadable URLs for custom font files.
- `wenkai` uses Doodle WenKai Lite, a TrueType merge of the LXGW WenKai Lite
  Latin and common CJK subsets shipped with Paper Ink Style. CoreText opens
  the bundled file directly. HTML and embeds inline it when needed, and
  `--runtime-js` includes it for raw specs. See the [OFL](../assets/fonts/OFL.txt).
- For glyphs outside the subset, CoreText tries `HanziPenSC-W5`,
  `HannotateSC-W7`, `HannotateSC-W5`, `STKaitiSC-Bold`, and
  `PingFangSC-Semibold`. Browsers use HanziPen SC, Hannotate SC, Kaiti SC,
  and PingFang SC when available.
- When CoreText is unavailable, PNG draws single-line ASCII glyphs with the
  built-in brush. Unsupported characters render as `?`.

## Delivery Recipes

### 1. Transparent MS Paint Character Sticker (`neat-rough + mspaint + transparent`)
See `assets/examples/chef-sticker-transparent.json`:
1. Start with the default canvas, `"preset": "neat-rough"`, and `"bg": "transparent"`.
2. Lay opaque bases first (`solidPoly` for body/apron, `solidEllipse` for head, `#ffffff` eye whites, and hat) so inner whites stay 100% solid on any card background.
3. Layer `fillEllipse` / `fillPoly` jagged MS Paint coloring on top of key zones for authentic mouse-scribble texture, then draw `2.2–2.8px` shaky outlines and googly eyes.
4. Quick RGBA integrity check (verifies PNG color type `6`, outer corner `alpha=0`, and interior white `alpha=255` with zero third-party deps):
   ```bash
   python3 -c 'import struct,zlib,sys; b=open(sys.argv[1],"rb").read(); w,h,_,ct=struct.unpack("!IIBB",b[16:26]); assert ct==6; p=8; d=bytearray()
   while p<len(b):
     n=struct.unpack("!I",b[p:p+4])[0]; d+=b[p+8:p+8+n] if b[p+4:p+8]==b"IDAT" else b""; p+=12+n
   raw=zlib.decompress(bytes(d)); s=w*4+1; px=lambda x,y:tuple(raw[y*s+1+x*4:y*s+5+x*4]); print("corner=",px(2,2),"white_px=",sum(raw[y*s+1+x*4:y*s+5+x*4]==b"\xff\xff\xff\xff" for y in range(h) for x in range(w)))' sticker.png
   ```

### 2. No-JS Static SVG / Confluence / Markdown Composite (with CJK Text)
For platforms that strip `<script>` (such as Confluence attachments, GitHub
READMEs, or static docs), keep the character PNG text-free and let an outer
self-contained `<svg>` render CJK titles, arrows, and cards:

```bash
python3 scripts/render_doodle.py chef.json --transparent --scale 2 -o chef.png
```

Then embed the supersampled base64 PNG inside your static SVG (size outer SVG typography so it remains `>= 11–12px` equivalent when shrunk to a `390px` phone screen; add `image-rendering: pixelated` only when rendering with `--pixelated`):

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 340" width="880" height="340">
  <rect width="880" height="340" rx="14" fill="#faf7f0" stroke="#222" stroke-width="2" />
  <!-- Crisp outer CJK headline & diagram structure -->
  <text x="36" y="54" font-size="24" font-weight="700" fill="#1d1b18"
        font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif">
    角色参与画面，而不是贴在右上角当角标
  </text>
  <!-- Supersampled transparent MS Paint sticker (no JS required) -->
  <image x="580" y="76" width="220" height="200"
         href="data:image/png;base64,REPLACE_WITH_BASE64_OF_CHEF_PNG" />
</svg>
```

Note on portable CJK fonts in static SVG: if target machines lack your preferred
handwritten/editorial CJK font, either stick to reliable system font stacks
(`"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`) or subset
only the rendered glyphs into an inline `@font-face` WOFF2 (check final SVG byte
budget before upload).

### 3. Multi-Canvas HTML Pages (Two Exact Integration Patterns)
Export the shared runtime once:
```bash
python3 scripts/render_doodle.py --runtime-js clumsy-doodle-runtime.js
```

**Pattern A — Imperative (`--embed --no-runtime`)**: load the runtime **before**
the snippets (each snippet calls `window.ClumsyDoodle.render(...)` immediately):
```bash
python3 scripts/render_doodle.py chef.json --transparent --embed chef.html --no-runtime --canvas-id chefCanvas
python3 scripts/render_doodle.py bot.json  --transparent --embed bot.html  --no-runtime --canvas-id botCanvas
```
```html
<script src="clumsy-doodle-runtime.js"></script>
<!-- paste contents of chef.html and bot.html below -->
```

**Pattern B — Declarative (`--embed --declarative --no-runtime`)**: place
`<script type="application/json">` + `<canvas data-doodle-spec="#id-spec">`
anywhere in the DOM, then load the runtime and mount all canvases once:
```bash
python3 scripts/render_doodle.py chef.json --transparent --embed chef-decl.html --declarative --no-runtime --canvas-id chefCanvas
python3 scripts/render_doodle.py bot.json  --transparent --embed bot-decl.html  --declarative --no-runtime --canvas-id botCanvas
```
```html
<!-- paste contents of chef-decl.html and bot-decl.html anywhere in <body> -->
<script src="clumsy-doodle-runtime.js"></script>
<script>window.ClumsyDoodle.mountAll();</script>
```

### 4. Mixed-Precision UI Recipe (`sketch + pencil + accent`)
When illustrating a phone screen or desktop window alongside a funny character:
1. Cast a light `hatchRect` drop shadow behind the device/window (`alpha: 0.4`, `angle: -0.7`).
2. Draw clean paper/white interiors with `solidRoundRect`, then frame them with `roundRect` (`jitterScale: 0.55–0.75`).
3. Keep screen text legible (`label` with `mono: true` for timestamps/commands) and reserve `"accent": true` for 1–2 focal elements (red `99+` badge, green chat reply, danger button).
4. Give surrounding stick-figure reactions or callout arrows `jitterScale: 1.5–1.8` so the comedic contrast pops.
