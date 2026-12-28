import io
import zipfile

import pandas as pd
import pytest

import chat_parser as cp
import stats
import wrapped


def ts(*a):
    return pd.Timestamp(*a)


@pytest.mark.parametrize("line, expected", [
    ("13/02/2026, 21:05 - Ada: selam", ts(2026, 2, 13, 21, 5)),
    ("13.02.2026 21:05 - Ada: selam", ts(2026, 2, 13, 21, 5)),
    ("[13.02.2026 21:05:09] Ada: selam", ts(2026, 2, 13, 21, 5, 9)),
    ("\u200e[13.02.26, 21:05:09] Ada: selam", ts(2026, 2, 13, 21, 5, 9)),
    ("2/13/26, 9:05\u202fPM - Ada: selam", ts(2026, 2, 13, 21, 5)),
    ("[2/13/26, 12:05:09 AM] Ada: selam", ts(2026, 2, 13, 0, 5, 9)),
    ("13.02.2026 ÖS 9:05 - Ada: selam", ts(2026, 2, 13, 21, 5)),
])
def test_headers(line, expected):
    row = cp.parse_chat(line).iloc[0]
    assert (row.date, row.user, row.text) == (expected, "Ada", "selam")


def test_ambiguous_dates_use_order():
    df = cp.parse_chat("1/2/26, 10:00 - A: x\n1/9/26, 10:00 - A: y\n2/1/26, 10:00 - A: z")
    assert df.date.dt.month.tolist() == [1, 1, 2]


def test_multiline_system_and_kinds():
    df = cp.parse_chat("\n".join([
        "01.01.2026 10:00 - Mesajlar ve aramalar uçtan uca şifrelidir.",
        "01.01.2026 10:00 - Ada grubu oluşturdu",
        "01.01.2026 10:01 - Ada: ilk satır", "ikinci: satır",
        "01.01.2026 10:02 - Can: <Medya dahil edilmedi>",
        "01.01.2026 10:03 - Can: Bu mesaj silindi",
        "01.01.2026 10:04 - Can: tamam <Bu mesaj düzenlendi>",
        "01.01.2026 10:05 - Can: IMG-20260101-WA0001.jpg (dosya ekli)",
        "01.01.2026 10:06 - Can: Çıkartma dahil edilmedi",
        "01.01.2026 10:07 - Can: rapor son.pdf • 3 sayfa belge dahil edilmedi",
    ]))
    assert df.text[0] == "ilk satır\nikinci: satır"
    assert df.kind.tolist() == ["text", "media", "deleted", "text", "media", "media", "media"]
    assert df.text[3] == "tamam"
    assert df.media.dropna().tolist() == ["Medya", "Fotoğraf", "Sticker", "Belge"]


def test_zip_and_titles():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("_chat.txt", "[01.01.2026 10:00:00] Ada: selam")
    text, title = cp.read_upload("WhatsApp Chat - Ekip.zip", buffer.getvalue())
    assert title == "Ekip" and len(cp.parse_chat(text)) == 1
    assert cp.chat_title("Ada ile WhatsApp Sohbeti.txt") == "Ada"


@pytest.mark.parametrize("raw", [b"", b"merhaba", b"PK\x03\x04bozuk"])
def test_bad_files(raw):
    with pytest.raises(cp.ChatParseError):
        cp.parse_chat(cp.read_upload("x.txt", raw)[0])


@pytest.mark.parametrize("word, expected", [
    ("hahaha", True), ("ahahah", True), ("sjdkdk", True), ("skdjskdj", True), ("random", False),
    ("kontrplak", False), ("arkadaşlar", False), ("hhhhhh", False), ("hala", False), ("shsh", True), ("dhss", True), ("sbsbs", True), ("kkkk", False), ("ssss", False), ("nbrsn", False),
])
def test_laugh(word, expected):
    assert stats.is_laugh(word) is expected


def chat(lines):
    return stats.enrich(cp.parse_chat("\n".join(lines)))


def test_counts_streak_and_silence():
    df = chat(["01.01.2026 10:00 - Ada: IRMAK kenarı güzel mi? ❤ ❤️", "02.01.2026 10:00 - Can: evet 👨‍👩‍👧",
               "06.01.2026 10:00 - Ada: https://example.com/a?b=1"])
    assert stats.longest_streak(df)[0] == 2
    assert stats.longest_silence(df) == (3, ts(2026, 1, 3), ts(2026, 1, 5))
    assert stats.top_emojis(df) == [("❤️", 2), ("👨‍👩‍👧", 1)]
    assert "ırmak" in dict(stats.top_words(df))
    info = stats.overview(df)
    assert (info["links"], info["questions"], info["active_days"], info["span_days"]) == (1, 1, 3, 6)


def test_wrapped_single_message_and_escaping():
    df = chat(["05.03.2026 10:00 - </script><b>x: selam"])
    html = wrapped.json.dumps(wrapped.build(df, 2026))
    assert wrapped.build(df, 2026)["silence"] is None and html
    df = chat([f"05.03.2026 10:{i:02} - {'Ada' if i % 2 else 'Can'}: selam kamp" for i in range(40)])
    data = wrapped.build(df, 2026)
    assert data["messages"] == sum(m or 0 for m in data["months"]) == sum(n for _, n in data["ranking"]) == 40
    assert data["versus"] is None and data["fastest"] is None


def test_location_and_pin():
    df = cp.parse_chat("\n".join([
        "[01.01.2026 10:00:00] Ada: \u200eLocation: https://maps.google.com/?q=1.0,2.0",
        "[01.01.2026 10:01:00] Ada: \u200eYou pinned a message.",
        "[01.01.2026 10:02:00] Can: tamam"]))
    assert df.media.tolist()[0] == "Konum" and len(df) == 2


def test_words_merge_spellings():
    df = chat(["01.01.2026 10:00 - Ada: günaydın günaydın gunaydin sey şey simdi"])
    assert stats.top_words(df) == [("günaydın", 3)]


def test_versus_uses_same_window():
    rows = [f"{d:%d.%m.%Y} 10:00 - Ada: selam" for d in pd.date_range("2025-02-01", "2026-06-30")]
    versus = wrapped.build(chat(rows), 2026)["versus"]
    assert (versus["before"], versus["now"], versus["change"]) == (150, 150, 0)


def test_iphone_notices_polls_and_captions():
    df = cp.parse_chat("\n".join([
        "[01.01.2026 10:00:00] Ada: \u200eAda added Can.",
        "[01.01.2026 10:01:00] Ada: \u200eAda created the username @ada.",
        "[01.01.2026 10:02:00] Ada: \u200ePOLL:", "Nereye?", "\u200eOPTION: Sahil (2 votes)",
        "\u200e[01.01.2026 10:03:00] Can: manzara harika \u200eimage omitted",
        "[01.01.2026 10:04:00] Can: \u200eWaiting for this message. This may take a while.",
        "[01.01.2026 10:05:00] Can: Ada added sugar"]))
    assert df.media.tolist()[:2] == ["Anket", "Fotoğraf"] and len(df) == 4
    assert df.text.tolist()[:2] == ["", "manzara harika"]
    words = dict(stats.top_words(stats.enrich(df)))
    assert "harika" in words and "option" not in words and "omitted" not in words


def test_swears_and_innocent_lookalikes():
    df = chat(["01.01.2026 10:00 - Ada: amk siktir ya AMK", "01.01.2026 10:01 - Can: amk",
               "01.01.2026 10:02 - Can: cok sikildim, film sikiciydi, bunu götür, pic attım, sıkıntı yok"])
    assert stats.top_swears(df)[0] == ("amk", 3, "Ada", 2)
    assert stats.overview(df)["swears"] == 4
    data = wrapped.build(df, 2026)
    assert data["swears"][0] == ["amk", 3, "Ada", 2] and data["swearer"] == {"user": "Ada", "n": 3}


def test_photo_and_video_counts():
    df = chat(["[01.01.2026 10:00:00] Ada: \u200eimage omitted", "[01.01.2026 10:01:00] Ada: \u200eimage omitted",
               "[01.01.2026 10:02:00] Can: \u200evideo omitted"])
    people = stats.people_table(df)
    assert people.photos["Ada"] == 2 and people.videos["Can"] == 1
    assert (stats.overview(df)["photos"], stats.overview(df)["videos"]) == (2, 1)
