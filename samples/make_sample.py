"""Tamamen uydurma iki grup sohbeti üretir, biri Türkçe biri İngilizce: python samples/make_sample.py"""
import random
from datetime import datetime, timedelta
from pathlib import Path

# Sırayla dört kişinin huyları. traits: ağırlık, soru, gülme, emoji, medya, uzun yazma, gece;
# media: fotoğraf, video, sticker, ses ağırlıkları
PEOPLE = [
    {"traits": (34, .12, .10, .05, .05, .10, .10), "media": (5, 1, 3, 2), "morning": .22, "swear": .012},
    {"traits": (29, .08, .30, .20, .05, .05, .05), "media": (3, 1, 7, 1), "morning": .1, "swear": .02},
    {"traits": (21, .30, .08, .04, .06, .10, .30), "media": (4, 3, 2, 3), "morning": .05, "swear": .006},
    {"traits": (16, .06, .06, .04, .28, .45, .02), "media": (9, 3, 1, 0), "morning": .45, "swear": .003},
]
TURKISH = {
    "names": ("Deniz", "Ekin", "Mavi", "Toprak"),
    "short": ["geliyorum birazdan", "kahve içelim mi", "toplantı bitti sonunda", "akşam sinema var", "harika fikir",
              "yoldayım trafik berbat", "maç başladı koşun", "yemek hazır bekliyorum", "kesinlikle katılıyorum",
              "kahve şart bugün", "biletleri aldım", "müzik listesi çok güzel olmuş", "uyuyakalmışım kusura bakmayın",
              "tatil planı yapalım artık", "kamp için çadır buldum", "pizza söylüyorum", "bisiklet turu harikaydı",
              "yağmur başladı burada", "kahve bende", "film efsaneydi", "kamp ateşi yakarız", "tatil yaklaşıyor"],
    "ask": ["akşam kim geliyor?", "saat kaçta buluşuyoruz?", "kahve mi çay mı?", "tatil için nereye gidiyoruz?",
            "biletleri kim aldı?", "kamp ne zaman?", "film izleyen var mı?"],
    "long": ["bence hafta sonu erkenden yola çıkalım, önce kahvaltı yaparız sonra göl kenarında kamp kurarız",
             "dün izlediğim film gerçekten çok etkileyiciydi, özellikle müzikler ve son sahne aklımdan çıkmıyor"],
    "laugh": ["hahahaha", "sjdkfksjdk", "ahahah yok artık", "skdjskdj öldüm", "😂😂"],
    "calls": ["canım", "abi", "kanka", "hocam", "kuzum"],
    "ill": ["amk otobüsü yine kaçtı", "bok gibi hava var", "siktir maçı kaybettik", "amk bu trafik ne", "boktan bir gündü"],
    "morning": "günaydın", "first_name": "Kahve Molası", "name": "Hafta Sonu Ekibi",
    "notice": "Mesajlar ve aramalar uçtan uca şifrelidir.",
}
ENGLISH = {
    "names": ("Maya", "Leo", "Ava", "Noah"),
    "short": ["on my way", "coffee first, then we talk", "that meeting could have been an email", "movie tonight, my place",
              "best idea ever", "traffic is terrible today", "the match just started", "dinner is ready", "totally agree",
              "I need coffee", "got the tickets", "this playlist is amazing", "overslept, sorry everyone",
              "we need a holiday plan", "found a tent for camping", "ordering pizza", "the bike ride was amazing",
              "raining again over here", "coffee is on me", "that movie was a masterpiece", "campfire weekend, I'm in",
              "holiday countdown starts now", "save me a slice of pizza", "the lake was freezing but worth it",
              "my plants are thriving, thanks for asking", "somebody left a jacket in my car", "I burned the pancakes again",
              "new neighbours have a drum kit, pray for me", "found our old photo album", "leaving in five minutes, I promise"],
    "ask": ["who is coming tonight?", "what time are we meeting?", "coffee or tea?", "where are we going on holiday?",
            "who bought the tickets?", "when is the camping trip?", "has anyone seen that movie?"],
    "long": ["I say we leave early on Saturday, get breakfast on the road and set up the tent by the lake before noon",
             "the movie I watched last night was incredible, I keep thinking about the music and that final scene"],
    "laugh": ["hahahaha", "sksjdksjd", "hahaha stop it", "lmaooo", "😂😂"],
    "calls": ["babe", "dude", "bro", "bestie", "mate"],
    "ill": ["shit, missed the bus again", "this weather is crap", "damn, we lost the match", "what the fuck is this traffic",
            "shitty day, tell me something good"],
    "morning": "good morning", "first_name": "Coffee Break", "name": "Weekend Crew",
    "notice": "Messages and calls are end-to-end encrypted.",
}
EMOJI = ["🔥", "😍", "🎉", "☕", "🏕️", "❤️", "😂", "👏"]
OMITTED = ["image omitted", "video omitted", "sticker omitted", "audio omitted"]
BUSY = [1.1, 1.3, .9, .8, 1, 1.2, 1.5, .25, .8, 1, 1.1, 1.5]


def line(when, who, text):
    return f"[{when.day:02}.{when.month:02}.{when.year} {when:%H:%M:%S}] {who}: {text}"


def write(texts):
    R = random.Random(34)
    day, rows = datetime(2025, 1, 1), []
    names, habits = texts["names"], dict(zip(texts["names"], PEOPLE))
    weights = [person["traits"][0] for person in PEOPLE]
    while day <= datetime(2026, 12, 27):
        quiet = datetime(2026, 8, 6) <= day <= datetime(2026, 8, 19)
        chance = .62 * min(BUSY[day.month - 1], 1.4)
        streak = datetime(2026, 6, 20) <= day <= datetime(2026, 7, 24)
        if not quiet and (streak or R.random() < chance):
            n = int(R.gammavariate(2, 7) * BUSY[day.month - 1] * (1 if day.year == 2026 else .75)) + 2
            when = day + timedelta(hours=R.choice([8, 12, 13, 18, 19, 20, 21, 21, 22]), minutes=R.randrange(60))
            if (day.month, day.day, day.year) == (7, 18, 2026):
                n, when = 214, day + timedelta(hours=17)
            for _ in range(n):
                who = R.choices(names, weights)[0]
                _, ask, laugh, icon, media, long, night = habits[who]["traits"]
                x = R.random()
                text = R.choice(texts["short"])
                if x < ask:
                    text = R.choice(texts["ask"])
                elif x < ask + laugh:
                    text = R.choice(texts["laugh"])
                elif x < ask + laugh + media:
                    text = "\u200e" + R.choices(OMITTED, habits[who]["media"])[0]
                elif R.random() < long:
                    text = R.choice(texts["long"])
                if R.random() < icon and "omitted" not in text:
                    text += " " + R.choices(EMOJI, range(8, 0, -1))[0]
                if R.random() < .008:
                    text = "https://example.com/kamp-rotasi"
                if "omitted" not in text:
                    if R.random() < .05:
                        text = f"{R.choice([n for n in names if n != who])} {text}"
                    elif R.random() < .06:
                        text = f"{R.choices(texts['calls'], [5, 3, 6, 2, 1])[0]} {text}"
                    if R.random() < habits[who]["swear"]:
                        text = R.choice(texts["ill"])
                rows.append((when, who, text))
                if R.random() < night / 8:
                    late = day + timedelta(days=1, hours=R.randrange(0, 3), minutes=R.randrange(60))
                    rows.append((late, who, R.choice(texts["short"])))
                when += timedelta(minutes=R.choice([0, 0, 1, 1, 2, 3, 8]), seconds=R.randrange(5, 55))
            for who in names:
                if R.random() < habits[who]["morning"]:
                    rows.append((day + timedelta(hours=7, minutes=R.randrange(150)), who, texts["morning"]))
        day += timedelta(days=1)
    rows.sort(key=lambda r: r[0])
    a, b, c, d = names
    notices = [("01.01.2025 00:01:00", texts["name"], texts["notice"]),
               ("01.01.2025 00:01:00", a, f"{a} created the group “{texts['first_name']}”"),
               ("01.01.2025 00:02:00", a, f"{a} added {b} and {c}."),
               ("01.01.2025 00:05:00", b, f"{b} changed the group name to “{texts['name']}”"),
               ("01.01.2025 00:06:00", a, f"{a} added {d}.")]
    head = "\n".join(f"[{t}] {u}: \u200e{x}" for t, u, x in notices)
    target = Path(__file__).with_name(f"WhatsApp Chat with {texts['name']}.txt")
    target.write_text("\n".join([head] + [line(*r) for r in rows]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write(TURKISH)
    write(ENGLISH)
