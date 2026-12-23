# Storyboard & Player Contract

A storyboard is a UTF-8 JSON file (`version: 1`) containing metadata and an
ordered list of free-form `scenes`, each carrying its own domain data and one
or more narration `beats`. Validate changes before rendering:

```bash
uv run --no-project scripts/motion_explainer.py validate storyboard.json
```

---

## Top-Level Fields

| Field | Required | Meaning |
| --- | --- | --- |
| `version` | Yes | Must be `1` |
| `title` | Yes | Video title and MP4 metadata title |
| `language` | No | BCP-47 tag (`zh-CN`, `en-US`, `ja-JP`, `ko-KR`, ...); defaults to `zh-CN` in `prepare_speech.py` |
| `speech_provider` | No | `auto`, `doubao`, `qwen3-mlx`, `edge`, or `supplied` |
| `speed` | No | Whole-script speed for generated `qwen3-mlx` narration, `0.5–2.0`, default `1.0` |
| `voice` | No | Voice ID for the selected TTS provider (or macOS `say` fallback) |
| `speech_rate` | No | Words per minute for macOS `say` (`80–400`, default `180`) |
| `tts_command` | No | Direct CLI fallback without word timestamps; argv array containing `{text_file}`, `{output}`, optional `{voice}` |
| `labels` | No | Localized UI strings keyed by stable semantic names |
| `chapters` | No | Navigation entries with `id`, `label`, and optional `sceneId` for the chapter’s opening scene |
| `pronunciation_map` | No | Shared display-to-spoken terms for this locale |
| `sfx_gain_db` | No | Default cue effect gain in dB (default `-26`, clamped to `[-48, -18]`) |
| `scenes` | Yes | Non-empty scene list |

---

## Free-Form Scenes (Primary Schema)

Each scene defines only the fields its custom stage needs—no `layout` field is
required:

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | Yes | Unique ASCII identifier (`[a-zA-Z0-9_-]+`) |
| `title` | Yes | Scene headline (newlines allowed) |
| `text` | No | Optional short supporting line |
| `stage` | No | Custom player dispatch key or staging data, shared across locales |
| `chapter` | No | Chapter ID or `{id, label}` starting at this scene |
| `beats` | Yes | Non-empty list of narration beats |
| *custom domain fields* | No | Any JSON fields consumed by your `player.html` (e.g. `surface`, `theme`, `nodes`, `metrics`, `layers`, `snippet`, `props`) |

Example layout-free scene with custom data and semantic word cues (see full
runnable starter in [assets/example.free.zh.json](../assets/example.free.zh.json)):

```json
{
  "id": "hot-cache",
  "title": "命中热缓存，三毫秒直返",
  "metrics": { "before": "148ms", "after": "3ms" },
  "beats": [
    {
      "narration": "请求一进网关，先命中热缓存，3ms 内直接返回，数据库根本不用醒来。",
      "pause_ms": 420,
      "anchors": [
        {"id": "gateway-enter", "word": "网关", "state": "enter", "action": "push-camera", "data": {"target": "gateway"}},
        {"id": "cache-hit", "word": "热缓存", "state": "hit", "badge": "HIT", "action": "absorb"},
        {"word": "3ms", "state": "metric", "data": {"latency": "3ms"}},
        {"word": "数据库", "state": "idle-db", "badge": "0 QPS"}
      ]
    }
  ]
}
```

*Legacy compatibility*: existing storyboards that set `layout` to `"title"`,
`"flow"` (with 2–5 `items`), `"code"` (with `code` up to 12 lines), or
`"custom"` remain silently supported by `validate`, `prepare_speech.py`, and
the zero-config fallback `assets/player.html`.

### Locales and chapter navigation

Reuse one custom player with one storyboard per locale. Keep scene IDs,
`scene.stage` keys, `storyboard.labels` keys, and anchor IDs stable across
locales. Translate label values, narration, and anchor `word` values. Dispatch
visual actions by `cue.id` and prepare audio separately per locale so each
storyboard has its own cue times and timeline.

A chapter starts at its `sceneId` or at a scene carrying the matching
`chapter` ID, and runs until the next chapter. Use a chapter object on the
scene to define a local label when there is no top-level entry. Use unique
chapter IDs in timeline order.

---

## Speech Preparation, Beats & Anchors

Run `prepare_speech.py` to generate per-beat audio, aligned word timestamps,
and keyword-synced cues:

```bash
uv run --no-project scripts/prepare_speech.py storyboard.json \
  --out /path/to/artifacts/speech \
  --provider auto
```

Target 60–90 seconds for a quick share or team update. Use 2–3 minutes when
the user explicitly requests a full walkthrough.

Write each beat's `narration` as one complete semantic thought (may span
multiple sentences) and place mid-beat visual state shifts in `anchors`.
`narration` is the displayed caption text. Preserve Arabic numerals and
standard PR, MR, issue and build IDs, versions, status codes, percentages,
and units as written (`500`, `MR !188`, `PR #1023`, `429`, `200ms`, `v0.0.92`,
`5%`). Use digits for these forms in both Chinese and English captions.

| Field | Meaning |
| --- | --- |
| `narration` | Displayed caption text and default spoken text (required, non-empty) |
| `pronunciation_map` | Beat-level display-to-spoken terms that override matching storyboard entries |
| `delivery.instruction` | Natural-language speaking direction for `doubao` |
| `delivery.speed` | Per-beat speed for `doubao` and `edge`, `0.5–2.0`, default `1.0` |
| `pause_ms` | Trailing silence after the beat (`0–30000`, default `350`), rounded up to whole video frames |
| `anchors` | Keyword string or `{word, id?, occurrence?, ...custom}` object carrying arbitrary semantic fields (`state`, `action`, `badge`, `data`, `camera`, etc.) and optional non-negative `focus` / positive `show` |

`occurrence` is 1-based (default `1`); matching ignores punctuation, spaces,
and ASCII letter case. `prepare_speech.py` preserves every custom field on
generated `cues` (stripping only `occurrence` and writing authoritative `word`,
`start`, `end`), taking effect at the first video frame reaching `start`
(`~33.3 ms` at 30 fps).

For long explainers that need uniform continuous pacing across consecutive
Doubao beats without bypassing `preview`/`build`/`verify`, pass `--continuous`:
`prepare_speech.py` synthesizes contiguous beats in continuous chunks, slices
them back into per-beat `.wav` and aligned `words` at inter-beat breath
midpoints, and defaults unconfigured inter-beat `pause_ms` to `0` (honoring
explicit `pause_ms`).

`prepare_speech.py` writes `speech/storyboard.json` along with per-beat `.wav`,
`.words.json`, `.request.json`, and `speech-session.json`:

- `audio`: relative audio path.
- `words`: `[{"text": "...", "start": 0.2, "end": 0.8}]` with original
  punctuation/spaces restored for karaoke captions.
- `cues`: `[{"word": "...", "start": 0.2, "end": 0.8, ...preservedFields}]`.

### Pronunciation Map

Reserve `pronunciation_map` for genuinely mispronounced acronyms, jargon, or
polyphonic words. Leave plain numbers and their standard forms to the TTS
engine. For example, set `"pronunciation_map": {"SQL": "sequel", "重庆": "崇庆"}`
on the storyboard or beat. Terms are case-sensitive and matched literally,
with longer terms considered first and ASCII identifier boundaries respected
at ASCII word edges. Keys and values must be trimmed strings containing a
letter or digit.
Matching spans are replaced once for synthesis and automatic alignment.
Projected `words` concatenate to the original `narration`. A replacement
becomes one display token spanning its spoken timestamps. Unchanged words
retain their timestamps. Match anchors against display text. When supplying
your own `words`, provide display text and its final timestamps.

### Cue Sound Effects

Add `"sfx": "tick"` to an anchor or a timed cue. The renderer mixes
`tick`, `pop`, `success`, `error`, `whoosh`, and `chime` procedurally from
cue start, up to the end of the beat. Set `sfx_gain_db` on an anchor or cue
to override the storyboard default. `pop` adds 3.5 dB before the gain clamp.
The mixed master `audio/audio.wav` feeds the MP4 audio track and is exported
alongside the dry per-beat speech files when effects are present.

### Cache & Safety Rules

- Re-running `prepare_speech.py` on the same output directory reuses cached
  audio offline when display and effective spoken text, voice, provider, delivery
  parameters, and beat order are unchanged—so editing custom scene fields, cue payloads, pauses, or
  `anchors` triggers **zero** synthesis calls.
- If display or effective spoken text, voice, provider, delivery settings, beat order, or cached
  files change—or if a previous run partially failed—`prepare_speech.py` stops
  before making any new request and asks for a new output directory.
- Beats with supplied `audio` are validated before any billable or network
  request and are never uploaded into server context.
- `motion_explainer.py build` rejects unprepared `delivery` or `anchors` so
  configurations are never silently ignored.

### Direct `tts_command` (Optional Without Word Timestamps)

When skipping `prepare_speech.py` and building directly with an external CLI,
`tts_command` is an argv array containing `{text_file}` and `{output}` (and
optional `{voice}`). Audio-file paths in `beat.audio` resolve relative to the
storyboard file.

---

## Custom `player.html` & Offline Bundling

Build against your scene-specific player with `--player /path/to/player.html`.
`motion_explainer.py build` writes to a new directory or one carrying
`.motion-explainer`:

- `video.mp4` (H.264 / AAC / `mov_text`, default `1920×1080`, `24` fps;
  any even `--width`/`--height` such as `1080×1920` and `--fps 12|24|30` supported)
- `storyboard.json`, `player.html` (self-contained offline bundle),
  `timeline.json`, `captions.srt`, `poster.png`, `manifest.json`, `audio/`,
  `frames/`

### Bundling Placeholder (`bundle_player`)

Because headless rendering blocks all network requests, `bundle_player()`
expands one optional placeholder inline into the exported `player.html`:

- `/* motion-explainer-fonts */` (inside `<style>`): embeds bundled `LXGW
  WenKai Lite` Latin + CJK subsets (`Motion Hand`, SIL OFL 1.1). Pair with
  `"HanziPen SC", "Hannotate SC", "Motion Hand", "Kaiti SC", "PingFang SC",
  sans-serif` so macOS renders natural pen handwriting while non-macOS hosts
  fall back cleanly offline. Omit when your stage uses other verified local
  system fonts.

### Minimal Custom Renderer Contract

Author `player.html` directly in native HTML, SVG, Canvas, and CSS, and pass it
to `preview` and `build` via `--player /path/to/player.html`. Register
`window.motionExplainer` with just two required methods:

```html
<script>
  let SB, TL;
  window.motionExplainer = {
    load({ storyboard, timeline, width, height }) {
      SB = storyboard; TL = timeline;
      // Build the width × height stage once.
    },
    seek(seconds, settled = false) {
      // timeline[].start/end are cumulative video seconds; words/cues are relative to beat.start.
      const beat = TL.findLast(b => seconds >= b.start) || TL[0];
      const local = Math.max(0, seconds - beat.start);
      const src = SB.scenes[beat.scene].beats[beat.beat];
      // Compare `local` directly against `word.start` and `cue.start` (never add beat.start twice).
    },
    // Optional: omit audit() and inspect real frames via `preview`.
  };
</script>
```

#### Data Passed to `load({ storyboard, timeline, width, height })`

- `width`, `height`: exact pixel dimensions of the headless viewport (default
  `1920×1080` landscape, or `1080×1920` vertical). Keep embedded `<canvas>` and
  raster assets at full rendered pixel resolution (avoid upscaling small 1×
  canvases).
- `timeline`: ordered beat intervals with `{ scene, scene_id, beat, start, end,
  frames, audio_duration, narration, focus, show, audio, frame }`, where `start`
  and `end` are cumulative video seconds.
- `storyboard.scenes[entry.scene].beats[entry.beat]`: includes `words`
  (`[{ text, start, end }]`) and resolved `cues`
  (`[{ word, start, end, id, state, action, badge, data, ... }]`), with times
  relative to `entry.start`.

#### Determinism & Layout Freedom

- **Pure function of `seconds`**: never rely on `Date.now()`, `Math.random()`,
  `requestAnimationFrame`, or CSS infinite animations. Reverse `seek()` must
  reproduce the exact earlier frame.
- **No forced chrome**: bottom progress bars, uniform top `h1` banners, and
  fixed bottom caption boxes are all optional. Iterate quickly with
  `motion_explainer.py preview` (2–4 seconds per pass) before running full
  `build`.
