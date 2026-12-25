"""Smoke tests for the Streamlit page, run headless through AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")

from streamlit.testing.v1 import AppTest  # noqa: E402

APP_PATH = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


def _run() -> AppTest:
    return AppTest.from_file(APP_PATH, default_timeout=60).run()


def _page_text(app: AppTest) -> str:
    return " ".join(str(block.value) for block in app.get("html"))


def _click(app: AppTest, key: str) -> AppTest:
    next(button for button in app.button if button.key == key).click()
    return app.run()


def test_page_opens_on_an_example_with_a_score() -> None:
    app = _run()

    assert not app.exception
    text = _page_text(app)
    assert "Your resilience score" in text
    assert "These are example figures" in text


def test_result_follows_an_edit_in_the_same_run() -> None:
    app = _run()
    before = _page_text(app)

    app.number_input(key="in_savings_balance").set_value(60_000).run()
    after = _page_text(app)

    assert not app.exception
    assert "These are example figures" not in after
    assert before != after
    assert "2+ years" in after


def test_cleared_form_asks_for_figures_instead_of_scoring() -> None:
    app = _click(_run(), "clear_form")

    assert not app.exception
    assert "Enter your figures to see your score" in _page_text(app)


def test_no_income_is_scored_and_called_out() -> None:
    app = _run()
    app.number_input(key="in_monthly_income").set_value(0).run()

    assert not app.exception
    assert "No income is entered" in _page_text(app)


def test_shock_beyond_savings_is_shown_as_borrowing() -> None:
    app = _click(_run(), "example_2")
    app = _click(app, "preset_3")

    assert not app.exception
    assert "Savings would not cover this" in _page_text(app)


def test_message_check_never_calls_a_message_safe() -> None:
    app = _run()
    app.text_area(key="scam_text").set_value(
        "Reminder: your dental appointment is on Tuesday at 10:30am."
    ).run()
    text = _page_text(app)

    assert not app.exception
    assert "No known warning signs" in text
    assert "This does not mean the message is genuine" in text
    assert "is safe" not in text.lower()


def test_message_check_flags_a_family_impersonation_text() -> None:
    app = _click(_run(), "scam_example_1")
    text = _page_text(app)

    assert not app.exception
    assert "No known warning signs" not in text
    assert "Looks like" in text
