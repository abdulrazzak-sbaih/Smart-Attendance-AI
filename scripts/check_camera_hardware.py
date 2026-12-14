"""Opt-in Windows hardware exercise of the real application camera page.

Activates the selected laptop camera for short preview cycles. Saves only metadata
and screenshots AFTER capture has stopped and the preview has been cleared.
Never saves real camera pixels. Uses a temporary database and random credentials.
"""

import argparse
import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

os.environ["QT_QPA_PLATFORM"] = "windows"

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.core.config import PROJECT_ROOT, AppConfig  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.main import apply_theme  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.settings_service import Preferences, SettingsService  # noqa: E402
from app.ui.windows.main_window import MainWindow  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screenshots-only",
        action="store_true",
        help="Discover devices and render stopped pages; never start capture",
    )
    args = parser.parse_args()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app)
    output = PROJECT_ROOT / "docs/screenshots/phase3"
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "tested_at_utc": datetime.now(UTC).isoformat(),
        "platform": app.platformName(),
        "method": "Programmatically driven native Windows application UI with real hardware",
        "real_camera_images_saved": False,
        "cycles": [],
        "passed": False,
    }
    with TemporaryDirectory(prefix="smart-attendance-camera-qa-") as temporary:
        config = AppConfig(Path(temporary))
        db = Database(config.database_path)
        db.migrate()
        auth = AuthService(db)
        password = secrets.token_urlsafe(24)
        auth.setup_administrator("hardware.review", "Temporary hardware review", password)
        handle = auth.login("hardware.review", password)
        window = MainWindow(config, db, SettingsService(db), auth=auth, handle=handle)
        window.resize(1280, 960)
        window.show()
        window.navigate("live")
        c = window.camera_controller
        step = "discover"
        started = stage_at = last_tick = monotonic()
        gaps = []
        cycle = 0
        cycles = [(640, 480), (1280, 720), (640, 480)]
        last_frames = 0

        def screenshot(name):
            page = window.pages["live"]
            assert c.state in {"camera_stopped", "camera_error"}
            assert page.preview.image.isNull() and c.mailbox.take() is None
            assert page.preview.isVisible()
            if not window.grab().save(str(output / name)):
                raise RuntimeError("Screenshot failed")

        def finish(reason=None):
            nonlocal step
            if reason:
                report["failure"] = reason
            step = "closing"
            window.close()

        def tick():
            nonlocal step, stage_at, last_tick, cycle, last_frames
            now = monotonic()
            gaps.append(round(now - last_tick, 4))
            last_tick = now
            page = window.pages["live"]
            if now - started > 45 and step != "closing":
                finish("hardware_test_timeout")
            if step == "closing":
                if c.thread is None:
                    report["worker_joined"] = True
                    report["maximum_ui_tick_gap_seconds"] = max(gaps)
                    timer.stop()
                    app.quit()
                return
            if c.error:
                finish(c.error)
                return
            if step == "discover":
                if not c.devices:
                    if now - stage_at > 10:
                        finish("no_camera_discovered")
                    return
                device = next((d for d in c.devices if "HP Wide Vision" in d.name), None)
                if not device:
                    finish("requested_HP_camera_not_found")
                    return
                report["camera"] = device.name
                report["formats"] = [
                    dict(width=m.width, height=m.height, min_fps=m.min_fps, max_fps=m.max_fps)
                    for m in device.modes
                ]
                page.devices.setCurrentIndex(page.devices.findData(device.identifier))
                screenshot("camera-en-stopped.png")
                if args.screenshots_only:
                    window.save_preferences(Preferences("ar", False))
                    window.notice.hide()
                    window.resize(1024, 768)
                    stage_at, step = now, "arabic_only"
                    return
                step = "start"
            if step == "start":
                size = cycles[cycle]
                index = page.resolutions.findData(f"{size[0]}x{size[1]}")
                if index < 0:
                    finish("required_test_resolution_unavailable")
                    return
                page.resolutions.setCurrentIndex(index)
                last_frames = page.preview.displayed_frames
                page.start_button.click()
                stage_at, step = now, "capture"
            elif step == "capture":
                if now - stage_at > 12:
                    finish("preview_did_not_arrive")
                    return
                displayed = page.preview.displayed_frames - last_frames
                if c.state == "camera_active" and displayed >= 60 and now - stage_at >= 4:
                    report["cycles"].append(
                        {
                            "requested": list(cycles[cycle]),
                            "measured": c.metrics,
                            "frames_displayed": displayed,
                            "window_visible": window.isVisible(),
                        }
                    )
                    if cycle == 2:
                        report["close_while_active"] = True
                        report["passed"] = True
                        finish()
                    else:
                        page.stop_button.click()
                        step, stage_at = "stopped", now
            elif step == "stopped" and c.state == "camera_stopped":
                assert page.preview.image.isNull() and c.mailbox.take() is None
                report["stop_cleared_preview"] = True
                cycle += 1
                if cycle == 1:
                    window.save_preferences(Preferences("ar", False))
                    window.notice.hide()
                    window.resize(1024, 768)
                    stage_at, step = now, "arabic"
                else:
                    step = "start"
            elif step == "arabic" and now - stage_at > 0.4:
                screenshot("camera-ar-stopped.png")
                step = "start"
            elif step == "arabic_only" and now - stage_at > 0.4:
                screenshot("camera-ar-stopped.png")
                finish()

        def safe_tick():
            try:
                tick()
            except Exception as error:
                finish(type(error).__name__)

        timer = QTimer()
        timer.setInterval(50)
        timer.timeout.connect(safe_tick)
        timer.start()
        app.exec()
        db.close()
    if args.screenshots_only:
        print("Stopped camera screenshots refreshed; capture was not started.")
        return 1 if "failure" in report else 0
    destination = PROJECT_ROOT / "docs/phase3-hardware-test.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] and report.get("worker_joined") else 1


if __name__ == "__main__":
    raise SystemExit(main())
