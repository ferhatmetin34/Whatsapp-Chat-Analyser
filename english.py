"""Sayfaların İngilizcesi.

Şablonlar Türkçe yazılır. Buradaki her çift, şablondaki bir Türkçe parçanın yerine konacak İngilizceyi
verir; veri eklenmeden önce uygulanır, bu yüzden sohbetin kendi kelimelerine dokunmaz. Şablonda artık
bulunmayan bir parça hata verir, çeviri sessizce eskimez.
"""
import re


def translate(html, pairs):
    """Çiftleri şablona tek geçişte uygular."""
    missing = [turkish for turkish in pairs if turkish not in html]
    if missing:
        raise ValueError(f"Şablonda bulunmayan çeviri: {missing[0]!r}")
    # Uzun parça önce denenir; bir yer iki kez çevrilmez.
    rule = re.compile("|".join(map(re.escape, sorted(pairs, key=len, reverse=True))))
    return rule.sub(lambda m: pairs[m[0]], html)


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

MEASURES = {
    "messages": "Messages", "photos": "Photos", "videos": "Videos", "laughs": "Laughs", "randoms": "Keysmashes",
    "swears": "Swears", "words": "Words", "stickers": "Stickers", "voices": "Voice notes", "links": "Links",
    "emojis": "Emojis", "questions": "Questions", "night": "Night messages", "mornings": "Good mornings",
    "morning_first": "First good morning", "starts": "Chats started", "closes": "Last word of the day",
    "mentioned": "Name mentions", "deleted": "Deleted",
}
TITLES = {
    "night": ("Night owl", "Still typing while everyone slept."),
    "morning": ("Early bird", "Started the day right here."),
    "questions": ("Question machine", "Wondered, asked, then asked again."),
    "laughs": ("Laugh track", "Laughed out loud at every joke."),
    "emojis": ("Emoji artist", "When words ran out, emojis took over."),
    "media": ("Media mogul", "Why tell it when you can show it?"),
    "links": ("Link library", "You all had to see this."),
    "novel": ("Novelist", "Never one to keep it short."),
    "starts": ("Icebreaker", "Always first to break the silence."),
    "fast": ("Speed of light", "Message in, reply out."),
    "talk": ("Chatterbox", "The engine of this chat."),
    "calm": ("Quiet force", "Few words, all of them read."),
}
FACTS = {"mesaj": "messages", "kelime": "words", "kahkaha": "laughs", "soru": "questions", "medya": "media",
         "emoji": "emojis", "ortalama cevap": "average reply"}
TOPICS = {
    "Yemek": "Food", "Kahve ve çay": "Coffee and tea", "Uyku": "Sleep", "Yol": "Getting around",
    "İş ve okul": "Work and school", "Film ve müzik": "Films and music", "Spor": "Sports", "Gezi": "Trips",
    "Hayvanlar": "Animals", "Hava": "Weather", "Alışveriş ve para": "Shopping and money", "Sağlık": "Health",
}

WRAPPED = {
    '<html lang="tr">': '<html lang="en">',
    "toLocaleString('tr-TR')": "toLocaleString('en-US')",
    "String(s).toLocaleUpperCase('tr')": "String(s).toLocaleUpperCase('en')",
    "const AY=['Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık']":
        f"const AY={MONTHS}",
    "padStart(2,'0')+'.00',ayda=AY[pm]+'’'+DA[pm]": "padStart(2,'0')+':00',ayda=AY[pm]",
    "`Geçen yılın aynı dönemine göre %${vs.change} fazla.`": "`${vs.change}% more than the same time last year.`",
    "`Geçen yılın aynı dönemine göre %${-vs.change} az.`": "`${-vs.change}% less than the same time last year.`",
    "'Geçen yılla tam aynı tempo.'": "'Exactly the same pace as last year.'",
    "`${V.users} kişi, ${f(V.activeDays)} gün, ${f(V.messages)} mesaj`":
        "`${V.users} people, ${f(V.activeDays)} days, ${f(V.messages)} messages`",
    "Yılın her günü: konuşulan ve sessiz günler": "Every day of the year: talking and silent days",
    ">konuştuk<": ">we talked<", ">en uzun seri<": ">longest streak<", ">sessiz<": ">silent<",
    "['Mesaj',": "['Messages',", "['Kelime',": "['Words',", "['Konuşulan gün',": "['Days we talked',",
    "['En çok yazan',ilk]": "['Top texter',ilk]", "['En yoğun gün',": "['Busiest day',",
    "['Yılın kelimesi',": "['Word of the year',", "['Yılın emojisi',": "['Emoji of the year',",
    "['Kahkaha',": "['Laughs',", "['En uzun seri',V.streak&&V.streak.n+' gün']": "['Longest streak',V.streak&&V.streak.n+' days']",
    "'Sohbeti en çok kim başlattı?',V.starter.user,f(V.starter.n)+' kez'":
        "'Who started the most chats?',V.starter.user,f(V.starter.n)+' times'",
    "'En çok kim soru sordu?',V.asker.user,f(V.asker.n)+' soru'":
        "'Who asked the most questions?',V.asker.user,f(V.asker.n)+' questions'",
    "'En hızlı kim cevap verdi?',V.fastest.user,'ortalama '+V.fastest.t":
        "'Who replied the fastest?',V.fastest.user,V.fastest.t+' on average'",
    "Random mesajlarda en çok basılan harfler": "The letters hit most in keysmashes",
    "h.toLocaleUpperCase('tr')": "h.toLocaleUpperCase('en')",
    "Kimler art arda yazıyor": "Who writes back to back",
    "'gün']:[HV.hours,'saat']": "'days']:[HV.hours,'hours']",
    "'Ardından 12 saat kimsenin yazmadığı mesajlar.'": "'Messages nobody followed for 12 hours.'",
    "'10 dakika içinde art arda yazdıkları sayıldı.'": "'Counts messages within 10 minutes of each other.'",
    # Baloncuk
    "padding-block:5cqh": "padding-block:3.4cqh",
    "${esc(V.name)} bu yıl neler yazdı?": "What did ${esc(V.name)} say this year?",
    "Bu yıl çok konuştuk": "We talked a lot this year",
    '<p class="k" style="font-size:22px">mesaj</p>': '<p class="k" style="font-size:22px">messages</p>',
    '<p class="k">kelime</p>': '<p class="k">words</p>', '<p class="k">ayrı gün</p>': '<p class="k">different days</p>',
    "En çok yazan ${esc(ilk)}": "${esc(ilk)} texted the most",
    "Bütün mesajların %${pay}’i ondan geldi.": "That is ${pay}% of all messages.",
    "En çok ${ayda} yazdık": "${ayda} was our peak",
    "${f(V.months[pm])} mesajla yılın zirvesi.": "${f(V.months[pm])} messages, the most in a month.",
    "Yılın en yoğun günü": "Our busiest day", "mesaj, tek günde": "messages in one day",
    "Saat ${sa(ph)} oldu mu telefon elde": "At ${sa(ph)} the phones came out",
    "Mesajların 24 saate dağılımı": "Messages across 24 hours",
    "Gece yarısından sonra en çok yazan <b>${esc(V.owl.user)}</b>, ${f(V.owl.n)} mesaj.":
        "Most active after midnight: <b>${esc(V.owl.user)}</b>, ${f(V.owl.n)} messages.",
    "Yılın emojisi belli": "The emoji of the year", "</span><br>kez</span>": "</span><br>times</span>",
    "Dilimizden düşmeyenler": "Words we wore out", "Ekrana bakıp güldük": "We laughed at our screens",
    "mesajda kahkaha var": "messages with a laugh", ">En çok gülen<br>": ">Laughed the most<br>",
    "hahahaha ${f(V.laugher.n)} kez": "hahahaha ${f(V.laugher.n)} times",
    "Ağzı en bozuk ${ad(KF.people[0][0])}": "Foulest mouth: ${ad(KF.people[0][0])}",
    "${f(KF.n)} küfrün ${f(KF.people[0][1])} tanesi ondan.": "${f(KF.people[0][1])} of our ${f(KF.n)} swear words.",
    "En çok fotoğraf atan ${ad(FT.people[0][0])}": "${ad(FT.people[0][0])} sent the most photos",
    "Toplam ${f(FT.n)} fotoğraf ve ${f(FT.videos)} video.": "${f(FT.n)} photos and ${f(FT.videos)} videos in total.",
    "Klavyeye en çok ${ad(RN.people[0][0])} bastı": "${ad(RN.people[0][0])} smashed the most keys",
    "${f(RN.people[0][1])} random mesaj": "${f(RN.people[0][1])} keysmashes",
    "Kısa kısa sorduk": "Quick questions",
    "En sıkı ikili ${k0} ve ${k1}": "Tightest duo: ${k0} and ${k1}",
    "kez</b> peş peşe konuştular.": "times</b> back to back.",
    "En çok havada kalan ${ad(HV.people[0][0])}": "${ad(HV.people[0][0])} was left hanging most",
    "${HV.date} günü ${ad(HV.user)} yazdı, en uzun sessizlik geldi.":
        "${ad(HV.user)} wrote on ${HV.date}, then came the longest silence.",
    "${V.streak.n} gün hiç ara vermedik": "${V.streak.n} days without a break",
    "`En uzun sessizlik ${V.silence.n} gün: ${ara(V.silence)}.`":
        "`Longest silence: ${V.silence.n} day${V.silence.n==1?'':'s'}, ${ara(V.silence)}.`",
    "'Bir gün bile susmadık.'": "'Not one silent day.'",
    "Bunu kim yazdı?": "Who wrote this?", "${V.year} özeti": "${V.year} in short",
    # Gazete
    "fiil={night:'UYUMADI',morning:'ERKEN KALKTI',questions:'SORDU DA SORDU',laughs:'GÜLMEKTEN KIRILDI',emojis:'EMOJİYE BOĞDU',"
    "media:'MEDYA YAĞDIRDI',links:'LİNKE DOYMADI',novel:'ROMAN YAZDI',starts:'SESSİZLİĞİ BOZDU',fast:'IŞIK HIZINDA',"
    "talk:'SUSMADI',calm:'AZ VE ÖZ YAZDI'}":
        "fiil={night:'NEVER SLEPT',morning:'UP AT DAWN',questions:'KEPT ASKING',laughs:'DIED LAUGHING',emojis:'DROWNED US IN EMOJI',"
        "media:'FLOODED THE FEED',links:'HAD A LINK FOR IT',novel:'WROTE A NOVEL',starts:'BROKE THE SILENCE',fast:'AT LIGHT SPEED',"
        "talk:'WOULD NOT STOP',calm:'KEPT IT BRIEF'}",
    "${V.users>2?'GRUP':'SOHBET'} POSTASI": "THE ${V.users>2?'GROUP':'CHAT'} GAZETTE",
    "Yıl sonu özel sayısı ${V.year}": "Year-end special ${V.year}", "${f(V.messages)} MESAJ!": "${f(V.messages)} MESSAGES!",
    "${V.silence.n} GÜN SÜREN SESSİZLİK": "${V.silence.n} DAYS OF SILENCE",
    "${f(V.activeDays)} GÜN SOHBET EDİLDİ": "${f(V.activeDays)} DAYS OF CHATTER",
    "BİR GÜNDE ${f(V.busiest.n)} MESAJ ATILDI": "${f(V.busiest.n)} MESSAGES IN A SINGLE DAY",
    "GEÇEN YIL GERİDE KALDI": "LAST YEAR LEFT IN THE DUST", "YILIN BİLANÇOSU ÇIKTI": "THE FINAL COUNT IS IN",
    "<b>mesaj yazıldı.</b>": "<b>messages sent.</b>",
    "<span>kelime</span>": "<span>words</span>", "<span>ayrı gün</span>": "<span>different days</span>",
    "</span>SUSMADI</h2>": "</span>WON’T STOP</h2>",
    "Bütün mesajların yüzde ${pay} kadarı ondan.": "Behind ${pay}% of all messages.",
    "En yakın rakibi ${esc(V.ranking[1][0])}, fark ${f(ilkN-V.ranking[1][1])} mesaj.":
        "Runner-up ${esc(V.ranking[1][0])} is ${f(ilkN-V.ranking[1][1])} behind.",
    "${U(AY[pm])} AYI REKOR KIRDI": "${U(AY[pm])} BREAKS THE RECORD",
    "${f(V.months[pm])} mesaj, yılın en yüksek ay toplamı.": "${f(V.months[pm])} messages, the highest month of the year.",
    "Tarihe geçen gün": "A day for the history books", 'aria-label="${V.busiest.n} mesaj"': 'aria-label="${V.busiest.n} messages"',
    'font-weight="700">mesaj</text>': 'font-weight="700">messages</text>',
    "SAAT ${sa(ph)} ALARMI": "${sa(ph)} RED ALERT",
    "Mesaj trafiği her gün en çok bu saatte sıkıştı.": "Message traffic jammed at this hour.",
    "Gece mesaisinin yıldızı ${esc(V.owl.user)}, ${f(V.owl.n)} mesaj.":
        "Star of the night shift: ${esc(V.owl.user)}, ${f(V.owl.n)} messages.",
    "BU YÜZ HER YERDE": "THIS FACE IS EVERYWHERE",
    "<b>Yılın emojisi</b> tam ${f(E[0][1])} kez kullanıldı.": "<b>Emoji of the year</b>, used ${f(E[0][1])} times.",
    "YILIN BULMACASI ÇÖZÜLDÜ": "PUZZLE OF THE YEAR SOLVED", "En çok bu kelimeler yazıldı.": "The words we typed most.",
    "<b>mesajda kahkaha tespit edildi.</b>": "<b>cases of laughter reported.</b>",
    "Olayın baş şüphelisi ${esc(V.laugher.user)}, ${f(V.laugher.n)} mesaj.":
        "Prime suspect: ${esc(V.laugher.user)}, ${f(V.laugher.n)} messages.",
    "SANSÜR KURULU ÇARESİZ": "CENSORS GIVE UP",
    "${f(KF.n)} küfrün ${f(KF.people[0][1])} tanesi ${ad(KF.people[0][0])} imzalı.":
        "${ad(KF.people[0][0])} signed ${f(KF.people[0][1])} of ${f(KF.n)} swear words.",
    "FOTO MUHABİRİ <span": "PHOTO REPORTER <span", "Yılın karesi onun arşivinde.": "Keeper of the archive.",
    "Toplam ${f(FT.n)} fotoğraf, ${f(FT.videos)} video.": "${f(FT.n)} photos, ${f(FT.videos)} videos in total.",
    "DİZGİ HATASI DEĞİL": "THIS IS NOT A TYPO", "Tam ${f(RN.n)} random mesaj.": "${f(RN.n)} keysmashes in all.",
    "SERİ İLANLAR": "CLASSIFIED ADS", "YILIN İKİLİSİ": "DUO OF THE YEAR", "${U(k0)} VE ${U(k1)}": "${U(k0)} AND ${U(k1)}",
    "kez</b> peş peşe yazdılar.": "times</b> back to back.", "ARANIYOR": "WANTED",
    "${ad(HV.people[0][0])} adlı kişinin ${f(HV.people[0][1])} mesajına cevap":
        "Replies to ${f(HV.people[0][1])} messages by ${ad(HV.people[0][0])}",
    "${HB} süren sessizlik, ${HV.date}": "${HB} of silence, ${HV.date}",
    "${V.streak.n} GÜN KESİNTİSİZ YAYIN": "${V.streak.n} DAYS ON AIR NONSTOP",
    "`En uzun sessizlik ${V.silence.n} gün sürdü: ${ara(V.silence)}.`":
        "`Longest silence: ${V.silence.n} day${V.silence.n==1?'':'s'}, ${ara(V.silence)}.`",
    "'Bir gün bile ara verilmedi.'": "'Not a single day off.'",
    "Yılın unvanı: <b>${p.title}</b>.": "Title of the year: <b>${p.title}</b>.",
    "BUNU KİM YAZDI?": "WHO WROTE THIS?", "YILIN KARNESİ": "REPORT CARD",
    # Festival
    "Ana sahne yıkıldı": "We rocked the main stage", '<b style="font-size:22px;color:#fff">mesaj</b>': '<b style="font-size:22px;color:#fff">messages</b>',
    "Yılın sahnesi onlarındı": "This year’s headliners", "<b>${f(v)} mesaj</b>": "<b>${f(v)} messages</b>",
    "${ayda} çiçek açtık": "${ayda} was in full bloom", "Aylara göre mesaj sayısı": "Messages by month",
    "Yaprak ne kadar uzunsa o ay o kadar çok yazdık.": "The longer the petal, the more we wrote.",
    "Kapalı gişe": "Sold out", "mesaj, yılın en yoğun günü": "messages, our busiest day",
    "Sahne ışıkları saat ${sa(ph)} deyince yandı": "Stage lights on at ${sa(ph)}",
    "Gece yarısından sonra mikrofon <b>${esc(V.owl.user)}</b> adındaydı, ${f(V.owl.n)} mesaj.":
        "After midnight the mic belonged to <b>${esc(V.owl.user)}</b>, ${f(V.owl.n)} messages.",
    '<h2 class="t">Yılın emojisi</h2>': '<h2 class="t">Emoji of the year</h2>', "${f(E[0][1])} kez</p>": "${f(E[0][1])} times</p>",
    "Hep bir ağızdan": "All together now", "<b>mesajda kahkaha koptu.</b>": "<b>messages brought the house down.</b>",
    "Koronun solisti ${esc(V.laugher.user)}, ${f(V.laugher.n)} mesaj.": "Lead singer: ${esc(V.laugher.user)}, ${f(V.laugher.n)} laughs.",
    "Mikrofon açık kaldı": "The mic was still on",
    "${f(KF.n)} küfür. Assolist ${ad(KF.people[0][0])}, ${f(KF.people[0][1])} tane.":
        "${f(KF.n)} swear words. Headliner: ${ad(KF.people[0][0])}, ${f(KF.people[0][1])}.",
    "Flaşlar ${ad(FT.people[0][0])} için patladı": "Flashes went off for ${ad(FT.people[0][0])}",
    "${f(FT.people[0][1])} kare</div>": "${f(FT.people[0][1])} shots</div>",
    "Klavye solosu ${ad(RN.people[0][0])}": "Keyboard solo: ${ad(RN.people[0][0])}",
    "f(n)+' random'": "f(n)+' keysmashes'",
    "Kulisten notlar": "Backstage notes", "Yılın düeti<br>${k0} ve ${k1}": "Duet of the year<br>${k0} and ${k1}",
    "kez</b> peş peşe söylediler.": "times</b> back to back.", "Alkış gelmedi": "No applause",
    "${HV.date} günü ${ad(HV.user)} yazdı, salon sustu.": "${ad(HV.user)} wrote on ${HV.date}. The room went quiet.",
    "${HB} sessizlik</b>": "${HB} of silence</b>",
    "Işıklar ${V.streak.n} gün hiç sönmedi": "The lights stayed on for ${V.streak.n} days",
    "`En uzun ara ${V.silence.n} gün: ${ara(V.silence)}.`":
        "`Longest break: ${V.silence.n} day${V.silence.n==1?'':'s'}, ${ara(V.silence)}.`",
    "'Bir gün bile ara vermedik.'": "'We never took a day off.'",
    # Oyun ve düğmeler
    "'Grubu ezbere biliyorsun.'": "'You know this group by heart.'", "'Fena değil, herkesi tanıyorsun.'": "'Not bad, you know them all.'",
    "'Bu grupta yeni misin?'": "'Are you new here?'", "Yeniden oyna": "Play again",
    "${i+1}. mesaj, toplam ${L.length}": "Message ${i+1} of ${L.length}", "Kim olduğuna dokun.": "Tap who it was.",
    "${ok?'Bildin':'Bilemedin, '+ad(d)+' yazdı'}. ${i==L.length-1?'Sonucu gör':'Sıradaki'}":
        "${ok?'Correct':'Nope, it was '+ad(d)}. ${i==L.length-1?'See result':'Next one'}",
    "Resim hazırlanıyor": "Preparing the image", ">Kapat<": ">Close<", "'Kartın resmi'": "'Image of the card'",
    "Resme basılı tutarak da kaydedebilirsin.": "You can also press and hold the image to save it.",
    "'Resmi indir'": "'Download image'", "p.textContent='Paylaş'": "p.textContent='Share'",
    "Resim hazırlanamadı. Kartın ekran görüntüsünü alabilirsin.": "The image could not be made. You can take a screenshot of the card.",
    "Wrapped’ını hangi stilde izleyelim?": "Pick a style for your Wrapped",
    "${esc(V.name)}, ${V.year}. Sonra değiştirebilirsin.": "${esc(V.name)}, ${V.year}. You can change it later.",
    ">Baloncuk</b>": ">Bubbles</b>", "Dev mesaj baloncukları": "Giant message bubbles", ">GAZETE</b>": ">TABLOID</b>",
    "Magazin manşetleri": "Front-page headlines", "Retro konser afişi": "Retro concert poster",
    "${V.year} hikâyesi, yana kaydır": "${V.year} story, swipe sideways",
    '<button id="geri">Geri</button><button id="stil">Stil</button><button id="kaydet">Paylaş</button><button id="ileri">İleri</button>':
        '<button id="geri">Back</button><button id="stil">Style</button><button id="kaydet">Share</button><button id="ileri">Next</button>',
    "?'Baştan':'İleri'": "?'Restart':'Next'",
    "const TUS=['qwertyuıop'": "const TUS=['qwertyuiop'", "yüzde ${p} kadarı ondan": "${p}% of all messages",
}

DASHBOARD = {
    # Virgül noktadan aşağı iner; büyük sayının altındaki satıra değmesin.
    ".B .dev{line-height:1.18}": ".B .dev{line-height:1.18}.A .dev,.C .dev{padding-bottom:.14em}",
    '<html lang="tr">': '<html lang="en">',
    'aria-label="Dönem"': 'aria-label="Period"', 'aria-label="Stil"': 'aria-label="Style"', ">Kapat<": ">Close<",
    "f=n=>Number(n).toLocaleString('tr-TR')": "f=n=>Number(n).toLocaleString('en-US'),kac=(n,w)=>f(n)+' '+w+(n==1?'':'s')",
    "f(Math.round(n/1e3))+' bin'": "f(Math.round(n/1e3))+'k'",
    "['Pzt','Sal','Çar','Per','Cum','Cmt','Paz']": str([d[:3] for d in DAYS]),
    "['Pazartesi','Salı','Çarşamba','Perşembe','Cuma','Cumartesi','Pazar']": str(DAYS),
    "['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara']": str([m[:3] for m in MONTHS]),
    "String(h).padStart(2,'0')+'.00'": "String(h).padStart(2,'0')+':00'",
    ">En çok kurulan cümle<": ">Most repeated message<", "${f(l[0][1])} kez${l.length>1?`. Sonra: ": "${kac(l[0][1],'time')}${l.length>1?`. Then: ",
    "${f(n)} mesaj`)}></i>`).join('')}</div>`};": "${kac(n,'message')}`)}></i>`).join('')}</div>`};",
    "messages:'En çok yazan'": "messages:'Top texter:'", "words:'En çok kelime harcayan'": "words:'Most words:'",
    "photos:'En çok fotoğraf atan'": "photos:'Most photos:'", "videos:'En çok video atan'": "videos:'Most videos:'",
    "stickers:'En çok sticker atan'": "stickers:'Most stickers:'", "voices:'En çok ses kaydı atan'": "voices:'Most voice notes:'",
    "links:'En çok link atan'": "links:'Most links:'", "emojis:'En çok emoji kullanan'": "emojis:'Most emojis:'",
    "laughs:'En çok gülen'": "laughs:'Laughed the most:'", "randoms:'En çok random atan'": "randoms:'Most keysmashes:'",
    "questions:'En çok soran'": "questions:'Most questions:'", "swears:'En çok küfreden'": "swears:'Swore the most:'",
    "night:'Gece en çok yazan'": "night:'Night owl:'", "mornings:'En çok günaydın diyen'": "mornings:'Most good mornings:'",
    "morning_first:'Günaydını ilk yazan'": "morning_first:'First to say good morning:'",
    "starts:'Sohbeti en çok başlatan'": "starts:'Starts the chat:'", "closes:'Günü en çok kapatan'": "closes:'Has the last word:'",
    "mentioned:'Adı en çok geçen'": "mentioned:'Mentioned the most:'", "deleted:'En çok mesaj silen'": "deleted:'Deleted the most:'",
    "'Hafta: '": "'Week of '", "startsWith('Hafta')?'Haftalık':'Günlük'} mesaj sayısı": "startsWith('Week')?'Messages per week':'Messages per day'}",
    "${r[0]}: ${f(r[1])} mesaj`": "${r[0]}: ${kac(r[1],'message')}`", 'aria-label="En sık kelimeler"': 'aria-label="Most used words"',
    "${c.w}: ${f(c.n)} kez": "${c.w}: ${kac(c.n,'time')}",
    "}PDF indir</button>": "}Download PDF</button>", "${PAYLAS}Paylaş</button>": "${PAYLAS}Share</button>",
    "[['kelime',t.words],['fotoğraf',t.photos],['video',t.videos],['sticker',t.stickers],['ses kaydı',t.voices],['link',t.links],"
    "['emoji',t.emojis],['kahkaha',t.laughs],['random',t.randoms],['soru',t.questions],['küfür',t.swears],['silinen',t.deleted],"
    "['konuşulan gün',t.active_days]]":
        "[['words',t.words],['photos',t.photos],['videos',t.videos],['stickers',t.stickers],['voice notes',t.voices],['links',t.links],"
        "['emojis',t.emojis],['laughs',t.laughs],['keysmashes',t.randoms],['questions',t.questions],['swears',t.swears],['deleted',t.deleted],"
        "['days talked',t.active_days]]",
    "${t.users>2?'GRUP':'SOHBET'} POSTASI": "THE ${t.users>2?'GROUP':'CHAT'} GAZETTE",
    "mesaj, ${t.users} kişi, ${f(t.active_days)} gün${": "messages, ${t.users} people, ${kac(t.active_days,'day')}${",
    "${yil(P)} Wrapped’ını izle": "Watch your ${yil(P)} Wrapped",
    "En yoğun gün <span": "Busiest day <span", "${P.busiest.weekday} günü ${f(P.busiest.n)} mesaj yazıldı.": "${kac(P.busiest.n,'message')} on that ${P.busiest.weekday}.",
    "Aylara göre mesaj": "Messages by month", "Her gün konuşulan en uzun seri": "Longest daily streak", "<b>${P.streak.n} gün</b>": "<b>${kac(P.streak.n,'day')}</b>",
    "En uzun sessizlik": "Longest silence", "<b>${P.silence.n} gün</b>": "<b>${kac(P.silence.n,'day')}</b>",
    "Konuşulan gün başına": "On a day we talk", "${f(Math.round(P.totals.messages/P.totals.active_days))} mesaj": "${kac(Math.round(P.totals.messages/P.totals.active_days),'message')}",
    "'yüzde 1’den az'": "'under 1%'", "`yüzde ${Math.round(p[k]/t*100)}`": "`${Math.round(p[k]/t*100)}%`",
    "V.measures[k].toLocaleLowerCase('tr')": "V.measures[k].toLocaleLowerCase('en')",
    ">Kişi</th>": ">Person</th>", ">Yazdığı<br>gün</th>": ">Days<br>active</th>", ">Mesaj başına<br>kelime</th>": ">Words per<br>message</th>",
    "${P.others} kişi daha az yazdığı için burada görünmüyor.": "${P.others} more ${P.others==1?'person':'people'} wrote less and ${P.others==1?'is':'are'} not shown here.",
    "En hareketli saat ${sa(ph)}, en hareketli gün ${GUNU[pg]}": "Busiest at ${sa(ph)}, busiest on ${GUNU[pg]}s",
    "Hangi gün, hangi saat": "Which day, which hour", 'aria-label="Gün ve saate göre mesaj yoğunluğu"': 'aria-label="Messages by day and hour"',
    "${GUNU[i]} ${sa(j)}: ${f(n)} mesaj": "${GUNU[i]} ${sa(j)}: ${kac(n,'message')}", "Saatlere göre": "By hour", "Günlere göre": "By day",
    "`${ad?esc(ad)+' en çok':'En çok'} “${esc(l[0][0])}” ${ad?'dedi':'dendi'}`": "`${ad?esc(ad)+' says':'We said'} “${esc(l[0][0])}” the most`",
    "'Tekrar eden cümle yok'": "'No repeated messages'", "'Herkes'": "'Everyone'", "'Kelimeler'": "'Words'", "'Cümleler'": "'Sentences'",
    "'Bağlaçsız'": "'Without fillers'", "'Bağlaçlı'": "'With fillers'", "['balon','Baloncuk']": "['balon','Bubbles']", "['liste','Liste']": "['liste','List']",
    "yat(l,'kez')": "yat(l,'times')", "'Bağlaçlar ve dolgu kelimeleri dahil.'": "'Includes little words such as “the” and “and”.'",
    "'“ve”, “ama”, “bir” gibi bağlaç ve dolgu kelimeleri sayılmadı.'": "'Leaves out little words such as “the”, “and” and “but”.'",
    "En çok kullanılan emojiler": "Most used emojis",
    "Küfür şampiyonu ${esc(l.user)}": "Swearing champion: ${esc(l.user)}",
    "${f(P.totals.swears)} küfrün ${f(l.swears)} tanesi ondan.": "${f(l.swears)} of our ${kac(P.totals.swears,'swear word')}.",
    "${f(n)} kez, en çok <b>": "${kac(n,'time')}, mostly <b>", "'Sansürsüz'": "'Uncensored'", "'Sansürlü'": "'Censored'",
    "İmza gülüşler": "Signature laughs", "${f(p.laugh[1])} kez": "${kac(p.laugh[1],'time')}",
    "Birbirinize nasıl sesleniyorsunuz": "What you call each other", "${f(n)} kez, en çok ${esc(u)}": "${kac(n,'time')}, mostly ${esc(u)}",
    "'En çok gülen',l.user,f(l.laughs)+' mesajda güldü'": "'Laughs the most',l.user,'laughed in '+kac(l.laughs,'message')",
    "'En çok random atan',r.user,f(r.randoms)+' mesajda klavyeye bastı'": "'Smashes the keyboard',r.user,kac(r.randoms,'message')+' of pure keysmash'",
    "'Günaydın şampiyonu',m.user,f(m.mornings)+' günaydın'+(i?`, güne ilk yazan ${i.user}`:'')": "'Good morning champion',m.user,kac(m.mornings,'good morning')+(i?`, first of the day: ${i.user}`:'')",
    "'Günü kapatan',c.user,f(c.closes)+' gece son mesaj ondan'": "'Has the last word',c.user,'last message on '+kac(c.closes,'night')",
    "'Sohbeti başlatan',s.user,f(s.starts)+' kez ilk yazan o'": "'Starts the chat',s.user,'wrote first '+kac(s.starts,'time')",
    "'Adı en çok geçen',a.user,'başkalarının '+f(a.mentioned)+' mesajında'": "'Mentioned the most',a.user,'in '+kac(a.mentioned,'message')+' by others'",
    "Bu sohbetin huyları": "Habits of this chat",
    # Grup geçmişi
    "' ve $1'": "' and $1'", "return e.who=='Sen'&&e.kind!='first'?t.replace(/(kurdu|ı|i)(?=$|: “)/,'$1n'):t}": "return t.replace(/<b>Sen<\\/b>/g,'<b>You</b>')}",
    "</b> grubu kurdu${": "</b> created the group${",
    "added:e.people.length==1&&e.people[0]=='Sen'?`<b>${esc(e.who)}</b> <b>seni</b> ekledi`:`<b>${esc(e.who)}</b>, <b>${ki(e.people)}</b> kişisini ekledi`.replace(/kişisini/,e.people.length>1?'kişilerini':'kişisini')":
        "added:`<b>${esc(e.who)}</b> added <b>${ki(e.people.map(p=>p=='Sen'?'you':p))}</b>`",
    "</b> bağlantıyla katıldı": "</b> joined with a link",
    "removed:e.people.length==1&&e.people[0]=='Sen'?`<b>${esc(e.who)}</b> <b>seni</b> çıkardı`:`<b>${esc(e.who)}</b>, <b>${ki(e.people)}</b> kişisini çıkardı`":
        "removed:`<b>${esc(e.who)}</b> removed <b>${ki(e.people.map(p=>p=='Sen'?'you':p))}</b>`",
    "</b> gruptan ayrıldı": "</b> left", "</b> grubun adını “${esc(e.name)}” yaptı": "</b> renamed the group “${esc(e.name)}”",
    "</b> grup fotoğrafını değiştirdi": "</b> changed the group photo", "</b> ilk mesajını yazdı": "</b> sent a first message",
    "Grubun geçmişi": "Group history", "'Daha az göster'": "'Show less'", "`Hepsini göster (${g.length})`": "`Show all (${g.length})`",
    "Katılma bildirimi dosyada olmayan kişiler için ilk mesaj tarihi yazıyor.": "People without a join notice in the file show the date of their first message.",
    # Diğer bölümler
    "En çok konuşulan konu: ${esc(P.topics[0][0].toLocaleLowerCase('tr'))}": "Top topic: ${esc(P.topics[0][0].toLocaleLowerCase('en'))}",
    "`en çok ${u}, ${f(un)} mesaj`]),'mesaj'": "`mostly ${u}, ${kac(un,'message')}`]),'messages'",
    "Konular anahtar kelimelerden tahmin edilir.": "Topics are guessed from keywords.",
    "'Herkes aynı hızda cevap veriyor'": "'Everyone replies at the same speed'", "En hızlı cevap ${esc(a.user)}, en yavaş ${esc(z.user)}": "Fastest reply ${esc(a.user)}, slowest ${esc(z.user)}",
    "Kişi başına ortalama cevap süresi. Gece gibi 6 saatten uzun aralar sayılmadı.": "Average reply time per person. Gaps over 6 hours, such as nights, are left out.",
    "15 dakikada ${f(b.n)} mesaj": "${kac(b.n,'message')} in 15 minutes", "${b.date}, saat ${b.time}. Sohbetin en hızlı aktığı an.": "${b.date} at ${b.time}. The fastest this chat ever moved.",
    "`${i+1}. dakika`": "`Minute ${i+1}`", "['1. dk','8. dk','15. dk']": "['1 min','8 min','15 min']",
    "Bütün sayılar": "All the numbers", 'aria-label="Kişi kişi bütün sayılar"': 'aria-label="All the numbers, person by person"', ">Ölçü</th>": ">Measure</th>",
    ">Ortalama cevap</th>": ">Average reply</th>", ">Yazdığı gün</th>": ">Days active</th>",
    "['A','Baloncuk'],['B','Gazete']": "['A','Bubbles'],['B','Tabloid']",
    # PDF ve paylaşma
    "Listenin devamında ${V.history.length-12} olay daha var.": "The full list has ${V.history.length-12} more.",
    "P.label=='Tümü'?'tüm zamanlar':P.label": "P.label=='All time'?'all time':P.label", "||'sohbet'": "||'chat'",
    "'İndirildi.'": "'Downloaded.'", "Hazırlanamadı. Kapatıp yeniden dene.": "That did not work. Close this and try again.",
    "PDF hazırlanıyor": "Preparing the PDF", ">Başlıyor<": ">Starting<", "`Sayfa ${o.i} / ${o.n}`": "`Page ${o.i} of ${o.n}`", "PDF hazır</h2>": "Your PDF is ready</h2>",
    "Sayılar ve Wrapped kartları, ${o.n} sayfa.": "Numbers and Wrapped cards, ${o.n} pages.", 'aria-label="PDF sayfaları, yana kaydır"': 'aria-label="PDF pages, swipe sideways"',
    'alt="Sayfa ${i+1}"': 'alt="Page ${i+1}"', "Ne paylaşalım?": "What do you want to share?",
    "Sohbet dosyan gönderilmez, yalnızca seçtiğin gider.": "Your chat file is never sent, only what you pick.", "Özet kartı<": "Summary card<", ">Hazırlanıyor<": ">Preparing<",
    "Bütün sonuçlar<": "All results<", "'Resim, hikâye boyu'": "'Image, story size'", "`PDF, ${o.n} sayfa`": "`PDF, ${o.n} pages`", "='Hazırlanamadı'": "='Did not work'",
}

APP = {
    "Başka sohbet": "New chat", "İndir": "Download", "Önce örnek sohbetle dene": "Try it with a sample chat",
    "Sohbet dosyası (.txt veya .zip)": "Chat file (.txt or .zip)",
    "Mesajlar okunuyor. Uzun sohbetlerde yarım dakikayı bulabilir.": "Reading the messages. Long chats can take half a minute.",
    "WhatsApp’tan medyasız olarak dışa aktardığın dosyayı yükle.": "Upload the file you exported from WhatsApp without media.",
    "Bu sohbeti hazırlarken bir sorun çıktı. Sayfayı yenileyip yeniden dene.":
        "Something went wrong while preparing this chat. Refresh the page and try again.",
    "En çok fotoğraf atan": "Most photos", "Yılın emojisi": "Emoji of the year", "Kişi kartı": "Person card",
    "En yoğun gün": "Busiest day", "En uzun seri": "Longest streak", "Kahkaha sayısı": "Number of laughs",
}
START = {
    "Sohbetini yükle": "Upload your chat", "Başka dosya seç": "Choose another file",
    "Sohbetin neler anlatıyor?": "What does your chat say?",
    "WhatsApp sohbetini yükle, yılın Wrapped’ını izle. En çok kim yazmış, kim küfretmiş, gör.":
        "Upload a WhatsApp chat and watch its Wrapped. See who texts the most and who swears the most.",
    "Örnek Wrapped kartları": "Sample Wrapped cards",
    "Sonucunu yalnızca sen görürsün. Dosyan diske kaydedilmez, sayfayı kapatınca silinir.":
        "Only you can see your results. Your file is never saved to disk and is gone when you close the page.",
    "Bunları göreceksin": "What you will see", "Kartlar üç stilde. Beğendiğini paylaş ya da hepsini PDF indir.": "Cards in three styles. Share your favourite or download them all as a PDF.",
    "Örnek kartlar, yana kaydır": "Sample cards, swipe sideways", "Dosyayı nasıl alırım?": "How do I get the file?",
    "WhatsApp’ta sohbeti aç, üstteki ada dokun.": "Open the chat in WhatsApp and tap the name at the top.",
    "En altta <b>Sohbeti dışa aktar</b>’a dokun.": "Scroll down and tap <b>Export Chat</b>.",
    "<b>Medyasız</b> seç, <b>Dosyalar’a Kaydet</b>.": "Pick <b>Without Media</b>, then <b>Save to Files</b>.",
    "Dosyayı buraya yükle.": "Upload the file here.", "Sohbeti aç, sağ üstte üç noktaya dokun.": "Open the chat and tap the three dots, top right.",
    "<b>Diğer</b>, sonra <b>Sohbeti dışa aktar</b>.": "<b>More</b>, then <b>Export chat</b>.",
    "<b>Medyasız</b> seç, dosyayı telefonuna kaydet.": "Pick <b>Without media</b> and save the file to your phone.",
    "WhatsApp’ın resmî uygulaması değildir.": "Not an official WhatsApp app.",
}
APP |= {
    "Zip dosyasının içinde sohbet metni (.txt) yok.": "There is no chat text (.txt) inside the zip file.",
    "Sohbet dosyası çok büyük.": "The chat file is too large.", "Zip dosyası açılamadı.": "The zip file could not be opened.",
    "Dosyadaki tarihler okunamadı.": "The dates in the file could not be read.",
    "Bu dosyada WhatsApp mesajı bulunamadı.": "No WhatsApp messages were found in this file.",
    "Dosyada kişilerin yazdığı bir mesaj bulunamadı.": "The file has no messages written by people.",
}

# Buradan sonrası arayüzün değil, İngilizce yazılmış sohbetlerin kelime listeleri.
COMMON = re.compile(r"\b(?:the|you|and|is|are|to|that|for|what|have|it's|i'm)\b", re.I)
STOPWORDS = set("""
a able about actually after again all almost already alright also although always am an and another any anymore anyone anything
anyway are aren't around as ask at away back bad be because been before being better between big both bring but by call came can
can't cannot come coming could couldn't cool cos cuz day days did didn't do does doesn't doing don't done down each either else
em enough even ever every everyone everything exactly far feel few find fine first for found from get gets getting give go goes
going gonna good got gotta great guess guys had hadn't has hasn't have haven't having he he'd he'll he's hear hello help her here
here's hers hey hi him his hope how how's i i'd i'll i'm i've idk if ill im in instead into is isn't it it'll it's its ive just
keep kind kinda knew know last later least leave left less let let's lets like literally little long look looking looks lot lots
made make makes making many may maybe me mean might mine more most much must my myself near need needs never new next nice no nope
not nothing now of off oh ok okay old omg on once one ones only or other our out over own people please pls plus pretty probably
put quite rather really right rn said same saw say saying says see seems seen send sent she she's should shouldn't since so some
someone something sometimes soon sorry stay still stop stuff such sure take taking talk tell than thank thanks that that'll that's
the their them then there there's these they they'd they'll they're they've thing things think this those though thought through
till time to today together told tomorrow tonight too took totally tried try trying two u um until up upon ur us use used very
wait wanna want wants was wasn't way we we'd we'll we're we've well went were weren't what what's whatever when where where's
whether which while who who's whole whom why will with without won't would wouldn't wow ya yall y'all yea yeah yep yes yesterday
yet you you'd you'll you're you've your yours yourself yup
""".split())
PETS = {w: name for name, forms in {
    "babe": "babe babes bae", "baby": "baby babyy", "honey": "honey hun hunny", "darling": "darling", "sweetheart": "sweetheart sweetie",
    "bro": "bro bruh brother bros", "dude": "dude dudes", "mate": "mate mates", "buddy": "buddy bud", "bestie": "bestie besties",
    "sis": "sis sister",
}.items() for w in forms.split()}
# Konu adları Türkçe sürümle aynıdır; "=" ile başlayan kelimenin tamamı olmalı.
TOPIC_WORDS = {
    "Yemek": "food breakfast lunch dinner brunch pizza burger soup chicken pasta sushi taco sandwich restaurant hungry starving =snack =snacks =cook =cooking dessert cake =eat =eating =ate",
    "Kahve ve çay": "coffee =tea =teas latte espresso cappuccino starbucks",
    "Uyku": "sleep asleep =slept =nap =naps =bed =bedtime insomnia =awake =tired",
    "Yol": "traffic =bus =buses =train =trains subway =metro =taxi =cab =uber =lyft =car =cars =drive =driving parking =highway =airport",
    "İş ve okul": "=work =working =office =meeting =meetings =boss =shift =salary =job =jobs =class =classes =exam =exams =school homework =college =university =project =projects =assignment",
    "Film ve müzik": "movie =film =films netflix cinema =episode =episodes =song =songs music concert playlist =album",
    "Spor": "football soccer basketball baseball tennis =match =matches =gym workout =goal =goals =league =training =swim swimming",
    "Gezi": "holiday vacation =trip =trips travel =flight =flights hotel =beach =camp camping =tent passport airbnb",
    "Hayvanlar": "=cat =cats kitten =dog =dogs puppy puppies =bird =birds =vet",
    "Hava": "weather =rain =raining =rainy =snow =snowing sunny =storm =cold =freezing =hot =windy",
    "Alışveriş ve para": "money =price =prices =cheap expensive =sale =shopping =shop =store =pay =paid =payday =rent =budget amazon =delivery",
    "Sağlık": "doctor hospital =sick =ill medicine headache =flu =fever pharmacy dentist =pain",
}
SWEARS = [
    ("fuck", r"(?:mother|cluster)?fuck\w*|f+u+c+k+|fck\w*|fkn|fk|mfs?|stfu"), ("shit", r"(?:bull|dip|horse)?shit(?!ake|zu)\w*|sht|bs"),
    ("wtf", r"wtf+"), ("bitch", r"bitch\w*|biatch"), ("ass", r"(?:dumb|bad|smart|jack|lame)?ass(?:es)?"), ("asshole", r"assholes?|arseholes?|arse"),
    ("damn", r"(?:god)?damn(?:n+|it|ed)?|dammit"), ("crap", r"crap(?:py|s)?"), ("dick", r"dick(?:s|head|heads)?"),
    ("piss", r"piss(?:ed|ing|es)?"), ("bastard", r"bastards?"), ("cunt", r"cunts?"), ("prick", r"pricks?"), ("whore", r"whores?|sluts?"),
    ("bollocks", r"bollocks"), ("twat", r"twats?"), ("wanker", r"wank(?:er|ers)?"),
]
