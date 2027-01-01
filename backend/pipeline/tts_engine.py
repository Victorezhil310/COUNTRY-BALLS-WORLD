"""AI Voice-Over Engine (Gemini 3.8 TTS -> Edge Neural TTS -> Kokoro ONNX Offline -> SAPI5 Fallback)."""

from __future__ import annotations

import asyncio
import base64
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import edge_tts
import numpy as np
import soundfile as sf

from backend.config import BACKEND_DIR, SUPPORTED_DUB_LANGUAGES, get_ffmpeg_path
from backend.pipeline.gemini_client import get_client

TTS_ASSETS_DIR = BACKEND_DIR / "assets" / "tts"
_KOKORO_LOCK = threading.Lock()
_KOKORO_INSTANCE = None


@dataclass
class WordTiming:
    text: str
    start: float
    end: float
    scene_index: int


def _get_kokoro():
    global _KOKORO_INSTANCE
    with _KOKORO_LOCK:
        if _KOKORO_INSTANCE is not None:
            return _KOKORO_INSTANCE
        model_path = TTS_ASSETS_DIR / "kokoro-v1.0.int8.onnx"
        voices_path = TTS_ASSETS_DIR / "voices-v1.0.bin"
        if model_path.exists() and voices_path.exists():
            from kokoro_onnx import Kokoro

            _KOKORO_INSTANCE = Kokoro(str(model_path), str(voices_path))
            return _KOKORO_INSTANCE
    return None


def _convert_to_wav_48k(src: Path, dst: Path) -> None:
    ffmpeg = get_ffmpeg_path()
    subprocess.run(
        [ffmpeg, "-y", "-i", str(src), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)],
        check=True,
        capture_output=True,
    )


async def _edge_tts_segment(text: str, voice: str, out_mp3: Path) -> List[Tuple[str, float, float]]:
    comm = edge_tts.Communicate(text, voice, rate="+6%", boundary="WordBoundary")
    words: List[Tuple[str, float, float]] = []
    audio_chunks: List[bytes] = []
    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.append(chunk["data"])
        elif ctype == "WordBoundary":
            wtxt = str(chunk.get("text", "")).strip()
            off = float(chunk.get("offset", 0)) / 1e7
            dur = float(chunk.get("duration", 0)) / 1e7
            if wtxt:
                words.append((wtxt, off, off + max(0.08, dur)))
    if not audio_chunks:
        raise RuntimeError("Edge TTS returned empty audio stream.")
    out_mp3.write_bytes(b"".join(audio_chunks))
    return words


def _try_edge_tts_with_fallback(text: str, primary_voice: str, language: str, out_mp3: Path) -> Optional[List[Tuple[str, float, float]]]:
    candidates = [primary_voice]
    if language == "en":
        for alt in ("en-US-BrianNeural", "en-GB-RyanNeural", "en-US-JennyNeural"):
            if alt not in candidates:
                candidates.append(alt)

    for v in candidates:
        try:
            return asyncio.run(_edge_tts_segment(text, v, out_mp3))
        except Exception:
            continue
    return None


def _try_kokoro_tts(text: str, language: str, mood: str, out_wav: Path) -> bool:
    """Offline neural TTS via Kokoro ONNX (never fails on WebSocket 1006)."""
    lang_map = {
        "en": ("en-us", "am_michael" if mood in ("dramatic", "suspense", "cinematic") else "af_heart"),
        "es": ("es", "em_alex"),
        "fr": ("fr-fr", "ff_siwis"),
        "hi": ("hi", "hm_omega"),
        "ja": ("ja", "jm_kumo"),
        "pt": ("pt-br", "pm_alex"),
    }
    if language not in lang_map:
        return False
    try:
        kokoro = _get_kokoro()
        if kokoro is None:
            return False
        k_lang, k_voice = lang_map[language]
        if k_voice not in kokoro.get_voices():
            k_voice = "am_michael"
        samples, sr = kokoro.create(text, voice=k_voice, speed=1.08, lang=k_lang)
        raw_wav = out_wav.with_suffix(".kokoro.wav")
        sf.write(str(raw_wav), samples.astype(np.float32), int(sr), subtype="PCM_16")
        _convert_to_wav_48k(raw_wav, out_wav)
        raw_wav.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def _try_gtts(text: str, language: str, out_wav: Path) -> bool:
    try:
        from gtts import gTTS

        tmp_mp3 = out_wav.with_suffix(".gtts.mp3")
        gTTS(text=text, lang=language, slow=False).save(str(tmp_mp3))
        _convert_to_wav_48k(tmp_mp3, out_wav)
        tmp_mp3.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def _try_sapi5_offline(text: str, out_wav: Path) -> bool:
    try:
        import pyttsx3

        tmp_wav = out_wav.with_suffix(".sapi.wav")
        engine = pyttsx3.init()
        engine.setProperty("rate", 172)
        engine.save_to_file(text, str(tmp_wav))
        engine.runAndWait()
        if tmp_wav.exists() and tmp_wav.stat().st_size > 1000:
            _convert_to_wav_48k(tmp_wav, out_wav)
            tmp_wav.unlink(missing_ok=True)
            return True
    except Exception:
        return False
    return False


def _try_gemini_tts_segment(text: str, style: str, out_wav: Path) -> bool:
    try:
        client = get_client(api_version="v1beta", timeout_ms=60_000)
        resp = client.interactions.create(
            model="gemini-3.8-flash-tts",
            input=[
                {
                    "type": "text",
                    "text": text,
                    "annotations": [
                        {
                            "type": "speech_metadata",
                            "speaker": "Narrator",
                            "style": style or "Engaging, crisp, expressive documentary storyteller",
                        }
                    ],
                }
            ],
            response_modalities=["audio"],
            response_format={"type": "audio", "mime_type": "audio/wav"},
        )
        if getattr(resp, "output_audio", None) and resp.output_audio.data:
            raw_wav = out_wav.with_suffix(".raw.wav")
            raw_wav.write_bytes(base64.b64decode(resp.output_audio.data))
            _convert_to_wav_48k(raw_wav, out_wav)
            raw_wav.unlink(missing_ok=True)
            return True
    except Exception:
        return False
    return False


def _normalize_speech(data: np.ndarray, target_rms: float = 0.16) -> np.ndarray:
    data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    rms = float(np.sqrt(np.mean(data ** 2))) if len(data) else 0.0
    if rms > 1e-5:
        gain = min(4.5, target_rms / rms)
        data = np.clip(data * gain, -0.92, 0.92)
    return data


def synthesize_narration_tracks(
    scenes_text: List[Tuple[int, str, str]],
    work_dir: Path,
    language: str = "en",
    tts_preference: str = "auto",
) -> Tuple[Path, List[Tuple[float, float]], List[WordTiming]]:
    """
    Synthesize each scene's narration track with automatic multi-engine failover:
    Gemini 3.8 TTS (if chosen/paid) -> Edge Neural -> Kokoro ONNX (offline neural) -> gTTS -> SAPI5.
    """
    tts_dir = work_dir / f"tts_{language}"
    tts_dir.mkdir(parents=True, exist_ok=True)

    lang_cfg = SUPPORTED_DUB_LANGUAGES.get(language, SUPPORTED_DUB_LANGUAGES["en"])
    voice = lang_cfg["edge_voice"]

    sr = 48000
    pause_samples = int(0.16 * sr)
    silence_pad = np.zeros(pause_samples, dtype=np.float32)

    all_audio: List[np.ndarray] = []
    scene_timings: List[Tuple[float, float]] = []
    word_timings: List[WordTiming] = []
    cursor_sec = 0.0

    def _synth_one(item: Tuple[int, str, str]) -> Tuple[int, np.ndarray, List[Tuple[str, float, float]]]:
        idx, text, mood = item
        clean_text = " ".join((text or "").split()) or "..."
        seg_wav = tts_dir / f"seg_{idx:02d}.wav"
        seg_words: List[Tuple[str, float, float]] = []
        synthesized = False

        if tts_preference in ("auto", "gemini") and language == "en":
            style_map = {
                "dramatic": "Dramatic, authoritative history narrator with crisp pacing",
                "comedy": "Playful, energetic YouTube Shorts storyteller with comedic timing",
                "suspense": "Intriguing, mysterious documentary narrator building tension",
                "cinematic": "Warm, inspiring cinematic narrator",
                "educational": "Clear, engaging, enthusiastic explainer voice",
            }
            synthesized = _try_gemini_tts_segment(clean_text, style_map.get(mood, ""), seg_wav)
            if not synthesized and tts_preference == "gemini":
                raise RuntimeError(
                    "Gemini 3.8 TTS failed or is unavailable on the current API key tier. "
                    "Switch TTS engine to Auto in Settings."
                )

        if not synthesized and tts_preference in ("auto", "edge"):
            seg_mp3 = tts_dir / f"seg_{idx:02d}.mp3"
            maybe_words = _try_edge_tts_with_fallback(clean_text, voice, language, seg_mp3)
            if maybe_words is not None and seg_mp3.exists():
                _convert_to_wav_48k(seg_mp3, seg_wav)
                seg_words = maybe_words
                synthesized = True

        if not synthesized and tts_preference in ("auto", "kokoro", "edge"):
            synthesized = _try_kokoro_tts(clean_text, language, mood, seg_wav)

        if not synthesized:
            synthesized = _try_gtts(clean_text, language, seg_wav)

        if not synthesized and language == "en":
            synthesized = _try_sapi5_offline(clean_text, seg_wav)

        if not synthesized or not seg_wav.exists():
            raise RuntimeError(
                f"All voice synthesis engines failed for scene {idx} ({language}). "
                "Verify internet connectivity or offline Kokoro/SAPI5 setup."
            )

        data, file_sr = sf.read(str(seg_wav), dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        if file_sr != sr:
            tmp_wav = tts_dir / f"seg_{idx:02d}_48k.wav"
            _convert_to_wav_48k(seg_wav, tmp_wav)
            data, _ = sf.read(str(tmp_wav), dtype="float32")

        return idx, _normalize_speech(data, target_rms=0.17), seg_words

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(_synth_one, scenes_text))

    for idx, data, seg_words in results:
        seg_dur = len(data) / float(sr)
        start_sec = cursor_sec
        end_sec = start_sec + seg_dur + (pause_samples / float(sr))
        scene_timings.append((start_sec, end_sec))

        for wtxt, ws, we in seg_words:
            word_timings.append(
                WordTiming(
                    text=wtxt,
                    start=start_sec + ws,
                    end=min(end_sec, start_sec + we),
                    scene_index=idx,
                )
            )

        all_audio.append(data)
        all_audio.append(silence_pad)
        cursor_sec = end_sec

    combined = np.concatenate(all_audio) if all_audio else np.zeros(sr, dtype=np.float32)
    out_wav = work_dir / f"narration_{language}.wav"
    sf.write(str(out_wav), combined, sr, subtype="PCM_16")
    return out_wav, scene_timings, word_timings
