"""Run with Playwright and Chromium against a disposable Studio on loopback."""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def check(page):
    page.goto("http://127.0.0.1:8000")
    key = os.environ.get("API_KEY") or Path(".free-cloud/api-key").read_text().strip()
    page.locator("#key").fill(key)
    page.locator("#refresh").click()
    expect(page.locator("#status")).to_contain_text("Connected", timeout=60000)
    for theme in ("Dark", "Light", "System"):
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme", theme)
    page.locator("#memory").check()
    page.locator("#prompt").fill("Write a long story about a garden.")
    page.locator("#send").click()
    reply = page.locator(".assistant")
    expect(reply).not_to_be_empty(timeout=90000)
    page.locator("#stop").click()
    expect(page.locator("#send")).to_be_enabled()
    expect(page.locator("#stop")).to_be_disabled()
    print(page.inner_text("#status"), flush=True)
    expect(page.locator("#status")).to_have_text("Generation stopped.")
    assert "abort" not in reply.inner_text().lower()
    expect(page.locator("#threads button")).to_have_count(0)
    page.locator("#new").click()
    for code, color in [("AX-101", "green"), ("AX-102", "blue")]:
        page.locator("#file").set_input_files({
            "name": code + ".txt", "mimeType": "text/plain",
            "buffer": f"The garden project {code} has a {color} gate.".encode(),
        })
        page.locator("#upload").click()
        expect(page.locator("#documents")).to_contain_text(code, timeout=60000)
    page.locator("#rag").check()
    page.locator("#prompt").fill("Quote only the exact sentence about AX-102 followed by its bracketed source number.")
    page.locator("#send").click()
    expect(page.locator("#status")).to_contain_text("Completed locally", timeout=180000)
    page.locator("summary").click()
    expect(page.locator(".source article").first).to_contain_text("AX-102.txt")
    print(page.inner_text("#status"), reply.inner_text()[-180:], flush=True)
    answer = reply.inner_text().strip()
    assert "[1]" in answer, "Missing first-source citation"
    normalized = re.sub(r'[*_"“”]', '', answer.replace("[1]", "")).strip()
    assert re.fullmatch(
        r"(?:The (?:exact )?sentence about AX-102 is:\s*)?"
        r"The garden project AX-102 has a blue gate[.\s]*",
        normalized, re.IGNORECASE,
    ), "Expected the quoted AX-102 sentence without conflicting claims"
    page.reload()
    expect(page.locator("#memory")).to_be_checked()
    expect(reply).to_have_text(answer)
    page.locator("#memory").uncheck()
    page.reload()
    expect(page.locator(".message")).to_have_count(0)
    page.set_viewport_size({"width": 375, "height": 812})
    page.locator("#menu").click()
    expect(page.locator("#close")).to_be_in_viewport()
    page.locator("#close").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print("Studio browser checks passed")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        try:
            check(browser.new_page(viewport={"width": 1440, "height": 900}))
        finally:
            browser.close()
