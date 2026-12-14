"""Render English/Arabic Phase 4 screens using original geometric drawings and real YuNet.

This script never opens a physical camera. All saved face-like pixels are synthetic drawings.
"""

import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.camera.types import CameraDevice, CameraMode  # noqa: E402
from app.core.config import PROJECT_ROOT, AppConfig  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.main import apply_theme  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.settings_service import Preferences, SettingsService  # noqa: E402
from app.tests.fake_camera import FakeCamera  # noqa: E402
from app.tests.synthetic_faces import as_qimage, cartoon_pair  # noqa: E402
from app.ui.windows.main_window import MainWindow  # noqa: E402


class DrawingCamera(FakeCamera):
    def __init__(self):
        super().__init__()
        mode = CameraMode(800, 400, 15, 15, 1)
        self.devices = [CameraDevice("synthetic", "Synthetic drawings · NO WEBCAM", (mode,))]
        self.drawing = as_qimage(cartoon_pair())

    def take_frame(self):
        packet = super().take_frame()
        return (self.drawing, packet[1], packet[2]) if packet else None


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app)
    output = PROJECT_ROOT / "docs/screenshots/phase4"
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with TemporaryDirectory(prefix="smart-attendance-synthetic-preview-") as temporary:
        config = AppConfig(Path(temporary))
        database = Database(config.database_path)
        database.migrate()
        auth = AuthService(database)
        password = secrets.token_urlsafe(24)
        auth.setup_administrator("synthetic.review", "Synthetic review", password)
        handle = auth.login("synthetic.review", password)
        window = MainWindow(config, database, SettingsService(database), auth=auth, handle=handle)
        c = window.camera_controller
        c.factory = DrawingCamera
        window.resize(1280, 1080)
        window.show()
        window.navigate("live")
        stage, language = "start", "en"
        started = stage_at = monotonic()

        def tick():
            nonlocal stage, language, stage_at
            page = window.pages["live"]
            if monotonic() - started > 30 and stage != "closing":
                errors.append("synthetic_render_timeout")
                window.close()
                stage = "closing"
            if stage == "start" and c.devices and c.state == "camera_stopped":
                window.notice.setText(
                    "SYNTHETIC DRAWINGS · NO CAMERA / رسومات اصطناعية · بلا كاميرا"
                )
                window.notice.show()
                page.start_button.click()
                stage = "camera"
            elif stage == "camera" and c.state == "camera_active":
                page.detection_toggle.click()
                stage = "detect"
                stage_at = monotonic()
            elif (
                stage == "detect"
                and c.detection.result
                and c.detection.result.fps > 0
                and monotonic() - stage_at > 2
            ):
                assert len(c.detection.result.faces) == 2
                assert window.grab().save(str(output / f"synthetic-{language}.png"))
                page.stop_button.click()
                stage = "stopped"
            elif stage == "stopped" and not c.detection.thread and c.state == "camera_stopped":
                if language == "en":
                    language = "ar"
                    window.save_preferences(Preferences(language, False))
                    stage = "start"
                else:
                    window.close()
                    stage = "closing"
            elif stage == "closing" and not c.running:
                timer.stop()
                app.quit()

        def safe_tick():
            nonlocal stage
            try:
                tick()
            except Exception as error:
                errors.append(type(error).__name__)
                stage = "closing"
                window.close()

        timer = QTimer()
        timer.setInterval(50)
        timer.timeout.connect(safe_tick)
        timer.start()
        app.exec()
        database.close()
    print("Synthetic render:", "passed" if not errors else errors)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
