"""Open the live dashboard in a real browser, and wake it if Streamlit put it to sleep."""
import re
import sys
import time

from playwright.sync_api import sync_playwright

URL = "https://zippto-night-owl-pyg5e2rbhqqtbzw3vr47qv.streamlit.app/"
WAIT_SECONDS = 240


def dashboard_loaded(page):
    """Streamlit Cloud may show the app inside a frame, so look in all of them."""
    return any(f.locator('[data-testid="stMetricValue"]').count() for f in page.frames)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(URL, timeout=60_000)
    wake_button = page.get_by_role("button", name=re.compile("get this app back up", re.I))
    deadline = time.time() + WAIT_SECONDS
    while not dashboard_loaded(page) and time.time() < deadline:
        if wake_button.count():
            print("The app was asleep. Waking it up.")
            wake_button.first.click()
            page.wait_for_timeout(5_000)
        page.wait_for_timeout(2_000)
    loaded = dashboard_loaded(page)
    page.wait_for_timeout(5_000)
    browser.close()

print("Dashboard is up." if loaded else "Dashboard did not load.")
sys.exit(0 if loaded else 1)
