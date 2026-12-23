#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Prepare narrated audio, word timestamps, and visual cues across TTS providers."""

from __future__ import annotations

import argparse
import copy
from functools import cache
import hashlib
from itertools import groupby
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
import wave

import manage_runtime
from motion_explainer import (
    media_info, pronunciation_spans, read_storyboard, validate_visual, validate_word_times, write_json,
)
import volcengine_tts


SCRIPTS_DIR = Path(__file__).resolve().parent
CONTINUOUS_MAX_CHARS = 300

QWEN3_DEFAULT_VOICES = {
    "zh": "serena",
    "en": "aiden",
    "ja": "ono_anna",
    "ko": "sohee",
}

EDGE_DEFAULT_VOICES = {
    "zh": "zh-CN-XiaoxiaoNeural",
    "en": "en-US-AndrewNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
    "pt": "pt-BR-FranciscaNeural",
    "it": "it-IT-ElsaNeural",
    "ru": "ru-RU-SvetlanaNeural",
}


def normalized(text: str) -> str:
    return "".join(char for char in text if char.isalnum()).lower()


def lang_prefix(language: str) -> str:
    return (language or "en-US").lower().split("-")[0].split("_")[0]


def default_voice_for(provider: str, language: str) -> str:
    prefix = lang_prefix(language)
    if provider == "doubao":
        return volcengine_tts.default_voice_for_language(language)
    if provider == "qwen3-mlx":
        return QWEN3_DEFAULT_VOICES.get(prefix, "serena")
    if provider == "edge":
        if prefix in EDGE_DEFAULT_VOICES:
            return EDGE_DEFAULT_VOICES[prefix]
        raise ValueError(
            f"No default Edge voice for language {language!r}; pass --voice or set storyboard.voice"
        )
    return "supplied"


def default_instruction_for(language: str) -> str:
    return volcengine_tts.default_instruction_for_language(language)


def punctuation_boundary(text, start, end):
    for index in range(start, end):
        char = text[index]
        if char in "“‘（([<{〈《「『【" or unicodedata.category(char).startswith("S"):
            return index
    return end


def align_words(text, words):
    validate_word_times(words, "speech")
    usable = [word for word in words if normalized(word["text"])]
    if normalized("".join(word["text"] for word in usable)) != normalized(text):
        raise ValueError("Returned word text differs from narration; inspect the saved audio and word times")
    positions = [i for i, char in enumerate(text) if char.isalnum()]
    result, mapping = [], []
    offset = raw_start = 0
    for word in usable:
        count = len(normalized(word["text"]))
        offset += count
        raw_end = positions[offset] if offset < len(positions) else len(text)
        if offset < len(positions):
            raw_end = punctuation_boundary(text, positions[offset - 1] + 1, raw_end)
        item = {"text": text[raw_start:raw_end], "start": word["start"], "end": word["end"]}
        result.append(item)
        mapping.extend([item] * count)
        raw_start = raw_end
    if not result:
        raise ValueError("Narration has no alignable words")
    return result, mapping


def project_words(spans, words):
    spoken = "".join(text for _, text in spans)
    aligned, spoken_mapping = align_words(spoken, words)
    if all(display == text for display, text in spans):
        return aligned, spoken_mapping

    result, mapping = [], []
    offset = 0
    prefix = ""
    for display, text in spans:
        plain = normalized(text)
        times = spoken_mapping[offset:offset + len(plain)]
        offset += len(plain)
        if display == text and result and not prefix:
            # Leading separators belong to the previous token, as they do in
            # align_words. Keep opening quotes and symbols on the next token.
            first_letter = next((i for i, char in enumerate(display) if char.isalnum()), len(display))
            cut = punctuation_boundary(display, 0, first_letter)
            result[-1]["text"] += display[:cut]
            display = text = display[cut:]
        if not times:
            prefix += display
            continue
        suffix = ""
        if display != text:
            item = {"text": display, "start": times[0]["start"], "end": max(w["end"] for w in times)}
            tokens = [item]
            display_mapping = [item] * len(normalized(display))
        else:
            # A provider token can cross a substitution boundary. Retain its
            # bounds on each affected span instead of interpolating timestamps.
            tokens_with_times = []
            cursor = 0
            for _, group in groupby(times, key=id):
                group = list(group)
                end = cursor + len(group)
                tokens_with_times.append({**group[0], "text": plain[cursor:end]})
                cursor = end
            last_letter = next(i for i in range(len(display) - 1, -1, -1) if display[i].isalnum())
            cut = punctuation_boundary(display, last_letter + 1, len(display))
            tokens, display_mapping = align_words(display[:cut], tokens_with_times)
            suffix = display[cut:]
        tokens[0]["text"] = prefix + tokens[0]["text"]
        prefix = suffix
        result.extend(tokens)
        mapping.extend(display_mapping)
    result[-1]["text"] += prefix
    return result, mapping


def anchor_ranges(text, anchors):
    plain = normalized(text)
    ranges = []
    for anchor in anchors:
        if isinstance(anchor, str):
            anchor = {"word": anchor}
        target = normalized(anchor["word"])
        start = -len(target)
        for _ in range(anchor.get("occurrence", 1)):
            start = plain.find(target, start + len(target))
            if start < 0:
                raise ValueError(f"Keyword occurrence not found in narration: {anchor['word']!r}")
        ranges.append((start, start + len(target) - 1, anchor))
    return sorted(ranges, key=lambda item: item[0])


def make_cues(mapping, ranges):
    cues = []
    for start, end, anchor in ranges:
        cue = {
            "word": anchor["word"],
            "start": mapping[start]["start"],
            "end": mapping[end]["end"],
        }
        for key, value in anchor.items():
            if key not in {"word", "occurrence", "start", "end"}:
                cue[key] = copy.deepcopy(value)
        cues.append(cue)
    return cues


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_audio_words(path: Path, words: list[dict]) -> None:
    info = media_info(path)
    if not any(stream.get("codec_type") == "audio" for stream in info.get("streams", [])):
        raise ValueError(f"{path.name}: no audio stream")
    duration = float(info["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"{path.name}: audio duration must be positive and finite")
    if any(word["end"] > duration + 0.05 for word in words):
        raise ValueError(f"{path.name}: word timing exceeds audio duration")


def partition_continuous_words(spokens: list[str], raw_words: list[dict]) -> list[list[dict]]:
    validate_word_times(raw_words, "speech")
    usable = [word for word in raw_words if normalized(word["text"])]
    expected = "".join(normalized(text) for text in spokens)
    actual = normalized("".join(word["text"] for word in usable))
    if actual != expected:
        raise ValueError("Returned continuous word text differs from narration; inspect the saved audio and word times")
    queue = [
        (normalized(word["text"]), word["text"], float(word["start"]), float(word["end"]))
        for word in usable
    ]
    pos = 0
    partitioned: list[list[dict]] = []
    for spoken in spokens:
        need = len(normalized(spoken))
        if need == 0:
            raise ValueError("Continuous narration beat has no alignable words")
        beat_words: list[dict] = []
        while need > 0:
            norm_tok, raw_tok, start, end = queue[pos]
            if len(norm_tok) <= need:
                beat_words.append({"text": raw_tok, "start": start, "end": end})
                need -= len(norm_tok)
                pos += 1
            else:
                split_t = start + (end - start) * (need / len(norm_tok))
                beat_words.append({"text": norm_tok[:need], "start": start, "end": split_t})
                queue[pos] = (norm_tok[need:], norm_tok[need:], split_t, end)
                need = 0
        partitioned.append(beat_words)
    return partitioned


def slice_wav_and_words(
    master_wav: Path,
    beat_words_list: list[list[dict]],
    targets: list[tuple[str, Path, Path]],
) -> None:
    with wave.open(str(master_wav), "rb") as src:
        nchannels = src.getnchannels()
        sampwidth = src.getsampwidth()
        framerate = src.getframerate()
        nframes = src.getnframes()
        raw_frames = src.readframes(nframes)
    if nframes <= 0 or framerate <= 0:
        raise ValueError(f"{master_wav.name}: synthesized continuous audio is empty")
    frame_bytes = nchannels * sampwidth
    total_duration = nframes / framerate

    cuts = [0.0]
    for index in range(len(beat_words_list) - 1):
        prev_end = beat_words_list[index][-1]["end"]
        next_start = beat_words_list[index + 1][0]["start"]
        mid = (prev_end + next_start) / 2.0 if next_start >= prev_end else prev_end
        cuts.append(max(cuts[-1], min(total_duration, mid)))
    cuts.append(total_duration)

    count = len(beat_words_list)
    frame_cuts = [0] + [min(nframes, max(0, round(t * framerate))) for t in cuts[1:-1]] + [nframes]
    if nframes >= count:
        for index in range(1, count):
            min_frame = frame_cuts[index - 1] + 1
            max_frame = nframes - (count - index)
            frame_cuts[index] = max(min_frame, min(frame_cuts[index], max_frame))

    for index, ((spoken_text, audio_path, timing_path), beat_words) in enumerate(zip(targets, beat_words_list)):
        f0, f1 = frame_cuts[index], frame_cuts[index + 1]
        if f1 <= f0:
            f0 = max(0, min(f0, nframes - 1))
            f1 = min(nframes, f0 + 1)
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        temp_wav = audio_path.with_name(f".{audio_path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with wave.open(str(temp_wav), "wb") as dst:
                dst.setnchannels(nchannels)
                dst.setsampwidth(sampwidth)
                dst.setframerate(framerate)
                dst.writeframes(raw_frames[f0 * frame_bytes : f1 * frame_bytes])
            temp_wav.replace(audio_path)
        finally:
            temp_wav.unlink(missing_ok=True)

        actual_start = f0 / framerate
        actual_dur = (f1 - f0) / framerate
        shifted: list[dict] = []
        for word in beat_words:
            start = round(max(0.0, min(actual_dur, word["start"] - actual_start)), 4)
            end = round(max(start, min(actual_dur, word["end"] - actual_start)), 4)
            if shifted and start < shifted[-1]["start"]:
                start = shifted[-1]["start"]
                end = max(start, end)
            shifted.append({"text": word["text"], "start": start, "end": end})
        write_json(timing_path, {"text": spoken_text, "words": shifted})


def group_continuous_jobs(entries: list[dict], max_chars: int) -> list[list[int]]:
    groups: list[list[int]] = []
    current: list[int] = []
    current_key: tuple | None = None
    current_chars = 0
    for idx, entry in enumerate(entries):
        if entry["supplied"] is not None:
            if current:
                groups.append(current)
                current, current_key, current_chars = [], None, 0
            continue
        req = entry["request"]
        spoken = req.get("spoken_narration", req["text"])
        key = (req["speed"], req.get("instruction"))
        extra = len(spoken) + (1 if current else 0)
        if current and (key != current_key or current_chars + extra > max_chars):
            groups.append(current)
            current, current_key, current_chars = [], None, 0
        current.append(idx)
        current_key = key
        current_chars += len(spoken) + (1 if len(current) > 1 else 0)
    if current:
        groups.append(current)
    return groups


def owned_speech_dir(output: Path) -> bool:
    for name, expected in [
        (".motion-explainer-speech", "motion-explainer-speech-v1\n"),
        (".animatic-speech", "animatic-speech-v1\n"),
    ]:
        marker = output / name
        if marker.is_file() and marker.read_text(encoding="utf-8") == expected:
            return True
    return False


def resolve_provider(requested: str | None, board: dict, all_supplied: bool, session: dict | None,
                     resolve_qwen_runtime) -> str:
    chosen = requested or board.get("speech_provider") or (session.get("provider") if session else None) or "auto"
    if chosen != "auto":
        return chosen
    if all_supplied:
        return "supplied"
    if os.environ.get("DOUBAO_APPID") and os.environ.get("DOUBAO_ACCESS_TOKEN"):
        return "doubao"
    if resolve_qwen_runtime():
        return "qwen3-mlx"
    raise ValueError(
        "SETUP_REQUIRED: No configured TTS provider found. "
        "Configure Doubao Seed-TTS 2.0 (DOUBAO_APPID + DOUBAO_ACCESS_TOKEN; see references/setup.md), "
        "install the local Qwen3-TTS MLX runtime (manage_runtime.py setup), "
        "or explicitly choose --provider edge for zero-key online Microsoft Edge TTS."
    )


def run_edge_tts(text: str, voice: str, language: str, speed: float, audio: Path, timing: Path) -> None:
    if not shutil.which("uv"):
        raise RuntimeError("uv is required to run edge_tts_adapter.py")
    adapter = SCRIPTS_DIR / "edge_tts_adapter.py"
    with tempfile.TemporaryDirectory(prefix=".edge-") as tmp:
        text_file = Path(tmp) / "narration.txt"
        text_file.write_text(text, encoding="utf-8")
        proc = subprocess.run([
            "uv", "run", "--no-project", str(adapter),
            "--text-file", str(text_file),
            "--output", str(audio),
            "--language", language,
            "--voice", voice,
            "--speed", str(speed),
            "--timestamps", str(timing),
            "--format", "wav",
        ], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Edge TTS failed: {(proc.stderr or proc.stdout).strip()[-1500:]}")


def run_qwen3_mlx_batch(runtime: dict, mode: str, jobs: list[dict]) -> None:
    worker = SCRIPTS_DIR / "qwen3_mlx_tts.py"
    model_dir = runtime["tts_model_dir"] if mode == "tts" else runtime["aligner_model_dir"]
    env = os.environ.copy()
    env["HF_HOME"] = runtime["hf_home"]
    with tempfile.TemporaryDirectory(prefix=f".qwen3-{mode}-") as tmp:
        batch_file = Path(tmp) / "jobs.json"
        batch_file.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")
        cmd = [
            runtime["python"], str(worker),
            "--mode", mode,
            "--model-dir", model_dir,
            "--batch", str(batch_file),
        ]
        if mode == "tts":
            for flag, key in (
                ("--base-model-dir", "base_model_dir"),
                ("--anchors-cache-dir", "anchors_cache_dir"),
                ("--custom-voice-revision", "tts_model_revision"),
            ):
                if runtime.get(key):
                    cmd.extend([flag, runtime[key]])
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Qwen3 MLX {mode} failed: {(proc.stderr or proc.stdout).strip()[-1500:]}")


def prepare(source: Path, output: Path, *, provider: str | None = None,
            voice_override: str | None = None, language_override: str | None = None,
            align_supplied: bool = False, continuous: bool = False,
            continuous_max_chars: int = CONTINUOUS_MAX_CHARS) -> dict:
    if type(continuous_max_chars) is not int or continuous_max_chars <= 0:
        raise ValueError("continuous_max_chars must be a positive integer")
    source, output = source.resolve(), output.resolve()
    board = read_storyboard(source)
    if language_override:
        board["language"] = language_override
    language = board.setdefault("language", "zh-CN")

    if output.exists() and any(output.iterdir()) and not owned_speech_dir(output):
        raise ValueError("Speech output must be empty or owned by prepare_speech")

    session_path = output / "speech-session.json"
    session_exists = session_path.exists()
    session = None
    if session_exists:
        session = json.loads(session_path.read_text(encoding="utf-8"))
        if not isinstance(session, dict) or session.get("version") != 1:
            raise ValueError("Invalid speech context; inspect it and use a new output directory")

    all_supplied = all("audio" in beat for scene in board["scenes"] for beat in scene["beats"])
    resolve_qwen_runtime = cache(manage_runtime.resolve_ready_runtime)
    resolved_provider = resolve_provider(provider, board, all_supplied, session, resolve_qwen_runtime)
    board["speech_provider"] = resolved_provider
    effective_continuous = continuous or bool(session_exists and session.get("synthesis_mode") == "continuous")
    if effective_continuous and (all_supplied or resolved_provider != "doubao"):
        raise ValueError("--continuous is currently supported only with provider 'doubao'")

    if voice_override:
        board["voice"] = voice_override
    elif not board.get("voice") and resolved_provider != "supplied":
        board["voice"] = default_voice_for(resolved_provider, language)

    section_id = None
    if resolved_provider == "doubao":
        if session_exists:
            if not isinstance(session.get("section_id"), str):
                raise ValueError("Invalid speech context; inspect it and use a new output directory")
            section_id = str(uuid.UUID(session["section_id"]))
        else:
            section_id = str(uuid.uuid4())
    elif session_exists and session.get("provider") and session.get("provider") != resolved_provider:
        raise ValueError("Speech provider changed for existing output directory; use a new output directory")

    qwen_runtime = None
    qwen_settings = {}
    if resolved_provider == "qwen3-mlx" and not all_supplied:
        import qwen3_mlx_tts as qwen

        speed = board.get("speed", 1.0)
        if type(speed) not in (int, float) or not 0.5 <= speed <= 2.0:
            raise ValueError("Storyboard speed must be between 0.5 and 2.0")
        qwen_runtime = resolve_qwen_runtime()
        if not qwen_runtime:
            raise ValueError(
                "SETUP_REQUIRED: Local Qwen3-TTS MLX runtime is not installed. "
                "Inspect host readiness with `manage_runtime.py inspect --json` and run `manage_runtime.py setup` after user approval."
            )
        qwen_settings = {
            "speed": speed, "tts_mode": "custom-voice", "seed": qwen.SEED,
            "instruction": qwen.stable_instruction_for(language),
        }
        if qwen_runtime.get("base_model_dir"):
            voice = board["voice"].lower()
            prefix = qwen.language_prefix(language)
            revision = qwen_runtime["tts_model_revision"]
            anchor = qwen.read_cached_anchor(Path(qwen_runtime["anchors_cache_dir"]), voice, prefix, revision)
            identity = qwen.anchor_identity_for(voice, prefix, anchor, revision)
            if identity:
                qwen_settings.update(
                    tts_mode="base-icl", base_model_revision=qwen_runtime["base_model_revision"],
                    anchor_identity=identity, instruction=None,
                    anchor_ref_text=anchor["ref_text"] if anchor and anchor["source"] == "custom" else qwen.bootstrap_ref_text(language),
                )

    jobs = []
    need_supplied_align = False
    for scene in board["scenes"]:
        layout = scene.get("layout")
        if layout == "flow":
            focus_count = len(scene["items"])
        elif layout == "code":
            focus_count = len(scene["code"].split("\n"))
        elif layout == "title":
            focus_count = 0
        else:
            focus_count = None
        for index, beat in enumerate(scene["beats"]):
            name = f"{scene['id']}-{index}"
            ranges = anchor_ranges(beat["narration"], beat.get("anchors", []))
            state = {key: beat[key] for key in ["focus", "show"] if key in beat}
            for _, _, anchor in ranges:
                state.update({key: anchor[key] for key in ["focus", "show"] if key in anchor})
                validate_visual(state, focus_count, name)
            delivery = beat.get("delivery", {})
            supplied = (source.parent / beat["audio"]).resolve() if "audio" in beat else None
            if supplied:
                if beat.get("words"):
                    align_words(beat["narration"], beat["words"])
                    validate_audio_words(supplied, beat["words"])
                    request = {
                        "provider": "supplied",
                        "text": beat["narration"],
                        "source_audio_sha256": digest(supplied),
                        "supplied_words": beat["words"],
                    }
                elif align_supplied:
                    info = media_info(supplied)
                    if not any(stream.get("codec_type") == "audio" for stream in info.get("streams", [])):
                        raise ValueError(f"{supplied.name}: no audio stream")
                    need_supplied_align = True
                    request = {
                        "provider": "supplied-aligned",
                        "text": beat["narration"],
                        "language": language,
                        "source_audio_sha256": digest(supplied),
                    }
                else:
                    raise ValueError(
                        f"{name}: supplied audio requires words for speech preparation "
                        "(or pass --align-supplied when the local Qwen3 MLX runtime is installed)"
                    )
            else:
                if resolved_provider == "supplied":
                    raise ValueError(f"{name}: provider 'supplied' requires audio on every beat")
                request = {
                    "provider": resolved_provider,
                    "text": beat["narration"],
                    "voice": board["voice"],
                    "language": language,
                    "speed": delivery.get("speed", 1),
                    "format": "wav",
                    "enable_subtitle": True,
                }
                if resolved_provider == "doubao":
                    request["instruction"] = delivery.get("instruction", default_instruction_for(language))
                    request["section_id"] = section_id
                elif resolved_provider == "qwen3-mlx":
                    request.update(qwen_settings)

            if request["provider"] != "supplied":
                spoken_narration = "".join(spoken for _, spoken in pronunciation_spans(board, beat))
                if spoken_narration != request["text"]:
                    request["spoken_narration"] = spoken_narration

            audio = output / f"{name}{supplied.suffix if supplied else '.wav'}"
            timing = output / f"{name}.words.json"
            record = output / f"{name}.request.json"
            jobs.append({
                "name": name,
                "beat": beat,
                "supplied": supplied,
                "request": request,
                "audio": audio,
                "timing": timing,
                "record": record,
                "ranges": ranges,
                "seamless_next": False,
            })

    continuous_groups: list[list[int]] = []
    if effective_continuous:
        continuous_groups = group_continuous_jobs(jobs, continuous_max_chars)
        for chunk_index, group in enumerate(continuous_groups):
            for pos, job_index in enumerate(group):
                req = jobs[job_index]["request"]
                req["synthesis_mode"] = "continuous"
                req["continuous_chunk"] = chunk_index
                req["continuous_max_chars"] = continuous_max_chars
                jobs[job_index]["seamless_next"] = len(group) > 1 and pos < len(group) - 1

    checked_jobs = []
    for entry in jobs:
        name, audio, timing, record, request = (
            entry["name"], entry["audio"], entry["timing"], entry["record"], entry["request"],
        )
        present = [path.exists() for path in [audio, timing, record]]
        if any(present):
            if not all(present):
                raise ValueError(f"{name}: incomplete speech cache; inspect it and choose a new output directory")
            saved = json.loads(record.read_text(encoding="utf-8"))
            if not isinstance(saved, dict) or saved.get("request") != request or saved.get("audio_sha256") != digest(audio) or saved.get("timing_sha256") != digest(timing):
                raise ValueError(f"{name}: speech settings or cached files changed; use a new output directory")
        checked_jobs.append((
            entry["beat"], entry["supplied"], request, audio, timing, record,
            all(present), entry["ranges"], entry["seamless_next"],
        ))
    jobs = checked_jobs

    sequence = [{"audio": job[3].name, "request": job[2]} for job in jobs]
    fingerprint = hashlib.sha256(json.dumps(sequence, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if session_exists and session.get("request_sha256") != fingerprint:
        raise ValueError("Speech context or narration order changed; use a new output directory")

    generated = [job for job in jobs if job[1] is None]
    pending_generated = [job for job in generated if not job[6]]
    pending_supplied_align = [job for job in jobs if job[1] is not None and not job[6] and not job[0].get("words")]

    if pending_generated and (session_exists or any(job[6] for job in generated)):
        raise ValueError("Incomplete speech context; use a new output directory to regenerate the continuous narration")

    if pending_generated and resolved_provider == "doubao":
        missing = [name for name in ["DOUBAO_APPID", "DOUBAO_ACCESS_TOKEN"] if not os.environ.get(name)]
        if missing:
            raise ValueError(f"Missing environment variables: {', '.join(missing)}")
    if pending_supplied_align and not qwen_runtime:
        qwen_runtime = resolve_qwen_runtime()
        if not qwen_runtime:
            raise ValueError("SETUP_REQUIRED: --align-supplied requires the local Qwen3 MLX runtime (`manage_runtime.py setup`).")

    output.mkdir(parents=True, exist_ok=True)
    (output / ".motion-explainer-speech").write_text("motion-explainer-speech-v1\n", encoding="utf-8")

    if pending_generated:
        session_payload = {"version": 1, "provider": resolved_provider, "request_sha256": fingerprint}
        if section_id is not None:
            session_payload["section_id"] = section_id
        if effective_continuous:
            session_payload["synthesis_mode"] = "continuous"
        with session_path.open("x", encoding="utf-8") as stream:
            json.dump(session_payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")

    synthesized = 0
    # Copy any uncached supplied audio first
    for beat, supplied, request, audio, timing, record, cached, _, _ in jobs:
        if cached or not supplied:
            continue
        shutil.copyfile(supplied, audio)
        if beat.get("words"):
            write_json(timing, {"text": beat["narration"], "words": beat["words"]})
            write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})

    # Run provider synthesis for pending generated beats
    if pending_generated:
        if resolved_provider == "doubao":
            if effective_continuous:
                chunk_map: dict[int, list] = {}
                for item in pending_generated:
                    chunk_map.setdefault(item[2]["continuous_chunk"], []).append(item)
                for chunk_idx in sorted(chunk_map):
                    chunk = chunk_map[chunk_idx]
                    if len(chunk) == 1:
                        _, _, request, audio, timing, record, _, _, _ = chunk[0]
                        volcengine_tts.synthesize(
                            request.get("spoken_narration", request["text"]), board["voice"], audio,
                            instruction=request["instruction"], speed=request["speed"],
                            timestamps=timing, audio_format="wav", section_id=section_id,
                        )
                        synthesized += 1
                        write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})
                    else:
                        spokens = [item[2].get("spoken_narration", item[2]["text"]) for item in chunk]
                        first_req = chunk[0][2]
                        with tempfile.TemporaryDirectory(prefix=".continuous-doubao-", dir=output) as tmp:
                            master_wav = Path(tmp) / "master.wav"
                            master_timing = Path(tmp) / "master.words.json"
                            volcengine_tts.synthesize(
                                "\n".join(spokens), board["voice"], master_wav,
                                instruction=first_req["instruction"], speed=first_req["speed"],
                                timestamps=master_timing, audio_format="wav", section_id=section_id,
                            )
                            raw_data = json.loads(master_timing.read_text(encoding="utf-8"))
                            beat_words_list = partition_continuous_words(spokens, raw_data["words"])
                            targets = [
                                (spoken, item[3], item[4])
                                for spoken, item in zip(spokens, chunk)
                            ]
                            slice_wav_and_words(master_wav, beat_words_list, targets)
                        for _, _, request, audio, timing, record, _, _, _ in chunk:
                            synthesized += 1
                            write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})
            else:
                for _, _, request, audio, timing, record, _, _, _ in pending_generated:
                    volcengine_tts.synthesize(
                        request.get("spoken_narration", request["text"]), board["voice"], audio,
                        instruction=request["instruction"], speed=request["speed"],
                        timestamps=timing, audio_format="wav", section_id=section_id,
                    )
                    synthesized += 1
                    write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})
        elif resolved_provider == "qwen3-mlx":
            tts_batch = [
                {
                    "text": request.get("spoken_narration", request["text"]),
                    "voice": board["voice"],
                    "language": language,
                    "instruction": request["instruction"],
                    "speed": request["speed"],
                    "anchor_identity": request.get("anchor_identity"),
                    "anchor_ref_text": request.get("anchor_ref_text"),
                    "output": str(audio),
                }
                for _, _, request, audio, _, _, _, _, _ in pending_generated
            ]
            run_qwen3_mlx_batch(qwen_runtime, "tts", tts_batch)
            align_batch = [
                {
                    "audio": str(audio),
                    "text": request.get("spoken_narration", request["text"]),
                    "language": language,
                    "timestamps": str(timing),
                }
                for _, _, request, audio, timing, _, _, _, _ in pending_generated
            ]
            run_qwen3_mlx_batch(qwen_runtime, "align", align_batch)
            for _, _, request, audio, timing, record, _, _, _ in pending_generated:
                synthesized += 1
                write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})
        elif resolved_provider == "edge":
            for _, _, request, audio, timing, record, _, _, _ in pending_generated:
                run_edge_tts(
                    request.get("spoken_narration", request["text"]), board["voice"],
                    language, request["speed"], audio, timing,
                )
                synthesized += 1
                write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})
        else:
            raise ValueError(f"Unsupported speech provider: {resolved_provider!r}")

    if pending_supplied_align:
        align_batch = [
            {"audio": str(audio), "text": request.get("spoken_narration", request["text"]),
             "language": language, "timestamps": str(timing)}
            for _, _, request, audio, timing, _, _, _, _ in pending_supplied_align
        ]
        run_qwen3_mlx_batch(qwen_runtime, "align", align_batch)
        for _, _, request, audio, timing, record, _, _, _ in pending_supplied_align:
            write_json(record, {"request": request, "audio_sha256": digest(audio), "timing_sha256": digest(timing)})

    result = copy.deepcopy(board)
    prepared = [beat for scene in result["scenes"] for beat in scene["beats"]]
    for target, (beat, _, request, audio, timing, _, _, ranges, seamless_next) in zip(prepared, jobs):
        data = json.loads(timing.read_text(encoding="utf-8"))
        supplied_words = request["provider"] == "supplied"
        expected = request["text"] if supplied_words else request.get("spoken_narration", request["text"])
        if not isinstance(data, dict) or data.get("text") != expected:
            raise ValueError(f"{audio.name}: saved narration differs from the input")
        spans = [(expected, expected)] if supplied_words else pronunciation_spans(board, beat)
        words, mapping = project_words(spans, data["words"])
        validate_audio_words(audio, words)
        target.update(audio=audio.name, words=words)
        if seamless_next and "pause_ms" not in beat:
            target["pause_ms"] = 0
        if "anchors" in beat:
            target["cues"] = make_cues(mapping, ranges)

    path = output / "storyboard.json"
    write_json(path, result)
    read_storyboard(path)
    return {
        "storyboard": str(path),
        "provider": resolved_provider,
        "voice": board.get("voice"),
        "language": language,
        "beats": len(jobs),
        "synthesized": synthesized,
        "reused": len(jobs) - synthesized,
        **({"synthesis_mode": "continuous", "continuous_chunks": len(continuous_groups)} if effective_continuous else {}),
        **({"tts_mode": qwen_settings.get("tts_mode")} if resolved_provider == "qwen3-mlx" else {}),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prepare narrated audio and word-level timing across TTS providers")
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--provider", choices=["auto", "doubao", "qwen3-mlx", "edge", "supplied"])
    parser.add_argument("--voice", help="Override storyboard voice ID")
    parser.add_argument("--language", help="Override storyboard BCP-47 language code (e.g. zh-CN, en-US)")
    parser.add_argument("--align-supplied", action="store_true", help="Run local Qwen3-ForcedAligner on supplied audio without words")
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Synthesize consecutive Doubao beats in continuous chunks and slice into per-beat WAVs for uniform long-form pacing",
    )
    args = parser.parse_args(argv)
    try:
        print(json.dumps(
            prepare(
                args.storyboard, args.out,
                provider=args.provider,
                voice_override=args.voice,
                language_override=args.language,
                align_supplied=args.align_supplied,
                continuous=args.continuous,
            ),
            ensure_ascii=False,
        ))
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
        message = str(exc)
        for name in ["DOUBAO_APPID", "DOUBAO_ACCESS_TOKEN"]:
            if os.environ.get(name):
                message = message.replace(os.environ[name], "[redacted]")
        print(message[:1000], file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
