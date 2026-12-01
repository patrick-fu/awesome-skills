# MotionKit API Reference

Read this reference before planning choreography and when coding a custom `player.html` with
`/* motion-explainer-kit */`. `bundle_player()` inlines `assets/motion-kit.js`
and exposes `window.MotionKit`. Every primitive is stateless, pure in
time/inputs, safe for forward and reverse `seek()`, and honors `settled: true`.

## Stage Constants & Helpers

- `STAGE_WIDTH` (`1280`), `STAGE_HEIGHT` (`720`)
- `clamp(value, min = 0, max = 1)`
- `mix(a, b, t)`
- `easeOutCubic(t)`, `easeInOutCubic(t)`
- `element(tag, className, text)` — creates a DOM node concisely

## 15 Deterministic Motion Primitives

| # | Primitive | Signature & Defaults | Key Return Fields |
| --- | --- | --- | --- |
| 1 | `spring` / `springState` | `(age, { stiffness=220, damping=18, mass=1, velocity=0, from=0, to=1, settled=false, restDelta=1e-4 })` | `spring` returns scalar `value`; `springState` returns `{ value, velocity, done }` |
| 2 | `impact` | `(age, { intensity=0.22, frequency=16, damping=7.5, axis='y', offset=8, settled=false })` | `{ scaleX, scaleY, offsetX, offsetY, energy, transform }` |
| 3 | `smear` | `(vx, vy, { strength=0.00045, maxStretch=0.55, settled=false })` | `{ angle, stretch, squash, speed, transform, capsuleTransform }` |
| 4 | `sphereEyes` | `(yaw=0, pitch=0, { radius=40, eyeSpacing=22, eyeY=-4, maxAngle=55, radians=false })` | `left` and `right` each contain `{ x, y, z, scaleX, scaleY, visible }`. `center` contains `{ x, y, z }` |
| 5 | `inlineSlot` | `(age, { targetWidth=120, pad=0, duration=0.45, stiffness=240, damping=19, settled=false })` | `{ width, opacity, scale, progress, style: { width, opacity, transform } }`. Apply `style` directly to an element |
| 6 | `wipeClip` | `(age, { duration=0.42, direction='left-to-right', ease=easeInOutCubic, settled=false })` | `{ progress, clipPath, incomingClip, outgoingClip }`. `clipPath` aliases `incomingClip` |
| 7 | `pillMorph` | `(age, { fromWidth=48, toWidth=280, fromHeight, toHeight, anchor='left', stiffness=220, damping=20, settled=false })` | `{ width, height, progress, contentOpacity, transformOrigin }` |
| 8 | `camera` | `(keyframes, seconds, { stageWidth=1280, stageHeight=720, settled=false })` (`keyframes`: `[{ t, x, y, zoom, rotate, ease, spring }]`) | `{ x, y, zoom, rotate, transform, transformOrigin }` |
| 9 | `deterministicBlink` | `(seconds, { interval=3.6, blinkDuration=0.14, seed=0, doubleBlinkEvery=3, breathPeriod=2.8, settled=false })` | `{ open, scaleY, closed, breath, bobY }` |
| 10 | `blurBridge` | `(age, { duration=0.36, maxBlur=4, fromScale=0.95, toScale=1, fromOpacity=0, toOpacity=1, offsetY=6, ease=easeOutCubic, settled=false })` | `{ opacity, scale, blur, offsetY, filter, transform }` |
| 11 | `rollingDigits` | `(fromStr, toStr, progress, { settled=false, stagger=0.08, direction='auto', ease=easeOutCubic, lineHeight=1, padChar=' ' })` | `{ from, to, columns, text, progress, direction, changedCount }`. Each column has `{ index, fromChar, toChar, changed, progress, offset, stripTransform, fromOpacity, toOpacity, displayChar }` |
| 12 | `beamPath` | `(seconds, { pathLength=240, pulseLength=44, period=1.6, phase=0, direction='forward', settled=false, settledProgress=1 })` | `{ progress, direction, pathLength, pulseLength, headPosition, strokeDasharray, strokeDashoffset, opacity }`. `headPosition` is the distance along the path |
| 13 | `stackedDeck` | `(index, count, expandedProgress, { collapsedGap=14, expandedGap=86, scaleStep=0.05, opacityStep=0.14, maxVisible=4, baseZIndex=10, direction='up', settled=false, settledExpanded=1 })` | `{ translateY, scale, opacity, zIndex, visible, transform }` |
| 14 | `morphPath` | `(pointsA, pointsB, progress, { smooth=true, closed=false, precision=2, ease=null, settled=false })`. Input points accept `[x, y]` or `{ x, y }` | `{ d, points, progress, count, smooth, closed }`. Output points are `[x, y]` pairs |
| 15 | `microBurst` | `(age, { count=8, duration=0.35, radius=46, spread=2π, startAngle=-π/2, gravity=16, minScale=0.55, maxScale=1.05, maxRotation=160, seed=1, originX=0, originY=0, settled=false })` | `{ active, progress, count, particles: [{ index, x, y, scale, rotation, opacity, transform }] }` (`count` clamped to `6..12`) |

- For `rollingDigits`, use the returned `direction` to order each changed
  column's strip from top to bottom. For `'up'`, put `fromChar` above
  `toChar` and start the strip at the viewport top. For `'down'`, put
  `toChar` above `fromChar` and start the strip one line above the viewport.
  Apply `stripTransform` to move it from there.
- Bind the inner label's opacity to `pillMorph().contentOpacity` to keep the
  label hidden while the pill is collapsed.
- Each `microBurst` particle's `p.x` and `p.y` already include `originX`
  and `originY`. The returned `p.transform` already includes
  `translate(x, y)`. Apply it to an absolutely positioned particle at
  `left: 0; top: 0` in the origin's coordinate space to place it once.

## Player Shell — `MotionKit.createPlayerShell(config)`

Registers `window.motionExplainer` (and legacy alias `window.animatic`) and
handles scaling, word-synced karaoke caption pagination, progress bar, cue
state resolution, and multi-page `audit()`.

### Config Options

| Option | Default | Meaning |
| --- | --- | --- |
| `stage` | `'#stage'` | Selector or element for the `1280×720` stage |
| `caption` | `'#caption'` | Selector or element for karaoke subtitles |
| `captionMode` | `'paginated'` | Use `'single-line'` for short karaoke chunks in custom players |
| `maxLineChars` / `maxLineWords` | `14` / `8` | For chunks containing CJK, count each CJK glyph as 1 and other word characters as 0.55. The word limit counts non-CJK words |
| `chapterBadge` | optional | Selector or element whose text follows the active chapter label. Hidden before the first chapter |
| `hudSelector` | optional | Selector for stage HUD elements to audit alongside the chapter badge |
| `progress` | `'#progress'` | Selector or element for the bottom progress bar |
| `auditRoot` | `#front` or stage | Container inspected by `audit()` |
| `auditSelector` | `'h1,.support,.node,.code-line,[data-audit]'` | Elements checked for clipping, overflow, and caption clearance |
| `titleSelector` | `'h1,[data-title]'` | Required visible title check (disable with `requireTitle: false`) |
| `captionClearance` | `16` | Minimum pixel gap above `#caption` |
| `onLoad(ctx)` | optional | Called once during `load({storyboard, timeline, width})` |
| `onSeek(frame)` | required | Called on every `seek(seconds, settled)` |
| `onAudit(ctx)` | optional | Return extra error strings appended to `audit()` |

Single-line mode sets `white-space: nowrap`. It prefers sentence and clause
breaks before reaching either chunk limit or the available width. Aligned tokens
stay intact and retain their `.said` / `.now` sweep. With no timestamps, chunk
changes are estimated across the audio duration and highlighting is omitted.
`audit()` checks every chunk in the current beat, including those off screen
at the current seek position, and checks visible HUD elements for clipping,
stage overflow, and caption collisions. It also checks audited elements against
intermediate viewports on axes with `overflow: hidden` or `overflow: clip`.

### `onSeek(frame)` Payload

- `seconds` (requested seek position), `time` (clamped seek position),
  `settled`, `totalDuration`
- `storyboard`, `timeline`, `scenes`, `visualTracks`
- `beatIndex`, `beat` (timeline entry), `beatSource` (storyboard beat),
  `beatAge`, `beatProgress`, `visualTrack` (current beat)
- `sceneIndex`, `scene`, `sceneMeta`, `sceneAge`, `sceneProgress`
- `chapters` (in timeline order, with `sceneIndex`, `start`, `end`),
  `activeChapter` (`null` before the first chapter), `activeChapterIndex`
  (`-1` before the first chapter), `chapterBadge` (element or `null`)
- `cueTracks` (one track per timeline beat), `cueTrack` (ordered current
  beat entries), `cueIndex` (active entry in `cueTrack` including the baseline
  at index 0), `activeCue` (most recent triggered cue),
  `activeState` (accumulated cue fields across the beat, including `state`,
  `action`, `badge`, `data`, `focus`, `show`), `triggeredCues`
- `stage` and `caption` (configured elements)

Scene and beat progress are elapsed fractions of their audio-driven timeline
intervals, including pauses. They follow seek time even on a settled frame.
Use them to drive a deterministic spatial HUD in `onSeek`.
