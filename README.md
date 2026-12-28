# Analyse Your Chat

Upload a WhatsApp chat export and see what your year of talking looks like: a full statistics dashboard and a swipeable, year-end Wrapped you can share.

**[Open the app: analyseyourchat.streamlit.app](https://analyseyourchat.streamlit.app)**

![Three Wrapped cards from a made-up chat, one per style](docs/cards.jpg)

The app works in Turkish and English: it opens in your browser's language, and one button switches it. It reads exports from iPhone and Android in either language. Every name and number in these screenshots is made up.

## What you get

- **Dashboard:** who writes most, busiest days and hours, average reply times, most used words, sentences and emojis, topics, laughs, swear words, photos, voice notes and group history. Look at one year or all of them.
- **Wrapped:** about 20 story cards per year, with character cards, the closest pair, messages left hanging and a "Who wrote this?" game.
- **Three styles:** Bubbles, Tabloid and Festival (concert poster). Switch any time.
- **PDF and sharing:** download everything as an A4 PDF, or send a card through the phone's share menu.

| Start page | Dashboard | Wrapped |
| --- | --- | --- |
| ![Start page](docs/start.jpg) | ![Dashboard in the Bubbles style](docs/dashboard.jpg) | ![A Wrapped card in the Festival style](docs/wrapped.jpg) |

## Privacy

- The uploaded file is read in memory and never written to disk.
- Results live only in the visitor's own session, so nobody else can see them. They are gone when the session ends.
- PDFs and card images are drawn in the visitor's browser.

## Export a chat

- **iPhone:** open the chat, tap its name, choose *Export Chat*, then *Without Media*.
- **Android:** open the chat, tap the three dots, *More*, *Export chat*, then *Without media*.

Upload the `.txt` or `.zip` file you get. No chat at hand? The start page has a sample.

## Run it yourself

Tested with Python 3.11.

```
pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `pip install pytest` and `pytest`.

## How it is organised

| Path | What it does |
| --- | --- |
| `app.py` | Streamlit shell: start page, upload, result |
| `chat_parser.py` | Turns an export into a message table and group history |
| `stats.py` | All the numbers |
| `dashboard.py`, `wrapped.py` | Data for the two pages |
| `templates/` | Page designs, plain HTML, CSS and JavaScript |
| `samples/` | A fully made-up sample chat |

Built with Streamlit and pandas. Characters are from Open Peeps and confetti from canvas-confetti; see `templates/LICENSES.md`.

Not affiliated with WhatsApp.

Made by [Ferhat Metin](https://linkedin.com/in/ferhat-metin).
