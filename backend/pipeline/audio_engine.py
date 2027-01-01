"""Original AI/Procedural Music, Foley Sound Effects, and Auto-Ducked Audio Mixing Engine."""

from __future__ import annotations

import base64
import math
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt

from backend.config import get_ffmpeg_path
from backend.pipeline.gemini_client import get_client


def _try_lyria4_music(mood: str, topic: str, out_wav: Path) -> bool:
    try:
        client = get_client(api_version="v1beta", timeout_ms=240_000)
        mood_prompts = {
            "cinematic": "45-second instrumental cinematic documentary underscore, warm strings, subtle pulsing bass, inspiring brass swells, no vocals",
            "comedy": "45-second instrumental playful quirky pizzicato strings, light marimba, upbeat comedic bounce, no vocals",
            "dramatic": "45-second instrumental epic orchestral battle soundtrack, taiko percussion, tense cellos, dramatic brass, no vocals",
            "suspense": "45-second instrumental mysterious geopolitical thriller ambient pulse, deep sub bass, ticking clock percussion, no vocals",
            "educational": "45-second instrumental modern clean documentary synth marimba, uplifting airy pads, crisp soft percussion, no vocals",
        }
        prompt = f"{mood_prompts.get(mood, mood_prompts['cinematic'])}. Inspired by: {topic}."
        resp = client.interactions.create(
            model="lyria-4",
            input=prompt,
            response_format={"type": "audio", "mime_type": "audio/wav"},
        )
        if getattr(resp, "output_audio", None) and resp.output_audio.data:
            out_wav.write_bytes(base64.b64decode(resp.output_audio.data))
            return True
    except Exception:
        return False
    return False


def _synthesize_procedural_music(mood: str, duration_sec: float, sr: int = 48000) -> np.ndarray:
    """Synthesize a clean, warm, zero-NaN stereo musical underscore matched to mood."""
    n = max(sr, int(duration_sec * sr))
    t = np.linspace(0.0, duration_sec, n, endpoint=False, dtype=np.float32)

    if mood == "dramatic":
        bpm = 114.0
        chords = [(146.83, 220.0, 261.63), (130.81, 196.0, 246.94), (116.54, 174.61, 220.0), (110.0, 164.81, 220.0)]
    elif mood == "suspense":
        bpm = 98.0
        chords = [(110.0, 164.81, 233.08), (103.83, 155.56, 207.65), (110.0, 164.81, 233.08), (98.0, 146.83, 196.0)]
    elif mood == "comedy":
        bpm = 124.0
        chords = [(261.63, 329.63, 392.0), (196.0, 246.94, 293.66), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63)]
    elif mood == "educational":
        bpm = 110.0
        chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (261.63, 329.63, 392.0), (196.0, 246.94, 293.66)]
    else:
        bpm = 104.0
        chords = [(130.81, 196.0, 246.94), (110.0, 164.81, 220.0), (146.83, 220.0, 261.63), (196.0, 246.94, 293.66)]

    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0

    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)
    arp = np.zeros(n, dtype=np.float32)
    perc = np.zeros(n, dtype=np.float32)

    num_bars = int(math.ceil(duration_sec / bar_sec))
    for b in range(num_bars):
        chord = chords[b % len(chords)]
        i0 = int(b * bar_sec * sr)
        i1 = min(n, int((b + 1) * bar_sec * sr))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - t[i0]
        # Safe clamp before fractional power prevents NaN at sin(pi)
        sin_phase = np.maximum(0.0, np.sin(np.pi * np.clip(seg_t / max(0.05, bar_sec), 0.0, 1.0)))
        env = sin_phase ** 0.35

        bass = np.sin(2.0 * np.pi * (chord[0] * 0.5) * t[i0:i1]) * 0.28
        voice_l = bass.copy()
        voice_r = bass.copy()
        for ci, freq in enumerate(chord):
            det = 1.0 + (0.0022 if ci % 2 == 0 else -0.0022)
            voice_l += np.sin(2.0 * np.pi * freq * t[i0:i1]) * 0.14
            voice_r += np.sin(2.0 * np.pi * (freq * det) * t[i0:i1]) * 0.14
        pad_l[i0:i1] += voice_l * env
        pad_r[i0:i1] += voice_r * env

    step_sec = beat_sec * 0.5
    num_steps = int(math.ceil(duration_sec / step_sec))
    for s in range(num_steps):
        bar_idx = int((s * step_sec) // bar_sec)
        chord = chords[bar_idx % len(chords)]
        note = chord[s % len(chord)] * (2.0 if mood == "comedy" else 1.0)
        i0 = int(s * step_sec * sr)
        plen = min(n - i0, int(0.28 * sr))
        if plen <= 8:
            continue
        pt = np.linspace(0.0, plen / float(sr), plen, endpoint=False, dtype=np.float32)
        penv = np.exp(-pt * (14.0 if mood == "comedy" else 9.5))
        pluck = (np.sin(2.0 * np.pi * note * pt) + 0.25 * np.sin(2.0 * np.pi * note * 2.0 * pt)) * penv * 0.20
        arp[i0 : i0 + plen] += pluck

    num_beats = int(math.ceil(duration_sec / beat_sec))
    rng = np.random.default_rng(42)
    for b in range(num_beats):
        i0 = int(b * beat_sec * sr)
        klen = min(n - i0, int(0.16 * sr))
        if klen <= 8:
            continue
        kt = np.linspace(0.0, klen / float(sr), klen, endpoint=False, dtype=np.float32)
        if b % 2 == 0:
            freq_sweep = 90.0 * np.exp(-kt * 18.0) + 44.0
            kick = np.sin(2.0 * np.pi * np.cumsum(freq_sweep) / sr) * np.exp(-kt * 15.0) * 0.26
            perc[i0 : i0 + klen] += kick
        else:
            tick = rng.standard_normal(klen).astype(np.float32) * np.exp(-kt * 48.0) * 0.05
            perc[i0 : i0 + klen] += tick

    sos = butter(2, 2200, btype="low", fs=sr, output="sos")
    mix_l = sosfilt(sos, np.nan_to_num(pad_l)) * 0.50 + arp * 0.42 + perc * 0.50
    mix_r = sosfilt(sos, np.nan_to_num(pad_r)) * 0.50 + arp * 0.38 + perc * 0.50

    stereo = np.nan_to_num(np.stack([mix_l, mix_r], axis=1), nan=0.0, posinf=0.0, neginf=0.0)
    peak = max(1e-4, float(np.max(np.abs(stereo))))
    return ((stereo / peak) * 0.45).astype(np.float32)


def _synth_sfx(cue: str, sr: int = 48000) -> np.ndarray:
    """Generate crisp, punchy procedural Foley SFX for YouTube Shorts pacing."""
    rng = np.random.default_rng(7)
    if cue == "whoosh":
        d = 0.26
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * t / d)) ** 1.5
        noise = rng.standard_normal(len(t)).astype(np.float32)
        sos = butter(2, [380, 2600], btype="bandpass", fs=sr, output="sos")
        return np.nan_to_num(sosfilt(sos, noise) * env * 0.35).astype(np.float32)
    if cue == "pop":
        d = 0.11
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        f = 300.0 + 580.0 * (t / d)
        return (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 30.0) * 0.38).astype(np.float32)
    if cue == "cannon":
        d = 0.52
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        boom = np.sin(2 * np.pi * (82.0 * np.exp(-t * 8.0) + 34.0) * t) * np.exp(-t * 6.5)
        blast = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 10.0) * 0.40
        sos = butter(2, 950, btype="low", fs=sr, output="sos")
        return np.nan_to_num((boom * 0.60 + sosfilt(sos, blast)) * 0.48).astype(np.float32)
    if cue == "ping":
        d = 0.36
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        return ((np.sin(2 * np.pi * 1046.5 * t) + 0.3 * np.sin(2 * np.pi * 1567.98 * t)) * np.exp(-t * 9.0) * 0.28).astype(np.float32)
    if cue == "sparkle":
        d = 0.42
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        sig = np.zeros_like(t)
        for i, freq in enumerate((880.0, 1174.66, 1567.98, 2093.0)):
            off = int(i * 0.045 * sr)
            if off < len(t):
                lt = t[: len(t) - off]
                sig[off:] += np.sin(2 * np.pi * freq * lt) * np.exp(-lt * 10.5) * 0.16
        return sig.astype(np.float32)
    if cue == "gavel":
        d = 0.20
        t = np.linspace(0, d, int(d * sr), dtype=np.float32)
        return (np.sin(2 * np.pi * 195.0 * t) * np.exp(-t * 20.0) * 0.42).astype(np.float32)
    return np.zeros(1, dtype=np.float32)


def mix_audio_tracks(
    narration_wav: Path,
    scene_timings: List[Tuple[float, float]],
    sfx_cues: List[str],
    music_mood: str,
    topic_title: str,
    work_dir: Path,
    enable_music: bool = True,
    music_preference: str = "auto",
) -> Tuple[Path, str]:
    """Mix crystal-clear narration + sidechain-ducked music + scene/bubble SFX into 48kHz stereo WAV."""
    sr = 48000
    nar_data, _ = sf.read(str(narration_wav), dtype="float32")
    if nar_data.ndim > 1:
        nar_data = nar_data.mean(axis=1)
    nar_data = np.nan_to_num(nar_data, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    n_samples = len(nar_data)
    duration_sec = n_samples / float(sr)

    # Keep voice prominent and crisp
    nar_stereo = np.stack([nar_data, nar_data], axis=1)
    out = nar_stereo * 1.18
    engine_used = "narration_only"

    if enable_music:
        music_stereo: Optional[np.ndarray] = None
        lyria_wav = work_dir / "lyria_music.wav"
        if music_preference in ("auto", "lyria") and _try_lyria4_music(music_mood, topic_title, lyria_wav):
            ffmpeg = get_ffmpeg_path()
            lyria_48k = work_dir / "lyria_48k.wav"
            subprocess.run(
                [ffmpeg, "-y", "-i", str(lyria_wav), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(lyria_48k)],
                check=True,
                capture_output=True,
            )
            mdata, _ = sf.read(str(lyria_48k), dtype="float32")
            if len(mdata) < n_samples:
                reps = int(math.ceil(n_samples / max(1, len(mdata))))
                mdata = np.tile(mdata, (reps, 1))
            music_stereo = mdata[:n_samples]
            engine_used = "lyria-4"
        else:
            if music_preference == "lyria":
                raise RuntimeError(
                    "Lyria 4 music generation failed (requires Paid tier Gemini API key). "
                    "Switch Music Engine to Auto or Procedural Studio in Settings."
                )
            music_stereo = _synthesize_procedural_music(music_mood, duration_sec, sr=sr)
            engine_used = "procedural_studio_audio"

        if music_stereo.shape[0] < n_samples:
            music_stereo = np.pad(
                music_stereo,
                ((0, n_samples - music_stereo.shape[0]), (0, 0)),
            )
        music_stereo = music_stereo[:n_samples]
        music_stereo = np.nan_to_num(music_stereo, nan=0.0, posinf=0.0, neginf=0.0)
        speech_env = uniform_filter1d(np.abs(nar_data), size=int(0.20 * sr))
        denom = max(1e-4, float(np.percentile(speech_env, 85)))
        speech_active = np.clip(speech_env / denom, 0.0, 1.0)
        # Keep music gently ducked under narration (0.14 during speech, 0.30 in gaps)
        duck_gain = (0.30 - 0.16 * speech_active)[:, None]
        fade_len = min(n_samples, int(0.6 * sr))
        if fade_len > 0:
            duck_gain[-fade_len:, 0] *= np.linspace(1.0, 0.05, fade_len, dtype=np.float32)

        out = out + music_stereo * duck_gain

    # Place scene transition SFX + mid-scene comic pop SFX
    for (s0, s1), cue in zip(scene_timings, sfx_cues):
        if cue and cue != "none":
            sfx = _synth_sfx(cue, sr=sr)
            idx0 = int(max(0.0, s0) * sr)
            idx1 = min(n_samples, idx0 + len(sfx))
            if idx1 > idx0:
                seg = sfx[: idx1 - idx0]
                out[idx0:idx1, 0] += seg * 0.55
                out[idx0:idx1, 1] += seg * 0.55
        # Subtle comic pop when speech bubble enters at ~20% into scene
        pop_t = s0 + (s1 - s0) * 0.22
        pop_sfx = _synth_sfx("pop", sr=sr)
        p0 = int(pop_t * sr)
        p1 = min(n_samples, p0 + len(pop_sfx))
        if p1 > p0:
            seg = pop_sfx[: p1 - p0]
            out[p0:p1, 0] += seg * 0.28
            out[p0:p1, 1] += seg * 0.28

    out = np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)
    peak = max(1e-4, float(np.max(np.abs(out))))
    if peak > 0.90:
        out = out * (0.90 / peak)
    out = np.tanh(out * 0.95) * 0.92
    mixed_path = work_dir / "mixed_audio.wav"
    sf.write(str(mixed_path), out.astype(np.float32), sr, subtype="PCM_16")
    return mixed_path, engine_used
