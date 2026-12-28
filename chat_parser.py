"""WhatsApp dışa aktarma dosyasını (txt veya zip) DataFrame'e çevirir.

Android ve iPhone biçimleri, Türkçe ve İngilizce sistem metinleri, 12/24 saat
ve gün/ay ya da ay/gün sıralı tarihler desteklenir.
"""
import io
import re
import zipfile
from datetime import datetime

import pandas as pd

MAX_TEXT_BYTES = 200 * 1024 * 1024


class ChatParseError(ValueError):
    """Dosya bir WhatsApp sohbeti olarak okunamadığında."""


INVISIBLE = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_DATE = r"(?P<a>\d{1,4})[./-](?P<b>\d{1,2})[./-](?P<c>\d{2,4})"
_AMPM = r"(?:[AaPp]\.?\s?[Mm]\.?|ÖÖ|ÖS|öö|ös)"
_TIME = (rf"(?:(?P<pre>{_AMPM})\s)?(?P<h>\d{{1,2}})[:.](?P<m>\d{{2}})"
         rf"(?:[:.](?P<s>\d{{2}}))?(?:\s?(?P<post>{_AMPM}))?")
HEADER = re.compile(
    rf"^(?:\[{_DATE},?\s{_TIME}\]\s".replace("?P<", "?P<i_")
    + rf"|{_DATE},?\s{_TIME}\s-\s)(?P<rest>.*)$"
)
SENDER = re.compile(r"^(?P<user>[^:\n]{1,80}?):(?:\s(?P<text>.*))?$", re.S)

SYSTEM = re.compile(
    r"end-to-end encrypted|uçtan uca şifreli|"
    r"^(?:.{1,80} )?(?:created (?:this )?group|grubu oluşturdu|added you|sizi ekledi|seni ekledi)\b|"
    r"^(?:you |.{1,80} )?pinned a message|bir mesajı? sabitle(?:di|din|diniz)\b|"
    r"security code .*changed|güvenlik kodu.*değişti|"
    r"changed (?:the subject|the group|this group|their phone number)|"
    r"(?:grup|grubun) (?:adını|simgesini|açıklamasını|ayarlarını).*(?:değiştirdi|sildi)|"
    r"(?:joined using|katıldı.*bağlantı|bağlantısını kullanarak).*",
    re.I,
)
DELETED = re.compile(
    r"^(?:this message was deleted|you deleted this message|bu mesaj silindi|bu mesajı sildiniz|"
    r"bu mesajı sildin)\.?$", re.I)
CALL = re.compile(r"^(?:missed (?:voice|video|group).*call|cevapsız .*arama|(?:voice|video) call|"
                  r"(?:sesli|görüntülü) arama)\b.{0,40}$", re.I)
EDITED = re.compile(r"\s*<(?:this message was edited|bu mesaj düzenlendi)>\s*$", re.I)
GENERIC_MEDIA = re.compile(r"^(?:<media omitted>|<medya dahil edilmedi>|<medya atlandı>|null)$", re.I)
OMITTED = re.compile(r"^(?P<w>[^\n]{0,80}?)\s*(?:omitted|dahil edilmedi)$", re.I)
ATTACHED = re.compile(
    r"^(?:<(?:attached|ekli|eklendi):\s*(?P<f1>[^>\n]+)>|"
    r"(?P<f2>[^\n]+\.\w{2,5}) \((?:file attached|dosya ekli|dosya eklendi)\))", re.I)

LOCATION = re.compile(r"^(?:(?:live )?location|(?:canlı )?konum): https?://\S+$|^(?:live location shared|canlı konum paylaşıldı)",
                      re.I)

POLL = re.compile(r"^(?:poll|anket):\s*(?:\n|$)", re.I)
# iPhone, WhatsApp'ın kendi yazdığı satırların başına bu görünmez işareti koyar.
MARK = "\u200e"
CAPTIONED = re.compile(MARK + r"(?P<tail><?[^\n\u200e]{1,80}(?:omitted|dahil edilmedi|[\w-]+\.\w{2,5})>?)\s*$", re.I)
KEPT_NOTICE = re.compile(r"waiting for this message|bu mesaj bekleniyor|view once|tek seferlik|tek görüntüleme", re.I)

MEDIA_WORDS = [
    ("Sticker", ("sticker", "çıkartma")),
    ("GIF", ("gif",)),
    ("Fotoğraf", ("image", "photo", "görüntü", "fotoğraf", "resim")),
    ("Video", ("video",)),
    ("Ses", ("audio", "ses", "ptt")),
    ("Belge", ("document", "belge")),
    ("Kişi kartı", ("contact", "kişi")),
]
MEDIA_EXT = {
    "Fotoğraf": ("jpg", "jpeg", "png", "heic"), "Video": ("mp4", "mov", "3gp"),
    "Ses": ("opus", "m4a", "mp3", "aac", "ogg"), "Sticker": ("webp",), "Kişi kartı": ("vcf",),
}


def _media_type(text):
    """Mesaj medya ise türünü, değilse None döndürür."""
    if GENERIC_MEDIA.match(text):
        return "Medya"
    if LOCATION.match(text):
        return "Konum"
    if POLL.match(text):
        return "Anket"
    attached = ATTACHED.match(text)
    if attached:
        name = (attached["f1"] or attached["f2"]).strip().lower()
        if "sticker" in name or name.startswith("stk-"):
            return "Sticker"
        ext = name.rsplit(".", 1)[-1]
        return next((k for k, v in MEDIA_EXT.items() if ext in v), "Belge")
    omitted = OMITTED.match(text)
    if omitted:
        words = omitted["w"].lower().replace("i̇", "i").split()
        # Belge satırlarında türden önce dosya adı gelir, bu yüzden son kelimeye bakılır.
        last = words[-1] if words else ""
        for kind, keys in MEDIA_WORDS:
            if last in keys or (len(words) <= 3 and any(w in keys for w in words)):
                return kind
    return None


def read_upload(name, raw):
    """Yüklenen dosyadan (metin, sohbet adı) çıkarır."""
    title_source = name
    if raw[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                texts = [i for i in archive.infolist() if i.filename.lower().endswith(".txt")]
                if not texts:
                    raise ChatParseError("Zip dosyasının içinde sohbet metni (.txt) yok.")
                chosen = max(texts, key=lambda i: (i.filename.endswith("_chat.txt"), i.file_size))
                if chosen.file_size > MAX_TEXT_BYTES:
                    raise ChatParseError("Sohbet dosyası çok büyük.")
                raw = archive.read(chosen)
                if not chosen.filename.endswith("_chat.txt"):
                    title_source = chosen.filename.rsplit("/", 1)[-1]
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ChatParseError("Zip dosyası açılamadı.") from exc
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return raw.decode(encoding, errors="replace"), chat_title(title_source)


def chat_title(filename):
    """Dosya adından sohbetin adını bulur; bulamazsa boş döner."""
    stem = re.sub(r"\.(?:txt|zip)$", "", filename, flags=re.I)
    stem = re.sub(r"\s*\(\d+\)$", "", stem).replace("_", " ").strip()
    for pattern in (r"^WhatsApp Chat (?:with|-) (.+)$", r"^WhatsApp Sohbeti\s*-\s*(.+)$",
                    r"^(.+?) ile WhatsApp Sohbeti$"):
        match = re.match(pattern, stem, re.I)
        if match:
            return match[1].strip()
    return ""


def _to_datetime(parts, month_first):
    a, b, c, hour, minute, second, ampm = parts
    if a > 31:
        year, month, day = a, b, c
    else:
        day, month = (b, a) if month_first else (a, b)
        year = c + 2000 if c < 100 else c
    if ampm:
        pm = ampm[0] in "pP" or ampm.upper() == "ÖS"
        hour = hour % 12 + (12 if pm else 0)
    return datetime(year, month, day, hour, minute, second)


def _resolve_dates(rows):
    """Gün/ay sırasını dosyanın tamamına bakarak seçer."""
    options = []
    for month_first in (False, True):
        try:
            dates = [_to_datetime(r, month_first) for r in rows]
        except ValueError:
            continue
        backwards = sum(later < earlier for earlier, later in zip(dates, dates[1:]))
        options.append((backwards, month_first, dates))
    if not options:
        raise ChatParseError("Dosyadaki tarihler okunamadı.")
    return min(options, key=lambda o: o[:2])[2]


_WHO = r"(?P<who>.{1,80}?)"
_WHOM = r"(?P<whom>.{1,200}?)"
_NAME = r"[“\"'‘](?P<name>.{1,100}?)[”\"'’]"
EVENTS = [(kind, re.compile(rf"^(?:{pattern})\.?$", re.I)) for kind, pattern in [
    ("created", rf"{_WHO} created (?:the |this )?group(?: {_NAME})?"),
    ("created", rf"{_WHO},? {_NAME} grubunu oluşturdu|(?P<who2>.{{1,80}}?),? (?:bu )?grubu oluşturdu"),
    ("joined", rf"{_WHO} joined (?:using|from|via) .*|(?P<who2>.{{1,80}}?),? .*bağlantı.* katıldı|(?P<who3>.{{1,80}}?) (?:gruba )?katıldı"),
    ("added", rf"{_WHO} added {_WHOM}"),
    ("added", rf"{_WHO}, {_WHOM} (?:kişisini |adlı kişiyi )?(?:gruba )?ekledi|(?P<whom2>.{{1,200}}?) (?:gruba )?eklendi"),
    ("removed", rf"{_WHO} removed {_WHOM}"),
    ("removed", rf"{_WHO}, {_WHOM} (?:kişisini |adlı kişiyi )?(?:gruptan )?çıkardı"),
    ("left", rf"{_WHO} left(?: the group)?|(?P<who2>.{{1,80}}?) (?:gruptan )?ayrıldı"),
    ("renamed", rf"{_WHO} changed the (?:subject|group name)(?: from .*?)? to {_NAME}"),
    ("renamed", rf"{_WHO},? grup(?:un)? (?:adını|konusunu) .*{_NAME} olarak değiştirdi"),
    ("photo", rf"{_WHO} changed this group's icon|(?P<who2>.{{1,80}}?),? (?:bu )?grubun simgesini değiştirdi"),
]]
NOT_PEOPLE = re.compile(r"\b(?:poll|option|message|anket|seçenek|mesaj|admin|yönetici)", re.I)


def _self(name):
    """Bildirimlerde dosyayı dışa aktaran kişi adıyla değil "you" / "sizi" diye geçer."""
    return "Sen" if name.lower() in ("you", "siz", "sizi", "sen", "seni") else name


def _event(text):
    """WhatsApp bildirimi grup geçmişiyse (tür, yapan, kişiler, grup adı) döndürür."""
    text = text.strip().replace("’s icon", "'s icon")
    for kind, pattern in EVENTS:
        match = pattern.match(text)
        if not match:
            continue
        g = match.groupdict()
        who = next((g[k] for k in ("who", "who2", "who3") if g.get(k)), "")
        whom = g.get("whom") or g.get("whom2") or ""
        if NOT_PEOPLE.search(whom):
            return None
        people = [p.strip() for p in re.split(r",| and | ve ", whom) if p.strip()]
        # İngilizce bildirimde cümlenin noktası tırnağın içinde kalır: created the group “Kamp.”
        name = (g.get("name") or "").removesuffix(".")
        return kind, _self(who.strip().lstrip("~").strip()), [_self(p) for p in people], name
    return None


def parse_chat(text):
    """Metni date, user, text, kind, media sütunlu tabloya çevirir."""
    return parse(text)[0]


def parse(text):
    """(mesaj tablosu, grup geçmişi). Geçmiş: [{date, kind, who, people, name}], eskiden yeniye."""
    stamps, bodies, raws = [], [], []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        raw_line = line.replace("\u202f", " ").replace("\xa0", " ")
        line = INVISIBLE.sub("", raw_line)
        match = HEADER.match(line)
        if match:
            g = match.groupdict()
            p = "i_" if g["i_a"] else ""
            stamps.append((int(g[p + "a"]), int(g[p + "b"]), int(g[p + "c"]), int(g[p + "h"]),
                           int(g[p + "m"]), int(g[p + "s"] or 0), g[p + "pre"] or g[p + "post"]))
            bodies.append([g["rest"]])
            raws.append([raw_line])
        elif bodies:
            bodies[-1].append(line)
            raws[-1].append(raw_line)
    if not bodies:
        raise ChatParseError("Bu dosyada WhatsApp mesajı bulunamadı.")

    records, events = [], []

    def note(date, body):
        event = _event(body)
        if event:
            events.append(dict(zip(("date", "kind", "who", "people", "name"), (date, *event))))

    for date, lines, raw in zip(_resolve_dates(stamps), bodies, raws):
        match = SENDER.match("\n".join(lines).rstrip())
        if not match:
            note(date, "\n".join(lines).rstrip())
            continue
        body = EDITED.sub("", match["text"] or "").strip()
        if SYSTEM.search(match["user"]) or (len(body) < 400 and SYSTEM.search(body)):
            if MARK in raw[0]:
                note(date, body)
            continue
        # Altına yazı eklenmiş fotoğraf: türü medya, yazısı kelimelere sayılır.
        caption = CAPTIONED.search("\n".join(raw))
        tail = INVISIBLE.sub("", caption["tail"]).strip() if caption else ""
        media = _media_type(tail) if tail and body.endswith(tail) else None
        if media:
            body = body[:-len(tail)].strip()
        else:
            media = _media_type(body)
            body = "" if media else body
        notice = len(lines) == 1 and re.search(r":\s" + MARK, raw[0])
        if (notice and not media and not DELETED.match(body) and not CALL.match(body)
                and not KEPT_NOTICE.search(body)):
            note(date, body)
            continue
        kind = ("media" if media else "deleted" if DELETED.match(body)
                else "call" if CALL.match(body) else "text")
        records.append((date, match["user"].strip().lstrip("~").strip(), body, kind, media))
    if not records:
        raise ChatParseError("Dosyada kişilerin yazdığı bir mesaj bulunamadı.")
    df = pd.DataFrame(records, columns=["date", "user", "text", "kind", "media"])
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date", kind="stable").reset_index(drop=True), events
