"""Dashboard'un gösterdiği bütün sayıları dönem dönem hazırlar."""
import pandas as pd

import english
import stats
import wrapped

MAX_PEOPLE = 8
# sütun: "Kim?" grafiğinde ve kişi tablosunda görünen ad
MEASURES = {
    "messages": "Mesaj", "photos": "Fotoğraf", "videos": "Video", "laughs": "Kahkaha", "randoms": "Random",
    "swears": "Küfür", "words": "Kelime", "stickers": "Sticker", "voices": "Ses kaydı", "links": "Link",
    "emojis": "Emoji", "questions": "Soru", "night": "Gece mesajı", "mornings": "Günaydın", "morning_first": "İlk günaydın",
    "starts": "Sohbeti başlatma", "closes": "Günü kapatma", "mentioned": "Adı geçme", "deleted": "Silinen mesaj",
}


def _user_part(df):
    return {"topWords": stats.top_words(df, 30), "allWords": stats.top_words(df, 30, fillers=True),
            "sentences": stats.top_sentences(df), "allSentences": stats.top_sentences(df, fillers=True),
            "topEmojis": stats.top_emojis(df, 5)}


def _period(df, label, first, last, lang):
    info, people = stats.overview(df), stats.people_table(df)
    days = stats.daily_counts(df)
    streak, silence = stats.longest_streak(df), stats.longest_silence(df)
    written = df[df.kind == "text"]
    burst = stats.busiest_minutes(written if len(written) else df)
    months = df.groupby(df.date.dt.to_period("M")).size()
    months = months.reindex(pd.period_range(first, last, freq="M"), fill_value=0)
    heat = pd.crosstab(df.weekday, df.hour).reindex(index=range(7), columns=range(24), fill_value=0)
    laughs = stats.signature_laughs(df)
    replies = people.reply_s.dropna()
    shown = people.index[:MAX_PEOPLE]
    month_names = english.MONTHS if lang == "en" else stats.AYLAR
    topics = stats.top_by_user(df, "topics", 12)
    if lang == "en":
        topics = [(english.TOPICS[name], *rest) for name, *rest in topics]

    def span(run):
        n, start, end = run
        return {"n": n, "from": stats.fmt_date(start, True, lang), "to": stats.fmt_date(end, True, lang)} if n else None

    return {
        "label": label,
        "totals": {k: info[k] for k in ("messages", "words", "users", "active_days", "span_days", "media", "photos",
                                        "videos", "stickers", "voices", "links", "emojis", "laughs", "randoms",
                                        "questions", "swears", "deleted")},
        "first": stats.fmt_date(info["first"], True, lang), "last": stats.fmt_date(info["last"], True, lang),
        "days": {"start": f"{days.index[0]:%Y-%m-%d}", "n": days.tolist()},
        "busiest": {"date": stats.fmt_date(info["busiest_day"], True, lang), "n": info["busiest_count"],
                    "weekday": stats.fmt_weekday(info["busiest_day"], lang)},
        "months": [[f"{month_names[m.month - 1]} {m.year}", int(n)] for m, n in months.items()],
        "heat": heat.to_numpy().tolist(),
        "people": [{"user": u, "share": round(people.share[u] * 100),
                    "reply": stats.fmt_duration(people.reply_s[u], True, lang) if u in replies else None,
                    "replySeconds": float(people.reply_s[u]) if u in replies else None,
                    "wpm": round(float(people.words_per_message[u]), 1), "days": int(people.active_days[u]),
                    "laugh": list(laughs[u]) if u in laughs else None,
                    **{k: int(people[k][u]) for k in MEASURES}, **_user_part(df[df.user == u])} for u in shown],
        "others": len(people) - len(shown),
        "all": _user_part(df),
        "swears": [list(r) for r in stats.top_swears(df, 6)],
        "pets": [list(r) for r in stats.top_by_user(df, "pets", 6)],
        "topics": [list(r) for r in topics],
        "burst": {"date": stats.fmt_date(burst[0], True, lang), "n": burst[1], "minutes": burst[2],
                  "time": f"{burst[0]:%H:%M}" if lang == "en" else f"{burst[0]:%H.%M}"},
        "streak": span(streak), "silence": span(silence),
    }


def build(df, title="", events=(), lang="tr"):
    """Tüm zamanlar ve her yıl için ayrı bölüm. Sayıların yanında sık kelimeleri ve aynen tekrar eden mesajları içerir."""
    years = stats.years(df)
    parts = [(str(y), df[df.date.dt.year == y].reset_index(drop=True)) for y in years]
    if len(years) > 1:
        parts.insert(0, ("All time" if lang == "en" else "Tümü", df))
    people = df.user.value_counts().index
    return {
        "name": title or (" & ".join(people) if len(people) == 2 else "Chat" if lang == "en" else "Sohbet"),
        "measures": english.MEASURES if lang == "en" else MEASURES,
        "history": [{**row, "date": stats.fmt_date(row["date"], True, lang)} for row in stats.group_history(df, events)]
        if len(people) > 2 or events else [],
        "periods": [_period(part, label, part.date.min(), part.date.max(), lang) for label, part in parts],
    }


def render(df, title="", events=(), lang="tr"):
    """Dashboard ve bütün yılların Wrapped'ı, tek dosyalık HTML. lang: "tr" ya da "en"."""
    story = {"html": wrapped.template(lang), "years": {str(y): wrapped.build(df, y, title, lang) for y in stats.years(df)}}
    html = (wrapped.TEMPLATES / "dashboard.html").read_text(encoding="utf-8")
    if lang == "en":
        html = english.translate(html, english.DASHBOARD)
    # Hikâye şablonu ve onu açan kod da /*DATA*/ içerir; yalnızca ilk yer tutucular doldurulur.
    html = html.replace("/*DATA*/null", wrapped.to_json(build(df, title, events, lang)), 1)
    return html.replace("/*STORY*/null", wrapped.to_json(story), 1)
