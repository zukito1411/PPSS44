"""Check the APK's actual dashboard in Chromium with and without a CSS viewport height.

Run python3 tests/home_viewport.py after assembly with Playwright for Python
and Chromium installed. CHROME_BIN optionally selects the Chromium binary.
"""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def check_layout(frame, height):
    boxes = frame.evaluate("""() => Object.fromEntries(
        ['header','#sky','.chosen','.detail','footer'].map(selector => {
            const {top,bottom,height,width} = document.querySelector(selector).getBoundingClientRect()
            return [selector,{top,bottom,height,width}]
        }))""")
    tile = boxes['.chosen']
    assert abs(boxes['#sky']['height'] - height) < 1, boxes
    assert abs(tile['width'] - tile['height']) < 1 and tile['height'] > height / 4, boxes
    assert 0 < boxes['header']['bottom'] < tile['top'], boxes
    assert tile['bottom'] < boxes['.detail']['top'], boxes
    assert boxes['.detail']['bottom'] < boxes['footer']['top'], boxes
    assert abs(boxes['footer']['bottom'] - height) < 1, boxes


def test_home():
    with TemporaryDirectory() as tmp, sync_playwright() as playwright:
        path = sys.argv[1] if len(sys.argv) == 2 else "build/PPSS44-unsigned.apk"
        with ZipFile(path) as apk:
            prefix = "assets/ppss44/" if "assets/ppss44/home.js" in apk.namelist() else "assets/"
            for name in ("index.html", "home.css", "home.js", "logo.png", "profile.js"):
                if name == "profile.js" and prefix + name not in apk.namelist():
                    continue
                Path(tmp, name).write_bytes(apk.read(prefix + name))
        host = Path(tmp, "host.html")
        host.write_text('<!DOCTYPE html><iframe width="900" height="0" src="index.html"></iframe>')
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        page = browser.new_page(reduced_motion="reduce")
        page.goto(host.as_uri())
        frame = page.frames[1]
        assert frame.evaluate("innerHeight") == 0
        # A zero-height CSS viewport used to collapse the tiles and stack both bars at y=0.
        for height in (416, 505, 416):
            frame.evaluate('value => window.receive("viewport", value)', str(height / 900))
            check_layout(frame, height)
        frame.evaluate('window.receive("key", "Enter")')
        assert frame.locator(".sheet").evaluate("el => el.offsetHeight") > 0
        page.goto(Path(tmp, "index.html").as_uri())
        for width, height in ((923, 427), (720, 405), (640, 460)):
            page.set_viewport_size({"width": width, "height": height})
            check_layout(page, height)
        browser.close()


if __name__ == "__main__":
    test_home()
    print("PASS: packaged home layout, zero-height recovery, resizes and Add a game dialog.")
