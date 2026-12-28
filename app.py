import base64
import importlib
import logging
import re
import sys
import traceback
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
MODULES = ("chat_parser", "english", "stats", "wrapped", "dashboard")


def version():
    """Kodun ve şablonların diskteki hâli; site güncellenince değişir."""
    files = [HERE / f"{name}.py" for name in MODULES] + sorted((HERE / "templates").glob("*.*"))
    return tuple((path.name, path.stat().st_mtime_ns, path.stat().st_size) for path in files)


@st.cache_resource(show_spinner=False, max_entries=1)
def load_modules(version):
    """Modülleri baştan yükler.

    Streamlit Cloud güncellemede süreci yeniden başlatmaz. O sırada açık ziyaretçi yoksa bu dosya yeni,
    içe aktarılan modüller eski kalır ve site hata verir; bu yüzden sürüm değişince hepsi birlikte yenilenir.
    """
    for name in MODULES:
        sys.modules.pop(name, None)
    return {name: importlib.import_module(name) for name in MODULES}


VERSION = version()
modules = load_modules(VERSION)
chat_parser, dashboard, english, stats = (modules[name] for name in ("chat_parser", "dashboard", "english", "stats"))

SAMPLES = {lang: HERE / "samples" / f"WhatsApp Chat with {name}.txt"
           for lang, name in (("tr", "Hafta Sonu Ekibi"), ("en", "Weekend Crew"))}
TEMPLATES = HERE / "templates"
SAMPLE_CARDS = [("A-10", "En çok fotoğraf atan"), ("B-6", "Yılın emojisi"), ("C-17", "Kişi kartı"),
                ("B-4", "En yoğun gün"), ("A-15", "En uzun seri"), ("C-8", "Kahkaha sayısı")]
READING = "Mesajlar okunuyor. Uzun sohbetlerde yarım dakikayı bulabilir."

st.set_page_config(page_title="Analyse Your Chat", page_icon="💬", layout="centered")


def language():
    """Adresteki ?lang=, yoksa ziyaretçinin tarayıcı dili: Türkçe değilse İngilizce."""
    chosen = st.query_params.get("lang")
    if chosen not in ("tr", "en"):
        chosen = "tr" if (st.context.locale or "tr").lower().startswith("tr") else "en"
    return chosen


def t(text):
    return english.APP[text] if LANG == "en" else text


def switch_language():
    st.query_params["lang"] = "tr" if LANG == "en" else "en"


def language_button():
    st.button("Türkçe" if LANG == "en" else "English", key="dil", on_click=switch_language, icon=":material/translate:")


def analyse(name, raw):
    """Sohbeti okur, sayfayı üretir. Sonuç yalnızca bu ziyaretçinin oturumunda durur.

    Olmazsa ziyaretçiye gösterilecek açıklamayı döndürür.
    """
    try:
        text, title = chat_parser.read_upload(name, raw)
        messages, events = chat_parser.parse(text)
        st.session_state.page = dashboard.render(stats.enrich(messages), title, events, LANG)
        # Dil değişince sayfa aynı dosyadan yeniden üretilir.
        st.session_state.upload, st.session_state.page_lang = (name, raw), LANG
    except chat_parser.ChatParseError as error:
        return f"{t(str(error))} {t('WhatsApp’tan medyasız olarak dışa aktardığın dosyayı yükle.')}"
    except Exception as error:
        # Hatanın metninde sohbetten bir parça olabilir; kayda yalnızca türü ve yeri yazılır.
        logging.getLogger(__name__).error("%s\n%s", type(error).__name__, "".join(traceback.format_tb(error.__traceback__)))
        return t("Bu sohbeti hazırlarken bir sorun çıktı. Sayfayı yenileyip yeniden dene.")
    finally:
        stats.forget_words()


def start_over():
    for key in ("page", "page_lang", "upload"):
        st.session_state.pop(key, None)


def show_result():
    problem = None
    if st.session_state.page_lang != LANG:
        with st.spinner(t(READING)):
            problem = analyse(*st.session_state.upload)
    # Dashboard kendi içinde kayar; Streamlit'in boşlukları kalkınca ekranı uygulama gibi doldurur.
    st.html("""<style>
    [data-testid="stHeader"], [data-testid="stToolbar"] {display: none}
    [data-testid="stMainBlockContainer"] {max-width: none; padding: 0; gap: 0}
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {gap: 0}
    .st-key-ust {padding: 8px 16px; min-height: 56px; flex-wrap: nowrap; gap: 8px}
    .st-key-ust > .st-key-dil {margin-left: auto}
    [data-testid="stElementContainer"]:has([data-testid="stIFrame"]) {height: auto !important; flex: none !important}
    [data-testid="stIFrame"] {display: block; height: calc(100dvh - 56px) !important; border: 0}
    </style>""")
    with st.container(horizontal=True, key="ust"):
        st.button(t("Başka sohbet"), on_click=start_over, icon=":material/arrow_back:")
        st.download_button(t("İndir"), st.session_state.page,
                           "chat-analysis.html" if LANG == "en" else "sohbet-analizi.html", "text/html",
                           icon=":material/download:", on_click="ignore")
        language_button()
    if problem:
        st.error(problem)
    st.iframe(st.session_state.page, height=800)


@st.cache_data
def start_parts(lang, version):
    """Giriş ekranının parçaları. Örnek kartlar uydurma sohbetten çizildi, sayfaya gömülür."""
    def embed(match):
        return "data:image/webp;base64," + base64.b64encode((TEMPLATES / "giris" / lang / match[0]).read_bytes()).decode()

    html = (TEMPLATES / "giris.html").read_text(encoding="utf-8")
    if lang == "en":
        html = english.translate(html, english.START)
    html = html.replace("@RAY@", "".join(f'<img src="{name}.webp" alt="{t(alt)}">' for name, alt in SAMPLE_CARDS))
    return re.sub(r"[ABC]-\d+\.webp", embed, html).split("<!--bolum-->")


def show_start():
    style, heading, cards, privacy, rest = start_parts(LANG, VERSION)
    st.html(style)
    with st.container(key="giris"):
        language_button()
        st.html(heading)
        st.html(cards)
        upload = st.file_uploader(t("Sohbet dosyası (.txt veya .zip)"), type=["txt", "zip"], label_visibility="collapsed")
        sample = st.button(t("Önce örnek sohbetle dene"), width="stretch")
        if upload or sample:
            name, raw = (upload.name, upload.getvalue()) if upload else (SAMPLES[LANG].name, SAMPLES[LANG].read_bytes())
            with st.spinner(t(READING)):
                problem = analyse(name, raw)
            if not problem:
                st.rerun()
            st.error(problem)
        st.html(privacy)
    st.html(rest)


LANG = language()
# Güncellemeden önce açılmış bir oturumda bu anahtarların hepsi olmayabilir.
if all(key in st.session_state for key in ("page", "page_lang", "upload")):
    show_result()
else:
    show_start()
