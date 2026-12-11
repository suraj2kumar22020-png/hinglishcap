"""Transcription via faster-whisper (optional dependency).

Kept separate from the caption writers so the core package works with
zero heavy dependencies: you can feed HinglishCap an existing SRT/JSON
transcript, or let it transcribe audio/video itself.
"""
from __future__ import annotations


def transcribe(path, model_size="small", language="hi", device="auto",
               compute_type="int8"):
    """Return segments with word timestamps.

    device="auto" uses CUDA when available, else CPU (critique fix:
    CPU-only as a default, not a hard rule).
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SystemExit(
            "faster-whisper is not installed. Install the extra:\n"
            "  pip install 'hinglishcap[transcribe]'"
        ) from exc

    if device == "auto":
        device = "cuda" if _cuda_available() else "cpu"
        if device == "cuda" and compute_type == "int8":
            compute_type = "float16"

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, _info = model.transcribe(
        path, language=language, word_timestamps=True, vad_filter=True)
    out = []
    for seg in segments:
        words = [{"start": w.start, "end": w.end, "word": w.word}
                 for w in (seg.words or [])]
        out.append({"start": seg.start, "end": seg.end,
                    "text": seg.text.strip(), "words": words})
    return out


def _cuda_available() -> bool:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False
