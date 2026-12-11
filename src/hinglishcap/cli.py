"""HinglishCap CLI.

Examples:
  hinglishcap video.mp4 --script roman --format ass --burn
  hinglishcap video.mp4 --script devanagari --format srt
  hinglishcap --from-srt subs.srt --script roman --format vtt
  hinglishcap --text "दोस्तों आज हम video बनाएंगे" --script roman
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from .captions import write_ass, write_srt, write_vtt
from .romanize import devanagari_to_roman


def convert_segments(segments, script):
    if script == "devanagari":
        return segments
    out = []
    for seg in segments:
        new = dict(seg)
        new["text"] = devanagari_to_roman(seg["text"])
        if seg.get("words"):
            new["words"] = [
                {**w, "word": devanagari_to_roman(w["word"].strip())}
                for w in seg["words"]]
        out.append(new)
    return out


_SRT_TIME = re.compile(
    r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")


def read_srt(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    segments = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        for idx, line in enumerate(lines):
            m = _SRT_TIME.search(line)
            if m:
                g = [int(x) for x in m.groups()]
                start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                body = " ".join(lines[idx + 1:])
                # Even word timing estimate so karaoke still works.
                tokens = body.split()
                span = max(end - start, 0.1)
                words = [{"start": start + span * i / max(len(tokens), 1),
                          "end": start + span * (i + 1) / max(len(tokens), 1),
                          "word": tok} for i, tok in enumerate(tokens)]
                segments.append({"start": start, "end": end,
                                 "text": body, "words": words})
                break
    return segments


def burn(video, ass_path, output):
    cmd = ["ffmpeg", "-y", "-i", str(video),
           "-vf", f"ass={ass_path}",
           "-c:v", "libx264", "-crf", "18", "-preset", "medium",
           "-c:a", "aac", "-b:a", "192k", str(output)]
    subprocess.run(cmd, check=True)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="hinglishcap",
        description="Hindi/Hinglish captions: Devanagari or natural "
                    "Roman Hinglish, karaoke ASS + SRT + VTT, CPU-friendly.")
    p.add_argument("--version", action="version", version="hinglishcap 0.1.0")
    p.add_argument("input", nargs="?", help="audio/video file to transcribe")
    p.add_argument("--from-srt", help="convert an existing SRT instead")
    p.add_argument("--text", help="just convert this text and print it")
    p.add_argument("--script", choices=["roman", "devanagari"],
                   default="roman")
    p.add_argument("--format", choices=["ass", "srt", "vtt", "all"],
                   default="ass")
    p.add_argument("--model", default="small",
                   help="faster-whisper model size (tiny/base/small/medium)")
    p.add_argument("--language", default="hi")
    p.add_argument("--device", default="auto",
                   help="auto (GPU if present), cpu or cuda")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    p.add_argument("--font", default="Arial")
    p.add_argument("--fontsize", type=int, default=64)
    p.add_argument("--margin-v", type=int, default=420,
                   help="caption distance from bottom (safe zone)")
    p.add_argument("--max-words", type=int, default=5)
    p.add_argument("--burn", action="store_true",
                   help="burn ASS captions into the video with ffmpeg")
    p.add_argument("-o", "--output", help="output file (or prefix for all)")
    p.add_argument("--json", action="store_true",
                   help="also dump segments as JSON")
    args = p.parse_args(argv)

    if args.text:
        print(devanagari_to_roman(args.text)
              if args.script == "roman" else args.text)
        return 0

    if args.from_srt:
        segments = read_srt(args.from_srt)
        stem = Path(args.from_srt).stem
    elif args.input:
        from .transcribe import transcribe
        segments = transcribe(args.input, model_size=args.model,
                              language=args.language, device=args.device)
        stem = Path(args.input).stem
    else:
        p.error("give an input file, --from-srt, or --text")

    segments = convert_segments(segments, args.script)
    formats = ["ass", "srt", "vtt"] if args.format == "all" else [args.format]
    written = []
    for fmt in formats:
        out = Path(args.output) if (args.output and len(formats) == 1) \
            else Path(f"{stem}.{args.script}.{fmt}")
        if fmt == "ass":
            write_ass(segments, out, width=args.width, height=args.height,
                      font=args.font, fontsize=args.fontsize,
                      margin_v=args.margin_v, max_words=args.max_words)
        elif fmt == "srt":
            write_srt(segments, out)
        else:
            write_vtt(segments, out)
        written.append(out)
        print(f"wrote {out}")

    if args.json:
        jpath = Path(f"{stem}.{args.script}.json")
        jpath.write_text(json.dumps(segments, ensure_ascii=False, indent=2),
                         encoding="utf-8")
        print(f"wrote {jpath}")

    if args.burn:
        if not args.input:
            p.error("--burn needs a video input")
        ass = next((w for w in written if w.suffix == ".ass"), None)
        if ass is None:
            ass = Path(f"{stem}.{args.script}.ass")
            write_ass(segments, ass, width=args.width, height=args.height,
                      font=args.font, fontsize=args.fontsize,
                      margin_v=args.margin_v, max_words=args.max_words)
        output = Path(f"{stem}.captioned.mp4")
        burn(args.input, ass, output)
        print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
