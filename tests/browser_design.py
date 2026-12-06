import os,subprocess,sys,time,tempfile,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
from beta.app import create_invite
ROOT=Path.cwd()
def ready(url):
    for _ in range(60):
        try:
            with urllib.request.urlopen(url,timeout=1) as r:
                if r.status==200:return
        except Exception:time.sleep(.25)
    raise RuntimeError("Server not ready")
with tempfile.TemporaryDirectory() as d:
    env=dict(os.environ);env.pop("HB_DEMO_DATABASE_URL",None);env.pop("RENDER_EXTERNAL_HOSTNAME",None)
    db=Path(d)/"beta.db"
    code=create_invite(db,"admin")
    public=subprocess.Popen([sys.executable,"-m","uvicorn","service:app","--host","127.0.0.1","--port","8766","--no-access-log"],env=env)
    beta=subprocess.Popen([sys.executable,"-m","beta.app","serve","--db",str(db)],env=env)
    try:
        ready("http://127.0.0.1:8766/")
        ready("http://127.0.0.1:8765/")
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":1440,"height":900})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:8766/")
            page.locator("#modules .module").last.wait_for()
            assert page.locator("#modules .module").count()==9
            assert page.locator("#modules .glyph svg").count()==9
            page.locator("#modules button").first.click()
            page.locator("#detail[open]").wait_for()
            page.locator("#close").click()
            page.locator("#lang").select_option("en")
            page.wait_for_function("document.documentElement.lang === 'en'")
            assert not page.locator("#detail").is_visible()
            assert not errors,errors
            print("PASS public desktop, catalog, icons, modal and localization")
            page.set_viewport_size({"width":390,"height":844})
            page.locator("#menu-toggle").click()
            assert page.locator("#site-nav").is_visible()
            page.keyboard.press("Escape")
            assert not page.locator("#site-nav").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            print("PASS public mobile, navigation and no horizontal overflow")
            page.goto("http://127.0.0.1:8765/")
            page.locator("#code").fill(code)
            page.locator("#form button").click()
            page.locator("#dashboard").wait_for()
            page.locator("#content .card").last.wait_for()
            assert page.locator("#content .card").count()==9
            page.get_by_role("button",name="Administración").click()
            page.get_by_role("heading",name="Actividad de la beta").wait_for()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.locator("#logout").click()
            page.locator("#login").wait_for()
            assert not page.locator("#dashboard").is_visible()
            assert not errors,errors
            print("PASS mobile private beta, invitation, dashboard, admin and logout")
            browser.close()
    finally:
        for proc in (public,beta):
            proc.terminate()
            proc.wait(timeout=10)
