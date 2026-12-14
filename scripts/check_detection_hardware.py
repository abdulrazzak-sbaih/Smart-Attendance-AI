"""Opt-in HP webcam + real YuNet Windows QA. Save aggregate metrics and stopped screens only.

Run: python -m scripts.check_detection_hardware
No real frames, crops, coordinates or track IDs are written to disk or printed.
"""

import argparse
import json
import os
import secrets
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median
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
    parser.add_argument("--seconds", type=int, default=10, choices=range(5, 31))
    args = parser.parse_args()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app)
    output = PROJECT_ROOT / "docs/screenshots/phase4"
    output.mkdir(parents=True, exist_ok=True)
    report = dict(
        tested_at_utc=datetime.now(UTC).isoformat(),
        platform=app.platformName(),
        method="Programmatically driven native Windows UI, real HP webcam and real local YuNet",
        camera_images_saved=False,
        track_ids_saved=False,
        production_database_used=False,
        cycles=[],
        pipeline_passed=False,
        faces_observed=False,
        accuracy_assessment="No ground-truth labels or human visual accuracy assessment",
    )
    with TemporaryDirectory(prefix="smart-attendance-detection-qa-") as temporary:
        config = AppConfig(Path(temporary))
        database = Database(config.database_path)
        database.migrate()
        auth = AuthService(database)
        password = secrets.token_urlsafe(24)
        auth.setup_administrator("hardware.review", "Temporary hardware review", password)
        handle = auth.login("hardware.review", password)
        window = MainWindow(config, database, SettingsService(database), auth=auth, handle=handle)
        window.setWindowTitle("Smart Attendance AI · Phase 4 hardware validation")
        window.resize(1280, 1040)
        window.show()
        window.navigate("live")
        c, d = window.camera_controller, window.camera_controller.detection
        step, cycle = "discover", 0
        started = stage_at = last_tick = monotonic()
        sizes = [(640, 480), (1280, 720)]
        samples, gaps, steady_gaps, quality_counts = [], [], [], Counter()
        last_result = 0.0
        previous_single = None
        single_pairs = stable_pairs = 0

        def finish(reason=None):
            nonlocal step
            if reason:
                report["failure"] = reason
            if step != "closing":
                step = "closing"
                window.close()

        def stopped_screenshot(name):
            page = window.pages["live"]
            assert c.state == "camera_stopped" and d.thread is None
            assert page.preview.image.isNull() and page.preview.detection_result is None
            assert c.mailbox.take() is None and d.inputs.take() is None
            assert window.grab().save(str(output / name))

        def tick():
            nonlocal step, cycle, stage_at, last_tick, last_result
            nonlocal previous_single, single_pairs, stable_pairs
            now = monotonic()
            gaps.append(now - last_tick)
            if step == "detect" and now - stage_at >= 2:
                steady_gaps.append(now - last_tick)
            last_tick = now
            page = window.pages["live"]
            if now - started > 100 and step != "closing":
                finish("hardware_test_timeout")
            if step == "closing":
                if not c.running:
                    report["both_workers_joined"] = True
                    report["maximum_ui_tick_gap_ms"] = round(max(gaps) * 1000, 1)
                    report["steady_detection_maximum_ui_tick_gap_ms"] = round(
                        max(steady_gaps, default=0) * 1000, 1
                    )
                    if steady_gaps:
                        report["steady_detection_p95_ui_tick_gap_ms"] = round(
                            sorted(steady_gaps)[int(0.95 * (len(steady_gaps) - 1))] * 1000, 1
                        )
                    timer.stop()
                    app.quit()
                return
            if c.error:
                finish(c.error)
                return
            if d.status in {
                "detection_error",
                "detection_model_missing",
                "detection_model_invalid",
                "detection_dependency_missing",
                "detection_frame_error",
            }:
                finish(d.status)
                return
            if step == "discover":
                device = next((item for item in c.devices if "HP Wide Vision" in item.name), None)
                if not device:
                    if now - stage_at > 10:
                        finish("requested_HP_camera_not_found")
                    return
                report["camera"] = device.name
                report["detection_settings"] = vars(d.config)
                page.devices.setCurrentIndex(page.devices.findData(device.identifier))
                step = "start"
            if step == "start":
                index = page.resolutions.findData(f"{sizes[cycle][0]}x{sizes[cycle][1]}")
                if index < 0:
                    finish("test_resolution_unavailable")
                    return
                page.resolutions.setCurrentIndex(index)
                page.start_button.click()
                step, stage_at = "camera", now
            elif step == "camera" and c.state == "camera_active":
                page.detection_toggle.click()
                step, stage_at = "detect", now
                samples.clear()
                quality_counts.clear()
                previous_single, single_pairs, stable_pairs = None, 0, 0
            elif step == "detect":
                result = d.result
                if result and result.completed_at != last_result:
                    last_result = result.completed_at
                    if now - stage_at >= 2:  # exclude model loading / initial rate warmup
                        count = len(result.faces)
                        samples.append(
                            (
                                result.latency_ms,
                                result.fps,
                                result.cpu_percent,
                                (now - result.captured_at) * 1000,
                                count,
                            )
                        )
                        quality_counts.update(
                            issue for f in result.faces for issue in f.quality.issues
                        )
                        current_single = result.faces[0].track_id if count == 1 else None
                        if current_single is not None and previous_single is not None:
                            single_pairs += 1
                            stable_pairs += current_single == previous_single
                        previous_single = current_single
                if now - stage_at >= args.seconds + 2 and samples:
                    latencies = sorted(s[0] for s in samples)
                    nonempty = sum(s[4] > 0 for s in samples)
                    report["faces_observed"] |= nonempty > 0
                    report["cycles"].append(
                        dict(
                            resolution=list(sizes[cycle]),
                            camera_metrics=c.metrics,
                            samples=len(samples),
                            samples_with_faces=nonempty,
                            maximum_simultaneous_faces=max(s[4] for s in samples),
                            detection_fps_median=round(median(s[1] for s in samples), 2),
                            processing_ms_mean=round(mean(latencies), 2),
                            processing_ms_p95=round(latencies[int(0.95 * (len(latencies) - 1))], 2),
                            app_cpu_percent_of_total_mean=round(mean(s[2] for s in samples), 2),
                            sample_age_ms_mean=round(mean(s[3] for s in samples), 2),
                            quality_warning_observations=dict(quality_counts),
                            single_face_consecutive_pairs=single_pairs,
                            single_face_same_track_pairs=stable_pairs,
                        )
                    )
                    page.detection_toggle.click()
                    step, stage_at = "disable", now
            elif step == "disable" and d.thread is None:
                assert d.result is None and page.preview.detection_result is None
                assert c.state == "camera_active" and not page.preview.image.isNull()
                report["disable_keeps_preview"] = True
                page.detection_toggle.click()
                step, stage_at = "restart", now
            elif step == "restart" and d.result is not None:
                report["detection_restart"] = True
                if cycle == 1:
                    report["close_while_detection_active"] = True
                    report["pipeline_passed"] = True
                    finish()
                else:
                    page.stop_button.click()
                    step, stage_at = "stopped", now
            elif step == "stopped" and c.state == "camera_stopped" and d.thread is None:
                stopped_screenshot("camera-en-stopped.png")
                report["stop_clears_preview_and_tracks"] = True
                window.save_preferences(Preferences("ar", False))
                window.notice.hide()
                step, stage_at = "arabic", now
            elif step == "arabic" and now - stage_at > 0.5:
                stopped_screenshot("camera-ar-stopped.png")
                cycle += 1
                step = "start"

        def safe_tick():
            try:
                tick()
            except Exception as error:
                finish(type(error).__name__)  # No exception text / frame contents.

        timer = QTimer()
        timer.setInterval(50)
        timer.timeout.connect(safe_tick)
        timer.start()
        app.exec()
        database.close()
    destination = PROJECT_ROOT / "docs/phase4-hardware-test.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["pipeline_passed"] and report.get("both_workers_joined") else 1


if __name__ == "__main__":
    raise SystemExit(main())
