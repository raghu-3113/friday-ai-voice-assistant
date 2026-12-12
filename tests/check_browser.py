"""Exercise a fresh keyless server and capture the real page in Chromium."""

import sys
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from friday.conversation import Conversation
from friday.server import FridayServer


def check(page, url: str, output: Path) -> None:
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("#state")).to_have_text("Ready")
    expect(page.locator("#mode")).to_have_text("Local commands")
    expect(page.locator("#sound")).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=output / "welcome.png", full_page=True)

    field = page.get_by_label("Message Friday")
    for question in ("My name is Sam", "What's my name?"):
        field.fill(question)
        field.press("Enter")
        expect(field).to_have_value("")
    expect(page.get_by_role("log")).to_contain_text("Your name is Sam.")
    page.screenshot(path=output / "conversation.png", full_page=True)

    page.get_by_role("button", name="Reset").click()
    expect(page.locator("#welcome")).to_be_visible()
    page.get_by_role("button", name="Commands").click()
    expect(page.get_by_role("log")).to_contain_text("General questions use Groq")
    field.fill("Explain an eclipse.")
    field.press("Enter")
    expect(page.locator("#error")).to_contain_text("GROQ_API_KEY")
    expect(field).to_have_value("Explain an eclipse.")
    page.get_by_role("button", name="Reset").click()
    expect(page.locator("#log")).to_be_hidden()
    page.set_viewport_size({"width": 375, "height": 812})
    page.emulate_media(color_scheme="dark")
    page.reload()
    expect(page.locator("#state")).to_have_text("Ready")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=output / "mobile-dark.png", full_page=True)
    page.get_by_role("button", name="Setup and privacy").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.get_by_role("button", name="Done").click()
    assert not errors, errors


if __name__ == "__main__":
    output = Path("artifacts")
    output.mkdir(exist_ok=True)
    with FridayServer(Conversation(), "", port=0) as server, sync_playwright() as playwright:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1360, "height": 850}, color_scheme="light")
            check(page, "http://" + server.host, output)
        finally:
            browser.close()
            server.shutdown()
            thread.join()
