# Contributing to HinglishCap

Thanks for helping Hindi/Hinglish creators caption their videos for free.

## Quick start

```bash
git clone https://github.com/suraj2kumar22020-png/hinglishcap
cd hinglishcap
pip install -e ".[transcribe]"
python -m pytest tests -q
```

## Easiest contributions

1. **Override words** — if a common Hindi word romanizes wrong
   (e.g. you type it differently), add it to `OVERRIDES` in
   `src/hinglishcap/romanize.py` with a test in `tests/`.
2. **Failing examples** — open an issue with the Devanagari input, what
   HinglishCap produced, and what a creator would actually type.
3. **Caption styles** — new ASS presets (fonts, colours, positions) for
   Shorts/Reels/YouTube.

## Rules

- Keep the core dependency-free; heavy deps stay in optional extras.
- Every behaviour change needs a test.
- Roman spellings should match how creators type, not textbook
  transliteration.
