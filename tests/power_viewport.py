"""Render the assembled dashboard assets and exercise small landscape phones in Chromium."""
from pathlib import Path
import os
import sys
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN"), args=["--no-sandbox"])
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.add_init_script("window.Deck={send:(cmd,data)=>{window.last=[cmd,data]}}")
    def tap(name):
        page.locator('[data-action="'+name+'"]').first.click()
    def assertFits():
        assert page.evaluate("""() => {
            const box = document.querySelector('.right').getBoundingClientRect();
            const footer = document.querySelector('footer').getBoundingClientRect();
            return box.bottom <= footer.top+1 && box.height > innerHeight * .60 &&
              ['.right','.side'].every(x=>{let el=document.querySelector(x);return el.scrollWidth<=el.clientWidth+1}) &&
              [...document.querySelectorAll('.right button,.side button')].every(btn=>btn.scrollWidth <= btn.clientWidth+1)
        }""")
    for w,h in [(1536,709),(844,390),(740,330),(640,320),(568,284)]:
        page.set_viewport_size({"width":w,"height":h})
        page.goto((root/"index.html").as_uri())
        page.evaluate('receive("status","built-in")')
        tap("settings")
        assertFits()
        if w == 1536 and len(sys.argv)>2:
            page.screenshot(path=sys.argv[2],type="jpeg",quality=87)
        page.evaluate('receive("key","ArrowRight")')
        assert page.evaluate("document.activeElement.dataset.action") == "plan-optimized"
        page.evaluate('receive("key","ArrowRight");receive("key","Enter")')
        assert page.evaluate("JSON.parse(window.last[1]).mode")=="performance"
        for item in ["switch-gpu","switch-ram","switch-cpu","tab-graphics","family-mali","family-adreno","family-auto"]:
            tap(item)
            assertFits()
        if w == 1536 and len(sys.argv)>3:
            page.screenshot(path=sys.argv[3],type="jpeg",quality=87)
        tap("driverhelp")
        tap("close")
        tap("drivers")
        assert page.evaluate("window.last[0]")=="drivers"
        for tab in ["look","presets","explain","engine","power"]:
            tap("tab-"+tab)
            assertFits()
        assert not errors, errors
        print("PASS",w,h,"side navigation, control focus, power and driver commands")
    browser.close()
