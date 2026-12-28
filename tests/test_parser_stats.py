import io
import json
import re
import zipfile

import pandas as pd
import pytest

import chat_parser as cp
import stats
import dashboard
import english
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
    assert wrapped.build(df, 2026)["swear"] is None  # kart en az 5 küfürde çıkar
    card = wrapped.build(pd.concat([df, df]), 2026)["swear"]
    assert card["n"] == 8 and card["people"] == [["Ada", 6], ["Can", 2]] and card["words"][0] == ["amk", 6]


def test_photo_and_video_counts():
    df = chat(["[01.01.2026 10:00:00] Ada: \u200eimage omitted", "[01.01.2026 10:01:00] Ada: \u200eimage omitted",
               "[01.01.2026 10:02:00] Can: \u200evideo omitted"])
    people = stats.people_table(df)
    assert people.photos["Ada"] == 2 and people.videos["Can"] == 1
    assert (stats.overview(df)["photos"], stats.overview(df)["videos"]) == (2, 1)


def test_mornings_closers_mentions_and_laughs():
    df = chat(["01.01.2026 08:00 - Ada: günaydın canım", "01.01.2026 08:01 - Can Demir: Gunaydin Ada'ya selam",
               "01.01.2026 22:00 - Ada: hahaha hahaha kedi uyudu", "02.01.2026 01:00 - Can Demir: iyi geceler",
               "02.01.2026 09:00 - Ada: canım nerede"])
    people = stats.people_table(df)
    assert people.mornings.to_dict() == {"Ada": 1, "Can Demir": 1} and people.morning_first["Ada"] == 1
    assert people.closes.to_dict() == {"Ada": 1, "Can Demir": 1}
    assert people.mentioned.to_dict() == {"Ada": 1, "Can Demir": 0}
    assert stats.signature_laughs(df) == {"Ada": ("hahaha", 2)}
    assert stats.top_by_user(df, "pets")[0] == ("canım", 2, "Ada", 2)
    assert {t[0] for t in stats.top_by_user(df, "topics")} == {"Hayvanlar", "Uyku"}


def test_busiest_minutes():
    df = chat(["01.01.2026 10:00 - Ada: bir", "01.01.2026 12:00 - Ada: iki", "01.01.2026 12:14 - Can: selam",
               "01.01.2026 12:15 - Can: olmaz"])
    start, total, minutes = stats.busiest_minutes(df)
    assert (start.hour, total, minutes[0], minutes[14]) == (12, 2, 1, 1)


def test_dashboard_periods():
    df = chat(["30.12.2025 10:00 - Ada: selam kedi", "02.01.2026 10:00 - Can: hahaha", "02.01.2026 10:01 - Ada: amk"])
    data = dashboard.build(df, "Deneme")
    assert [p["label"] for p in data["periods"]] == ["Tümü", "2026", "2025"]
    everything, this_year, _ = data["periods"]
    assert everything["totals"]["messages"] == 3 and this_year["totals"]["swears"] == 1
    assert sum(map(sum, everything["heat"])) == sum(n for _, n in everything["months"]) == sum(everything["days"]["n"]) == 3
    json.dumps(data)


def test_group_history():
    df, events = cp.parse("\n".join([
        "[01.01.2026 10:00:00] Ada: \u200eAda created the group “Kamp”",
        "[01.01.2026 10:01:00] Ada: \u200eAda added Can and Ece.",
        "[01.01.2026 10:02:00] Can: \u200eCan added an option to the poll",
        "[02.01.2026 10:00:00] Mert: selam", "[02.01.2026 10:01:00] Ada: Can left",
        "[03.01.2026 10:00:00] Can: \u200eCan left."]))
    assert [(e["kind"], e["people"]) for e in events] == [("created", []), ("added", ["Can", "Ece"]), ("left", [])]
    assert events[0]["name"] == "Kamp" and len(df) == 2
    assert [(r["kind"], r["who"]) for r in stats.group_history(df, events)][2] == ("first", "Mert")
    _, android = cp.parse("01.01.2026 10:00 - Ada added Can\n01.01.2026 10:01 - Can gruptan ayrıldı\n01.01.2026 10:02 - Ada: selam")
    assert [e["kind"] for e in android] == ["added", "left"]


def test_group_history_addresses_exporter_and_cleans_name():
    _, events = cp.parse("\n".join([
        "[01.01.2026 10:00:00] Ada: \u200eAda created the group “Kamp.”",
        "[01.01.2026 10:00:00] Kamp: \u200eAda added you.",
        "[01.01.2026 10:01:00] Kamp: \u200eYou added Can.", "[01.01.2026 10:02:00] Can: selam"]))
    assert [(e["who"], e["people"], e["name"]) for e in events] == [
        ("Ada", [], "Kamp"), ("Ada", ["Sen"], ""), ("Sen", ["Can"], "")]


def test_random_laughs_are_separate():
    df = chat(["01.01.2026 10:00 - Ada: sjdkfjs", "01.01.2026 10:01 - Ada: hahaha", "01.01.2026 10:02 - Can: 😂"])
    people = stats.people_table(df)
    assert people.randoms.to_dict() == {"Ada": 1, "Can": 0} and people.laughs.to_dict() == {"Ada": 2, "Can": 1}


def test_repeated_words_and_sentences_with_and_without_fillers():
    df = chat(["01.01.2026 10:00 - Ada: ama kahve içelim ve bir film", "01.01.2026 10:01 - Can: Kahve içelim film!",
               "01.01.2026 10:02 - Ada: tamam ama", "01.01.2026 10:03 - Ada: Tamam ama."])
    assert stats.top_sentences(df) == [("kahve içelim film", 2)]
    assert stats.top_sentences(df, fillers=True) == [("tamam ama", 2)]
    assert dict(stats.top_words(df, fillers=True))["ama"] == 3 and "ama" not in dict(stats.top_words(df))
    assert stats.fmt_duration(108, fine=True) == "1 dk 48 sn" and stats.fmt_duration(108) == "2 dk"


def test_reply_time_is_average_without_long_gaps():
    rows = [f"01.01.2026 10:{m:02} - {'Can' if m % 2 else 'Ada'}: selam" for m in range(40)]
    rows += ["02.01.2026 12:00 - Ada: selam", "02.01.2026 12:21 - Can: selam"]
    seconds = stats.reply_seconds(chat(rows))
    assert seconds["Ada"] == 60 and round(seconds["Can"]) == round((20 * 60 + 21 * 60) / 21)


def test_page_embeds_data_safely():
    evil = "</script><img src=x onerror=alert(1)>"
    df = stats.enrich(cp.parse_chat(f"01.01.2026 10:00 - {evil}: selam\n01.01.2026 10:01 - Ada: {evil}"))
    page = dashboard.render(df, evil)
    assert evil not in page and "/*DATA*/null" in page and "/*STORY*/" not in page
    assert page.count("<script") == page.count("</script")


def test_pairs_count_only_close_turns():
    df = chat(["01.01.2026 10:00 - Ada: a", "01.01.2026 10:05 - Can: b", "01.01.2026 10:06 - Can: c",
               "01.01.2026 10:07 - Ada: d", "01.01.2026 10:30 - Ece: e", "01.01.2026 10:31 - Ada: f"])
    assert stats.pairs(df, ["Ada", "Can", "Ece"]) == [("Ada", "Can", 2), ("Ada", "Ece", 1)]
    assert stats.pairs(df, ["Ada", "Can"]) == [("Ada", "Can", 2)]


def test_unanswered_ignores_last_message():
    counts, longest = stats.unanswered(chat(["01.01.2026 10:00 - Ada: a", "01.01.2026 21:00 - Can: b",
                                             "02.01.2026 10:00 - Ada: c", "04.01.2026 10:00 - Can: d"]))
    assert counts.to_dict() == {"Can": 1, "Ada": 1}
    assert longest == (pd.Timedelta(days=2), "Ada", ts(2026, 1, 2, 10))
    assert stats.unanswered(chat(["01.01.2026 10:00 - Ada: a"]))[1] is None


def test_random_laugh_signature_and_letters():
    signatures, letters = stats.random_laughs(chat(["01.01.2026 10:00 - Ada: sjdkfjs", "01.01.2026 10:01 - Ada: hahaha",
                                                    "01.01.2026 10:02 - Can: 😂"]))
    assert signatures == {"Ada": ("sjdkfjs", 1)}
    assert letters["s"] == letters["j"] == 1 and "h" not in letters and "a" not in letters


def test_quiz_skips_private_repeated_and_short_messages():
    rows = [f"01.01.2026 10:{i:02} - {'Ada' if i % 2 else 'Can'}: {w} kahve içmeye gidelim mi"
            for i, w in enumerate("yarın akşam sabah hemen birazdan cumartesi".split())]
    rows += ["01.01.2026 11:00 - Ada: numaram 0532 111 22 33 bunu yaz", "01.01.2026 11:01 - Ada: adresim ada@ornek.com oraya yolla",
             "01.01.2026 11:02 - Can: şuna bak https://ornek.com çok güzelmiş", "01.01.2026 11:03 - Can: tamam",
             "01.01.2026 11:04 - Ada: bugün hava çok güzel", "01.01.2026 11:05 - Can: bugün hava çok güzel"]
    df = chat(rows)
    quiz = stats.quiz_messages(df, ["Ada", "Can"])
    assert len(quiz) == 6 and all(text.endswith("kahve içmeye gidelim mi") for text, _ in quiz)
    assert [user for _, user in quiz].count("Ada") == 3 and stats.quiz_messages(df, ["Ada"]) == []
    data = wrapped.build(df, 2026)
    assert len(data["quiz"]) == 6
    assert all(data[k] is None for k in ("swear", "photo", "random", "pairs", "left"))


def test_page_offers_pdf_and_share():
    page = dashboard.render(chat(["01.01.2026 10:00 - Ada: a", "01.01.2026 10:05 - Can: b"]), "Deneme")
    assert "PDF indir" in page and 'data-al="pay"' in page and "pdfYap" in page


def test_english_page_has_no_turkish_left():
    for template, pairs in (("wrapped", english.WRAPPED), ("dashboard", english.DASHBOARD), ("giris", english.START)):
        html = english.translate((wrapped.TEMPLATES / f"{template}.html").read_text(encoding="utf-8"), pairs)
        html = re.sub(r"(?m)(?:^|(?<=[\s;]))//.*|/\*.*?\*/", "", html)
        html = html.replace("/ı/g", "").replace("'aş'", "")  # dosya adı ve yazı tipi yoklaması
        assert not re.findall(r".{0,30}[çğışöüÇĞİŞÖÜ].{0,30}", html)


def test_translation_fails_when_template_changes():
    with pytest.raises(ValueError):
        english.translate("<p>Merhaba</p>", {"Selam": "Hi"})


def test_every_label_has_english():
    assert set(english.MEASURES) == set(dashboard.MEASURES)
    assert set(english.TITLES) == set(wrapped.TITLES) | {wrapped.FALLBACK[0]}
    assert set(english.TOPICS) == set(stats.KONULAR) == set(stats.TOPICS_EN)


def test_english_numbers_dates_and_page():
    assert stats.fmt_int(12345, "en") == "12,345" and stats.fmt_date(pd.Timestamp(2026, 7, 18), True, "en") == "18 July 2026"
    assert stats.fmt_duration(108, True, "en") == "1 min 48 sec" and stats.fmt_duration(0, lang="en") == "under 1 min"
    df = chat(["01.01.2026 10:00 - Ada: İyi yıllar", "01.02.2026 21:05 - Can: sağ ol"])
    data = dashboard.build(df, lang="en")
    assert data["periods"][0]["busiest"]["date"] == "1 January 2026" and data["measures"]["photos"] == "Photos"
    assert '<html lang="en">' in dashboard.render(df, "Deneme", lang="en")


def test_english_chat_uses_english_word_lists():
    df = chat([f"01.01.2026 10:{i:02} - {'Ada' if i % 2 else 'Can'}: {text}" for i, text in enumerate([
        "Good morning babe", "morning!", "the morning meeting is long", "damn, that is a shitty backslash", "asdfghjk",
        "we have to book the hotel for the trip", "dont forget the coffee and the pizza", "I love the highlights"])])
    assert stats.is_english(df.text) and not stats.is_english(chat(["01.01.2026 10:00 - Ada: iyi akşamlar"]).text)
    assert df.morning_wish.sum() == 2 and df.random.sum() == 1 and df.pets.sum() == ["babe"]
    assert sorted(df.swears.sum()) == ["damn", "shit"]
    words = dict(stats.top_words(df, 50))
    assert "dont" not in words and "the" not in words and words["hotel"] == 1
    assert {"Gezi", "Yemek", "Kahve ve çay", "İş ve okul"} <= set(df.topics.sum())
