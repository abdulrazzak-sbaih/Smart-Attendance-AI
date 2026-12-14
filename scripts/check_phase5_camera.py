"""Opt-in Windows HP camera QA. Real frames only reach Phase 4 detection, never SFace."""

import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "windows"

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402
from sqlalchemy import func, select  # noqa: E402

from app.biometrics.embedding import SFace  # noqa: E402
from app.core.config import PROJECT_ROOT, AppConfig  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.database.models import BiometricTemplate  # noqa: E402
from app.main import apply_theme  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.settings_service import SettingsService  # noqa: E402
from app.ui.i18n import tr  # noqa: E402
from app.ui.windows.main_window import MainWindow  # noqa: E402


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app)
    report = dict(
        utc=datetime.now(UTC).isoformat(),
        platform=app.platformName(),
        scope="Real HP preview and YuNet only. No authorized live recognition or enrollment.",
        real_images_saved=False,
        embedding_calls=0,
        cycles=[],
        passed=False,
    )

    def block_embedding(*_args, **_kwargs):
        # No mock argument history. Even a regression must never embed a live frame.
        report["embedding_calls"] += 1
        raise RuntimeError("Unexpected embedding attempt")

    with TemporaryDirectory(prefix="phase5-hp-") as local:
        config = AppConfig(Path(local))
        db = Database(config.database_path)
        db.migrate()
        auth = AuthService(db)
        password = secrets.token_urlsafe(24)
        auth.setup_administrator("qa.local", "Temporary QA", password)
        handle = auth.login("qa.local", password)
        w = MainWindow(config, db, SettingsService(db), auth=auth, handle=handle)
        w.show()
        w.navigate("live")
        c = w.camera_controller
        d = c.detection
        page = w.pages["live"]
        sizes = ["640x480", "1280x720"]
        stage = "discover"
        start = stage_at = monotonic()
        samples = []
        last = None

        def finish(code=None):
            nonlocal stage
            if code:
                report["failure"] = code
            stage = "closing"
            w.close()

        def tick():
            nonlocal stage, stage_at, last
            now = monotonic()
            if stage == "closing":
                if not c.running:
                    report["workers_joined"] = True
                    timer.stop()
                    app.quit()
                return
            if now - start > 50 or c.error:
                finish(c.error or "timeout")
                return
            if d.job is not None:
                finish("unexpected_biometric_job")
                return
            if stage == "discover":
                hp = next(
                    (device for device in c.devices if "HP Wide Vision HD Camera" in device.name),
                    None,
                )
                if not hp:
                    if now - start > 8:
                        finish("hp_not_found")
                    return
                report["camera"] = hp.name
                page.devices.setCurrentIndex(page.devices.findData(hp.identifier))
                stage = "start"
            if stage == "start":
                index = page.resolutions.findData(sizes[len(report["cycles"])])
                if index < 0:
                    finish("missing_mode")
                    return
                page.resolutions.setCurrentIndex(index)
                page.start_button.click()
                stage = "opening"
            elif stage == "opening" and c.state == "camera_active":
                page.detection_toggle.click()
                stage = "guard"
            elif stage == "guard" and d.result:
                page.biometric.toggle.click()
                if page.biometric.status.text() != tr("bio_no_approval", "en") or d.job is not None:
                    finish("approval_gate_failed")
                    return
                report["unsigned_recognition_blocked"] = True
                samples.clear()
                stage_at = now
                stage = "sample"
            elif stage == "sample":
                result = d.result
                if result and now - stage_at > 2 and result.completed_at != last:
                    last = result.completed_at
                    samples.append((result.fps, result.latency_ms, result.cpu_percent))
                if now - stage_at > 7 and len(samples) > 5:
                    report["cycles"].append(
                        dict(
                            resolution=sizes[len(report["cycles"])],
                            camera_fps=c.metrics["fps"],
                            detection_fps=round(median(s[0] for s in samples), 2),
                            detection_ms_mean=round(mean(s[1] for s in samples), 2),
                            process_cpu_percent=round(mean(s[2] for s in samples), 2),
                            samples=len(samples),
                        )
                    )
                    if len(report["cycles"]) == 2:
                        finish()
                    else:
                        page.stop_button.click()
                        stage = "stop"
            elif stage == "stop" and c.state == "camera_stopped" and d.thread is None:
                if not page.preview.image.isNull() or d.result is not None:
                    finish("preview_not_cleared")
                    return
                report["stop_cleared"] = True
                stage = "start"

        def safe_tick():
            try:
                tick()
            except Exception as exc:
                finish(type(exc).__name__)

        timer = QTimer()
        timer.timeout.connect(safe_tick)
        timer.start(40)
        with patch.object(SFace, "embed", block_embedding):
            app.exec()
        with db.session() as session:
            report["templates_created"] = session.scalar(select(func.count(BiometricTemplate.id)))
        db.close()
    report["passed"] = (
        len(report["cycles"]) == 2
        and report.get("workers_joined", False)
        and not report.get("failure")
        and report["templates_created"] == 0
        and report["embedding_calls"] == 0
        and report.get("unsigned_recognition_blocked", False)
    )
    content = json.dumps(report, indent=2)
    (PROJECT_ROOT / "docs/phase5-hardware-test.json").write_text(content + "\n", encoding="utf8")
    print(content)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
