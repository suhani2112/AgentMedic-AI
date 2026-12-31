"""Smoke test the built site with controlled responses and optional real providers."""
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

url = os.getenv("CHECK_URL", Path("site/index.html").resolve().as_uri())
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN") or shutil.which("google-chrome"))
    page = browser.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(25000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    assert page.evaluate("document.body.scrollWidth <= 390")

    def check(mode):
        page.select_option("#mode", mode)
        page.click("#start")
        page.wait_for_function("!document.querySelector('#start').disabled")
        print(mode, page.inner_text("#phase"), page.inner_text("#answer"), flush=True)
        return page.inner_text("#phase")

    if os.getenv("LIVE_CHECK"):
        assert check("normal") in ("Verified", "Recovered")
        assert check("invalid") == "Recovered"

    def reply(route):
        route.fulfill(json={"name": "express", "version": "1.2.3"},
                      headers={"Access-Control-Allow-Origin": "*"})

    page.route("https://registry.npmjs.org/**", reply)
    page.route("https://cdn.jsdelivr.net/npm/express@latest/**", reply)
    for case, status in [("normal","Verified"), ("timeout","Recovered"), ("invalid","Recovered"),
                         ("denied","Review"), ("offline","Review")]:
        assert check(case) == status
    assert "linear" in page.inner_text("#risk")
    page.click("#labTab")
    page.click("#launch")
    assert "18 units" in page.inner_text("#result")
    page.click("#check")
    assert "Recovered" in page.inner_text("#decision")
    page.fill("#payload", '{"sku":"AX7","stock":19}')
    page.click("#check")
    assert "Human review" in page.inner_text("#decision")
    page.click("#statsTab")
    assert int(page.inner_text("#total")) >= 6
    page.select_option("#scope", "Fault test")
    assert int(page.inner_text("#fixed")) >= 2
    assert page.locator("#bars div").count() >= 4
    assert page.evaluate("document.body.scrollWidth <= 390")
    assert not errors, errors
    browser.close()
