"""Save four views of the fictional sample from a running Streamlit URL."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page

IMAGES = Path(__file__).resolve().parents[1] / "docs/img"
SIZE = {"width": 1600, "height": 1000}


def wait_for_chart(page: Page) -> None:
    """Wait for the Plotly bars, base marker and asking price to be painted."""
    chart = page.get_by_test_id("stPlotlyChart")
    chart.locator(".barlayer .point path:visible").nth(4).wait_for()
    chart.locator(".scatterlayer path.point:visible").first.wait_for()
    chart.get_by_text("Asking $3.75m", exact=True).first.wait_for()


def open_sample(page: Page, url: str) -> None:
    """Wait for the initial sample run, including lazy components and fonts."""
    page.goto(url, wait_until="domcontentloaded")
    # Keep the two sensitivity tables together in the 1,000 px viewport.
    page.add_style_tag(content="""
        .stMain .grid td, .stMain .grid th { padding: .4rem .7rem }
        .stMainBlockContainer { padding-bottom: 155px !important }
    """)
    page.get_by_test_id("stMain").locator(".cards").get_by_text("A$3,689,109").wait_for()
    wait_for_chart(page)
    page.locator('[data-testid="stDataFrame"]:visible canvas').first.wait_for()
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)


def capture(page: Page, url: str) -> None:
    """Frame the chart, value calculation, forecast and both sensitivity tables."""
    IMAGES.mkdir(parents=True, exist_ok=True)
    open_sample(page, url)
    main = page.get_by_test_id("stMain")
    for name, label in (
        ("dashboard", "Valuation ranges"),
        ("detail", "WACC & terminal value"),
        ("forecast", "Forecast & FCF"),
        ("sensitivities", "Sensitivities"),
    ):
        tab = main.get_by_test_id("stTab").filter(has_text=label)
        if name != "dashboard":
            tab.click()
            if name == "sensitivities":
                main.locator(".grid:visible tbody").nth(1).wait_for()
            else:
                tables = main.locator('[data-testid="stDataFrame"]:visible')
                tables.nth(1).locator("canvas").first.wait_for()
        page.mouse.move(0, 0)
        page.wait_for_timeout(350)
        # Streamlit scrolls its own container. Keep the cards just below the
        # fixed header, or leave the full company heading on the overview.
        main.evaluate("""(el, overview) => {
            const cards = el.querySelector('.cards');
            el.scrollTop = overview ? 0 : el.scrollTop + cards.getBoundingClientRect().top - 74;
        }""", name == "dashboard")
        page.wait_for_timeout(300)
        path = IMAGES / f"{name}.png"
        page.screenshot(path=path, animations="disabled")
        print(path)


def main() -> None:
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://localhost:8501")
    parser.add_argument("--url", dest="app_url", help="Alternative to a positional URL")
    args = parser.parse_args()
    with sync_playwright() as api:
        browser = api.chromium.launch()
        try:
            page = browser.new_page(viewport=SIZE, device_scale_factor=1)
            capture(page, args.app_url or args.url)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
