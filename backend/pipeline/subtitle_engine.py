"""Synchronized Subtitle & Animated ASS Caption Engine (WordBoundary + faster-whisper alignment)."""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import srt

from backend.pipeline.tts_engine import WordTiming


def _align_with_faster_whisper(
    wav_path: Path,
    scenes_text: List[Tuple[int, str]],
    scene_timings: List[Tuple[float, float]],
    language: str,
) -> List[WordTiming]:
    """Fallback/STT word-level alignment using local faster-whisper when WordBoundary is unavailable."""
    try:
        from faster_whisper import WhisperModel

        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(str(wav_path), language=language, word_timestamps=True)
        words: List[WordTiming] = []
        for seg in segments:
            for w in getattr(seg, "words", None) or []:
                ws, we = float(w.start), float(w.end)
                sc_idx = 0
                for idx, (s0, s1) in enumerate(scene_timings):
                    if s0 <= ws < s1:
                        sc_idx = idx
                        break
                txt = (w.word or "").strip()
                if txt:
                    words.append(WordTiming(text=txt, start=ws, end=max(ws + 0.08, we), scene_index=sc_idx))
        if words:
            return words
    except Exception:
        pass

    # Deterministic proportional fallback if both WordBoundary and Whisper produced nothing
    fallback: List[WordTiming] = []
    for (idx, txt), (s0, s1) in zip(scenes_text, scene_timings):
        tokens = (txt or "").split()
        if not tokens:
            continue
        dur = max(0.3, (s1 - s0) - 0.15)
        step = dur / len(tokens)
        for ti, tok in enumerate(tokens):
            fallback.append(
                WordTiming(
                    text=tok,
                    start=s0 + ti * step,
                    end=s0 + (ti + 1) * step,
                    scene_index=idx,
                )
            )
    return fallback


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _group_words_into_phrases(words: List[WordTiming], max_words: int = 4) -> List[List[WordTiming]]:
    groups: List[List[WordTiming]] = []
    buf: List[WordTiming] = []
    for w in words:
        if buf and (len(buf) >= max_words or w.scene_index != buf[-1].scene_index or (w.start - buf[-1].end) > 0.45):
            groups.append(buf)
            buf = []
        buf.append(w)
    if buf:
        groups.append(buf)
    return groups


def generate_subtitles(
    wav_path: Path,
    scenes_text: List[Tuple[int, str]],
    scene_timings: List[Tuple[float, float]],
    highlight_map: Dict[int, List[str]],
    word_timings: List[WordTiming],
    work_dir: Path,
    width: int,
    height: int,
    language: str = "en",
) -> Tuple[Path, Path]:
    """Generate both clean downloadable .srt and animated keyword-highlighted .ass subtitles."""
    words = word_timings
    if not words:
        words = _align_with_faster_whisper(wav_path, scenes_text, scene_timings, language)

    phrases = _group_words_into_phrases(words, max_words=4)

    # 1. Build clean SRT
    srt_subs: List[srt.Subtitle] = []
    for i, grp in enumerate(phrases, start=1):
        start_td = datetime.timedelta(seconds=max(0.0, grp[0].start))
        end_td = datetime.timedelta(seconds=max(grp[0].start + 0.15, grp[-1].end))
        text = " ".join(w.text for w in grp)
        srt_subs.append(srt.Subtitle(index=i, start=start_td, end=end_td, content=text))

    srt_path = work_dir / f"subtitles_{language}.srt"
    srt_path.write_text(srt.compose(srt_subs), encoding="utf-8")

    # 2. Build animated ASS with safe Shorts margins (kept clear of characters/maps & bottom UI)
    font_size = max(44, int(width * 0.056))
    outline_px = max(3, int(width * 0.0045))
    margin_v = int(height * 0.085)
    margin_lr = int(width * 0.08)

    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H0000D4FF,&H00120B08,&H90080A12,-1,0,0,0,100,100,1.2,0,1,{outline_px},3,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: List[str] = []
    for grp in phrases:
        sc_idx = grp[0].scene_index
        kw_set = {k.strip().lower().strip(".,!?\"'") for k in highlight_map.get(sc_idx, []) if k.strip()}

        # Render per-word active highlight step inside each phrase for snappy Shorts cadence
        for wi, active_w in enumerate(grp):
            seg_start = active_w.start
            seg_end = grp[wi + 1].start if wi + 1 < len(grp) else max(active_w.end, grp[-1].end)
            if seg_end <= seg_start:
                seg_end = seg_start + 0.08

            tokens_ass: List[str] = []
            for wj, w in enumerate(grp):
                clean = w.text.strip().lower().strip(".,!?\"'")
                is_kw = clean in kw_set
                if wj == wi:
                    # Active spoken word: bright amber-gold pop
                    tokens_ass.append(r"{\c&H0038C8FF&\fscx110\fscy110}" + w.text + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                elif is_kw:
                    # Keyword highlight: cyan glow
                    tokens_ass.append(r"{\c&H00FFF060&}" + w.text + r"{\c&H00FFFFFF&}")
                else:
                    tokens_ass.append(w.text)

            line_text = " ".join(tokens_ass)
            if wi == 0:
                line_text = r"{\fad(60,0)}" + line_text
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(seg_start)},{_fmt_ass_time(seg_end)},Default,,0,0,0,,{line_text}"
            )

    ass_path = work_dir / f"captions_{language}.ass"
    ass_path.write_text(ass_header + "\n".join(events) + "\n", encoding="utf-8")
    return srt_path, ass_path
