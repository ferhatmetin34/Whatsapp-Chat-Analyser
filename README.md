# Whatsapp-Chat-Analyser

WhatsApp sohbetini yükle, bütün istatistiklerini tek dashboard'da gör ve yılın Wrapped'ını izle. Üç stil var: Baloncuk, Gazete, Festival. Sonuçlar PDF olarak indirilir, özet kartı ve PDF telefonun paylaşma menüsüyle gönderilir; ikisi de ziyaretçinin tarayıcısında hazırlanır.

## Çalıştırma

```
pip install -r requirements.txt
streamlit run app.py
```

iPhone ve Android dışa aktarmaları (`.txt` veya `.zip`), Türkçe ve İngilizce okunur. Dosyalar diske kaydedilmez, sonuç yalnızca yükleyen kişinin oturumunda durur.

## Dosyalar

- `chat_parser.py`: dışa aktarılan metni mesaj tablosuna ve grup geçmişine çevirir
- `stats.py`: sayılar
- `dashboard.py`, `wrapped.py`: sayfaların verisi
- `templates/`: sayfaların tasarımı
- `samples/`: tamamen uydurma örnek sohbet

Testler: `pip install pytest` ve `pytest`.
