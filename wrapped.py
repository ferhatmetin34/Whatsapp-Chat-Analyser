"""Bir yılın sohbetinden Wrapped hikâyesini üretir."""
import json
from pathlib import Path

import pandas as pd

import english
import stats

TEMPLATES = Path(__file__).with_name("templates")
MAX_CARDS = 8

# anahtar: (unvan, açıklama, sütun, en az kaç adet, mesaja oranlansın mı)
TITLES = {
    "night": ("Gece nöbetçisi", "Herkes uyurken hâlâ yazıyordu.", "night", 10, True),
    "morning": ("Erkenci kuş", "Güne herkesten önce bu sohbette başladı.", "morning", 10, True),
    "questions": ("Soru makinesi", "Merak etti, sordu, bir daha sordu.", "questions", 10, True),
    "laughs": ("Kahkaha efekti", "Her şakaya sesli güldü.", "laughs", 10, True),
    "emojis": ("Emoji ressamı", "Kelimeler yetmeyince emojiler konuştu.", "emojis", 10, True),
    "media": ("Medya patronu", "Anlatmak yerine göstermeyi seçti.", "media", 10, True),
    "links": ("Link kütüphanesi", "Bunu mutlaka görmeniz lazımdı.", "links", 5, True),
    "novel": ("Roman yazarı", "Kısa kesmek ona göre değil.", "words_per_message", 0, False),
    "starts": ("Sohbeti açan", "Sessizliği ilk bozan hep oydu.", "starts", 5, False),
    "fast": ("Işık hızı", "Mesaj düştü, cevap yola çıktı.", "reply_s", 0, False),
    "talk": ("Çene şampiyonu", "Bu sohbetin motoru.", "messages", 0, False),
}
FALLBACK = ("calm", "Sakin güç", "Az yazdı, yazınca okundu.")


def assign_titles(people):
    """Herkese, sohbetin geri kalanından en çok ayrıldığı konuda ayrı bir unvan verir."""
    scores = []
    for key, (_, _, column, minimum, per_message) in TITLES.items():
        values = people[column].astype(float)
        rate = values / people.messages if per_message else values
        for user in people.index:
            others = rate.drop(user).dropna()
            if others.empty or pd.isna(rate[user]) or values[user] < minimum:
                continue
            if key == "fast":
                score = (others.mean() + 1) / (rate[user] + 1)
            else:
                score = rate[user] / max(others.mean(), rate.max() * .1, 1e-9)
            if score > 1.05:
                scores.append((min(score, 6), key, user))
    titles, used = {}, set()
    for _, key, user in sorted(scores, key=lambda s: -s[0]):
        if user not in titles and key not in used:
            titles[user] = (key, *TITLES[key][:2])
            used.add(key)
    return {u: titles.get(u, FALLBACK) for u in people.index}


def _versus_last_year(df, year):
    """Geçen yılın aynı tarih aralığıyla fark (%); veri o aralığı kapsamıyorsa None."""
    start = max(df.day.min(), pd.Timestamp(year - 1, 1, 1))
    if start.year != year - 1:
        return None
    end = min(df.day.max(), pd.Timestamp(year, 12, 31))
    # Aynı takvim aralığı: sohbet yıl içinde başladıysa iki yıl da o günden sayılır.
    previous = int(df.day.between(start, end - pd.DateOffset(years=1)).sum())
    current = int(df.day.between(start + pd.DateOffset(years=1), end).sum())
    if previous < 20 or end - start - pd.Timedelta(days=365) < pd.Timedelta(days=60):
        return None
    return {"before": previous, "now": current, "change": round((current / previous - 1) * 100),
            "partial": bool(df.date.max() < pd.Timestamp(year, 12, 31))}


def _top(people, column, minimum=1):
    if people[column].max() < minimum:
        return None
    user = people[column].idxmax()
    return {"user": user, "n": int(people[column][user])}


def _ranked(people, column):
    return [[u, int(n)] for u, n in people[column].sort_values(ascending=False, kind="stable").items() if n][:4]


def _extra_cards(df, people, lang):
    """Yalnızca yeterince verisi olan kartlar; diğerleri None kalır ve gösterilmez."""
    active = people.index[people.messages >= 5][:6].tolist()
    swears, photos, randoms = (int(people[c].sum()) for c in ("swears", "photos", "randoms"))
    signatures, letters = stats.random_laughs(df)
    pairs = stats.pairs(df, active) if len(active) > 2 else []
    left, longest = stats.unanswered(df)
    quiz = stats.quiz_messages(df, active, seed=int(df.date.iloc[0].year))
    return {
        "swear": {"n": swears, "people": _ranked(people, "swears"),
                  "words": [[w, n] for w, n, *_ in stats.top_swears(df, 5)]} if swears >= 5 else None,
        "photo": {"n": photos, "videos": int(people.videos.sum()),
                  "people": _ranked(people, "photos")} if photos >= 5 else None,
        "random": {"n": randoms, "letters": letters,
                   "people": [[u, n, signatures[u][0]] for u, n in _ranked(people, "randoms")]} if randoms >= 10 else None,
        "pairs": {"names": active, "links": [[active.index(a), active.index(b), n] for a, b, n in pairs]}
        if pairs and pairs[0][2] >= 10 else None,
        "left": {"n": int(left.sum()), "people": [[u, int(n)] for u, n in left.head(4).items()],
                 "hours": int(longest[0].total_seconds() // 3600), "user": longest[1],
                 "date": stats.fmt_date(longest[2], lang=lang)} if left.sum() >= 10 else None,
        "quiz": [list(q) for q in quiz] if len(quiz) >= 5 else None,
    }


def build(df, year, title="", lang="tr"):
    """Şablonun beklediği sözlük: sayılar, sık kelimeler ve "Bunu kim yazdı?" oyunu için en çok 15 mesaj."""
    current = df[df.date.dt.year == year].reset_index(drop=True)
    if current.empty:
        raise ValueError(f"{year} yılında mesaj yok")
    info, people = stats.overview(current), stats.people_table(current)
    counts = stats.daily_counts(current)
    busiest = current[current.day == info["busiest_day"]]
    streak, silence = stats.longest_streak(current), stats.longest_silence(current)
    titles = assign_titles(people)
    replies = people.reply_s.dropna().sort_values()
    in_chat = [df.date.min().to_period("M") <= pd.Period(year=year, month=m, freq="M")
               <= df.date.max().to_period("M") for m in range(1, 13)]
    jan1 = pd.Timestamp(year, 1, 1)

    def span(run):
        n, start, end = run
        return {"n": n, "from": stats.fmt_date(start, lang=lang), "to": stats.fmt_date(end, lang=lang),
                "start": (start - jan1).days} if n else None

    def card(user, row):
        facts = [("mesaj", stats.fmt_int(row.messages, lang)), ("kelime", stats.fmt_int(row.words, lang))]
        optional = [("kahkaha", row.laughs), ("soru", row.questions), ("medya", row.media), ("emoji", row.emojis)]
        optional = sorted(optional, key=lambda x: -x[1])[:3]
        facts += [(label, stats.fmt_int(n, lang)) for label, n in optional if n]
        if pd.notna(row.reply_s):
            facts.append(("ortalama cevap", stats.fmt_duration(row.reply_s, lang=lang)))
        key, name, why = titles[user]
        if lang == "en":
            name, why = english.TITLES[key]
            facts = [(english.FACTS[label], value) for label, value in facts]
        return {"user": user, "key": key, "title": name, "why": why,
                "facts": facts, "emoji": row.top_emoji}

    return {
        "year": year,
        "name": title or (" & ".join(people.index) if len(people) == 2 else "Our group" if lang == "en" else "Grubumuz"),
        "users": len(people), "messages": info["messages"], "words": info["words"],
        "activeDays": info["active_days"],
        "last": stats.fmt_date(info["last"], lang=lang), "first": stats.fmt_date(info["first"], lang=lang),
        "versus": _versus_last_year(df, year),
        "ranking": [[u, int(n)] for u, n in people.messages.head(6).items()],
        "months": [int((current.date.dt.month == m).sum()) if ok else None for m, ok in enumerate(in_chat, 1)],
        "busiest": {"date": stats.fmt_date(info["busiest_day"], lang=lang), "n": info["busiest_count"],
                    "weekday": stats.fmt_weekday(info["busiest_day"], lang),
                    "hours": busiest.hour.value_counts().reindex(range(24), fill_value=0).tolist()},
        "hours": current.hour.value_counts().reindex(range(24), fill_value=0).tolist(),
        "owl": _top(people, "night", 5),
        "emojis": stats.top_emojis(current, 6), "words_top": stats.top_words(current, 7),
        "laughs": info["laughs"], "laugher": _top(people, "laughs", 5),
        "fastest": {"user": replies.index[0], "t": stats.fmt_duration(replies.iloc[0], lang=lang)} if len(replies) > 1 and replies.iloc[0] < replies.iloc[1] else None,
        "starter": _top(people, "starts", 3) if len(people) > 1 else None,
        "asker": _top(people, "questions", 5) if len(people) > 1 else None,
        **_extra_cards(current, people, lang),
        "streak": span(streak), "silence": span(silence),
        "days": [int(counts.get(d, 0)) if df.day.min() <= d <= df.day.max() else None
                 for d in pd.date_range(jan1, pd.Timestamp(year, 12, 31))],
        "people": [card(u, row) for u, row in people.head(MAX_CARDS).iterrows() if row.messages >= 5],
    }


def to_json(data):
    """<script> içine güvenle konabilen JSON; mesajdaki </script> sayfayı bozamaz."""
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def template(lang="tr"):
    """Verisi boş, karakterleri ve konfetisi içinde hikâye sayfası."""
    html = (TEMPLATES / "wrapped.html").read_text(encoding="utf-8")
    if lang == "en":
        html = english.translate(html, english.WRAPPED)
    peeps = json.loads((TEMPLATES / "peeps.json").read_text(encoding="utf-8"))
    html = html.replace("/*PEEPS*/null", to_json(peeps))
    return html.replace("/*CONFETTI*/", (TEMPLATES / "confetti.browser.js").read_text(encoding="utf-8"))


def render(data, lang="tr"):
    """Tek dosyalık, kendi başına açılan HTML."""
    return template(lang).replace("/*DATA*/null", to_json(data), 1)
