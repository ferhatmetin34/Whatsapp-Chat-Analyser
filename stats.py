"""Sohbet tablosundan sayıları çıkarır. Çizim ve arayüz burada yok."""
import re
from collections import Counter
from datetime import timedelta

import emoji
import numpy as np
import pandas as pd
from urlextract import URLExtract

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
         "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
# Bu kadar sessizlikten sonra yazılan ilk mesaj yeni bir sohbet sayılır.
NEW_CHAT_GAP = pd.Timedelta(hours=6)

STOPWORDS = set("""
acaba ama ancak artık aslında ay aynı az bana bari bazen bazı belki ben bence benden beni benim beri bi bide
bile bir biraz biri birşey biz bizde bize bizi bizim boyle böyle bu buna bunda bundan bunlar bunu bunun burada
bura buraya cok çok çünkü da daha dahi de değil değilim dedi dedim den diye diyo diyor diyorum dk e eğer en
et falan filan gibi göre ha hadi hala hani hatta hem hep hepsi her herkes hiç hı i ıı için içinde iki ile ilk
ise işte iyi kadar kendi ki kim kimse lan mesela mi mı mu mü misin mısın musun müsün miyim mıyım ne neden nasıl
nasil nerede nereye neyse niye o ok olan olarak oldu olduğu olsun olur olmaz on ona ondan onlar onu onun
orada oraya oyle öyle öbür sadece sana sanki sen senden seni senin siz sizi sizin son sonra şey şeyi şimdi şu
şuan şunu tam tamam tane ya yaa yani yine yok var vardı ve veya ver yoksa zaten bugün yarın dün evet hayır
bişey birşey bisey bişi bende baya bayağı nasi orda burda şurda olabilir heralde herhalde sanırım tek
bn sn ln aa ya yaa böyle şöyle galiba tabi tabii bence yani hepsi kendini kendine onlara bize size gerek öyleyse işin varmış
oluyo oluyor olmuş geldi gel git yap yapıyorum olacak lazım bak tm tmm abi
a about all am an and are as at be been but by can can't could did do does don't for from get go got had has
have he her him his how i i'm if in into is it it's its just know like me my no not now of oh okay on one or
our out really she so some that that's the their them then there they this to too up us was we were what when
where which who will with would yeah yes you your
""".split())

URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
SYLLABLE_LAUGH = re.compile(r"^(?:a?(?:ha){2,}h*|e?(?:he){2,}h*|(?:hi){2,}h*|(?:hı){2,}h*|(?:ah){2,}|(?:eh){2,}|"
                            r"(?=.*h.*h)(?=.*a)[ah]{4,}|lo+l|lmf?ao+|xd+)$")
KEYS = set("asdfghjklş")
MASH = re.compile(r"^[sdfghjkbş]{4,}$")
VOWELS = set("aeıioöuü")
LAUGH_EMOJI = {"😂", "🤣", "😹"}
_urls = URLExtract()


def lower_tr(text):
    return text.replace("İ", "i").replace("I", "ı").lower()


FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
STOP_FOLDED = {w.translate(FOLD) for w in STOPWORDS}


# (gösterilecek yazım, kelimenin tamamına uyan kalıp). Türkçe harfsiz yazımda masum bir kelimeyle
# karışanlar bilerek yok: sikildim (sıkıldım), sikici (sıkıcı), sikti (sıktı), pic, got, götür.
SWEARS = [(name, re.compile(rf"(?:{pattern})$")) for name, pattern in [
    ("amk", r"a+m+k+|amq|a+q+|mk|mq|am[ıi]nak\w*|amına"),
    ("siktir", r"(?:has+)?siktir\w*"),
    ("sik", r"sik(?:eyim|iyim|im|imde|ime|erim|erler|er|ik|iş\w*|icem|eceğim|mişim|tiğimin?|tigimin?|keyim)"),
    ("orospu", r"or[ou]s[pb]u\w*|oç|oçlar\w*"),
    ("piç", r"piç\w*"),
    ("göt", r"göt|göt(?:ü|üm|ün|üne|ünü|üme|ümü|ünde|ünden|ümde|e|ten|ler|lek\w*|veren\w*)"),
    ("yarrak", r"(?:dal)?yarr?a[kğ]\w*"),
    ("bok", r"bok|bok(?:u|a|tan|um|un|unu|una|lu|luk)"),
    ("ibne", r"i[bp]ne\w*"), ("pezevenk", r"pezeven[kg]\w*"), ("puşt", r"puşt\w*"),
    ("kahpe", r"kahpe\w*"), ("kaltak", r"kalta[kğ]\w*"), ("gavat", r"[gk]avat\w*"),
    ("şerefsiz", r"[şs]erefsiz\w*|şrfsz|şrfsiz"), ("yavşak", r"yavşa[kğ]\w*"),
    ("taşak", r"taşş?a[kğ]\w*"),
    ("fuck", r"(?:mother)?fuck\w*"), ("shit", r"(?:bull)?shit\w*"), ("bitch", r"bitch\w*"),
]]


def swear_of(word):
    """Kelime küfürse sayıldığı ortak yazımı, değilse None döndürür."""
    return next((name for name, pattern in SWEARS if pattern.match(word)), None)


def is_laugh(word):
    """haha, hehe ve klavyeye rastgele basılan (sjdkdk) gülmeleri tanır."""
    if SYLLABLE_LAUGH.match(word):
        return True
    # Ünlüsüz kısa gülmeler: shsh, dhss, sbsbs
    if MASH.match(word) and len(set(word)) >= 2 and max(map(word.count, set(word))) < len(word) - 1:
        return True
    if len(word) < 5:
        return False
    consonants = sum(c not in VOWELS for c in word) / len(word)
    home_row = sum(c in KEYS for c in word) / len(word)
    # Tek harfin uzatılması (hhhhh, kkkk) gülme sayılmasın diye çeşit aranır.
    return consonants >= .7 and home_row >= .6 and len(set(word)) >= 3 and \
        re.search(r"[^aeıioöuü]{4}", word) is not None


def _emojis(text):
    if text.isascii():
        return []
    # Kalp gibi emojilerin iki yazımı (❤ ve ❤️) tek emoji olarak sayılır.
    found = [e["emoji"].replace("\ufe0f", "") for e in emoji.emoji_list(text)]
    return [e + "\ufe0f" if e + "\ufe0f" in emoji.EMOJI_DATA else e for e in found]


def enrich(df):
    """Mesaj başına bir kez hesaplanan özellikleri ekler."""
    df = df.copy()
    turkish = df.text.str.contains("[ışğİŞĞ]", regex=True).mean() > .02
    lower = lower_tr if turkish else str.lower
    n_words, words, laughs, emojis, links, swears = [], [], [], [], [], []
    for text, kind in zip(df.text, df.kind):
        if kind not in ("text", "media"):  # medyanın metni varsa altyazısıdır
            n_words.append(0), words.append([]), laughs.append(False), emojis.append([]), links.append(0), swears.append([])
            continue
        found = _urls.find_urls(text) if "." in text else []
        for url in found:
            text = text.replace(url, " ")
        clean = re.sub(r"@\S+", " ", URL.sub(" ", text))
        tokens = [lower(w).replace("’", "'") for w in WORD.findall(clean)]
        icons = _emojis(text)
        funny = [is_laugh(w) for w in tokens]
        n_words.append(len(tokens))
        words.append([w for w, f in zip(tokens, funny) if not f and len(w) > 1 and w.translate(FOLD) not in STOP_FOLDED])
        laughs.append(any(funny) or any(e in LAUGH_EMOJI for e in icons))
        emojis.append(icons)
        links.append(len(found))
        swears.append([s for s in map(swear_of, tokens) if s])
    df["n_words"], df["words"], df["laugh"], df["emojis"], df["links"], df["swears"] = (
        n_words, words, laughs, emojis, links, swears)
    df["question"] = (df.kind == "text") & df.text.str.replace(URL, "", regex=True).str.contains("?", regex=False)
    df["day"] = df.date.dt.normalize()
    df["hour"] = df.date.dt.hour
    df["weekday"] = df.date.dt.dayofweek
    return df


def years(df):
    return sorted(df.date.dt.year.unique().tolist(), reverse=True)


def top_words(df, n=30):
    """En sık kelimeler; "gunaydin" ve "günaydın" gibi yazımlar en yaygın hâlinde birleşir."""
    spellings = Counter(w for ws in df.words for w in ws)
    totals, display = Counter(), {}
    for word, count in spellings.most_common():
        key = word.translate(FOLD)
        display.setdefault(key, word)
        totals[key] += count
    return [(display[key], count) for key, count in totals.most_common(n)]


def top_emojis(df, n=10):
    return Counter(e for es in df.emojis for e in es).most_common(n)


def top_swears(df, n=10):
    """En çok edilen küfürler: [(küfür, adet, en çok eden, onun adedi)]."""
    by_user = {}
    for user, found in zip(df.user, df.swears):
        for word in found:
            by_user.setdefault(word, Counter())[user] += 1
    rows = [(word, c.total(), *c.most_common(1)[0]) for word, c in by_user.items()]
    return sorted(rows, key=lambda r: (-r[1], r[0]))[:n]


def daily_counts(df):
    """İlk ve son mesaj arasındaki her gün için mesaj sayısı (sessiz günler 0)."""
    return df.groupby("day").size().asfreq("D", fill_value=0)


def longest_streak(df):
    """Her gün konuşulan en uzun dizi: (gün sayısı, başlangıç, bitiş)."""
    days = pd.Series(sorted(df.day.unique()))
    groups = (days.diff() != pd.Timedelta(days=1)).cumsum()
    runs = days.groupby(groups).agg(["size", "min", "max"])
    best = runs.loc[runs["size"].idxmax()]
    return int(best["size"]), best["min"], best["max"]


def longest_silence(df):
    """Hiç mesaj atılmayan en uzun tam gün dizisi: (gün, ilk sessiz gün, son sessiz gün)."""
    days = pd.Series(sorted(df.day.unique()))
    gaps = days.diff().dt.days.fillna(1).astype(int) - 1
    i = int(gaps.idxmax())
    if gaps[i] < 1:
        return 0, None, None
    return int(gaps[i]), days[i - 1] + timedelta(days=1), days[i] - timedelta(days=1)


def reply_seconds(df):
    """Kişi başına ortanca cevap süresi; yeni sohbet açan mesajlar cevap sayılmaz."""
    gap = df.date.diff()
    is_reply = (df.user != df.user.shift()) & gap.notna() & (gap < NEW_CHAT_GAP)
    replies = pd.DataFrame({"user": df.user[is_reply], "s": gap[is_reply].dt.total_seconds()})
    grouped = replies.groupby("user").s
    return grouped.median()[grouped.size() >= 10]


def chat_starts(df):
    gap = df.date.diff()
    return df.user[gap.isna() | (gap >= NEW_CHAT_GAP)].value_counts()


MEDIA_COLUMNS = {"photos": "Fotoğraf", "videos": "Video", "stickers": "Sticker", "voices": "Ses"}


def people_table(df):
    """Kişi başına bütün sayılar; en çok yazandan en aza sıralı."""
    g = df.groupby("user")
    table = pd.DataFrame({
        "messages": g.size(), "words": g.n_words.sum(),
        "media": (df.kind == "media").groupby(df.user).sum(),
        **{column: (df.media == kind).groupby(df.user).sum() for column, kind in MEDIA_COLUMNS.items()},
        "links": g.links.sum(), "questions": g.question.sum(), "laughs": g.laugh.sum(),
        "emojis": df.emojis.str.len().groupby(df.user).sum(),
        "swears": df.swears.str.len().groupby(df.user).sum(),
        "deleted": (df.kind == "deleted").groupby(df.user).sum(),
        "night": (df.hour < 5).groupby(df.user).sum(),
        "morning": df.hour.between(5, 8).groupby(df.user).sum(),
        "active_days": g.day.nunique(),
    })
    texts = (df.kind == "text").groupby(df.user).sum()
    table["words_per_message"] = (table.words / texts.replace(0, np.nan)).fillna(0)
    table["share"] = table.messages / len(df)
    table["starts"] = chat_starts(df).reindex(table.index, fill_value=0)
    table["reply_s"] = reply_seconds(df).reindex(table.index)
    table["top_emoji"] = [next(iter(top_emojis(df[df.user == u], 1)), ("", 0))[0] for u in table.index]
    return table.sort_values("messages", ascending=False, kind="stable")


def overview(df):
    counts = daily_counts(df)
    return {
        "messages": len(df), "users": df.user.nunique(), "words": int(df.n_words.sum()),
        "media": int((df.kind == "media").sum()), "links": int(df.links.sum()),
        **{column: int((df.media == kind).sum()) for column, kind in MEDIA_COLUMNS.items()},
        "emojis": int(df.emojis.str.len().sum()), "laughs": int(df.laugh.sum()),
        "swears": int(df.swears.str.len().sum()),
        "questions": int(df.question.sum()), "deleted": int((df.kind == "deleted").sum()),
        "active_days": int((counts > 0).sum()), "span_days": len(counts),
        "busiest_day": counts.idxmax(), "busiest_count": int(counts.max()),
        "first": df.date.min(), "last": df.date.max(),
    }


def fmt_int(n):
    return f"{int(n):,}".replace(",", ".")


def fmt_date(d, year=False):
    return f"{d.day} {AYLAR[d.month - 1]}" + (f" {d.year}" if year else "")


def fmt_duration(seconds):
    seconds = int(round(seconds))
    if seconds < 60:
        # Android dakikaya yuvarlar; aynı dakikadaki cevap 0 saniye görünür.
        return f"{seconds} sn" if seconds else "1 dk altı"
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} dk"
    return f"{minutes // 60} sa" + (f" {minutes % 60} dk" if minutes % 60 else "")
