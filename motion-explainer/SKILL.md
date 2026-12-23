---
name: motion-explainer
description: >-
  Create narrated animated explainer videos of concepts, code changes, or
  supplied material with bespoke HTML/SVG/Canvas scenes, synced voiceover
  (cloud Doubao 2.0, local Qwen3-TTS MLX, Edge TTS, or supplied audio),
  captions, and MP4 export. Skip video player debugging or screen-recording
  analysis.
---

# Motion Explainer

Turn an explanation into a directed storyboard, synced voiceover, bespoke
offline HTML stage, and rendered MP4 video. Storyboards, custom players, word
timings, and audio stay editable for iteration. This skill is self-contained
and does not depend on any other skill.

## Language Selection

Determine the video language (narration, captions, titles, and diagram labels)
in this exact order:

1. **Explicit user declaration wins**: if the user asks for a specific language
   (for example, "make an English explainer" or "做一个中文视频"), follow it.
   Keep technical identifiers and code symbols in their original form.
2. **Infer from the conversation language**: when the user does not specify a
   video language, match the language the user is speaking in chat (Chinese
   conversation → Chinese; English, Japanese, Spanish, Korean, etc. → that
   inferred language). Do not let the language of source materials silently
   override the user's conversation language.
3. **Confirm in the pre-build snapshot**: state the chosen language explicitly
   before generating audio or rendering video.

## Pre-Production Alignment & Mandatory Confirmation Gate

Inspect discoverable facts first: supplied documents, code, git diffs, existing
storyboards, and available speech backends (`scripts/motion_explainer.py doctor`).
Ask only unresolved unknowns that materially change the story or visual
approach, in plain chat text (do not call structured form/multiple-choice
question tools).

Read [Visual Direction & Style Purity](references/visuals.md) for the default
house style, and skim [Motion Inspiration](references/motion/choreography.md)
as an optional natural-language menu of motion ideas.

**Hard gate before any speech synthesis or video rendering** (generation incurs
cloud API cost or local compute time): present one compact confirmation
snapshot and wait for user approval before running `prepare_speech.py` or
`motion_explainer.py build`:

- **Voice & TTS engine**: selected provider (`doubao`, `qwen3-mlx`, `edge`,
  or `supplied`; `macos_say` only if the user explicitly asks for robotic
  placeholder speech), recommended voice ID, online vs offline status, and
  billing/character-count notice when using a cloud API. If no speech backend
  is ready, enter the [Setup Guide](references/setup.md) branch first.
- **Visual direction & canvas**: default **Paper-Ink Engineering Stage**
  (state the paper surface dial—`warm paper`, `dotted paper`, or `true white`—
  and any localized dark code/UI slices embedded on paper), or an explicitly
  opted-in alternative (Swiss editorial, warm science illustration, dark UI
  slice, or user-requested palette) with rationale; plus resolution
  (e.g. `1280×720` landscape or `1080×1920` vertical), FPS (default `24`), and
  output directory.
- **Scene plan**: one compact **Mechanism → Visual Metaphor → Beat/Transition**
  row per scene. State what concrete object changes on the key spoken cue and
  how adjacent scenes connect—prefer **Magic Move** (smoothly carrying and
  re-anchoring a shared hero object across cuts) over flashing wipes or blank
  fade-outs.
- **Story & causal arc**: target audience, core causal mechanism to make clear,
  and estimated duration. Target 60–90 seconds for a quick share or team update.
  Use 2–3 minutes when the user explicitly requests a full walkthrough.
- **Final language**: explicitly declared or inferred language.

Small visual-only revisions that reuse existing cached audio do not require
re-billing TTS; still confirm before re-synthesizing voiceover.

## Directing Workflow (Primary Path)

Author every video from the mechanism outward in native HTML, SVG, Canvas, and
CSS—without boxing every scene into a fixed slide shell:

1. **Set the visual stage**: start from the default **Paper-Ink Engineering
   Stage** in [Visual Direction & Style Purity](references/visuals.md) (paper
   surface dial, entity-color/symbol bindings, localized dark code/UI slices
   on paper), or switch only when an opt-in alternative is requested or clearly
   warranted.
2. **Author the storyboard & prepare speech**: write layout-free scenes in
   `storyboard.json` with domain data and word-synced `anchors`—see
   [Storyboard & Player Contract](references/storyboard.md) and starter
   [assets/example.free.zh.json](assets/example.free.zh.json). `narration` is
   the displayed caption text. Preserve Arabic numerals and standard PR, MR,
   issue and build IDs, versions, status codes, percentages, and units as
   written (`500`, `MR !188`, `PR #1023`, `429`, `200ms`, `v0.0.92`, `5%`).
   Keep numbers in digit form in `narration`, with no number expansions in
   `pronunciation_map`. Use the map only to correct genuinely mispronounced
   acronyms, jargon, or polyphonic words. Run
   `prepare_speech.py` once to generate cached audio and word/cue timestamps.
3. **Author a clean native `player.html`**: expose only the minimal
   `window.motionExplainer = { load({ storyboard, timeline, width, height }), seek(seconds, settled) }`
   contract. Keep `/* motion-explainer-fonts */` in `<style>` by default to
   bundle the offline reading font. Use HanziPen SC for display titles, key
   takeaways, and short flow nodes. Use LXGW WenKai / Motion Hand for captions,
   support cards, and longer annotations. You are free to omit bottom progress
   bars, skip uniform top `h1` banners, place word-synced captions wherever
   each scene reads best, and design custom transitions. Just keep every frame
   strictly deterministic from `seconds`.
   (The bundled `assets/player.html` remains available only as a zero-config
   layout fallback when no `--player` is passed.)
4. **Iterate visually with `preview` first (2–4 seconds per pass)**: run
   `motion_explainer.py preview` to render key timestamps + `contact_sheet.png`
   and verify reverse-seek determinism. Inspect the contact sheet (and full-res
   single frames for fine text/line detail), fix blank openings, connector
   overlaps, or caption collisions, and re-run `preview` until every frame is
   clean.
5. **Run full `build` once & `verify`**: once `preview` looks sharp, run
   `motion_explainer.py build` once (parallel JPEG pipe by default) and verify
   the resulting `video.mp4`.

## Speech Routing & Setup Branch

Choose the speech backend in priority order based on what the host has ready
and what the user approves. Voice recommendations in
[Voice Guide](references/voices.md) are priority-ordered suggestions, never
mandatory locks—any voice supported by the chosen engine or user-supplied
recording is allowed.

1. **Doubao / Volcengine Seed-TTS 2.0 (`doubao`, recommended for best quality)**:
   - Best naturalness, serial cross-beat continuity (`section_id`), delivery
     instructions, and native word timestamps; near-zero local disk/RAM cost;
     billed per character via `DOUBAO_APPID` and `DOUBAO_ACCESS_TOKEN`.
   - When credentials are not configured yet, guide the user through
     [references/setup.md](references/setup.md) so they can register and
     configure Doubao Seed-TTS 2.0 for the best result. If they prefer not to
     set up a cloud API, fall back cleanly to local or zero-key options below.
2. **Local Offline MLX (`qwen3-mlx`, macOS Apple Silicon 16 GB+ recommended)**:
   - Uses a cached voice reference for Base-ICL when the speaker's native
     language matches the script or a custom anchor is available. CustomVoice
     creates the reference on first use and handles fallback narration.
   - Uses one top-level storyboard `speed` for the whole script. Retries beats
     that fail acoustic checks and applies linear gain toward −18 dBFS RMS.
     Qwen3-ForcedAligner adds word timestamps in a separate process.
   - Full setup uses ~7.52 GiB of disk and Apache-2.0 weights. The Qwen TTS
     models load sequentially (~6.5 GiB estimated peak GPU memory).
   - Check readiness with `scripts/manage_runtime.py inspect --json`. On
     `SETUP_REQUIRED`, read [references/setup.md](references/setup.md), report
     disk size, memory requirements, and storage path (external disk supported
     via `storage configure`), and run `manage_runtime.py setup` **only after
     explicit user approval**.
3. **Zero-Key Online Quick-Try (`edge`, cross-platform)**:
   - Uses Microsoft Edge's unofficial online TTS (`edge-tts`) with zero API
     keys and word-level timing (`WordBoundary` / `SentenceBoundary` fallback).
     Only select when the user chooses a quick zero-key online option or
     neither Doubao nor local MLX is desired.
4. **User-Supplied Audio (`supplied`) & Robotic Placeholder (`macos_say`)**:
   - Reuse user-supplied recordings (optionally aligned via `--align-supplied`
     when local Qwen3 MLX runtime is installed).
   - `macos_say` is robotic system speech with no word timestamps: **never**
     select `macos_say`, invoke raw `say`, or silently fall back to `edge` for
     deliverables or local-only/no-upload constraints unless the user
     explicitly asks for a robotic placeholder. If cloud engines are
     unavailable or restricted and `qwen3-mlx` is `SETUP_REQUIRED`, stop and
     ask the user to approve either installing `qwen3-mlx` or using `doubao` —
     never bypass `prepare_speech.py`.

## Local Production Commands

Run scripts by absolute path from your working directory (avoid `cd` into the
installed skill directory):

```bash
SKILL_DIR=/path/to/motion-explainer
uv run --no-project "$SKILL_DIR/scripts/motion_explainer.py" doctor
uv run --no-project "$SKILL_DIR/scripts/motion_explainer.py" validate /path/to/storyboard.json
uv run --no-project "$SKILL_DIR/scripts/prepare_speech.py" /path/to/storyboard.json --out /path/to/artifacts/speech --provider auto
# For long explainers (>3 min) needing uniform continuous pacing with Doubao while keeping preview/build/verify:
# uv run --no-project "$SKILL_DIR/scripts/prepare_speech.py" /path/to/storyboard.json --out /path/to/artifacts/speech --provider doubao --continuous
# Fast visual iteration loop (2-4s; repeat until clean before full render):
uv run --no-project "$SKILL_DIR/scripts/motion_explainer.py" preview /path/to/artifacts/speech/storyboard.json --player /path/to/player.html --out /path/to/artifacts/preview --width 1920 --height 1080
# Final parallel MP4 export (default 1920x1080 Full HD, 24fps, JPEG pipe; pass --width 1080 --height 1920 for 9:16):
uv run --no-project "$SKILL_DIR/scripts/motion_explainer.py" build /path/to/artifacts/speech/storyboard.json --player /path/to/player.html --out /path/to/artifacts/video --fps 24
uv run --no-project "$SKILL_DIR/scripts/motion_explainer.py" verify /path/to/artifacts/video
```

Host requirements: `uv`, `ffmpeg`, `ffprobe`, and Playwright's headless
Chromium shell. Install the headless renderer if `doctor` reports it missing:

```bash
uv run --no-project --with playwright==1.65.1 python -m playwright install chromium --only-shell
```

Keep source artifacts (`storyboard.json`, `player.html`, `timeline.json`,
per-beat audio, `captions.srt`) in a dedicated output directory owned by this
tool (`.motion-explainer` marker). When editing only visuals, custom cue
payloads, or pauses, re-run `prepare_speech.py` on the same speech output
directory to reuse cached audio offline with zero synthesis calls.

## Verification & Delivery

1. **Fast visual iteration (`preview`)**: check `audit_issues` /
   `geometry_warnings` in `preview.json` (built-in DOM preflight flags viewport
   clipping, caption overlaps, and low-res `<canvas>`/`<img>` assets), use
   `contact_sheet.png` to review pacing and composition, then inspect
   full-resolution single frames before editing fine text, borders, or lines.
   Check blank openings, connector/card overlaps, caption readability, offline
   font rendering, and `reverse_seek_deterministic: true`.
2. **Technical verification (`verify`)**: run `motion_explainer.py verify`
   (full FFmpeg decode, H.264/AAC/mov_text tracks, frame count, duration,
   timeline continuity, and SRT range match).
3. **Audio listening check**: confirm non-silent balanced loudness and check
   pacing/pronunciation/continuity; clearly report whether narration was
   listened to directly or still awaits user audition.
4. **Deliver**: playable `video.mp4`, editable source directory, short rebuild
   command, speech provider/voice used, visual direction chosen, and explicit
   technical + watching/listening verification results.
