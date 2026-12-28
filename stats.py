"""Sohbet tablosundan sayıları çıkarır. Çizim ve arayüz burada yok."""
import re
from collections import Counter
from datetime import timedelta
from functools import lru_cache

import emoji
import numpy as np
import pandas as pd
from urlextract import URLExtract

import english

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
SYLLABLE_LAUGH = re.compile(r"^(?:a?(?:ha){2,}h*|[bmw]+(?:ha){2,}h*|e?(?:he){2,}h*|(?:hi){2,}h*|(?:hı){2,}h*|(?:ah){2,}|(?:eh){2,}|"
                            r"(?=.*h.*h)(?=.*a)[ah]{4,}|lo+l(?:ol)*|lmf?ao+|rofl|xd+)$")
KEYS = set("asdfghjklş")
MASH = re.compile(r"^[sdfghjkbş]{4,}$")
VOWELS = set("aeıioöuü")
LAUGH_EMOJI = {"😂", "🤣", "😹"}
_urls = URLExtract()


def lower_tr(text):
    return text.replace("İ", "i").replace("I", "ı").lower()


FOLD = str.maketrans("çğıöşüâîû", "cgiosuaiu")
STOP_FOLDED = {w.translate(FOLD) for w in STOPWORDS}
# Kesme işareti yazılmayan hâller de atlanır: dont, thats.
STOP_EN = english.STOPWORDS | {w.replace("'", "") for w in english.STOPWORDS}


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


HITAPLAR = {w: name for name, forms in {
    "aşkım": "aşkım askim aşkımm askimm", "canım": "canım canim canımm", "hayatım": "hayatım hayatim",
    "bebeğim": "bebeğim bebegim bebişim bebisim", "birtanem": "birtanem bitanem", "tatlım": "tatlım tatlim",
    "sevgilim": "sevgilim", "güzelim": "güzelim guzelim", "kuzum": "kuzum", "balım": "balım", "canısı": "canısı canisi",
    "kanka": "kanka kankam kanki kankacım", "dostum": "dostum", "hocam": "hocam", "abi": "abi abicim abim",
    "abla": "abla ablacım ablam", "kardeşim": "kardeşim kardesim kardeş kardes", "reis": "reis", "moruk": "moruk",
}.items() for w in forms.split()}
# İngilizcede tek başına "morning" ancak kısa bir selamsa sayılır, "morning meeting" sayılmaz.
GUNAYDIN = re.compile(r"\b(?:g[üu]nayd[ıi]n\w*|good ?morning)\b|^\W*(?:gm|g?morning)\b"
                      r"(?!\W+(?:meeting|shift|class|run|coffee|flight|train|person))\W*(?:[^\W\d_]+\W*){0,2}$", re.I)
# Konu: harfsiz yazımla karşılaştırılan kelime başlangıçları; "=" ile başlayan kelimenin tamamı olmalı.
def _topic_rules(topics):
    return {name: re.compile("(?:" + "|".join(p[1:] + "$" if p[0] == "=" else p for p in patterns.split()) + ")")
            for name, patterns in topics.items()}


KONULAR = _topic_rules({
    "Yemek": "yemek yemeg kahvalti =aksamyemegi pizza =doner =donerci burger =corba tavuk =pilav makarna lahmacun =ackim =aciktim restoran =tatli",
    "Kahve ve çay": "kahve =cay =cayi =caya =caylar latte espresso starbucks",
    "Uyku": "uyku uyudu uyuy uyuya uyan uyuk uyus =yatiyorum =yaticam =yatak",
    "Yol": "=yol =yola =yolda yoldayim trafik metro otobus taksi(?!t) =arac =araba arabay vapur ucak =durak",
    "İş ve okul": "=is =isten =isteyim =isyeri toplanti mesai ofis patron maas =ders =derse =dersi sinav okul odev proje",
    "Film ve müzik": "film =dizi =diziyi =diziler sinema netflix sarki muzik konser",
    "Spor": "=mac =maci =maca =maclar futbol basket =gol antrenman kosu =spor =spora yuzme fenerbahce galatasaray besiktas",
    "Gezi": "tatil =bilet =bilete biletler =otel =oteli =kamp =kampa =kampi =kampta =deniz =plaj gezi",
    "Hayvanlar": "=kedi kedim kediy kediler kedin kopek kopeg =kus =kuslar",
    "Hava": "=hava =havalar =havada =havasi =havaya yagmur =kar =soguk =sicak gunes",
    "Alışveriş ve para": "=para =parayi =paranin fiyat indirim =kargo kargom siparis market alisveris trendyol",
    "Sağlık": "hasta doktor ilac agri =grip =ates eczane",
})
TOPICS_EN = _topic_rules(english.TOPIC_WORDS)
SWEARS_EN = [(name, re.compile(f"(?:{pattern})$")) for name, pattern in english.SWEARS] + SWEARS


@lru_cache(maxsize=100_000)
def topics_of(word, in_english=False):
    plain = word.translate(FOLD).split("'")[0]
    return tuple(name for name, rule in (TOPICS_EN if in_english else KONULAR).items() if rule.match(plain))


@lru_cache(maxsize=100_000)
def swear_of(word, in_english=False):
    """Kelime küfürse sayıldığı ortak yazımı, değilse None döndürür."""
    return next((name for name, pattern in (SWEARS_EN if in_english else SWEARS) if pattern.match(word)), None)


@lru_cache(maxsize=100_000)
def is_laugh(word, in_english=False):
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
    if len(set(word)) < 3 or re.search(r"[^aeıioöuü]{4}", word) is None:
        return False
    if in_english:  # backslash, angst ve highlights gibi kelimeler ünsüz yığını içerir; ölçü daha sıkı
        return consonants >= .75 and home_row >= .8 and "y" not in word and word != "flashlights"
    return consonants >= .7 and home_row >= .6


def _emojis(text):
    if text.isascii():
        return []
    # Kalp gibi emojilerin iki yazımı (❤ ve ❤️) tek emoji olarak sayılır.
    found = [e["emoji"].replace("\ufe0f", "") for e in emoji.emoji_list(text)]
    return [e + "\ufe0f" if e + "\ufe0f" in emoji.EMOJI_DATA else e for e in found]


def is_english(text):
    """Sohbetin İngilizce yazılıp yazılmadığı; kelime listeleri buna göre seçilir."""
    turkish = text.str.contains("[ışğİŞĞ]", regex=True).mean()
    return bool(turkish <= .02 and text.str.contains(english.COMMON).mean() > .08)


def enrich(df):
    """Mesaj başına bir kez hesaplanan özellikleri ekler."""
    df = df.copy()
    turkish = df.text.str.contains("[ışğİŞĞ]", regex=True).mean() > .02
    in_english = is_english(df.text)
    stop, pet_names = (STOP_EN, english.PETS) if in_english else (STOP_FOLDED, HITAPLAR)
    lower = lower_tr if turkish else str.lower
    n_words, words, laughs, emojis, links, swears = [], [], [], [], [], []
    laugh_words, pets, topics, randoms, all_words = [], [], [], [], []
    for text, kind in zip(df.text, df.kind):
        if kind not in ("text", "media"):  # medyanın metni varsa altyazısıdır
            n_words.append(0), words.append([]), laughs.append(False), emojis.append([]), links.append(0), swears.append([])
            laugh_words.append([]), pets.append([]), topics.append([]), randoms.append(False), all_words.append([])
            continue
        found = _urls.find_urls(text) if "." in text else []
        for url in found:
            text = text.replace(url, " ")
        clean = re.sub(r"@\S+", " ", URL.sub(" ", text))
        tokens = [lower(w).replace("’", "'") for w in WORD.findall(clean)]
        icons = _emojis(text)
        funny = [is_laugh(w, in_english) for w in tokens]
        n_words.append(len(tokens))
        all_words.append([w for w, f in zip(tokens, funny) if not f])
        words.append([w for w in all_words[-1] if len(w) > 1 and w.translate(FOLD) not in stop])
        laughs.append(any(funny) or any(e in LAUGH_EMOJI for e in icons))
        emojis.append(icons)
        links.append(len(found))
        swears.append([s for s in (swear_of(w, in_english) for w in tokens) if s])
        laugh_words.append([w for w, f in zip(tokens, funny) if f])
        randoms.append(any(not SYLLABLE_LAUGH.match(w) for w in laugh_words[-1]))
        pets.append([pet_names[w] for w in tokens if w in pet_names])
        topics.append(list(dict.fromkeys(t for w in tokens for t in topics_of(w, in_english))))
    df["n_words"], df["words"], df["laugh"], df["emojis"], df["links"], df["swears"] = (
        n_words, words, laughs, emojis, links, swears)
    df["laugh_words"], df["pets"], df["topics"] = laugh_words, pets, topics
    df["random"], df["all_words"] = randoms, all_words
    df["morning_wish"] = (df.kind == "text") & df.text.str.contains(GUNAYDIN)
    df["question"] = (df.kind == "text") & df.text.str.replace(URL, "", regex=True).str.contains("?", regex=False)
    df["day"] = df.date.dt.normalize()
    df["hour"] = df.date.dt.hour
    df["weekday"] = df.date.dt.dayofweek
    return df


def forget_words():
    """Kelime önbellekleri bütün ziyaretçilerde ortaktır; bir sohbetin kelimeleri bellekte kalmasın diye boşaltılır."""
    for cached in (topics_of, swear_of, is_laugh):
        cached.cache_clear()


def years(df):
    return sorted(df.date.dt.year.unique().tolist(), reverse=True)


def _merge_spellings(spellings, n):
    totals, display = Counter(), {}
    for word, count in spellings.most_common():
        key = word.translate(FOLD)
        display.setdefault(key, word)
        totals[key] += count
    return [(display[key], count) for key, count in totals.most_common(n)]


def top_words(df, n=30, fillers=False):
    """En sık kelimeler; "gunaydin" ve "günaydın" gibi yazımlar en yaygın hâlinde birleşir.

    fillers=True bağlaçları ve "bir", "çok" gibi dolgu kelimelerini de sayar.
    """
    return _merge_spellings(Counter(w for ws in df["all_words" if fillers else "words"] for w in ws), n)


def top_sentences(df, n=10, fillers=False):
    """Aynen tekrar eden mesajlar (en az 2 kelime, en az 2 kez); fillers=False dolgu kelimelerini atarak karşılaştırır."""
    lists = df["all_words" if fillers else "words"]
    ranked = _merge_spellings(Counter(" ".join(ws) for ws in lists if 2 <= len(ws) <= 12), n)
    return [(sentence, count) for sentence, count in ranked if count > 1]


def top_emojis(df, n=10):
    return Counter(e for es in df.emojis for e in es).most_common(n)


def top_by_user(df, column, n=10):
    """Liste sütunundaki en sık öğeler: [(öğe, adet, en çok kullanan, onun adedi)]."""
    by_user = {}
    for user, found in zip(df.user, df[column]):
        for word in found:
            by_user.setdefault(word, Counter())[user] += 1
    rows = [(word, c.total(), *c.most_common(1)[0]) for word, c in by_user.items()]
    return sorted(rows, key=lambda r: (-r[1], r[0]))[:n]


def top_swears(df, n=10):
    return top_by_user(df, "swears", n)


def signature_laughs(df):
    """Kişi başına en sık attığı gülme yazımı: {kişi: (yazım, adet)}."""
    out = {}
    for user, group in df.groupby("user"):
        top = Counter(w for ws in group.laugh_words for w in ws).most_common(1)
        if top and top[0][1] > 1:
            out[user] = top[0]
    return out


def morning_firsts(df):
    """Her gün ilk günaydını kimin yazdığı."""
    return df[df.morning_wish].drop_duplicates("day").user.value_counts()


def day_closers(df):
    """Günün son mesajını kimin yazdığı; gün sabah 5'te biter."""
    night = (df.date - pd.Timedelta(hours=5)).dt.normalize()
    return df.user[~night.duplicated(keep="last")].value_counts()


def name_mentions(df):
    """Kişinin adının başkalarının mesajlarında kaç kez geçtiği."""
    names = {}
    for user in df.user.unique():
        first = next((w for w in WORD.findall(lower_tr(user)) if len(w) >= 3), None)
        if first:
            names.setdefault(first.translate(FOLD), []).append(user)
    suffix = r"(?:y?[iıuüea]|n?[iıuü]n|[dt][ea]n?|l[ea]|c[iıuü]m|c[iıuü][gğ][iıuü]m)?"
    rules = [(users[0], re.compile(re.escape(name) + ("" if len(name) < 5 else suffix.translate(FOLD)) + "$"))
             for name, users in names.items() if len(users) == 1]
    counts = Counter()
    for user, text, kind in zip(df.user, df.text, df.kind):
        if kind == "text":
            tokens = {w.replace("’", "'").split("'")[0].translate(FOLD) for w in WORD.findall(lower_tr(text))}
            counts.update(who for who, rule in rules if who != user and any(map(rule.match, tokens)))
    return pd.Series(counts, dtype=float)


def busiest_minutes(df, window=15):
    """En çok mesaj yazılan aralık: (başlangıç dakikası, toplam, dakika dakika sayılar)."""
    minutes = df.date.dt.floor("min").value_counts().sort_index()
    index = minutes.index.to_numpy()
    ends = np.searchsorted(index, index + np.timedelta64(window, "m"))
    totals = np.concatenate([[0], minutes.to_numpy().cumsum()])
    sums = totals[ends] - totals[:-1]
    start = minutes.index[int(sums.argmax())]
    span = pd.date_range(start, periods=window, freq="min")
    return start, int(sums.max()), minutes.reindex(span, fill_value=0).tolist()


def group_history(df, events):
    """Grup geçmişi ve bildirimi olmayan üyelerin ilk mesaj tarihi."""
    first = df.groupby("user").date.min()
    rows = [{"date": e["date"], "kind": e["kind"], "who": e["who"], "people": e["people"], "name": e["name"]}
            for e in events]
    known = {p for e in events for p in (e["people"] if e["kind"] == "added" else [e["who"]] if
                                         e["kind"] in ("joined", "created") else [])}
    rows += [{"date": date, "kind": "first", "who": user, "people": [], "name": ""}
             for user, date in first.items() if user not in known]
    return sorted(rows, key=lambda r: r["date"])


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
    """Kişi başına ortalama cevap süresi.

    Cevap, başka birinin mesajından hemen sonra gelen ilk mesajdır. 6 saatten uzun aralar (gece gibi)
    yeni sohbet sayılır; hesaba girerlerse birkaç uzun ara ortalamayı ve sıralamayı bozar.
    """
    gap = df.date.diff()
    is_reply = (df.user != df.user.shift()) & gap.notna() & (gap < NEW_CHAT_GAP)
    replies = pd.DataFrame({"user": df.user[is_reply], "s": gap[is_reply].dt.total_seconds()})
    grouped = replies.groupby("user").s
    return grouped.mean()[grouped.size() >= 10]


def random_laughs(df):
    """Klavyeye rastgele basılan gülmeler: ({kişi: (en sık yazımı, adet)}, {harf: 0-1 arası sıklık})."""
    signatures, letters = {}, Counter()
    for user, group in df[df.random].groupby("user"):
        words = Counter(w for ws in group.laugh_words for w in ws if not SYLLABLE_LAUGH.match(w))
        signatures[user] = words.most_common(1)[0]
        for word, count in words.items():
            for letter in word:
                letters[letter] += count
    top = max(letters.values(), default=1)
    return signatures, {letter: round(count / top, 2) for letter, count in letters.items() if count / top >= .05}


PAIR_WINDOW = pd.Timedelta(minutes=10)


def pairs(df, users):
    """Art arda yazan ikililer: [(kişi, kişi, adet)], çoktan aza.

    Dışa aktarma hangi mesaja cevap verildiğini yazmaz; 10 dakika içinde peş peşe yazmak buna en yakın ölçüdür.
    """
    before = df.user.shift()
    close = (df.user != before) & (df.date.diff() <= PAIR_WINDOW) & df.user.isin(users) & before.isin(users)
    counts = Counter(tuple(sorted(pair)) for pair in zip(before[close], df.user[close]))
    return sorted(((a, b, n) for (a, b), n in counts.items()), key=lambda r: (-r[2], r[0], r[1]))


UNANSWERED_GAP = pd.Timedelta(hours=12)


def unanswered(df):
    """Ardından 12 saat kimsenin yazmadığı mesajlar: (kişi başına adet, en uzunu (süre, kişi, tarih)).

    Son mesajın cevabı dosyadan sonra gelmiş olabilir, o yüzden sayılmaz.
    """
    wait = df.date.shift(-1) - df.date
    left = df[wait >= UNANSWERED_GAP]
    if left.empty:
        return left.user.value_counts(), None
    longest = wait[left.index].idxmax()
    return left.user.value_counts(), (wait[longest], df.user[longest], df.date[longest])


def quiz_messages(df, users, n=15, seed=0):
    """"Bunu kim yazdı?" için kişilere eşit dağıtılmış mesajlar: [(mesaj, yazan)].

    Tek satırlık, bir kez yazılmış mesajlar seçilir; link, e-posta, etiket ve uzun numara içerenler alınmaz.
    """
    text = df.text.str.strip()
    good = ((df.kind == "text") & df.n_words.between(4, 16) & (df.words.str.len() >= 2) & (text.str.len() <= 110)
            & (df.links == 0) & ~text.str.contains(r"@|\n|\d{4}|(?:\d[ -]?){7}", regex=True)
            & ~text.str.lower().duplicated(keep=False) & df.user.isin(users))
    picks = {user: group.sample(min(n, len(group)), random_state=seed).tolist()
             for user, group in text[good].groupby(df.user[good])}
    if len(picks) < 2:
        return []
    rounds = [[(messages[i], user) for user, messages in picks.items() if i < len(messages)] for i in range(n)]
    return [pick for turn in rounds for pick in turn][:n]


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
        "randoms": df.random.groupby(df.user).sum(),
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
    table["closes"] = day_closers(df).reindex(table.index, fill_value=0)
    table["mornings"] = df.morning_wish.groupby(df.user).sum()
    table["morning_first"] = morning_firsts(df).reindex(table.index, fill_value=0)
    table["mentioned"] = name_mentions(df).reindex(table.index).fillna(0).astype(int)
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
        "randoms": int(df.random.sum()), "swears": int(df.swears.str.len().sum()),
        "questions": int(df.question.sum()), "deleted": int((df.kind == "deleted").sum()),
        "active_days": int((counts > 0).sum()), "span_days": len(counts),
        "busiest_day": counts.idxmax(), "busiest_count": int(counts.max()),
        "first": df.date.min(), "last": df.date.max(),
    }


def fmt_int(n, lang="tr"):
    return f"{int(n):,}" if lang == "en" else f"{int(n):,}".replace(",", ".")


def fmt_date(d, year=False, lang="tr"):
    months = english.MONTHS if lang == "en" else AYLAR
    return f"{d.day} {months[d.month - 1]}" + (f" {d.year}" if year else "")


def fmt_weekday(d, lang="tr"):
    return (english.DAYS if lang == "en" else GUNLER)[d.weekday()]


def fmt_duration(seconds, fine=False, lang="tr"):
    """fine=True 10 dakikanın altında saniyeyi de yazar."""
    seconds = int(round(seconds))
    sec, minute, hour, day, under = (("sec", "min", "h", "d", "under 1 min") if lang == "en"
                                     else ("sn", "dk", "sa", "gün", "1 dk altı"))
    if fine and 60 <= seconds < 600 and seconds % 60:
        return f"{seconds // 60} {minute} {seconds % 60} {sec}"
    if seconds < 60:
        # Android dakikaya yuvarlar; aynı dakikadaki cevap 0 saniye görünür.
        return f"{seconds} {sec}" if seconds else under
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} {minute}"
    if minutes >= 1440:
        days, hours = divmod(round(minutes / 60), 24)
        return f"{days} {day}" + (f" {hours} {hour}" if hours else "")
    return f"{minutes // 60} {hour}" + (f" {minutes % 60} {minute}" if minutes % 60 else "")
