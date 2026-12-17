"""Run Streamlit offline against the committed sample."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard() -> None:
    app = AppTest.from_file(
        Path("app/streamlit_app.py").resolve(), default_timeout=20
    ).run()
    assert not app.exception and not app.error
    assert len(app.get("plotly_chart")) == 1
    assert len(app.get("download_button")) == 1
    assert "Gordon growth" in app.caption[0].value
    app.radio[0].set_value("Exit multiple").run()
    assert not app.exception and "Exit multiple" in app.caption[0].value
    app.number_input[0].set_value(20.0).run()
    assert "WACC must exceed" in app.error[0].value
    app.number_input[0].set_value(2.5).run()
    assert not app.error and not app.exception
    assert len(app.get("plotly_chart")) == 1
    app.number_input[0].set_value(14.22).run()
    assert not app.exception and not app.error
