"""Exercise the unsigned Firefox ZIP in a fresh profile using Selenium 4.55+."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

ZIP = Path(__file__).resolve().parents[1] / "dist/hanzi-font-replacer-firefox-extension.zip"


class SamplePage(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write('<p style="font-size:48px">电脑 银行 電腦 銀行</p>'.encode())


def check_extension(driver, url):
    driver.install_web_extension(str(ZIP), permanent=False)
    driver.get(url)
    wait = WebDriverWait(driver, 10)
    wait.until(lambda d: d.execute_script("""
        return [...document.fonts].some(f =>
            f.family.includes('HFR_HanziPinyinID_Regular') && f.status === 'loaded');
    """))
    sample = driver.find_element(By.TAG_NAME, "p")
    assert "HFR_HanziPinyinID_Regular" in sample.value_of_css_property("font-family")
    assert sample.text == "电脑 银行 電腦 銀行"
    # Verify the public English WOFF2 is also readable from an ordinary page.
    status = driver.execute_async_script(r"""
        const done = arguments[0];
        const css = document.getElementById("__hfr-font-override-style__").textContent;
        const base = css.match(/moz-extension:\/\/[^/]+/)[0];
        const face = new FontFace("English", 'url("' + base + '/fonts/HanziPinyinENSans-Regular.woff2")');
        face.load().then(() => done(face.status), err => done(String(err)));
    """)
    assert status == "loaded", status
    print("Firefox", driver.capabilities["browserVersion"], "passed")


if __name__ == "__main__":
    options = webdriver.FirefoxOptions()
    options.add_argument("-headless")
    with ThreadingHTTPServer(("127.0.0.1", 0), SamplePage) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with webdriver.Firefox(options=options) as firefox:
                check_extension(firefox, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()
