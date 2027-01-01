"""Post-Render Video, Audio, Caption, and Frame Quality Verification Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import cv2
import numpy as np
import soundfile as sf
import srt


def verify_final_video(
    video_path: Path,
    audio_wav_path: Path,
    srt_path: Optional[Path],
    expected_width: int,
    expected_height: int,
    expected_fps: int,
) -> Dict[str, Any]:
    """Verify rendered MP4 dimensions, FPS, non-black visual frames, audio integrity, and SRT syntax."""
    if not video_path.exists() or video_path.stat().st_size < 10_000:
        raise RuntimeError(f"Final video file is missing or unexpectedly small: {video_path}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open rendered video for verification: {video_path}")

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    actual_fps = float(cap.get(cv2.CAP_PROP_FPS))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration_sec = frame_count / max(1.0, actual_fps)

    # Sample start, middle, and late frames to ensure non-black rendered output
    sample_indices = [min(frame_count - 1, max(0, int(frame_count * p))) for p in (0.1, 0.5, 0.85)]
    mean_lumas = []
    for idx in sample_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frm = cap.read()
        if ok and frm is not None:
            mean_lumas.append(float(np.mean(frm)))
    cap.release()

    if actual_w != expected_width or actual_h != expected_height:
        raise RuntimeError(
            f"Resolution mismatch: expected {expected_width}x{expected_height}, got {actual_w}x{actual_h}"
        )

    if abs(actual_fps - expected_fps) > 1.5:
        raise RuntimeError(f"FPS mismatch: expected ~{expected_fps}, got {actual_fps:.2f}")

    if not mean_lumas or max(mean_lumas) < 3.0:
        raise RuntimeError("Rendered video appears visually blank/black during QA sampling.")

    # Verify audio waveform has clean, non-clipped signal
    aud, sr = sf.read(str(audio_wav_path), dtype="float32")
    if len(aud) and not np.all(np.isfinite(aud)):
        raise RuntimeError("Mixed audio track contains NaN/Inf samples.")
    rms = float(np.sqrt(np.mean(aud ** 2))) if len(aud) else 0.0
    if rms < 1e-4:
        raise RuntimeError("Mixed audio track has near-zero signal.")
    if rms > 0.55:
        raise RuntimeError(f"Mixed audio track appears overly clipped/distorted (RMS={rms:.3f}).")

    srt_entries = 0
    if srt_path and srt_path.exists():
        parsed = list(srt.parse(srt_path.read_text(encoding="utf-8")))
        srt_entries = len(parsed)
        if srt_entries == 0:
            raise RuntimeError("Generated SRT subtitle file is empty.")

    return {
        "passed": True,
        "width": actual_w,
        "height": actual_h,
        "fps": round(actual_fps, 2),
        "frame_count": frame_count,
        "duration_sec": round(duration_sec, 2),
        "file_size_mb": round(video_path.stat().st_size / (1024 * 1024), 2),
        "sampled_mean_luma": [round(v, 1) for v in mean_lumas],
        "audio_rms": round(rms, 4),
        "srt_entries": srt_entries,
    }
