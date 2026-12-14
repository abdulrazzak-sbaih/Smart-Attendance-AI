"""Synthetic-only Windows benchmark and screen renderer. No physical camera is constructed."""

import argparse
import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.biometrics import policy  # noqa: E402
from app.core.config import PROJECT_ROOT, AppConfig  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.main import apply_theme  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.consent_service import ConsentService  # noqa: E402
from app.services.department_service import DepartmentService  # noqa: E402
from app.services.settings_service import Preferences, SettingsService  # noqa: E402
from app.services.student_service import StudentService  # noqa: E402
from app.tests.biometric_support import DrawingCamera, SyntheticIssuer  # noqa: E402
from app.ui.i18n import tr  # noqa: E402
from app.ui.windows.main_window import MainWindow  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manual", action="store_true", help="Review the locked Windows UI with a drawing"
    )
    manual = parser.parse_args().manual
    os.environ["QT_QPA_PLATFORM"] = "windows" if manual else "offscreen"
    app = QApplication([])
    apply_theme(app)
    app.setQuitOnLastWindowClosed(manual)
    report = dict(
        utc=datetime.now(UTC).isoformat(),
        real_camera_used=False,
        real_people_used=False,
        input="Repeated 400 x 400 drawing. One synthetic template. Test-only matching settings.",
        scope="Throughput and UI workflow only. No accuracy or threshold validation.",
        passed=False,
    )
    output = PROJECT_ROOT / "docs/screenshots/phase5"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="phase5-drawings-") as local:
        config = AppConfig(Path(local))
        db = Database(config.database_path)
        db.migrate()
        user = "fixture.review"
        secret = secrets.token_urlsafe(24)
        auth = AuthService(db)
        auth.setup_administrator(user, "Demo Administrator", secret)
        handle = auth.login(user, secret)
        department = DepartmentService(auth, handle).save("Test department")
        sid = StudentService(auth, handle).save(
            student_number="DEMO-01",
            full_name="Synthetic Student",
            department_id=department,
            academic_year=1,
        )
        consent = ConsentService(auth, handle)
        consent.record(sid, "granted", explicit=True)
        w = MainWindow(config, db, SettingsService(db), auth=auth, handle=handle)
        w.resize(1320, 1240)
        c = w.camera_controller
        c.factory = DrawingCamera
        d = c.detection
        if manual:
            w.setWindowTitle("Smart Attendance AI | Synthetic QA")
            w.resize(1120, 820)
            w.show()
            w.navigate("live")
            w.notice.setText("SYNTHETIC TEST  ·  Drawing only  ·  No deployment authorization")
            w.notice.show()
            QTimer.singleShot(300000, w.close)
            try:
                return app.exec()
            finally:
                db.close()
        issuer = SyntheticIssuer(config.data_dir, user)
        w.show()
        w.navigate("live")
        lang, stage = "en", "discover"
        start = stage_at = monotonic()
        samples = []

        def close(reason=None):
            nonlocal stage
            if reason:
                report["failure"] = reason
            stage = "closing"
            w.close()

        def shot(name):
            if not isinstance(c.worker.backend, DrawingCamera):
                raise RuntimeError("Synthetic camera required")
            if not w.grab().save(str(output / name)):
                raise OSError

        def tick():
            nonlocal stage, stage_at, lang
            page = w.pages["live"]
            bio = page.biometric
            now = monotonic()
            if stage == "closing":
                if not c.running:
                    report["workers_joined"] = True
                    timer.stop()
                    app.quit()
                return
            if now - start > 45 or c.error:
                close(c.error or "timeout_" + stage)
                return
            if stage == "discover" and c.devices and c.state == "camera_stopped":
                w.notice.setText(
                    "SYNTHETIC TEST  ·  No real people or webcam  /  اختبار اصطناعي بلا كاميرا"
                )
                w.notice.show()
                page.start_button.click()
                stage = "opening"
            elif stage == "opening" and c.state == "camera_active":
                page.detection_toggle.click()
                stage = "detect"
            elif stage == "detect" and d.result and d.result.faces:
                if lang == "en":
                    bio.manage.click()
                    bio.students.setCurrentIndex(bio.students.findData(sid))
                    stage = "enroll"
                else:
                    stage = "recognize"
                stage_at = now
            elif stage == "enroll" and now - stage_at > 2:
                shot("enrollment-en.png")
                if not bio.enroll.isEnabled():
                    close("enrollment_control_disabled")
                    return
                with patch.object(bio, "confirm", return_value=True):
                    bio.enroll.click()
                stage = "capture"
            elif stage == "capture" and not d.job:
                if bio.status.text() != tr("bio_enrolled", lang):
                    close("enrollment_did_not_complete")
                    return
                report["synthetic_enrollment"] = True
                bio.review.click()
                bio.manage.click()
                stage = "recognize"
            elif stage == "recognize":
                with patch.object(bio, "confirm", return_value=True):
                    bio.toggle.click()
                stage_at, stage = now, "sampling"
            elif stage == "sampling":
                result = d.result
                if not d.job:
                    close("recognition_stopped")
                    return
                if result and result.matches and now - stage_at > 2:
                    if not samples or samples[-1][0] != result.completed_at:
                        samples.append(
                            (
                                result.completed_at,
                                result.recognition_ms,
                                result.latency_ms,
                                result.cpu_percent,
                                result.fps,
                            )
                        )
                if now - stage_at > (8 if lang == "en" else 3) and result and result.matches:
                    if "DEMO-01" not in bio.results.text():
                        close("identity_check_failed")
                        return
                    shot(f"recognition-{lang}.png")
                    if lang == "en":
                        report["benchmark"] = dict(
                            samples=len(samples),
                            measured_fps=round(
                                (len(samples) - 1) / (samples[-1][0] - samples[0][0]), 2
                            ),
                            reported_fps_median=round(median(s[4] for s in samples), 2),
                            recognition_ms_mean=round(mean(s[1] for s in samples), 2),
                            recognition_ms_p95=round(
                                sorted(s[1] for s in samples)[int(0.95 * (len(samples) - 1))], 2
                            ),
                            full_processing_ms_mean=round(mean(s[2] for s in samples), 2),
                            process_cpu_percent_mean=round(mean(s[3] for s in samples), 2),
                        )
                        page.stop_button.click()
                        samples.clear()
                        stage = "stopped"
                    else:
                        consent.record(sid, "withdrawn")
                        report["cleared_before_next_frame"] = bool(
                            d.job is None
                            and not bio.results.text()
                            and not page.preview.detection_result.matches
                        )
                        stage_at, stage = now, "withdrawn"
            elif stage == "stopped" and c.state == "camera_stopped" and not d.thread:
                lang = "ar"
                w.save_preferences(Preferences(lang, False))
                stage = "discover"
            elif stage == "withdrawn" and d.job is None and not bio.results.text():
                report["withdrawal_removed_template"] = d.biometrics.review(sid) is None
                report["withdrawal_cleared_display"] = True
                close()

        def safe_tick():
            try:
                tick()
            except Exception as exc:
                close(type(exc).__name__ + "_" + stage)

        timer = QTimer()
        timer.timeout.connect(safe_tick)
        timer.start(30)
        with patch.object(policy, "PUBLIC_KEY", issuer.public):
            app.exec()
        db.close()
    report["passed"] = bool(
        report.get("withdrawal_removed_template")
        and report.get("workers_joined")
        and report.get("cleared_before_next_frame")
        and not report.get("failure")
        and report.get("benchmark")
    )
    content = json.dumps(report, indent=2)
    (PROJECT_ROOT / "docs/phase5-synthetic-benchmark.json").write_text(
        content + "\n", encoding="utf8"
    )
    print(content)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
