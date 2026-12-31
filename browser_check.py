"""Smoke test the built site with controlled responses and optional real providers."""
import os
import json
from datetime import datetime, timezone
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
    assert "excluded" in page.inner_text("#observed")
    assert check("normal") == "Verified"
    assert ("of 2 " if os.getenv("LIVE_CHECK") else "0 of 1 ") in page.inner_text("#observed")
    assert "linear" in page.text_content("#risk")
    page.select_option("#guideLang","hi")
    assert "पैकेज" in page.inner_text("#guide")
    page.select_option("#guideLang","en")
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
    assert "P95" in page.inner_text("#p95")
    page.evaluate("for(let i=0;i<3;i++)recordEvent('Browser','probe','Review',8)")
    assert page.is_visible("#incident")
    page.evaluate("recordEvent('Browser','probe','Verified',8)")
    assert not page.is_visible("#incident")
    page.select_option("#scope", "Fault test")
    assert int(page.inner_text("#fixed")) >= 2
    assert page.locator("#bars div").count() >= 4
    assert page.evaluate("document.body.scrollWidth <= 390")
    page.click("#trainingTab")
    assert page.is_disabled("#fit")
    page.check("#collect")
    page.select_option("#channel", "Browser")
    page.click("#liveTab")
    check("denied")
    check("normal")
    page.click("#trainingTab")
    assert page.inner_text("#sampleCount").startswith("1 live")
    page.select_option("#collection","file")
    def fixture(pattern):
        rows = [dict(recorded_at=datetime.fromtimestamp(1700000000+i,timezone.utc).isoformat(),
                     source="Browser",outcome="Review" if pattern(i) else "Verified",
                     attempts=1,latency_ms=100) for i in range(105)]
        page.set_input_files("#upload",dict(name="test.json",mimeType="application/json",
                                             buffer=json.dumps(rows[::-1]).encode()))
        page.wait_for_function("document.querySelector('#sampleCount').textContent.startsWith('105 live')")
    sdk_rows = [dict(id=i+1,agent="parser",at="2026-01-01T00:00:00Z",attempts=1,
                     latency_ms=4.3,outcome="review" if i%2 else "verified") for i in range(105)]
    page.set_input_files("#upload",dict(name="sdk.json",mimeType="application/json",
        buffer=json.dumps({"schema":"agentmedic.v1","runs":sdk_rows[::-1]}).encode()))
    page.wait_for_function("document.querySelector('#channel').value==='SDK'")
    page.click("#fit")
    assert "Neural comparison" in page.inner_text("#comparison")
    assert "ROC AUC 1.000" in page.inner_text("#classification")
    assert "uploaded agent" in page.inner_text("#finding")
    page.select_option("#channel","Browser")
    fixture(lambda i: False)
    assert page.is_disabled("#fit")
    assert "80 public reads" in page.inner_text("#batchInfo")
    assert "80 new reads" in page.inner_text("#fieldInfo")
    assert "46.89 ms" in page.inner_text("#fieldMetrics")
    assert "Only one outcome class" in page.inner_text("#fieldRisk")
    page.check("#autoFit")
    fixture(lambda i: i%2)
    page.wait_for_selector("#comparison div")
    page.uncheck("#autoFit")
    assert "Lower error" in page.inner_text("#finding")
    page.click("#liveTab")
    check("normal")
    assert "Personal estimate" in page.inner_text("#personal")
    page.click("#trainingTab")
    assert "since fit: 1" in page.inner_text("#prospective")
    fixture(lambda i: i%2 if i<80 else i>=92)
    page.click("#fit")
    assert "did not beat" in page.inner_text("#finding")
    page.click("#resetModel")
    assert page.is_disabled("#fit")
    assert page.evaluate("document.body.scrollWidth <= 390")
    assert not errors, errors
    page.click("#studioTab")
    assert page.evaluate("document.body.scrollWidth <= 390")
    page.route("https://pypi.org/**",lambda r:r.fulfill(json={"info":{"name":"requests","version":"2.1"}},headers={"Access-Control-Allow-Origin":"*"}))
    page.route("https://api.crossref.org/**",lambda r:r.fulfill(json={"message":{"items":[{"title":["Evidence"],"DOI":"10.1234/test"}]}},headers={"Access-Control-Allow-Origin":"*"}))
    for card, title in [("api","requests 2.1"),("research","Evidence")]:
        page.click("#"+card+"Card")
        page.select_option("#publicRoute","browser")
        page.click("#taskRun")
        page.wait_for_function("!document.querySelector('#taskRun').disabled")
        assert title in page.inner_text("#evidence")
    page.click("#analysisCard")
    page.fill("#taskText",'City;Orders\n"Jaipur; RJ";10\nMumbai;12')
    page.click("#taskRun")
    assert "sum 22" in page.inner_text("#evidence")
    assert page.inner_text("#taskPhase")=="Recovered"
    page.fill("#taskText","city,count\nJaipur,17,1")
    page.click("#taskRun")
    assert page.inner_text("#taskPhase")=="Review"
    page.click("#documentCard")
    page.click("#taskRun")
    assert "30 days" in page.inner_text("#evidence")
    assert page.input_value("#modelPick") == "extract"
    page.click("#generate")
    assert "30 days" in page.inner_text("#draft")
    page.fill("#taskQuery","When did Napoleon visit?")
    page.click("#taskRun")
    assert page.inner_text("#taskPhase")=="Review"
    assert "Health 50%" in page.inner_text("#documentCard")
    assert not errors, errors
    page.click('#analysisCard')
    page.click('#example')
    page.check('#chain')
    page.click('#taskRun')
    assert 'verified against upstream' in page.inner_text('#taskTrace')
    assert 'Revenue' in page.inner_text('#taskSummary')
    page.check('#autoPlan')
    page.click('#taskRun')
    assert 'Planner' in page.inner_text('#taskTrace')
    page.click('#documentCard')
    page.set_input_files('#taskFile',[
        dict(name='policy.txt',mimeType='text/plain',buffer=b'Returns accepted within 14 days.'),
        dict(name='dispatch.txt',mimeType='text/plain',buffer=b'Dispatch takes three days.')])
    page.wait_for_function("document.querySelector('#taskText').value.includes('Dispatch')")
    page.fill('#taskQuery','Dispatch takes')
    page.click('#taskRun')
    assert 'dispatch.txt' in page.inner_text('#evidence')
    page.click('#themeToggle')
    assert page.locator('html').get_attribute('data-theme')=='light'
    page.click('#sdkBox summary')
    page.set_input_files('#sdkFile',dict(name='runs.json',mimeType='application/json',
        buffer=json.dumps(dict(schema='agentmedic.v1',runs=[dict(agent='example',latency_ms=120,outcome='recovered')])).encode()))
    page.wait_for_selector('#sdkResult p')
    assert '1 recovered' in page.inner_text('#sdkResult')
    assert page.evaluate('document.body.scrollWidth <= 390')
    assert len(page.pdf())>1000
    assert not errors, errors
    browser.close()
