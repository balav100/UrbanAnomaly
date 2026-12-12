"""Exercise the production UI at desktop and mobile widths."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def verify(base, captures, chromium, ignore_https_errors):
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=chromium, args=["--no-sandbox"])
        page = browser.new_page(
            viewport={"width": 1440, "height": 1100}, accept_downloads=True, ignore_https_errors=ignore_https_errors,
        )
        page.on("pageerror", lambda exception: errors.append(str(exception)))
        page.goto(base, wait_until="domcontentloaded")
        page.get_by_role("heading", name="Monitoring map").wait_for()
        assert page.get_by_role("heading", name="Urban signals.").is_visible()
        page.locator(".leaflet-tile-loaded").first.wait_for(timeout=15_000)
        page.wait_for_function(
            "Array.from(document.querySelectorAll('.leaflet-tile')).every(tile => tile.complete)",
            timeout=15_000,
        )
        assert page.get_by_role("button", name="Export analysis").is_enabled()
        if captures:
            captures.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=captures / "workspace.png")
        page.locator(".map-pin").first.click()
        assert page.locator("#station").input_value()
        page.get_by_role("button", name="Associations").click()
        assert page.get_by_role("columnheader", name="Spearman ρ").is_visible()
        page.get_by_role("button", name="Data quality").click()
        assert page.get_by_role("columnheader", name="Missing").is_visible()
        with page.expect_download() as export:
            page.get_by_role("button", name="Export analysis").click()
        assert export.value.suggested_filename == "urbananomaly-analysis.json"
        page.locator("input[type=file]").set_input_files({
            "name": "invalid.csv", "mimeType": "text/csv", "buffer": b"invalid",
        })
        page.get_by_role("button", name="Run analysis").click()
        assert "Each CSV needs" in page.get_by_role("alert").inner_text()
        page.locator("input[type=file]").set_input_files(str(Path(__file__).resolve().parents[1] / "urban/data/beijing.csv"))
        page.get_by_role("button", name="Run analysis").click()
        page.get_by_text("Uploaded observations").wait_for(timeout=15_000)
        page.get_by_role("link", name="Overview").click()
        page.get_by_role("heading", name="When the city breaks its pattern.").wait_for()
        if captures:
            page.screenshot(path=captures / "overview.png")
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("link", name="Explore the workspace").click()
        page.get_by_role("heading", name="Monitoring map").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if captures:
            page.screenshot(path=captures / "mobile.png")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--chromium")
    parser.add_argument("--ignore-https-errors", action="store_true")
    args = parser.parse_args()
    verify(args.url, args.captures, args.chromium, args.ignore_https_errors)
    print("Desktop and mobile workflows passed.")
