"""Tamamen uydurma bir grup sohbeti üretir: python samples/make_sample.py"""
import random
from datetime import datetime, timedelta
from pathlib import Path

R = random.Random(34)
PEOPLE = {  # ağırlık, soru, gülme, emoji, medya, uzun yazma, gece
    "Deniz": (34, .12, .10, .05, .05, .10, .10),
    "Ekin": (29, .08, .30, .20, .05, .05, .05),
    "Mavi": (21, .30, .08, .04, .06, .10, .30),
    "Toprak": (16, .06, .06, .04, .28, .45, .02),
}
SHORT = ["geliyorum birazdan", "kahve içelim mi", "toplantı bitti sonunda", "akşam sinema var", "harika fikir",
         "yoldayım trafik berbat", "maç başladı koşun", "yemek hazır bekliyorum", "kesinlikle katılıyorum",
         "kahve şart bugün", "biletleri aldım", "müzik listesi çok güzel olmuş", "uyuyakalmışım kusura bakmayın",
         "tatil planı yapalım artık", "kamp için çadır buldum", "pizza söylüyorum", "bisiklet turu harikaydı",
         "yağmur başladı burada", "kahve bende", "film efsaneydi", "kamp ateşi yakarız", "tatil yaklaşıyor"]
ASK = ["akşam kim geliyor?", "saat kaçta buluşuyoruz?", "kahve mi çay mı?", "tatil için nereye gidiyoruz?",
       "biletleri kim aldı?", "kamp ne zaman?", "film izleyen var mı?"]
LONG = ["bence hafta sonu erkenden yola çıkalım, önce kahvaltı yaparız sonra göl kenarında kamp kurarız",
        "dün izlediğim film gerçekten çok etkileyiciydi, özellikle müzikler ve son sahne aklımdan çıkmıyor"]
LAUGH = ["hahahaha", "sjdkfksjdk", "ahahah yok artık", "skdjskdj öldüm", "😂😂"]
EMOJI = ["🔥", "😍", "🎉", "☕", "🏕️", "❤️", "😂", "👏"]
BUSY = [1.1, 1.3, .9, .8, 1, 1.2, 1.5, .25, .8, 1, 1.1, 1.5]


def line(when, who, text):
    return f"{when.day:02}.{when.month:02}.{when.year} {when:%H:%M} - {who}: {text}"


def main():
    day, rows = datetime(2025, 1, 1), []
    names, weights = list(PEOPLE), [p[0] for p in PEOPLE.values()]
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
                _, ask, laugh, icon, media, long, night = PEOPLE[who]
                x = R.random()
                text = R.choice(SHORT)
                if x < ask:
                    text = R.choice(ASK)
                elif x < ask + laugh:
                    text = R.choice(LAUGH)
                elif x < ask + laugh + media:
                    text = "<Medya dahil edilmedi>"
                elif R.random() < long:
                    text = R.choice(LONG)
                if R.random() < icon and "<" not in text:
                    text += " " + R.choices(EMOJI, range(8, 0, -1))[0]
                if R.random() < .008:
                    text = "https://example.com/kamp-rotasi"
                rows.append((when, who, text))
                if R.random() < night / 8:
                    late = day + timedelta(days=1, hours=R.randrange(0, 3), minutes=R.randrange(60))
                    rows.append((late, who, R.choice(SHORT)))
                when += timedelta(minutes=R.choice([0, 0, 1, 1, 2, 3, 8]))
        day += timedelta(days=1)
    rows.sort(key=lambda r: r[0])
    head = "01.01.2025 00:01 - Mesajlar ve aramalar uçtan uca şifrelidir."
    target = Path(__file__).with_name("WhatsApp Chat with Hafta Sonu Ekibi.txt")
    target.write_text("\n".join([head] + [line(*r) for r in rows]) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
