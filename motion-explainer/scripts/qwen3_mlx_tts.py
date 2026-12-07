#!/usr/bin/env python3
"""Local Apple Silicon MLX worker for Qwen3-TTS 1.7B and Qwen3-ForcedAligner 0.6B.

Executed inside the managed runtime venv created by manage_runtime.py.
Runs TTS and ForcedAligner in separate invocations so GPU memory never stacks.
"""

from __future__ import annotations

import argparse
from array import array
from dataclasses import dataclass
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile
import traceback
import wave


LANG_MAP = {
    "zh": "Chinese",
    "en": "English",
    "ja": "Japanese",
    "ko": "Korean",
    "fr": "French",
    "de": "German",
    "es": "Spanish",
    "pt": "Portuguese",
    "it": "Italian",
    "ru": "Russian",
}


NATIVE_SPEAKER_LANGUAGES = {
    "serena": "zh", "vivian": "zh", "uncle_fu": "zh", "dylan": "zh", "eric": "zh",
    "aiden": "en", "ryan": "en", "ono_anna": "ja", "sohee": "ko",
}
BOOTSTRAP_REF_TEXTS = {
    "zh": "窗边摆着一张木桌，桌上有一本打开的书。早晨的阳光照进屋里，墙上的时钟还在慢慢走着。",
    "en": ("A small table stands by the window. An open book rests on top, "
           "and the morning light falls gently across its pages."),
    "ja": "窓のそばに小さな机があります。机の上には開いた本があり、朝の光がそのページを静かに照らしています。",
    "ko": "창가에 작은 나무 탁자가 있습니다. 탁자 위에는 펼쳐 둔 책이 있고, 아침 햇살이 그 페이지를 비춥니다.",
}
STABLE_INSTRUCTIONS = {
    "zh": "用平静、自然的旁白语气朗读。语速、音高和音量保持稳定，按标点自然停顿。",
    "en": "Read as calm, natural narration. Keep a steady pace, pitch, and volume, with natural pauses at punctuation.",
    "ja": "落ち着いた自然なナレーションで、速さと声の高さ、音量を一定に保ち、句読点で自然に間を取ってください。",
    "ko": "차분하고 자연스러운 내레이션으로 읽으세요. 속도와 음높이, 음량을 일정하게 유지하고 문장 부호에서 자연스럽게 쉬세요.",
}
SEED = 42
SAMPLE_RATE = 24000
TOKENS_PER_SECOND = 12.5
LOW_VARIANCE_SAMPLING = {
    "temperature": 0.35, "top_p": 0.8, "top_k": 20, "repetition_penalty": 1.05,
}
CJK = r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]"
SPEECH_UNIT_PATTERN = re.compile(rf"({CJK})|(?:(?!{CJK})[^\W_])+", re.UNICODE)
CACHE_COMPONENT = re.compile(r"[a-z0-9_]+")


def language_prefix(code: str) -> str:
    return (code or "zh").lower().split("-")[0].split("_")[0]


def qwen_language(code: str) -> str:
    return LANG_MAP.get(language_prefix(code), "auto")


def stable_instruction_for(language: str) -> str:
    return STABLE_INSTRUCTIONS.get(language_prefix(language), STABLE_INSTRUCTIONS["en"])


def bootstrap_ref_text(language: str) -> str:
    return BOOTSTRAP_REF_TEXTS.get(language_prefix(language), BOOTSTRAP_REF_TEXTS["en"])


def is_anchor_eligible(voice: str, language: str) -> bool:
    return NATIVE_SPEAKER_LANGUAGES.get(voice.lower()) == language_prefix(language)


def anchor_identity_for(voice: str, language: str, anchor: dict | None, revision: str | None) -> str | None:
    if anchor and anchor["source"] == "custom":
        return f"custom:{anchor['audio_sha256']}"
    return f"auto:{revision}" if is_anchor_eligible(voice, language) else None


def _anchor_paths(cache_dir: Path, voice: str, lang_prefix: str) -> tuple[Path, Path]:
    if any(not CACHE_COMPONENT.fullmatch(part) for part in (voice, lang_prefix)):
        raise ValueError("Invalid voice or language in Qwen3-TTS anchor cache path")
    voice_dir = cache_dir / voice
    anchor_dir = voice_dir / lang_prefix
    wav = anchor_dir / "anchor.wav"
    manifest = anchor_dir / "anchor.json"
    if any(path.is_symlink() for path in (cache_dir.parent, cache_dir, voice_dir, anchor_dir, wav, manifest)):
        raise ValueError(f"Symlink in Qwen3-TTS anchor cache path: {anchor_dir}")
    if cache_dir.resolve() not in wav.resolve().parents:
        raise ValueError(f"Qwen3-TTS anchor escapes the cache directory: {wav}")
    return wav, manifest


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_cached_anchor(
    cache_dir: Path, voice: str, lang_prefix: str, custom_voice_revision: str | None = None,
) -> dict | None:
    wav, manifest = _anchor_paths(cache_dir, voice, lang_prefix)
    try:
        if not (manifest.is_file() and wav.is_file() and wav.stat().st_size > 0):
            return None
        meta = json.loads(manifest.read_text(encoding="utf-8"))
        if (not isinstance(meta, dict) or meta.get("schema_version") != 1
                or meta.get("voice") != voice or meta.get("language") != lang_prefix
                or not isinstance(meta.get("ref_text"), str) or not meta["ref_text"].strip()):
            return None
        if meta.get("source") != "custom" and (
            meta.get("source") != "auto" or meta.get("custom_voice_revision") != custom_voice_revision
            or meta["ref_text"] != bootstrap_ref_text(lang_prefix)
        ):
            return None
        if _sha256(wav) == meta.get("audio_sha256"):
            return {**meta, "audio_path": wav}
    except (OSError, ValueError):
        pass
    return None


def speech_units(text: str) -> float:
    cjk = words = 0
    for match in SPEECH_UNIT_PATTERN.finditer(text):
        if match[1]:
            cjk += 1
        else:
            words += 1
    return cjk + 1.2 * words


def expected_duration(units: float) -> float:
    return max(2.0, units / 4.2)


def max_tokens_for(units: float) -> int:
    return min(1200, max(180, round(expected_duration(units) * 3.0 * TOKENS_PER_SECOND)))


def _pick_f0_lag(correlations: list[float], first_lag: int) -> float | None:
    threshold = max(0.55, 0.90 * max(correlations[1:-1]))
    for index in range(1, len(correlations) - 1):
        left, peak, right = correlations[index - 1:index + 2]
        if peak >= threshold and peak > left and peak >= right:
            offset = 0.5 * (left - right) / (left - 2 * peak + right)
            return first_lag + index + offset
    return None


def estimate_f0_hz(audio, sr: int) -> float | None:
    decimation = 2 if sr >= 16000 else 1
    rate = sr / decimation
    low = max(2, math.ceil(rate / 450))
    high = math.floor(rate / 65)
    window = min(len(audio), round(sr * 0.06))
    if high <= low or window // decimation < 2 * high:
        return None
    voiced = []
    for start in sorted({round((len(audio) - window) * fraction) for fraction in (0.1, 0.3, 0.5, 0.7, 0.9)}):
        samples = [float(sample) for sample in audio[start:start + window:decimation]]
        average = sum(samples) / len(samples)
        centered = [sample - average for sample in samples]
        if max(map(abs, centered)) < 1e-4:
            continue
        energy = [0.0]
        for sample in centered:
            energy.append(energy[-1] + sample * sample)
        correlations = []
        for lag in range(low - 1, high + 2):
            cross = sum(a * b for a, b in zip(centered, centered[lag:]))
            denominator = math.sqrt(energy[len(centered) - lag] * (energy[-1] - energy[lag]))
            correlations.append(cross / denominator if denominator else 0.0)
        lag = _pick_f0_lag(correlations, low - 1)
        if lag is not None:
            voiced.append(rate / lag)
    return median(voiced) if voiced else None


def rms_dbfs(audio) -> float:
    if not len(audio):
        return -math.inf
    peak = max(map(abs, audio))
    threshold = max(1e-4, 0.02 * peak)
    active_sum = active_count = total = 0
    for sample in audio:
        square = float(sample) ** 2
        total += square
        if abs(sample) >= threshold:
            active_sum += square
            active_count += 1
    power = active_sum / active_count if active_count >= 0.05 * len(audio) else total / len(audio)
    return 10 * math.log10(power) if power else -math.inf


def linear_gain_normalize(audio, target_dbfs: float = -18.0) -> array:
    dbfs = rms_dbfs(audio)
    if dbfs == -math.inf:
        return array("f", audio)
    gain = min(10 ** ((target_dbfs - dbfs) / 20), 0.95 / max(map(abs, audio)))
    return array("f", (sample * gain for sample in audio))


def _write_pcm16(path: Path, audio, sr: int) -> None:
    pcm = array("h", (max(-32768, min(32767, round(sample * 32768))) for sample in audio))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, sr, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())


def _read_pcm16(path: Path) -> array:
    with wave.open(str(path), "rb") as wav:
        pcm = array("h")
        pcm.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        pcm.byteswap()
    return array("f", (sample / 32768 for sample in pcm))


def _estimate_anchor_f0(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as wav:
            if (wav.getnchannels(), wav.getsampwidth()) != (1, 2):
                return None
            sample_rate = wav.getframerate()
        return estimate_f0_hz(_read_pcm16(path), sample_rate)
    except (OSError, EOFError, ValueError, wave.Error):
        return None


def _as_samples(data) -> array:
    return array("f", data.tolist() if hasattr(data, "tolist") else data)


def _collect_audio(chunks) -> tuple[array, int]:
    audio = array("f")
    sr = SAMPLE_RATE
    for item in chunks:
        samples = _as_samples(item.audio)
        if samples:
            audio.extend(samples)
            sr = getattr(item, "sample_rate", None) or sr
    return audio, sr


def finalize_audio(
    audio, sr: int, output: Path, speed: float = 1.0, *, write_wav_fn=_write_pcm16,
) -> None:
    if not len(audio):
        raise RuntimeError(f"Qwen3-TTS produced empty audio for {output.name}")
    if not 0.5 <= speed <= 2.0:
        raise ValueError("Speed must be between 0.5 and 2.0")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".qwen-audio-", dir=output.parent) as tmp:
        final = Path(tmp) / "final.wav"
        if abs(speed - 1.0) > 1e-3 or sr != SAMPLE_RATE:
            raw = Path(tmp) / "raw.wav"
            filtered = Path(tmp) / "filtered.wav"
            write_wav_fn(raw, linear_gain_normalize(audio), sr)
            filters = ["-af", f"atempo={speed:.4f}"] if abs(speed - 1.0) > 1e-3 else []
            proc = subprocess.run([
                "ffmpeg", "-v", "error", "-i", str(raw), *filters,
                "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(filtered),
            ], capture_output=True, text=True)
            if proc.returncode:
                raise RuntimeError(f"ffmpeg failed for {output.name}: {proc.stderr[-1300:]}")
            audio = _read_pcm16(filtered)
            if not len(audio):
                raise RuntimeError(f"ffmpeg produced empty audio for {output.name}")
        write_wav_fn(final, linear_gain_normalize(audio), SAMPLE_RATE)
        final.replace(output)


@dataclass
class Candidate:
    audio: array
    sample_rate: int
    duration: float
    f0_hz: float | None
    rate: float
    hard_penalty: int

    @classmethod
    def from_chunks(cls, chunks, units: float, max_tokens: int) -> Candidate:
        audio, sr = _collect_audio(chunks)
        expected = expected_duration(units)
        duration = len(audio) / sr
        too_long = duration > max(expected * 2.3, expected + 8.0) or duration >= max_tokens / TOKENS_PER_SECOND * 0.95
        too_short = duration < 0.25 or (units >= 6 and duration < max(0.8, expected * 0.40))
        penalty = 2 if not audio else int(too_long or too_short)
        f0 = estimate_f0_hz(audio, sr) if not penalty else None
        return cls(audio, sr, duration, f0, units / duration if duration else 0.0, penalty)


def qa_score(candidate: Candidate, reference_f0: float | None, reference_rate: float | None) -> tuple[int, int, float]:
    pitch_drift = abs(12 * math.log2(candidate.f0_hz / reference_f0)) if candidate.f0_hz and reference_f0 else 0.0
    rate_drift = abs(candidate.rate / reference_rate - 1) if candidate.duration and reference_rate else 0.0
    needs_retry = bool(candidate.hard_penalty or pitch_drift > 1.2 or rate_drift > 0.18)
    return int(needs_retry), candidate.hard_penalty, pitch_drift / 1.2 + rate_drift / 0.18


def _bootstrap_anchor(
    model, cache_dir: Path, voice: str, prefix: str, revision: str | None, seed_fn, write_wav_fn,
) -> dict:
    import fcntl

    wav, manifest = _anchor_paths(cache_dir, voice, prefix)
    wav.parent.mkdir(parents=True, exist_ok=True)
    lock_fd = os.open(wav.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        cached = read_cached_anchor(cache_dir, voice, prefix, revision)
        if cached:
            return cached
        if manifest.is_file():
            try:
                previous = json.loads(manifest.read_text(encoding="utf-8"))
            except ValueError:
                previous = None
            if isinstance(previous, dict) and previous.get("source") == "custom":
                raise ValueError(f"Invalid custom Qwen3-TTS anchor: {manifest}")

        text = bootstrap_ref_text(prefix)
        # The ten-second reference can exceed the usual cap for short Latin word runs.
        cap = max(max_tokens_for(speech_units(text)), 250)
        for seed in (SEED, SEED + 100, SEED + 200):
            seed_fn(seed)
            chunks = model.generate_custom_voice(
                text=text, speaker=voice, language=qwen_language(prefix),
                instruct=stable_instruction_for(prefix), max_tokens=cap, **LOW_VARIANCE_SAMPLING,
            )
            audio, sr = _collect_audio(chunks)
            duration = len(audio) / sr
            f0_hz = estimate_f0_hz(audio, sr) if 5.0 <= duration <= 18.0 and sr == SAMPLE_RATE else None
            if f0_hz:
                break
        else:
            raise RuntimeError(f"Qwen3-TTS could not bootstrap a voiced 5–18 second anchor for {voice}/{prefix}")

        with tempfile.TemporaryDirectory(prefix=".bootstrap-", dir=wav.parent) as tmp:
            new_wav = Path(tmp) / wav.name
            new_manifest = Path(tmp) / manifest.name
            write_wav_fn(new_wav, linear_gain_normalize(audio), SAMPLE_RATE)
            meta = {
                "schema_version": 1, "source": "auto", "voice": voice, "language": prefix,
                "ref_text": text, "custom_voice_revision": revision,
                "audio_sha256": _sha256(new_wav), "duration_seconds": round(duration, 4),
                "f0_hz": round(f0_hz, 2),
            }
            new_manifest.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            new_wav.replace(wav)
            new_manifest.replace(manifest)
        return {**meta, "audio_path": wav}
    finally:
        os.close(lock_fd)


def _synthesize_group(model, group, voice, prefix, anchor, seed_fn, load_audio_fn, write_wav_fn) -> dict:
    language = qwen_language(prefix)
    ref_audio = None
    anchor_f0 = None
    if anchor:
        ref_audio = load_audio_fn(str(anchor["audio_path"]), sample_rate=SAMPLE_RATE)
        if _sha256(anchor["audio_path"]) != anchor["audio_sha256"]:
            raise RuntimeError("Qwen3-TTS anchor audio changed during speech preparation")
        anchor_f0 = anchor.get("f0_hz")
        if anchor_f0 is None:
            anchor_f0 = _estimate_anchor_f0(anchor["audio_path"])

    def generate(job, units, seed, temperature=LOW_VARIANCE_SAMPLING["temperature"]):
        seed_fn(seed)
        max_tokens = max_tokens_for(units)
        options = dict(text=job["text"], language=language, max_tokens=max_tokens, **LOW_VARIANCE_SAMPLING)
        options["temperature"] = temperature
        if anchor:
            # mlx_audio Model.generate clamps repetition_penalty to >= 1.5,
            # causing progressive acceleration in Base-ICL narration.
            chunks = model._generate_icl(ref_audio=ref_audio, ref_text=anchor["ref_text"], **options)
        else:
            chunks = model.generate_custom_voice(speaker=voice, instruct=stable_instruction_for(prefix), **options)
        return Candidate.from_chunks(chunks, units, max_tokens)

    initial = []
    for index, job in group:
        units = speech_units(job["text"])
        initial.append((index, job, units, generate(job, units, SEED)))
    valid = [candidate for _, _, _, candidate in initial if not candidate.hard_penalty]
    f0_values = [candidate.f0_hz for candidate in valid if candidate.f0_hz]
    reference_f0 = median(f0_values) if len(f0_values) >= 2 else None
    if type(anchor_f0) in (int, float) and 0 < anchor_f0 < math.inf:
        pool = [*f0_values, anchor_f0]
        if len(group) == 1:
            reference_f0 = anchor_f0
        elif len(pool) >= 2:
            reference_f0 = median(pool)
    reference_rate = median(candidate.rate for candidate in valid) if len(valid) >= 2 else None

    results = {}
    for index, job, units, best in initial:
        score = qa_score(best, reference_f0, reference_rate)
        for seed, temperature in ((SEED + 100, 0.35), (SEED + 200, 0.45)):
            if not score[0]:
                break
            candidate = generate(job, units, seed, temperature=temperature)
            candidate_score = qa_score(candidate, reference_f0, reference_rate)
            if candidate_score < score:
                best, score = candidate, candidate_score
        output = Path(job["output"])
        finalize_audio(
            best.audio, best.sample_rate, output, float(job.get("speed", 1.0)),
            write_wav_fn=write_wav_fn,
        )
        results[index] = {"output": str(output), "voice": voice, "language": language}
    return results


def run_tts_batch(
    model_dir: Path, jobs: list[dict], *,
    base_model_dir: Path | None = None, anchors_cache_dir: Path | None = None,
    custom_voice_revision: str | None = None, load_model_fn=None, load_audio_fn=None,
    write_wav_fn=_write_pcm16, seed_fn=None, clear_cache_fn=None,
) -> list[dict]:
    if not jobs:
        return []
    if load_model_fn is None:
        from mlx_audio.tts.utils import load_model as load_model_fn
    if load_audio_fn is None:
        from mlx_audio.utils import load_audio as load_audio_fn
    if seed_fn is None or clear_cache_fn is None:
        import mlx.core as mx

        seed_fn = seed_fn or mx.random.seed
        clear_cache_fn = clear_cache_fn or mx.clear_cache

    groups = {}
    for index, job in enumerate(jobs):
        key = ((job.get("voice") or "serena").lower(), language_prefix(job.get("language", "zh-CN")))
        groups.setdefault(key, []).append((index, job))

    anchors = {}
    bootstrap = []
    if base_model_dir and anchors_cache_dir:
        for key, group in groups.items():
            anchor = read_cached_anchor(anchors_cache_dir, *key, custom_voice_revision)
            identity = anchor_identity_for(*key, anchor, custom_voice_revision)
            if identity:
                if anchor:
                    anchors[key] = anchor
                else:
                    bootstrap.append(key)
            for _, job in group:
                ref_text = anchor["ref_text"] if anchor else bootstrap_ref_text(key[1])
                if (("anchor_identity" in job and job["anchor_identity"] != identity)
                        or (job.get("anchor_ref_text") and job["anchor_ref_text"] != ref_text)):
                    raise RuntimeError("Qwen3-TTS anchor changed during speech preparation")

    if bootstrap:
        model = load_model_fn(model_dir)
        try:
            for key in bootstrap:
                anchor = _bootstrap_anchor(model, anchors_cache_dir, *key, custom_voice_revision, seed_fn, write_wav_fn)
                if anchor["source"] == "custom" and any("anchor_identity" in job for _, job in groups[key]):
                    raise RuntimeError("Qwen3-TTS anchor changed during speech preparation")
                anchors[key] = anchor
        except BaseException as exc:
            # Failed generation may retain the model through generator frames.
            traceback.clear_frames(exc.__traceback__)
            raise
        finally:
            del model
            gc.collect()
            clear_cache_fn()

    results = {}
    for use_base in (True, False):
        keys = [key for key in groups if (key in anchors) == use_base]
        if not keys:
            continue
        model = load_model_fn(base_model_dir if use_base else model_dir)
        try:
            for key in keys:
                results.update(_synthesize_group(
                    model, groups[key], *key, anchors.get(key), seed_fn, load_audio_fn, write_wav_fn,
                ))
        except BaseException as exc:
            traceback.clear_frames(exc.__traceback__)
            raise
        finally:
            del model
            gc.collect()
            clear_cache_fn()
    return [results[index] for index in range(len(jobs))]


def run_align_batch(model_dir: Path, jobs: list[dict]) -> list[dict]:
    from mlx_audio.stt.utils import load_model

    model = load_model(model_dir)
    results = []
    for job in jobs:
        audio_path = Path(job["audio"])
        ts_path = Path(job["timestamps"])
        text = job["text"]
        language = qwen_language(job.get("language", "zh-CN"))
        if language == "auto":
            language = "English"
        aligned = model.generate(str(audio_path), text=text, language=language)
        items = getattr(aligned, "items", aligned)
        words = []
        for item in items:
            if isinstance(item, dict):
                w_text = str(item.get("text", ""))
                start = float(item["start_time"])
                end = float(item["end_time"])
            else:
                w_text = str(getattr(item, "text", ""))
                start = float(getattr(item, "start_time", getattr(item, "start", 0.0)))
                end = float(getattr(item, "end_time", getattr(item, "end", 0.0)))
            if not math.isfinite(start + end) or start < 0 or end < start:
                raise RuntimeError("Qwen3-ForcedAligner returned invalid timestamps")
            words.append({"text": w_text, "start": round(start, 4), "end": round(end, 4)})
        if not words:
            raise RuntimeError(f"Qwen3-ForcedAligner returned no word timestamps for {audio_path.name}")
        ts_path.parent.mkdir(parents=True, exist_ok=True)
        ts_path.write_text(
            json.dumps({"text": text, "words": words}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        results.append({"timestamps": str(ts_path), "words": len(words)})
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local Qwen3-TTS or Qwen3-ForcedAligner batch jobs")
    parser.add_argument("--mode", choices=["tts", "align"], required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--base-model-dir", type=Path)
    parser.add_argument("--anchors-cache-dir", type=Path)
    parser.add_argument("--custom-voice-revision")
    parser.add_argument("--batch", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        jobs = json.loads(args.batch.read_text(encoding="utf-8"))
        if args.mode == "tts":
            out = run_tts_batch(
                args.model_dir, jobs, base_model_dir=args.base_model_dir, anchors_cache_dir=args.anchors_cache_dir,
                custom_voice_revision=args.custom_voice_revision,
            )
        else:
            out = run_align_batch(args.model_dir, jobs)
        print(json.dumps({"ok": True, "mode": args.mode, "results": out}, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(str(exc)[:1500], file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
