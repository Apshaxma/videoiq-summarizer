"""Run explicitly against a live server and a generated fixture."""

import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ORIGIN = os.getenv("VIDEOIQ_TEST_URL", "http://127.0.0.1:8765")
FIXTURE = Path("evaluation/generated/orbital")


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1360, "height": 1000})
        page.goto(ORIGIN)
        page.locator("#upload-video").set_input_files(
            {
                "name": "Orbital systems.mp4",
                "mimeType": "video/mp4",
                "buffer": (FIXTURE / "video").read_bytes(),
            }
        )
        page.locator("#upload-transcript").set_input_files(
            {
                "name": "orbital.srt",
                "mimeType": "text/plain",
                "buffer": (FIXTURE / "transcript").read_bytes(),
            }
        )
        page.get_by_role("button", name="Upload and analyze").click()
        expect(page.locator("#job-status")).to_have_text("Analysis ready", timeout=30_000)
        page.wait_for_function("document.querySelector('video').readyState >= 1")
        page.get_by_role("button", name="Ask video").click()
        question = page.get_by_role("textbox", name="Question")
        question.fill("What did the speaker say about orbital stabilizers?")
        page.get_by_role("button", name="Find evidence").click()
        expect(page.locator("#answer")).to_contain_text("Orbital stabilizers operate automatically.")
        question.fill("What NIGHT text appeared on the slide?")
        page.get_by_role("button", name="Find evidence").click()
        citation = page.locator("#answer").get_by_role("button", name="Seek to 0:06.000")
        expect(citation).to_be_visible()
        citation.click()
        page.wait_for_function("Math.abs(document.querySelector('video').currentTime - 6) < 0.2")
        expect(page.locator("#answer")).to_contain_text("NIGHT TRANSFER")
        path = os.getenv("VIDEOIQ_SCREENSHOT")
        if path:
            page.screenshot(path=path, full_page=True)
        page.get_by_role("button", name="Timeline").click()
        expect(page.locator("#frames img").first).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        expect(page.get_by_role("heading", name="Speech and visible text")).to_be_visible()
        mobile_path = os.getenv("VIDEOIQ_MOBILE_SCREENSHOT")
        if mobile_path:
            page.locator("#timeline").scroll_into_view_if_needed()
            page.screenshot(path=mobile_path)
        browser.close()


if __name__ == "__main__":
    run()
