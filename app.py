import base64
import re
from pathlib import Path

import streamlit as st

import chat_parser
import dashboard
import stats

SAMPLE = Path(__file__).parent / "samples" / "WhatsApp Chat with Hafta Sonu Ekibi.txt"
TEMPLATES = Path(__file__).parent / "templates"
SAMPLE_CARDS = [("A-10", "En çok fotoğraf atan"), ("B-6", "Yılın emojisi"), ("C-17", "Kişi kartı"),
                ("B-4", "En yoğun gün"), ("A-15", "En uzun seri"), ("C-8", "Kahkaha sayısı")]

st.set_page_config(page_title="Analyse Your Chat", page_icon="💬", layout="centered")


def analyse(name, raw):
    """Sohbeti okur, sayfayı üretir. Sonuç yalnızca bu ziyaretçinin oturumunda durur."""
    try:
        text, title = chat_parser.read_upload(name, raw)
        messages, events = chat_parser.parse(text)
        st.session_state.page = dashboard.render(stats.enrich(messages), title, events)
    finally:
        stats.forget_words()


def start_over():
    st.session_state.pop("page", None)


def show_result():
    # Dashboard kendi içinde kayar; Streamlit'in boşlukları kalkınca ekranı uygulama gibi doldurur.
    st.html("""<style>
    [data-testid="stHeader"], [data-testid="stToolbar"] {display: none}
    [data-testid="stMainBlockContainer"] {max-width: none; padding: 0; gap: 0}
    [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {gap: 0}
    .st-key-ust {padding: 8px 16px; min-height: 56px}
    [data-testid="stElementContainer"]:has([data-testid="stIFrame"]) {height: auto !important; flex: none !important}
    [data-testid="stIFrame"] {display: block; height: calc(100dvh - 56px) !important; border: 0}
    </style>""")
    with st.container(horizontal=True, key="ust"):
        st.button("Başka sohbet", on_click=start_over, icon=":material/arrow_back:")
        st.download_button("Sayfayı indir", st.session_state.page, "sohbet-analizi.html", "text/html",
                           icon=":material/download:", on_click="ignore")
    st.iframe(st.session_state.page, height=800)


@st.cache_data
def start_parts():
    """Giriş ekranının parçaları. Örnek kartlar uydurma sohbetten çizildi, sayfaya gömülür."""
    def embed(match):
        return "data:image/webp;base64," + base64.b64encode((TEMPLATES / "giris" / match[0]).read_bytes()).decode()

    html = (TEMPLATES / "giris.html").read_text(encoding="utf-8")
    html = html.replace("@RAY@", "".join(f'<img src="{name}.webp" alt="{alt}">' for name, alt in SAMPLE_CARDS))
    return re.sub(r"[ABC]-\d+\.webp", embed, html).split("<!--bolum-->")


def show_start():
    style, heading, cards, privacy, rest = start_parts()
    st.html(style)
    with st.container(key="giris"):
        st.html(heading)
        st.html(cards)
        upload = st.file_uploader("Sohbet dosyası (.txt veya .zip)", type=["txt", "zip"], label_visibility="collapsed")
        sample = st.button("Önce örnek sohbetle dene", width="stretch")
        if upload or sample:
            name, raw = (upload.name, upload.getvalue()) if upload else (SAMPLE.name, SAMPLE.read_bytes())
            try:
                with st.spinner("Mesajlar okunuyor. Uzun sohbetlerde yarım dakikayı bulabilir."):
                    analyse(name, raw)
            except chat_parser.ChatParseError as error:
                st.error(f"{error} WhatsApp’tan medyasız olarak dışa aktardığın dosyayı yükle.")
            else:
                st.rerun()
        st.html(privacy)
    st.html(rest)


if "page" in st.session_state:
    show_result()
else:
    show_start()
