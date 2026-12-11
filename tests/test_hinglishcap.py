import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from hinglishcap.captions import (ass_karaoke_line, chunk_words,
                                  format_srt_time, format_vtt_time)
from hinglishcap.cli import convert_segments, read_srt
from hinglishcap.romanize import contains_devanagari, devanagari_to_roman


def test_common_words():
    assert devanagari_to_roman("दोस्तों") == "doston"
    assert devanagari_to_roman("नहीं") == "nahi"
    assert devanagari_to_roman("क्या") == "kya"
    assert devanagari_to_roman("है") == "hai"


def test_override_dictionary_expanded():
    for dev, rom in [
        ("प्यार", "pyar"), ("दुनिया", "duniya"), ("समझना", "samajhna"),
        ("मुश्किल", "mushkil"), ("गाड़ी", "gaadi"), ("लेकिन", "lekin"),
        ("क्योंकि", "kyunki"), ("ज़िंदगी", "zindagi"),
    ]:
        assert devanagari_to_roman(dev) == rom


def test_conjuncts():
    assert devanagari_to_roman("ज्ञान") == "gyaan"
    assert devanagari_to_roman("क्षत्रिय") == "kshatriya"
    assert devanagari_to_roman("प्रज्ञा") == "pragyaa"
    assert devanagari_to_roman("आज्ञा") == "aagyaa"
    assert devanagari_to_roman("क्षमा") == "kshama"
    assert devanagari_to_roman("नमस्ते") == "namaste"
    assert devanagari_to_roman("अक्षर") == "akshar"
    assert devanagari_to_roman("दृष्टि") == "drishti"


def test_zwj_zwnj_ignored():
    assert devanagari_to_roman("ज्\u200dञान") == "gyaan"
    assert devanagari_to_roman("क्\u200cषत्रिय") == "kshatriya"
    assert devanagari_to_roman("क्\u200cषमा") == "kshama"


def test_english_preserved():
    out = devanagari_to_roman("दोस्तों आज हम video बनाएंगे, subscribe करो")
    assert "video" in out and "subscribe" in out
    assert "doston" in out and "aaj" in out and "hum" in out
    assert not contains_devanagari(out)


def test_sentence():
    out = devanagari_to_roman("मैं ठीक हूँ")
    assert out.startswith("main theek")


def test_final_schwa():
    assert devanagari_to_roman("किताब") == "kitaab"
    assert devanagari_to_roman("समय") == "samay"


def test_digits_and_punctuation():
    assert devanagari_to_roman("३ दिन!") == "3 din!"


def test_times():
    assert format_srt_time(3661.5) == "01:01:01,500"
    assert format_vtt_time(61.25) == "00:01:01.250"
    assert format_srt_time(0) == "00:00:00,000"


def test_chunk_and_karaoke():
    words = [{"start": i * 0.3, "end": i * 0.3 + 0.25, "word": f" w{i}"}
             for i in range(7)]
    chunks = chunk_words(words, max_words=5)
    assert [len(c) for c in chunks] == [5, 2]
    line = ass_karaoke_line(chunks[0])
    assert line.count(r"{\k") == 5
    assert "}w0 " in line or " w1" in line.replace("}w1", " w1")


def test_convert_segments_roman():
    segs = [{"start": 0.0, "end": 1.0, "text": "दोस्तों सुनो",
             "words": [{"start": 0.0, "end": 0.5, "word": " दोस्तों"},
                       {"start": 0.5, "end": 1.0, "word": " सुनो"}]}]
    out = convert_segments(segs, "roman")
    assert out[0]["text"] == "doston suno"
    assert out[0]["words"][0]["word"] == "doston"
    # devanagari mode is a pass-through
    assert convert_segments(segs, "devanagari") is segs


def test_read_srt(tmp_path):
    p = tmp_path / "x.srt"
    p.write_text("1\n00:00:01,000 --> 00:00:03,500\nदोस्तों सुनो\n\n"
                 "2\n00:00:04,000 --> 00:00:05,000\nvideo देखो\n",
                 encoding="utf-8")
    segs = read_srt(p)
    assert len(segs) == 2
    assert segs[0]["start"] == 1.0 and segs[0]["end"] == 3.5
    assert len(segs[0]["words"]) == 2
