"""Sayfanın kendisi: örnek sohbet, dil değiştirme, güncellemeden kalan eski modüller, beklenmeyen hata."""
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
import streamlit as st
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app():
    st.cache_resource.clear()
    page = AppTest.from_file(APP, default_timeout=60)
    page.query_params["lang"] = "tr"
    return page


def press(page, label):
    return next(b for b in page.button if b.label == label).click().run()


def test_sample_chat_and_language_switch(app):
    app.run()
    press(app, "Önce örnek sohbetle dene")
    assert not app.exception and '<html lang="tr">' in app.session_state.page
    press(app, "English")
    assert not app.exception and '<html lang="en">' in app.session_state.page


def test_old_modules_left_in_memory_are_replaced(app, monkeypatch):
    old = types.ModuleType("dashboard")
    old.render = lambda df, title="", events=(): "eski"
    monkeypatch.setitem(sys.modules, "dashboard", old)
    app.run()
    press(app, "Önce örnek sohbetle dene")
    assert not app.exception and "<html" in app.session_state.page


def test_unexpected_error_shows_a_friendly_message(app, monkeypatch, caplog):
    app.run()
    message = "sohbetten bir parça"

    def broken(*args):
        raise TypeError(message)

    monkeypatch.setattr(sys.modules["dashboard"], "render", broken)
    press(app, "Önce örnek sohbetle dene")
    assert not app.exception and "bir sorun çıktı" in app.error[0].value
    assert "TypeError" in caplog.text and message not in caplog.text


def test_session_from_before_an_update_starts_over(app):
    app.session_state["page"] = "<p>eski sayfa</p>"
    app.run()
    assert not app.exception and any(b.label == "Önce örnek sohbetle dene" for b in app.button)
