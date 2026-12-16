#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.65.1"]
# ///

import argparse
from array import array
import base64
from concurrent.futures import ProcessPoolExecutor
import copy
import json
import math
import multiprocessing
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SFX_RATE = 48000
# Each tone specifies duration, starting frequency, and ending frequency.
SFX_TONES = {
    "tick": ((0.045, 1400, 1050),),
    "pop": ((0.10, 330, 650),),
    "success": ((0.075, 520, 520), (0.13, 780, 780)),
    "error": ((0.075, 420, 390), (0.12, 295, 260)),
    "whoosh": ((0.21, 210, 880),),
    "chime": ((0.10, 660, 660), (0.18, 990, 990)),
}
VALID_PROVIDERS = {"auto", "doubao", "qwen3-mlx", "edge", "supplied"}
BROWSER_ARGS = ["--disable-frame-rate-limit", "--disable-gpu-vsync"]


def bundle_player(source, target):
    html = source.read_text(encoding="utf-8")
    placeholder = next((tag for tag in ["/* motion-explainer-fonts */", "/* animatic-fonts */"] if tag in html), None)
    if placeholder:
        fonts = ASSETS / "fonts"
        css = ["/*\n" + (fonts / "OFL.txt").read_text(encoding="utf-8") + "\n*/"]
        for name in ["lxgw-wenkai-lite-latin.woff2", "lxgw-wenkai-lite-cjk-common.woff2"]:
            encoded = base64.b64encode((fonts / name).read_bytes()).decode("ascii")
            css.append(
                '@font-face{font-family:"Motion Hand";src:url("data:font/woff2;base64,' + encoded +
                '") format("woff2");font-weight:400;font-style:normal;font-display:block}'
            )
            css.append(
                '@font-face{font-family:"Animatic Hand";src:url("data:font/woff2;base64,' + encoded +
                '") format("woff2");font-weight:400;font-style:normal;font-display:block}'
            )
        html = html.replace(placeholder, "\n".join(css))
    target.write_text(html, encoding="utf-8")

def run(args, timeout=300):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stderr[-4000:]}")
    return result.stdout


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def media_info(path):
    return json.loads(run([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))


def validate_visual(data, focus_count, label):
    focus = data.get("focus", [])
    if focus_count is None:
        if not isinstance(focus, list) or any(type(i) is not int or i < 0 for i in focus):
            raise ValueError(f"{label}: focus indexes out of range")
        if "show" in data:
            shown = data["show"]
            if type(shown) is not int or shown < 1 or any(i >= shown for i in focus):
                raise ValueError(f"{label}: show must include the focused elements")
        return
    if not isinstance(focus, list) or any(type(i) is not int or not 0 <= i < focus_count for i in focus):
        raise ValueError(f"{label}: focus indexes out of range")
    if "show" in data:
        shown = data["show"]
        if type(shown) is not int or not 1 <= shown <= focus_count or any(i >= shown for i in focus):
            raise ValueError(f"{label}: show must include the focused elements")


def validate_word_times(words, label):
    if not isinstance(words, list) or not words:
        raise ValueError(f"{label}: words requires a non-empty list")
    previous = -1
    for word in words:
        if not isinstance(word, dict) or not isinstance(word.get("text"), str) or not word["text"]:
            raise ValueError(f"{label}: each word requires text")
        start, end = word.get("start"), word.get("end")
        if any(type(n) not in [int, float] or not math.isfinite(n) for n in [start, end]):
            raise ValueError(f"{label}: word times must be finite numbers")
        if start < 0 or end < start or start < previous:
            raise ValueError(f"{label}: word times must be ordered and non-negative")
        previous = start


def validate_pronunciation_map(data, label):
    rules = data.get("pronunciation_map", {})
    if not isinstance(rules, dict) or any(
        not isinstance(term, str) or term != term.strip() or not any(c.isalnum() for c in term)
        for rule in rules.items() for term in rule
    ):
        raise ValueError(f"{label}: pronunciation_map requires non-empty display and spoken terms with letters or digits")


def pronunciation_spans(board, beat):
    """Return (display, spoken) spans. Each replacement is a single display token."""
    narration = beat["narration"]
    rules = {**board.get("pronunciation_map", {}), **beat.get("pronunciation_map", {})}
    if not rules:
        return [(narration, narration)]
    alternatives = []
    for term in sorted(rules, key=len, reverse=True):
        left = r"(?<![A-Za-z0-9_])" if re.match(r"[A-Za-z0-9_]", term) else ""
        right = r"(?![A-Za-z0-9_])" if re.search(r"[A-Za-z0-9_]$", term) else ""
        alternatives.append(left + re.escape(term) + right)
    spans = []
    cursor = 0
    for match in re.finditer("|".join(alternatives), narration):
        display = match[0]
        spoken = rules[display]
        if display == spoken:
            continue
        if match.start() > cursor:
            unchanged = narration[cursor:match.start()]
            spans.append((unchanged, unchanged))
        spans.append((display, spoken))
        cursor = match.end()
    if cursor < len(narration):
        tail = narration[cursor:]
        spans.append((tail, tail))
    return spans


def validate_sfx(cue, label):
    if "sfx" in cue and (not isinstance(cue["sfx"], str) or cue["sfx"] not in SFX_TONES):
        raise ValueError(f"{label}: sfx must be one of {', '.join(SFX_TONES)}")
    validate_sfx_gain(cue, label)


def validate_sfx_gain(data, label):
    if "sfx_gain_db" in data:
        gain = data["sfx_gain_db"]
        if type(gain) not in (int, float) or (isinstance(gain, float) and not math.isfinite(gain)):
            raise ValueError(f"{label}: sfx_gain_db must be a finite number")


def read_storyboard(path):
    board = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(board, dict) or type(board.get("version")) is not int or board["version"] != 1:
        raise ValueError("storyboard requires version: 1")
    if not isinstance(board.get("title"), str) or not board["title"].strip():
        raise ValueError("storyboard requires a title")
    for key in ["language", "voice"]:
        if key in board and (not isinstance(board[key], str) or not board[key].strip()):
            raise ValueError(f"{key} must be a non-empty string")
    if "speech_provider" in board:
        provider = board["speech_provider"]
        if not isinstance(provider, str) or provider not in VALID_PROVIDERS:
            raise ValueError(f"speech_provider must be one of: {', '.join(sorted(VALID_PROVIDERS))}")
    validate_pronunciation_map(board, "storyboard")
    validate_sfx_gain(board, "storyboard")
    tts_command = board.get("tts_command")
    if tts_command is not None:
        if not isinstance(tts_command, list) or not tts_command or any(not isinstance(arg, str) or not arg for arg in tts_command):
            raise ValueError("tts_command must be a non-empty argv array")
        for placeholder in ["{text_file}", "{output}"]:
            if not any(placeholder in arg for arg in tts_command):
                raise ValueError(f"tts_command requires {placeholder}")
    scenes = board.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("storyboard requires non-empty scenes")
    identifiers = set()
    for scene in scenes:
        if not isinstance(scene, dict):
            raise ValueError("each scene must be an object")
        sid = scene.get("id", "")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", sid) or sid in identifiers:
            raise ValueError(f"invalid or duplicate scene id: {sid!r}")
        identifiers.add(sid)
        if not isinstance(scene.get("title"), str) or not scene["title"].strip():
            raise ValueError(f"{sid}: title required")
        if "text" in scene and not isinstance(scene["text"], str):
            raise ValueError(f"{sid}: text must be a string")
        layout = scene.get("layout")
        if layout is None or layout == "custom":
            focus_count = None
        elif layout == "flow":
            items = scene.get("items")
            if not isinstance(items, list) or not 2 <= len(items) <= 5 or any(not isinstance(s, str) or not s.strip() for s in items):
                raise ValueError(f"{sid}: flow requires 2–5 text items")
            focus_count = len(items)
        elif layout == "code":
            if not isinstance(scene.get("code"), str) or not scene["code"].strip():
                raise ValueError(f"{sid}: code required")
            focus_count = len(scene["code"].split("\n"))
            if focus_count > 12:
                raise ValueError(f"{sid}: split code into at most 12 lines per scene")
        elif layout == "title":
            focus_count = 0
        else:
            raise ValueError(f"{sid}: unknown layout {layout!r}")
        beats = scene.get("beats")
        if not isinstance(beats, list) or not beats:
            raise ValueError(f"{sid}: beats required")
        for beat in beats:
            if not isinstance(beat, dict) or not isinstance(beat.get("narration"), str) or not beat["narration"].strip():
                raise ValueError(f"{sid}: each beat requires narration")
            validate_pronunciation_map(beat, sid)
            validate_visual(beat, focus_count, sid)
            delivery = beat.get("delivery", {})
            if not isinstance(delivery, dict) or not isinstance(delivery.get("instruction", ""), str):
                raise ValueError(f"{sid}: delivery requires an instruction string")
            speed = delivery.get("speed", 1)
            if type(speed) not in [int, float] or not math.isfinite(speed) or not 0.5 <= speed <= 2:
                raise ValueError(f"{sid}: delivery.speed must be between 0.5 and 2")
            for field in ["anchors", "cues"]:
                if not isinstance(beat.get(field, []), list):
                    raise ValueError(f"{sid}: {field} must be a list")
            for anchor in beat.get("anchors", []):
                if isinstance(anchor, str):
                    anchor = {"word": anchor}
                if not isinstance(anchor, dict) or not isinstance(anchor.get("word"), str) or not any(c.isalnum() for c in anchor["word"]):
                    raise ValueError(f"{sid}: anchors require a non-empty keyword")
                occurrence = anchor.get("occurrence", 1)
                if type(occurrence) is not int or occurrence < 1:
                    raise ValueError(f"{sid}: anchor occurrence must be a positive integer")
                validate_sfx(anchor, sid)
                validate_visual(anchor, focus_count, sid)
            if "words" in beat:
                validate_word_times(beat["words"], sid)
            if beat.get("cues"):
                if any(not isinstance(cue, dict) for cue in beat["cues"]):
                    raise ValueError(f"{sid}: cues must be objects")
                validate_word_times([{**cue, "text": cue.get("word", "")} for cue in beat["cues"]], sid)
                state = {key: beat[key] for key in ["focus", "show"] if key in beat}
                for cue in beat["cues"]:
                    validate_sfx(cue, sid)
                    state.update({key: cue[key] for key in ["focus", "show"] if key in cue})
                    validate_visual(state, focus_count, sid)
            if "audio" in beat and (not isinstance(beat["audio"], str) or not (path.parent / beat["audio"]).is_file()):
                raise ValueError(f"{sid}: audio file does not exist")
            pause = beat.get("pause_ms", 350)
            if type(pause) is not int or not 0 <= pause <= 30000:
                raise ValueError(f"{sid}: pause_ms must be an integer from 0 to 30000")
    rate = board.get("speech_rate", 180)
    if type(rate) is not int or not 80 <= rate <= 400:
        raise ValueError("speech_rate must be an integer from 80 to 400")
    return board


def doctor():
    from playwright.sync_api import sync_playwright
    import manage_runtime

    result = {"tools": {tool: shutil.which(tool) for tool in ["uv", "ffmpeg", "ffprobe", "say"]}}
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(args=BROWSER_ARGS)
            result["renderer"] = browser.version
            browser.close()
        except Exception as exc:
            result["renderer_error"] = str(exc).splitlines()[0]
    doubao_ready = bool(os.environ.get("DOUBAO_APPID") and os.environ.get("DOUBAO_ACCESS_TOKEN"))
    qwen_info = manage_runtime.inspect_host()
    qwen_ready = qwen_info["status"] == "READY"
    result["recommended_speech_provider"] = (
        "doubao" if doubao_ready else ("qwen3-mlx" if qwen_ready else None)
    )
    result["speech_providers"] = {
        "doubao": {"ready": doubao_ready, "note": "Volcengine Seed-TTS 2.0 (recommended; requires DOUBAO_APPID and DOUBAO_ACCESS_TOKEN)"},
        "qwen3-mlx": {
            "ready": qwen_ready,
            "status": qwen_info["status"],
            "apple_silicon": qwen_info["platform"]["apple_silicon"],
            "unified_memory_gib": qwen_info["unified_memory_gib"],
        },
        "edge": {"ready": bool(result["tools"]["uv"]), "note": "Zero-key online Microsoft Edge TTS (unofficial; explicit opt-in)"},
        "macos_say": {
            "ready": bool(result["tools"]["say"]),
            "placeholder_only": True,
            "note": "Robotic system speech without word timestamps (placeholder only; never use for final deliverables unless explicitly requested)",
        },
    }
    result["ready"] = all(result["tools"][tool] for tool in ["ffmpeg", "ffprobe"]) and "renderer" in result
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ready"] else 1


def srt_time(seconds):
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3600000)
    minutes, milliseconds = divmod(milliseconds, 60000)
    seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"


def write_sfx_track(path, cues, duration, default_gain):
    """Write a beat-local, peak-bounded mono effect track at cue timestamps."""
    samples = array("f", [0.0]) * round(duration * SFX_RATE)
    for cue in cues:
        offset = round(cue["start"] * SFX_RATE)
        effect = cue["sfx"]
        base_gain_db = cue.get("sfx_gain_db", default_gain)
        gain_db = min(-18, max(-48, base_gain_db + (3.5 if effect == "pop" else 0)))
        gain = 10 ** (gain_db / 20)
        for length, start_hz, end_hz in SFX_TONES[effect]:
            count = min(round(length * SFX_RATE), len(samples) - offset)
            if count <= 0:
                break
            for i in range(count):
                t = i / SFX_RATE
                phase = math.tau * (start_hz * t + (end_hz - start_hz) * t * t / (2 * length))
                envelope = min(t / 0.004, 1) * (1 - i / count) ** 2
                samples[offset + i] += gain * math.sin(phase) * envelope
            offset += count
    peak_limit = 10 ** (-18 / 20)
    pcm = array("h", (round(32767 * min(peak_limit, max(-peak_limit, x))) for x in samples))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, SFX_RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm.tobytes())


def make_audio(board, source, root, fps):
    (root / "audio").mkdir()
    timeline = []
    bundled = copy.deepcopy(board)
    voice = board.get("voice") or ("Tingting" if board.get("language", "en-US").lower().startswith("zh") else "Samantha")
    cursor = 0
    has_sfx = False
    for scene_index, scene in enumerate(board["scenes"]):
        for beat_index, beat in enumerate(scene["beats"]):
            name = f"{len(timeline):03}-{scene['id']}-{beat_index}"
            audio = root / "audio" / f"{name}.wav"
            if "audio" in beat:
                original = (source.parent / beat["audio"]).resolve()
                bundled["scenes"][scene_index]["beats"][beat_index]["audio"] = f"audio/{name}.wav"
            else:
                text = root / f"{name}.txt"
                text.write_text("".join(spoken for _, spoken in pronunciation_spans(board, beat)), encoding="utf-8")
                if board.get("tts_command"):
                    original = root / f"{name}.mp3"
                    values = {"{voice}": voice, "{text_file}": str(text), "{output}": str(original)}
                    command = list(board["tts_command"])
                    for placeholder, value in values.items():
                        command = [arg.replace(placeholder, value) for arg in command]
                    try:
                        run(command)
                    except RuntimeError as exc:
                        raise RuntimeError(f"TTS {name} ({voice}): {exc}") from None
                else:
                    if not shutil.which("say"):
                        raise RuntimeError("macOS say is unavailable; run prepare_speech.py, configure tts_command, or supply audio")
                    original = root / f"{name}.aiff"
                    run(["say", "-v", voice, "-r", str(board.get("speech_rate", 180)), "-f", str(text), "-o", str(original)])
            info = media_info(original)
            if not any(s["codec_type"] == "audio" for s in info["streams"]):
                raise ValueError(f"{name}: input has no audio stream")
            audio_duration = float(info["format"]["duration"])
            if not math.isfinite(audio_duration) or audio_duration <= 0:
                raise ValueError(f"{name}: invalid audio duration")
            if any(word["end"] > audio_duration + 0.05 for word in beat.get("words", []) + beat.get("cues", [])):
                raise ValueError(f"{name}: word or cue timing exceeds the audio duration")
            frames = math.ceil((audio_duration + beat.get("pause_ms", 350) / 1000) * fps)
            duration = frames / fps
            run(["ffmpeg", "-v", "error", "-y", "-i", str(original), "-vn", "-ar", str(SFX_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(audio)])
            padded = root / f"padded-{name}.wav"
            cues = [cue for cue in beat.get("cues", []) if "sfx" in cue]
            ffmpeg = ["ffmpeg", "-v", "error", "-y", "-i", str(audio)]
            if cues:
                has_sfx = True
                effects = root / f"sfx-{name}.wav"
                write_sfx_track(effects, cues, duration, board.get("sfx_gain_db", -26))
                ffmpeg += [
                    "-i", str(effects), "-filter_complex",
                    "[0:a]apad[voice];[voice][1:a]amix=duration=shortest:normalize=0,"
                    "alimiter=limit=1:level=0:latency=1",
                ]
            else:
                ffmpeg += ["-af", "apad"]
            run(ffmpeg + ["-t", f"{duration:.9f}", "-c:a", "pcm_s16le", str(padded)])
            timeline.append({
                "scene": scene_index, "scene_id": scene["id"], "beat": beat_index,
                "start": cursor / fps, "end": (cursor + frames) / fps,
                "frames": frames, "audio_duration": audio_duration,
                "narration": beat["narration"], "focus": beat.get("focus", []),
                "show": beat.get("show"),
                "audio": f"audio/{name}.wav", "frame": f"frames/{name}.png"
            })
            cursor += frames
            print(f"audio {name}: {duration:.2f}s", flush=True)
    concat = root / "audio.txt"
    concat.write_text("\n".join(f"file 'padded-{Path(beat['audio']).name}'" for beat in timeline) + "\n", encoding="utf-8")
    master = root / ("audio/audio.wav" if has_sfx else "narration.wav")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c:a", "pcm_s16le", str(master)])
    captions = [f"{i + 1}\n{srt_time(beat['start'])} --> {srt_time(beat['end'])}\n{beat['narration']}\n" for i, beat in enumerate(timeline)]
    (root / "captions.srt").write_text("\n".join(captions), encoding="utf-8")
    return timeline, bundled



def resolve_dimensions(width, height):
    if type(width) is not int or width < 320 or width > 3840 or width % 2 != 0:
        raise ValueError("width must be an even integer between 320 and 3840")
    if height is None:
        height = width * 9 // 16
        if height % 2 != 0:
            height += 1
    if type(height) is not int or height < 320 or height > 3840 or height % 2 != 0:
        raise ValueError("height must be an even integer between 320 and 3840")
    return width, height


def _perf_core_count():
    if sys.platform == "darwin":
        try:
            out = subprocess.check_output(
                ["sysctl", "-n", "hw.perflevel0.physicalcpu"],
                stderr=subprocess.DEVNULL, text=True, timeout=2,
            ).strip()
            val = int(out)
            if val >= 1:
                return val
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return max(1, (os.cpu_count() or 2) // 2)


def resolve_workers(spec, total_frames):
    if spec == "auto":
        if total_frames < 180:
            return 1
        perf = _perf_core_count()
        # Leave headroom for paired FFmpeg encoders so workers do not thrash P-cores.
        return min(4, max(1, perf - 1 if perf >= 4 else perf))
    try:
        count = int(spec)
    except ValueError as exc:
        raise ValueError("workers must be 'auto' or an integer between 1 and 8") from exc
    if not 1 <= count <= 8:
        raise ValueError("workers must be between 1 and 8")
    return min(count, max(1, total_frames // 30)) if count > 1 else 1


def _optional_audit(page):
    return page.evaluate(
        "() => { const ctrl = window.motionExplainer || window.animatic; "
        "return typeof ctrl?.audit === 'function' ? ctrl.audit() : []; }"
    )


_DOM_PREFLIGHT_JS = r"""() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const dpr = window.devicePixelRatio || 1;
  const issues = [];
  const seen = new Set();
  const push = (msg) => { if (!seen.has(msg) && issues.length < 24) { seen.add(msg); issues.push(msg); } };
  const isVisible = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) <= 0.05) return false;
    let cur = el.parentElement;
    while (cur && cur !== document.documentElement) {
      const pcs = getComputedStyle(cur);
      if (pcs.display === 'none' || pcs.visibility === 'hidden' || parseFloat(pcs.opacity) <= 0.05) return false;
      cur = cur.parentElement;
    }
    return true;
  };
  const clippedByInnerAncestor = (el) => {
    let cur = el.parentElement;
    while (cur && cur !== document.body && cur !== document.documentElement) {
      if (cur.id === 'stage') { cur = cur.parentElement; continue; }
      const cs = getComputedStyle(cur);
      if (/(hidden|clip|auto|scroll)/.test(cs.overflowX + ' ' + cs.overflowY)) {
        const pr = cur.getBoundingClientRect();
        if (pr.left >= -2 && pr.top >= -2 && pr.right <= vw + 2 && pr.bottom <= vh + 2) return true;
      }
      cur = cur.parentElement;
    }
    return false;
  };
  const labelOf = (el) => {
    const id = el.id ? '#' + el.id : '';
    const cls = typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '';
    const txt = (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 24);
    return el.tagName.toLowerCase() + id + cls + (txt ? ` "${txt}"` : '');
  };

  const captionEls = Array.from(document.querySelectorAll('#caption,[data-caption],.caption'))
    .filter(el => isVisible(el) && (el.textContent || '').trim().length > 0)
    .map(el => ({ el, r: el.getBoundingClientRect() }))
    .filter(c => c.r.width >= 10 && c.r.height >= 10);

  const targets = document.querySelectorAll('h1,h2,h3,h4,p,svg,canvas,img,table,pre,blockquote,[data-audit-target]');
  for (const el of targets) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 8 || r.height < 8) continue;

    // 1. Low-resolution raster/canvas check (ignores explicit .pixelated)
    if ((el.tagName === 'CANVAS' || el.tagName === 'IMG') && r.width >= 64 && r.height >= 24 && !el.classList.contains('pixelated')) {
      const bw = el.tagName === 'CANVAS' ? el.width : el.naturalWidth;
      const bh = el.tagName === 'CANVAS' ? el.height : el.naturalHeight;
      const needW = Math.round(r.width * dpr), needH = Math.round(r.height * dpr);
      if (bw > 0 && bh > 0 && (bw < needW * 0.85 || bh < needH * 0.85)) {
        push(`dom: low-res ${labelOf(el)} (${bw}x${bh} backing vs ${needW}x${needH} rendered)`);
      }
    }

    // 2. Partial viewport overflow (intersects stage yet sticks out > 2px)
    const intersects = r.right > 0 && r.left < vw && r.bottom > 0 && r.top < vh;
    if (intersects && !clippedByInnerAncestor(el)) {
      const edges = [];
      if (r.left < -2) edges.push(`left=${Math.round(r.left)}`);
      if (r.top < -2) edges.push(`top=${Math.round(r.top)}`);
      if (r.right > vw + 2) edges.push(`right=${Math.round(r.right)}>${vw}`);
      if (r.bottom > vh + 2) edges.push(`bottom=${Math.round(r.bottom)}>${vh}`);
      if (edges.length) {
        push(`dom: viewport overflow ${labelOf(el)} (${edges.join(', ')})`);
      }
    }

    // 3. Caption safe-zone overlap
    for (const cap of captionEls) {
      if (el === cap.el || el.contains(cap.el) || cap.el.contains(el)) continue;
      if (el.tagName === 'SVG' && el.parentElement && el.parentElement.contains(cap.el)) continue;
      const ox = Math.min(r.right, cap.r.right) - Math.max(r.left, cap.r.left);
      const oy = Math.min(r.bottom, cap.r.bottom) - Math.max(r.top, cap.r.top);
      if (ox > 4 && oy > 4) {
        push(`dom: overlaps caption ${labelOf(el)} (${Math.round(ox)}x${Math.round(oy)}px)`);
      }
    }
  }
  return issues;
}"""


def _dom_geometry_preflight(page):
    return page.evaluate(_DOM_PREFLIGHT_JS)


def _screenshot_bytes(page, frame_format, cdp=None):
    if cdp is not None:
        params = {"format": "png"} if frame_format == "png" else {"format": "jpeg", "quality": 95}
        return base64.b64decode(cdp.send("Page.captureScreenshot", params)["data"])
    if frame_format == "png":
        return page.screenshot(type="png")
    return page.screenshot(type="jpeg", quality=95)


def _render_segment_worker(task):
    from playwright.sync_api import sync_playwright

    board, timeline, player_html, width, height, fps, frame_format, start_frame, end_frame, part_path, log_path = task
    codec_in = "png" if frame_format == "png" else "mjpeg"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=BROWSER_ARGS)
        process = None
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.abort())
            page.set_content(player_html)
            page.evaluate(
                "data => (window.motionExplainer || window.animatic).load(data)",
                {"storyboard": board, "timeline": timeline, "width": width, "height": height},
            )
            page.evaluate("() => document.fonts.ready")
            cdp = page.context.new_cdp_session(page)
            with Path(log_path).open("w", encoding="utf-8") as log:
                process = subprocess.Popen(
                    [
                        "ffmpeg", "-v", "error", "-y",
                        "-f", "image2pipe", "-vcodec", codec_in, "-framerate", str(fps), "-i", "pipe:0",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-an", str(part_path),
                    ],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log,
                )
                try:
                    for frame_index in range(start_frame, end_frame):
                        page.evaluate(
                            "t => (window.motionExplainer || window.animatic).seek(t, false)",
                            frame_index / fps,
                        )
                        process.stdin.write(_screenshot_bytes(page, frame_format, cdp))
                        if errors:
                            raise RuntimeError(f"renderer errors: {errors}")
                finally:
                    if process.stdin:
                        process.stdin.close()
                if process.wait():
                    raise RuntimeError(
                        f"ffmpeg segment failed: {Path(log_path).read_text(encoding='utf-8')[-4000:]}"
                    )
            return {"part": str(part_path), "frames": end_frame - start_frame}
        except BaseException:
            if process and process.poll() is None:
                process.kill()
                process.wait()
            raise
        finally:
            browser.close()


def render(board, timeline, root, player, width, height, fps, frame_format="jpeg", workers=1):
    from playwright.sync_api import sync_playwright

    (root / "frames").mkdir(exist_ok=True)
    player_html = player.read_text(encoding="utf-8")
    total_frames = sum(beat["frames"] for beat in timeline)
    master = root / "audio/audio.wav"
    if not master.is_file():
        master = root / "narration.wav"

    # Preflight representative frames & optional audit in one browser pass.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=BROWSER_ARGS)
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.abort())
            page.set_content(player_html)
            page.evaluate(
                "data => (window.motionExplainer || window.animatic).load(data)",
                {"storyboard": board, "timeline": timeline, "width": width, "height": height},
            )
            page.evaluate("() => document.fonts.ready")
            for beat in timeline:
                midpoint = (beat["start"] + beat["end"]) / 2
                page.evaluate("t => (window.motionExplainer || window.animatic).seek(t, true)", midpoint)
                issues = _optional_audit(page)
                if issues or errors:
                    raise RuntimeError(f"{beat['scene_id']}/{beat['beat']}: {issues + errors}")
                page.screenshot(path=str(root / beat["frame"]))
                for moment in [beat["start"] + min(0.35, (beat["end"] - beat["start"]) / 2), beat["end"] - 1 / fps]:
                    page.evaluate("t => (window.motionExplainer || window.animatic).seek(t, false)", moment)
                    issues = _optional_audit(page)
                    if issues or errors:
                        raise RuntimeError(f"{beat['scene_id']}/{beat['beat']} at {moment:.3f}s: {issues + errors}")

            if workers <= 1:
                cdp = page.context.new_cdp_session(page)
                codec_in = "png" if frame_format == "png" else "mjpeg"
                process = None
                with (root / "encode.log").open("w", encoding="utf-8") as log:
                    process = subprocess.Popen(
                        [
                            "ffmpeg", "-v", "error", "-y",
                            "-f", "image2pipe", "-vcodec", codec_in, "-framerate", str(fps), "-i", "pipe:0",
                            "-i", str(master), "-i", str(root / "captions.srt"),
                            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "128k", "-c:s", "mov_text", "-movflags", "+faststart",
                            "-metadata", f"title={board['title']}", str(root / "video.mp4"),
                        ],
                        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log,
                    )
                    try:
                        frame_index = 0
                        for beat in timeline:
                            print(f"render {beat['scene_id']}/{beat['beat']}: {beat['frames']} frames", flush=True)
                            for _ in range(beat["frames"]):
                                page.evaluate(
                                    "t => (window.motionExplainer || window.animatic).seek(t, false)",
                                    frame_index / fps,
                                )
                                process.stdin.write(_screenshot_bytes(page, frame_format, cdp))
                                frame_index += 1
                            if errors:
                                raise RuntimeError(f"renderer errors: {errors}")
                    except BaseException:
                        if process.stdin:
                            process.stdin.close()
                        if process.poll() is None:
                            process.kill()
                            process.wait()
                        raise
                    finally:
                        if process.stdin and not process.stdin.closed:
                            process.stdin.close()
                if process.wait():
                    raise RuntimeError(f"ffmpeg failed: {(root / 'encode.log').read_text(encoding='utf-8')[-4000:]}")
                return
        finally:
            browser.close()

    # Parallel multi-process segment rendering + lossless concat mux.
    seg_dir = root / ".segments"
    seg_dir.mkdir(exist_ok=True)
    chunk = math.ceil(total_frames / workers)
    tasks = []
    for idx in range(workers):
        start_f = idx * chunk
        end_f = min(total_frames, start_f + chunk)
        if start_f >= end_f:
            continue
        part_path = seg_dir / f"part-{idx:02d}.mp4"
        log_path = seg_dir / f"part-{idx:02d}.log"
        tasks.append((board, timeline, player_html, width, height, fps, frame_format, start_f, end_f, str(part_path), str(log_path)))

    print(f"render parallel: {total_frames} frames across {len(tasks)} workers ({frame_format})", flush=True)
    ctx = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=len(tasks), mp_context=ctx) as pool:
        results = list(pool.map(_render_segment_worker, tasks))

    concat_list = seg_dir / "segments.txt"
    concat_list.write_text(
        "\n".join(f"file '{Path(item['part']).name}'" for item in results) + "\n",
        encoding="utf-8",
    )
    run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-i", str(master), "-i", str(root / "captions.srt"),
            "-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-c:s", "mov_text", "-movflags", "+faststart",
            "-metadata", f"title={board['title']}", str(root / "video.mp4"),
        ],
        timeout=300,
    )


def estimate_preview_timeline(board, source, fps):
    timeline = []
    cursor = 0
    for scene_index, scene in enumerate(board["scenes"]):
        for beat_index, beat in enumerate(scene["beats"]):
            audio_duration = None
            if "audio" in beat:
                audio_path = Path(beat["audio"])
                if not audio_path.is_absolute():
                    audio_path = source.parent / audio_path
                if audio_path.is_file():
                    info = media_info(audio_path)
                    audio_duration = float(info["format"]["duration"])
            if audio_duration is None:
                if beat.get("words"):
                    audio_duration = max(float(w["end"]) for w in beat["words"])
                else:
                    audio_duration = max(2.5, len(beat["narration"]) / 4.8)
            frames = math.ceil((audio_duration + beat.get("pause_ms", 350) / 1000) * fps)
            timeline.append({
                "scene": scene_index, "scene_id": scene["id"], "beat": beat_index,
                "start": cursor / fps, "end": (cursor + frames) / fps,
                "frames": frames, "audio_duration": audio_duration,
                "narration": beat["narration"], "focus": beat.get("focus", []),
                "show": beat.get("show"),
                "audio": beat.get("audio", ""), "frame": f"frames/{cursor:03d}-{scene['id']}-{beat_index}.png",
            })
            cursor += frames
    return timeline


def default_preview_times(board, timeline, max_frames=16):
    candidates = []
    for entry in timeline:
        start, end = entry["start"], entry["end"]
        audio_end = min(end, start + entry["audio_duration"])
        dur = max(0.2, audio_end - start)
        candidates.append(start + min(0.25, dur * 0.12))
        beat = board["scenes"][entry["scene"]]["beats"][entry["beat"]]
        cues = beat.get("cues", [])
        if cues:
            mid_cue = cues[len(cues) // 2]
            candidates.append(min(audio_end - 0.1, start + float(mid_cue["start"]) + 0.35))
        else:
            candidates.append(start + dur * 0.5)
        candidates.append(max(start + 0.15, audio_end - 0.15))
    total = timeline[-1]["end"]
    cleaned = []
    for t in sorted(max(0.0, min(total - 0.02, round(x, 2))) for x in candidates):
        if not cleaned or t - cleaned[-1] >= 0.25:
            cleaned.append(t)
    if len(cleaned) > max_frames:
        step = (len(cleaned) - 1) / (max_frames - 1)
        cleaned = [cleaned[round(i * step)] for i in range(max_frames)]
    return cleaned


def _png_ssim(bytes_a, bytes_b):
    with tempfile.TemporaryDirectory(prefix=".ssim-") as tmp:
        td = Path(tmp)
        fa = td / "a.png"
        fb = td / "b.png"
        fa.write_bytes(bytes_a)
        fb.write_bytes(bytes_b)
        proc = subprocess.run(
            ["ffmpeg", "-i", str(fa), "-i", str(fb), "-lavfi", "ssim", "-f", "null", "-"],
            capture_output=True, text=True, timeout=30,
        )
        match = re.search(r"All:([0-9.]+)", proc.stderr)
        return float(match.group(1)) if match else 0.0


def preview(args):
    from playwright.sync_api import sync_playwright

    t0 = time.monotonic()
    source = args.storyboard.resolve()
    board = read_storyboard(source)
    width, height = resolve_dimensions(args.width, args.height)
    timeline = estimate_preview_timeline(board, source, args.fps)
    total = timeline[-1]["end"]
    if args.times:
        times = []
        for raw in args.times.split(","):
            val = float(raw.strip())
            if not math.isfinite(val) or val < 0 or val > total + 0.05:
                raise ValueError(f"preview time {val} outside [0, {total:.2f}]")
            times.append(min(total - 0.01, val))
    else:
        times = default_preview_times(board, timeline)
    if not times:
        raise ValueError("no preview timestamps selected")

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    player = (args.player or ASSETS / "player.html").resolve()
    bundled_player = out_dir / "player.preview.html"
    bundle_player(player, bundled_player)
    player_html = bundled_player.read_text(encoding="utf-8")

    frames_meta = []
    errors = []
    audit_issues = []
    first_bytes = None
    reverse_ok = True

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=BROWSER_ARGS)
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.abort())
            page.set_content(player_html)
            page.evaluate(
                "data => (window.motionExplainer || window.animatic).load(data)",
                {"storyboard": board, "timeline": timeline, "width": width, "height": height},
            )
            page.evaluate("() => document.fonts.ready")
            geometry_warnings = []
            for idx, moment in enumerate(times, start=1):
                page.evaluate("t => (window.motionExplainer || window.animatic).seek(t, false)", moment)
                issues = list(_optional_audit(page))
                dom_issues = _dom_geometry_preflight(page)
                if dom_issues:
                    geometry_warnings.append({"time": moment, "issues": dom_issues})
                    issues.extend(dom_issues)
                if issues:
                    audit_issues.append({"time": moment, "issues": issues})
                frame_path = out_dir / f"preview_{idx:02d}_t{moment:06.2f}s.png"
                png = page.screenshot(type="png")
                frame_path.write_bytes(png)
                if idx == 1:
                    first_bytes = png
                frames_meta.append({"index": idx, "time": moment, "path": str(frame_path)})

            # Reverse-seek determinism check: jump back to first timestamp after last.
            reverse_ssim = 1.0
            if len(times) > 1 and first_bytes is not None:
                page.evaluate("t => (window.motionExplainer || window.animatic).seek(t, false)", times[0])
                reverse_bytes = page.screenshot(type="png")
                if reverse_bytes == first_bytes:
                    reverse_ok = True
                else:
                    reverse_ssim = _png_ssim(first_bytes, reverse_bytes)
                    reverse_ok = reverse_ssim >= 0.999
        finally:
            browser.close()

    cols = args.cols or (4 if height > width else 3)
    rows = math.ceil(len(frames_meta) / cols)
    tile_w = 420 if height > width else 640
    contact_sheet = out_dir / "contact_sheet.png"
    with tempfile.TemporaryDirectory(prefix=".preview-", dir=out_dir) as tmp:
        tmp_dir = Path(tmp)
        for idx, meta in enumerate(frames_meta, start=1):
            shutil.copyfile(meta["path"], tmp_dir / f"f_{idx:03d}.png")
        run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-framerate", "1", "-i", str(tmp_dir / "f_%03d.png"),
                "-vf", f"scale={tile_w}:-2,tile={cols}x{rows}:padding=8:margin=8:color=0xe6e3d8",
                "-frames:v", "1", str(contact_sheet),
            ],
            timeout=120,
        )

    result = {
        "ok": not errors,
        "width": width,
        "height": height,
        "duration": round(total, 3),
        "count": len(frames_meta),
        "cols": cols,
        "rows": rows,
        "contact_sheet": str(contact_sheet),
        "frames": frames_meta,
        "reverse_seek_deterministic": reverse_ok,
        "reverse_seek_ssim": round(reverse_ssim, 5),
        "audit_issues": audit_issues,
        "geometry_warnings": geometry_warnings,
        "errors": errors,
        "elapsed_seconds": round(time.monotonic() - t0, 2),
    }
    write_json(out_dir / "preview.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if errors:
        raise RuntimeError(f"preview renderer errors: {errors}")


def verify(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    timeline = json.loads((root / "timeline.json").read_text(encoding="utf-8"))
    info = media_info(root / "video.mp4")
    streams = {stream["codec_type"]: stream for stream in info["streams"]}
    if not {"video", "audio", "subtitle"} <= set(streams):
        raise ValueError("video.mp4 must contain video, audio, and subtitle streams")
    video = streams["video"]
    expected_height = manifest.get("height", manifest["width"] * 9 // 16)
    if (video["width"], video["height"]) != (manifest["width"], expected_height):
        raise ValueError("video resolution does not match manifest")
    if int(video["nb_frames"]) != manifest["frames"]:
        raise ValueError("video frame count does not match manifest")
    expected = manifest["frames"] / manifest["fps"]
    if abs(float(info["format"]["duration"]) - expected) > 0.15:
        raise ValueError("video duration does not match timeline")
    if abs(float(streams["audio"]["duration"]) - expected) > 0.2:
        raise ValueError("audio duration does not match timeline")
    cursor = 0.0
    for beat in timeline:
        if abs(beat["start"] - cursor) > 0.00001 or beat["end"] <= beat["start"]:
            raise ValueError("timeline is not continuous")
        for key in ["audio", "frame"]:
            if not (root / beat[key]).is_file():
                raise ValueError(f"missing {beat[key]}")
        cursor = beat["end"]
    if abs(cursor - expected) > 0.00001:
        raise ValueError("timeline duration differs from manifest")
    subtitles = (root / "captions.srt").read_text(encoding="utf-8")
    expected_ranges = [f"{srt_time(beat['start'])} --> {srt_time(beat['end'])}" for beat in timeline]
    if re.findall(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", subtitles) != expected_ranges:
        raise ValueError("caption timings differ from timeline")
    run(["ffmpeg", "-v", "error", "-xerror", "-i", str(root / "video.mp4"), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], timeout=300)
    return {"ok": True, "duration": expected, "frames": manifest["frames"], "beats": len(timeline), "video": str(root / "video.mp4")}


def owned_directory(root):
    for name, expected in [(".motion-explainer", "motion-explainer-v1\n"), (".animatic", "animatic-v1\n")]:
        marker = root / name
        if marker.is_file() and marker.read_text(encoding="utf-8") == expected:
            return True
    return False


def build(args):
    source = args.storyboard.resolve()
    board = read_storyboard(source)
    width, height = resolve_dimensions(args.width, args.height)
    for scene in board["scenes"]:
        for beat in scene["beats"]:
            if (beat.get("delivery") and "audio" not in beat) or (beat.get("anchors") and not beat.get("cues")):
                raise ValueError("delivery and anchors require prepared speech; run prepare_speech.py first")
    root = args.out.resolve()
    if root.exists() and any(root.iterdir()) and not owned_directory(root):
        raise ValueError("output directory must be empty or owned by motion-explainer (.motion-explainer marker)")
    root.mkdir(parents=True, exist_ok=True)
    (root / ".motion-explainer").write_text("motion-explainer-v1\n", encoding="utf-8")
    player = (args.player or ASSETS / "player.html").resolve()
    with tempfile.TemporaryDirectory(prefix=".build-", dir=root) as temporary:
        staging = Path(temporary)
        bundle_player(player, staging / "player.html")
        timeline, bundled = make_audio(board, source, staging, args.fps)
        total_frames = sum(beat["frames"] for beat in timeline)
        workers = resolve_workers(args.workers, total_frames)
        render(
            board, timeline, staging, staging / "player.html",
            width, height, args.fps,
            frame_format=args.frame_format, workers=workers,
        )
        write_json(staging / "storyboard.json", bundled)
        write_json(staging / "timeline.json", timeline)
        shutil.copyfile(staging / timeline[0]["frame"], staging / "poster.png")
        write_json(staging / "manifest.json", {
            "version": 1, "title": board["title"], "width": width, "height": height,
            "fps": args.fps, "frames": total_frames, "duration": timeline[-1]["end"],
            "frame_format": args.frame_format, "workers": workers,
            "speech": sorted({"supplied audio" if "audio" in beat else "configured TTS command" if board.get("tts_command") else "macOS say" for scene in board["scenes"] for beat in scene["beats"]}),
            "speech_provider": board.get("speech_provider"),
            "voice": board.get("voice"),
            "language": board.get("language"),
            "renderer": "playwright==1.65.1",
        })
        result = verify(staging)
        for name in ["audio", "frames"]:
            target = root / name
            if target.exists():
                shutil.rmtree(target)
            shutil.move(str(staging / name), str(target))
        for name in ["video.mp4", "storyboard.json", "timeline.json", "player.html", "captions.srt", "manifest.json", "poster.png"]:
            (staging / name).replace(root / name)
        result["video"] = str(root / "video.mp4")
        print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Build editable narrated explainer videos")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    validate = commands.add_parser("validate")
    validate.add_argument("storyboard", type=Path)

    prev = commands.add_parser("preview")
    prev.add_argument("storyboard", type=Path)
    prev.add_argument("--out", type=Path, required=True)
    prev.add_argument("--player", type=Path)
    prev.add_argument("--width", type=int, default=1920)
    prev.add_argument("--height", type=int, default=None)
    prev.add_argument("--fps", type=int, choices=[12, 24, 30], default=24)
    prev.add_argument("--times", type=str, default=None, help="Comma-separated timestamps in seconds")
    prev.add_argument("--cols", type=int, default=None)

    make = commands.add_parser("build")
    make.add_argument("storyboard", type=Path)
    make.add_argument("--out", type=Path, required=True)
    make.add_argument("--player", type=Path)
    make.add_argument("--width", type=int, default=1920)
    make.add_argument("--height", type=int, default=None)
    make.add_argument("--fps", type=int, choices=[12, 24, 30], default=24)
    make.add_argument("--frame-format", choices=["jpeg", "png"], default="jpeg")
    make.add_argument("--workers", default="auto", help="Parallel Chromium workers ('auto' or 1-8)")

    check = commands.add_parser("verify")
    check.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            return doctor()
        if args.command == "validate":
            board = read_storyboard(args.storyboard.resolve())
            print(json.dumps({"ok": True, "scenes": len(board["scenes"]), "beats": sum(len(scene["beats"]) for scene in board["scenes"])}))
        elif args.command == "preview":
            preview(args)
        elif args.command == "build":
            build(args)
        else:
            print(json.dumps(verify(args.out.resolve()), ensure_ascii=False, indent=2))
        return 0
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"motion-explainer: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
