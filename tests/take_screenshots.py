"""
Takes the screenshots in documentation/Screenshots/ from the real running pages.

Run from the AirGuard folder:   python tests/take_screenshots.py
(needs: pip install playwright, playwright install chromium)
"""
import functools
import http.server
import pathlib
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "documentation" / "Screenshots"
PORT = 8767
BASE = "http://127.0.0.1:%d/" % PORT


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def shoot(browser, name, path, width=1366, setup=None, theme=None):
    context = browser.new_context(viewport={"width": width, "height": 900})
    context.route("https://cdnjs.cloudflare.com/**", lambda r: r.abort())  # use the local Chart.js copy
    if theme:
        context.add_init_script("localStorage.setItem('ag_theme', '%s')" % theme)
    page = context.new_page()
    page.goto(BASE + path, wait_until="load")
    if setup:
        setup(page)
    page.wait_for_timeout(1500)  # let the chart animation finish
    # make the window as tall as the page so the sidebar and layout are captured whole
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": width, "height": max(height, 600)})
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / (name + ".png")))
    context.close()
    print("saved", name)


def fill_example(page):
    page.select_option("#age", "adult")
    page.select_option("#job", "student")
    page.check('input[name="cond"][value="none"]')
    page.fill("#hours", "2")
    page.fill("#commute", "30")
    page.click("button.btn")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    socketserver.TCPServer.allow_reuse_address = True
    server = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        shoot(browser, "01_Dashboard", "index.html")
        shoot(browser, "02_Dark_Mode", "index.html", theme="dark")
        shoot(browser, "03_AQI_Overview", "pages/aqi.html")
        shoot(browser, "04_Exposure_Form", "pages/exposure.html")
        shoot(browser, "05_Exposure_Validation_Error", "pages/exposure.html", setup=lambda pg: pg.click("button.btn"))
        shoot(browser, "06_Exposure_Result", "pages/exposure.html", setup=fill_example)
        shoot(browser, "07_Best_Time_Outdoors", "pages/forecast.html")
        shoot(browser, "08_Analytics", "pages/analytics.html")
        shoot(browser, "09_Health_Advisory", "pages/advisory.html")
        shoot(browser, "10_About", "pages/about.html")
        shoot(browser, "11_Mobile_Dashboard", "index.html", width=390)
        shoot(browser, "12_Mobile_Menu", "index.html", width=390, setup=lambda pg: pg.click("#menuBtn"))
        shoot(browser, "13_Mobile_Health_Advisory", "pages/advisory.html", width=390)
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
