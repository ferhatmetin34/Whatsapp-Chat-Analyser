from pathlib import Path

import streamlit as st

import chat_parser
import dashboard
import stats

SAMPLE = Path(__file__).parent / "samples" / "WhatsApp Chat with Hafta Sonu Ekibi.txt"

st.set_page_config(page_title="Whatsapp Chat Analyser", page_icon="💬", layout="centered")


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


def show_start():
    st.title("Sohbetin neler anlatıyor?")
    st.write("WhatsApp sohbetini yükle, bütün istatistiklerini ve yılın Wrapped’ını gör.")
    upload = st.file_uploader("Sohbet dosyası (.txt veya .zip)", type=["txt", "zip"])
    sample = st.button("Önce örnek sohbetle dene")
    if upload or sample:
        name, raw = (upload.name, upload.getvalue()) if upload else (SAMPLE.name, SAMPLE.read_bytes())
        try:
            with st.spinner("Mesajlar okunuyor. Uzun sohbetlerde yarım dakikayı bulabilir."):
                analyse(name, raw)
        except chat_parser.ChatParseError as error:
            st.error(f"{error} WhatsApp’tan medyasız olarak dışa aktardığın dosyayı yükle.")
        else:
            st.rerun()
    st.subheader("Dosyayı nasıl alırım?")
    st.markdown(
        "**iPhone:** Sohbeti aç, üstteki ada dokun, en altta **Sohbeti dışa aktar**.\n\n"
        "**Android:** Sohbeti aç, üç nokta, **Diğer**, **Sohbeti dışa aktar**.\n\n"
        "Sorduğunda medyasız olanı seç. Dosya küçük olur, analiz için fotoğrafların kendisi gerekmez.")
    st.caption("Dosyan diske kaydedilmez. Sayfayı kapattığında oturumunla birlikte silinir.")
    st.caption("Ferhat Metin · [LinkedIn](https://linkedin.com/in/ferhat-metin) · "
               "[Kaggle](https://kaggle.com/ferhatmetin34) · [GitHub](https://github.com/ferhatmetin34) · "
               "ferhatmetin34@gmail.com")


if "page" in st.session_state:
    show_result()
else:
    show_start()
