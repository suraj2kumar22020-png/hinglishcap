"""Caption writers: SRT, VTT and karaoke ASS.

Segment shape: {"start": float, "end": float, "text": str,
                "words": [{"start": float, "end": float, "word": str}, ...]}
(words optional; required only for karaoke ASS.)
"""
from __future__ import annotations


# --- time formatting (written by GLM 5.3, verified by tests) ---
def format_srt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_vtt_time(seconds: float) -> str:
    ms = round(seconds * 1000)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"


def write_srt(segments, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(f"{i}\n")
            f.write(f"{format_srt_time(seg['start'])} --> "
                    f"{format_srt_time(seg['end'])}\n")
            f.write(f"{seg['text'].strip()}\n\n")


def write_vtt(segments, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for seg in segments:
            f.write(f"{format_vtt_time(seg['start'])} --> "
                    f"{format_vtt_time(seg['end'])}\n")
            f.write(f"{seg['text'].strip()}\n\n")


# --- word chunking + karaoke (GLM 5.3 draft, spacing fixed in review) ---
def chunk_words(words, max_words=5, max_gap=0.6):
    lines, line = [], []
    for w in words:
        if line and (len(line) == max_words
                     or w["start"] - line[-1]["end"] > max_gap):
            lines.append(line)
            line = []
        line.append(w)
    return lines + ([line] if line else [])


def ass_karaoke_line(words):
    """ASS text with {\\k<centiseconds>} per word; gaps absorbed."""
    parts, n = [], len(words)
    for i, w in enumerate(words):
        dur = (words[i + 1]["start"] if i + 1 < n else w["end"]) - w["start"]
        token = w["word"].strip().replace("{", "(").replace("}", ")")
        prefix = "" if i == 0 else " "
        parts.append(r"%s{\k%d}%s" % (prefix, max(round(dur * 100), 1), token))
    return "".join(parts)


ASS_HEADER = """[Script Info]
Title: HinglishCap karaoke captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{fontsize},&H00FFFFFF,&H0000D7FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ass_time(seconds: float) -> str:
    cs = round(seconds * 100)
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(segments, path, width=1080, height=1920, font="Arial",
              fontsize=64, margin_v=420, max_words=5):
    """Karaoke ASS tuned for vertical Shorts/Reels safe zone by default."""
    lines = [ASS_HEADER.format(width=width, height=height, font=font,
                                fontsize=fontsize, margin_v=margin_v)]
    for seg in segments:
        words = seg.get("words") or [
            {"start": seg["start"], "end": seg["end"], "word": seg["text"]}]
        for chunk in chunk_words(words, max_words=max_words):
            start, end = chunk[0]["start"], chunk[-1]["end"]
            lines.append(
                f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},"
                f"Default,,0,0,0,,{ass_karaoke_line(chunk)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
