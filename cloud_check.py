"""Exercise dashboard sync controls with an isolated fake Auth and REST transport."""
import os
import shutil
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN") or shutil.which("google-chrome"))
    page = browser.new_page()
    page.set_default_timeout(10000)
    rows, errors, docs = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def handle(route):
        req = route.request
        headers = {"Access-Control-Allow-Origin":"*", "Access-Control-Allow-Headers":"*",
                   "Access-Control-Allow-Methods":"GET,POST,PATCH,DELETE,OPTIONS"}
        result = {}
        if req.method == "OPTIONS":
            pass
        elif "/auth/v1/token" in req.url:
            result = dict(access_token="simulated", user=dict(id="simulated-user",email="tester@example.invalid"), expires_in=300)
        elif "agent_collections" in req.url:
            assert req.headers.get("authorization") == "Bearer simulated"
            if req.method in ("POST","PATCH"):
                docs[:] = [req.post_data_json]
            elif req.method == "DELETE":
                docs.clear()
            else:
                result = docs
        elif "agent_runs" in req.url:
            assert req.headers.get("authorization") == "Bearer simulated"
            if req.method == "POST":
                rows.append(dict(req.post_data_json,id="one",recorded_at="2026-12-01T00:00:00Z"))
            elif req.method == "DELETE":
                rows.clear()
            else:
                result = rows
        route.fulfill(json=result,headers=headers)

    page.route("https://*.supabase.co/**", handle)
    page.route("https://registry.npmjs.org/**",lambda r:r.fulfill(json={"name":"express","version":"1.2.3"},headers={"Access-Control-Allow-Origin":"*"}))
    page.route("**/packages/express",lambda r:r.fulfill(json={"result":{"name":"express","version":"1.2.3","source":"https://registry.npmjs.org/express/latest"}}))
    page.goto(os.getenv("APP_URL","http://127.0.0.1:8861/"))
    page.click("#cloud > summary")
    page.fill("#mail","tester@example.invalid")
    page.fill("#secret","dummy-input")
    page.click("#signin")
    page.wait_for_selector("#sync")
    page.click("#start")
    page.wait_for_function("!document.querySelector('#start').disabled")
    assert not rows
    page.check("#sync")
    page.check("#research")
    page.click("#start")
    page.wait_for_selector("#cloudList button")
    assert rows[0]["training_opt_in"]
    page.select_option("#mode","denied")
    page.click("#start")
    page.wait_for_function("document.querySelectorAll('#cloudList button').length===2")
    assert not rows[1]["training_opt_in"]
    page.on("dialog",lambda dialog:dialog.accept())
    page.click("#vault summary")
    page.evaluate("workstation.memory('save',{text:'fixture',vectors:[Array(384).fill(0)]})")
    for action in ("pushDocs","pushDocs"):
        page.click("#"+action)
        page.wait_for_function("document.querySelector('#syncResult').textContent.includes('uploaded')")
    assert len(docs)==1
    page.evaluate("workstation.memory('delete')")
    page.click("#pullDocs")
    page.wait_for_function("document.querySelector('#syncResult').textContent.includes('Restored')")
    assert page.evaluate("workstation.memory('read').then(d=>d.text)")=="fixture"
    page.click("#dropDocs")
    page.wait_for_function("document.querySelector('#syncResult').textContent.includes('deleted')")
    assert not docs
    page.click("#signout")
    assert not page.is_visible("#vault") and not errors, errors
    browser.close()
    print("Simulated sign-in, opt-in, test exclusion and sign-out passed")
