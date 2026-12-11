# HinglishCap

HinglishCap is a free, open-source CLI that turns Hindi/Hinglish speech into
usable captions. It can write Devanagari or natural Roman Hinglish, while
leaving English words in original form. It generates word-level karaoke ASS
for Shorts/Reels, plus SRT and VTT subtitles. Everything runs offline and is
CPU-friendly. Optional ffmpeg burn-in is available when you want hard
subtitles.

Hindi, Hinglish, or Hinglish-English mix — sab theek chal jaata hai, but
messy audio needs little editing. It is simple, not magic. HinglishCap is a
practical local tool for creators who need captions without uploading audio
to a cloud service.

## Why

Whisper transcribes Hindi into Devanagari. But most Hindi creators caption
their Shorts and Reels in **Roman Hinglish** — `doston aaj hum video
banayenge, subscribe karo` — with English words left in English. Converting
by hand is slow, and generic transliterators mangle the English words and
produce stiff spellings nobody types. HinglishCap does the whole chain in
one command, offline, free.

## Install

```bash
pip install hinglishcap                # core: romanizer + caption writers
pip install "hinglishcap[transcribe]"  # + faster-whisper transcription
```

From source:

```bash
git clone https://github.com/suraj2kumar22020-png/hinglishcap
cd hinglishcap && pip install -e ".[transcribe]"
```

Burn-in needs `ffmpeg` on your PATH.

## Usage

```bash
# Video -> Roman Hinglish karaoke ASS (Shorts/Reels safe zone), burned in
hinglishcap video.mp4 --script roman --format ass --burn

# Video -> Devanagari SRT for YouTube upload
hinglishcap video.mp4 --script devanagari --format srt

# All three formats at once
hinglishcap video.mp4 --format all

# Convert an existing SRT (no transcription, zero heavy deps)
hinglishcap --from-srt subs.srt --script roman --format vtt

# Just romanize text
hinglishcap --text "दोस्तों आज हम video बनाएंगे, subscribe करो"
# doston aaj hum video banayenge, subscribe karo
```

Useful flags: `--model tiny|base|small|medium` (bigger = better Hindi,
slower), `--device auto|cpu|cuda` (GPU used automatically when present),
`--width/--height/--fontsize/--margin-v` for caption layout,
`--max-words` per karaoke line, `--json` to dump segments.

## How it works

1. **Transcribe** (optional): faster-whisper with word timestamps + VAD.
2. **Romanize**: a dependency-free Devanagari→Roman engine tuned for how
   creators actually type — common-word overrides (`नहीं` → `nahi`, not
   `naheen`), final-schwa deletion (`किताब` → `kitaab`), context-aware
   anusvara (`अंबानी` → `ambani`), and English tokens passed through
   untouched.
3. **Write captions**: karaoke ASS (`{\k}` word highlighting, safe-zone
   margins for 9:16), SRT, VTT.
4. **Burn** (optional): ffmpeg composites the ASS into the video.

Each stage is separate: feed it your own SRT, pipe the output anywhere.

## Honest limits

- Whisper's Hindi accuracy depends on audio quality and model size; `small`
  is the practical CPU default, `medium` is better if you can wait.
- Romanization is rule-based with a common-word dictionary, not a learned
  model. Odd spellings will happen — the override dictionary in
  `src/hinglishcap/romanize.py` is the escape hatch, and PRs adding words
  are very welcome.
- CPU transcription of a long video takes minutes, not seconds.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Easiest first PR: add common Hindi
words to the override dictionary, or a failing romanization example as a
test. Issues labelled `good first issue` are scoped for newcomers.

## Licence

MIT — see [LICENSE](LICENSE).
