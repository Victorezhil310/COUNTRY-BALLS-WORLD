"""Playwright live UI verification for Country World AI Shorts Studio."""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright


def test_dashboard_ui_controls_and_dialog():
    def run_srv():
        uvicorn.run("backend.main:app", host="127.0.0.1", port=8767, log_level="error")

    t = threading.Thread(target=run_srv, daemon=True)
    t.start()

    for _ in range(40):
        try:
            with socket.create_connection(("127.0.0.1", 8767), timeout=0.5):
                break
        except OSError:
            time.sleep(0.2)

    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        page.on("console", lambda m: errors.append(f"console:{m.type}:{m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror:{e}"))
        page.goto("http://127.0.0.1:8767", wait_until="networkidle")
        page.wait_for_timeout(400)

        screenshot_path = Path(
            r"C:\Users\TAJ PC\.gemini\antigravity\brain\19eb61da-a426-48ea-bf1d-4e9f37880af9\scratch\dashboard.png"
        )
        screenshot_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(screenshot_path), full_page=True)

        # Select 2160p 4K and 120 FPS, then restore 1080p / 60 FPS
        page.get_by_role("radio", name="2160p 4K").click()
        page.get_by_role("radio", name="120 FPS").click()
        assert page.get_by_role("radio", name="2160p 4K").get_attribute("aria-checked") == "true"
        assert page.get_by_role("radio", name="120 FPS").get_attribute("aria-checked") == "true"

        page.get_by_role("radio", name="1080p Full HD").click()
        page.get_by_role("radio", name="60 FPS").click()

        # Open & close Settings dialog
        page.locator("#open-settings-btn").click()
        page.wait_for_timeout(200)
        assert page.locator("#settings-dialog").evaluate("el => el.open") is True
        page.locator('#settings-dialog button[value="close"]').click()
        page.wait_for_timeout(200)
        assert page.locator("#settings-dialog").evaluate("el => el.open") is False

        # Mobile viewport zero-overflow check (375x812)
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(200)
        overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert overflow is False, "Horizontal overflow detected on mobile viewport"

        browser.close()

    assert not errors, f"Browser console/page errors: {errors}"
