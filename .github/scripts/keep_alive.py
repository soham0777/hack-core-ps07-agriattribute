"""Keep the AgriAttribute Streamlit Community Cloud app awake, and check it is healthy.

Why a real browser and not curl:
  * The first request to *.streamlit.app is a 303 to share.streamlit.io/-/auth/app,
    which sets a cookie and redirects back. curl without a cookie jar loops until
    it gives up ("Maximum redirects followed", exit code 47), so every run failed.
  * Even when the HTML loads, a plain GET only fetches the page shell. A sleeping
    app shows its "Yes, get this app back up!" button through JavaScript, so only a
    browser can see the sleep screen and click it. A GET never wakes the app.

Exit codes: 0 = app is up and rendered without errors; 1 = app could not be
brought up, or it shows a Python exception (a real problem worth an email).
"""
from __future__ import annotations

import os
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import Page, sync_playwright

APP_URL = os.environ.get(
    "APP_URL", "https://hack-core-ps07-agriattribute-owurehhkah57avqs7qrjfm.streamlit.app/"
)
ATTEMPTS = int(os.environ.get("ATTEMPTS", "3"))
BOOT_TIMEOUT_S = int(os.environ.get("BOOT_TIMEOUT_S", "300"))  # a cold start can take minutes
WAKE_BUTTON = "Yes, get this app back up"


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def app_frame(page: Page):
    """The Streamlit app runs in a child iframe on the same host (usually /~/+/).

    Match any child frame on the app's host rather than one exact path, because
    the iframe URL is not always the same.
    """
    host = urlparse(APP_URL).netloc
    for frame in page.frames:
        if frame is not page.main_frame and urlparse(frame.url).netloc == host:
            return frame
    return None


def app_state(page: Page) -> str:
    """Return 'asleep', 'error', 'up' or 'loading'."""
    try:
        # Force a layout pass: the app iframe is lazy-loaded, and headless Chrome
        # does not start loading it until the page has been laid out.
        page.evaluate("() => document.body && document.body.getBoundingClientRect().height")
    except Exception:
        pass
    try:
        if page.get_by_text(WAKE_BUTTON).count():
            return "asleep"
    except Exception:
        pass
    frame = app_frame(page)
    if frame is None:
        return "loading"
    try:
        if frame.locator('[data-testid="stException"]').count():
            return "error"
        # Count rendered Streamlit elements rather than one container name: the
        # container test IDs differ between Streamlit versions.
        rendered = frame.locator(
            '[data-testid="stMarkdownContainer"], [data-testid="stElementContainer"]'
        ).count()
        if rendered >= 5:
            return "up"
    except Exception:
        pass
    return "loading"


def check_once(page: Page) -> str:
    log(f"Opening {APP_URL}")
    page.goto(APP_URL, wait_until="domcontentloaded", timeout=90_000)
    deadline = time.time() + BOOT_TIMEOUT_S
    woke = False
    state = "loading"
    while time.time() < deadline:
        state = app_state(page)
        if state == "asleep" and not woke:
            log("App is asleep, clicking the wake-up button")
            page.get_by_text(WAKE_BUTTON).first.click()
            woke = True
        elif state in ("up", "error"):
            break
        time.sleep(5)
    if state == "up":
        # Stay a little so the visit counts as real viewer activity, then re-check.
        time.sleep(20)
        state = app_state(page)
    log(f"State: {state}{' (after wake-up)' if woke else ''}")
    return state


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for attempt in range(1, ATTEMPTS + 1):
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                try:
                    state = check_once(page)
                except Exception as exc:  # network blip, navigation timeout
                    log(f"Attempt {attempt} failed: {exc.__class__.__name__}: {exc}".splitlines()[0])
                    state = "loading"
                finally:
                    page.close()
                if state == "up":
                    log("OK: the app is awake and rendered without errors")
                    return 0
                if state == "error":
                    log("FAIL: the app is running but shows a Python exception")
                    return 1
                log(f"Attempt {attempt}/{ATTEMPTS}: app not ready yet, retrying")
            log("FAIL: the app did not come up after all attempts")
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
