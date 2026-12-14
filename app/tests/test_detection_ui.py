"""Real Qt threading/rendering with synthetic frames; never accesses a webcam."""

from time import monotonic, sleep

import pytest
from PySide6.QtCore import QRect, Qt, QThread, QTimer
from PySide6.QtWidgets import QApplication

from app.core.config import AppConfig
from app.core.errors import SessionExpired
from app.main import apply_theme
from app.services.settings_service import Preferences, SettingsService
from app.tests.synthetic_faces import as_qimage, cartoon_pair
from app.ui.dialogs.detection_settings import DetectionSettingsDialog
from app.ui.i18n import tr
from app.ui.windows.camera import PreviewSurface
from app.ui.windows.main_window import MainWindow
from app.vision.types import DetectionError, FaceBox


class FakeDetector:
    def __init__(self, config):
        self.created_on = QThread.currentThread()
        self.closed_on = None
        self.calls = 0
        self.delay = 0
        self.broken = False

    def detect(self, _frame):
        self.calls += 1
        sleep(self.delay)
        if self.broken:
            raise RuntimeError("Synthetic inference failure")
        return [FaceBox(20, 30, 100, 130, 0.9), FaceBox(240, 30, 80, 90, 0.85)]

    def close(self):
        self.closed_on = QThread.currentThread()


@pytest.fixture
def detection_window(campus, database, tmp_path, qtbot, qapp):
    apply_theme(qapp)
    window = MainWindow(
        AppConfig(tmp_path),
        database,
        SettingsService(database),
        auth=campus["auth"],
        handle=campus["handle"],
    )
    window.camera_controller.detection.factory = FakeDetector

    def cleanup(widget):
        widget.close()
        qtbot.waitUntil(lambda: not widget.camera_controller.running, timeout=5000)

    qtbot.addWidget(window, before_close_func=cleanup)
    window.show()
    window.navigate("live")
    qtbot.waitUntil(lambda: bool(window.camera_controller.devices))
    yield window
    cleanup(window)
    QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


def enable(window, qtbot):
    page = window.pages["live"]
    page.start_button.click()
    qtbot.waitUntil(lambda: window.camera_controller.state == "camera_active")
    page.detection_toggle.click()
    qtbot.waitUntil(lambda: window.camera_controller.detection.result is not None)
    return window.camera_controller.detection


def test_detection_has_independent_worker_and_disable_clears_all_buffers(detection_window, qtbot):
    window = detection_window
    d = enable(window, qtbot)
    backend, thread = d.worker.detector, d.thread
    assert backend.created_on == thread
    assert thread != window.camera_controller.thread and thread != QThread.currentThread()
    assert len(d.result.faces) == 2
    assert window.pages["live"].preview.detection_result is not None
    d.disable()
    assert d.result is None and d.inputs.take() is None
    qtbot.waitUntil(lambda: d.thread is None)
    assert backend.closed_on == thread
    assert d.outputs.take() is None
    assert window.camera_controller.state == "camera_active"
    d.enable()
    qtbot.waitUntil(lambda: d.result is not None)
    assert [face.track_id for face in d.result.faces] == [1, 2]


def test_slow_inference_does_not_block_capture_or_gui(detection_window, qtbot):
    c = detection_window.camera_controller
    d = enable(detection_window, qtbot)
    d.worker.detector.delay = 0.18
    before_frames, before_calls = c.worker.backend.count, d.worker.detector.calls
    ticks = []
    timer = QTimer(detection_window)
    timer.setInterval(10)
    timer.timeout.connect(lambda: ticks.append(monotonic()))
    timer.start()
    qtbot.waitUntil(lambda: len(ticks) >= 30)
    assert c.worker.backend.count - before_frames >= 3
    assert d.worker.detector.calls - before_calls <= 5
    assert max(b - a for a, b in zip(ticks, ticks[1:], strict=False)) < 0.15


@pytest.mark.parametrize("action", ["stop", "navigate", "language", "close", "logout", "revoke"])
def test_detection_stops_on_all_camera_session_exit_paths(detection_window, campus, qtbot, action):
    window = detection_window
    d = enable(window, qtbot)
    backend = d.worker.detector
    if action == "stop":
        window.pages["live"].stop_button.click()
    elif action == "navigate":
        window.navigate("dashboard")
    elif action == "language":
        window.save_preferences(Preferences("ar", False))
    elif action == "close":
        window.close()
    elif action == "logout":
        window.request_logout()
    else:
        campus["auth"].logout(campus["handle"])
        window.check_session()
    qtbot.waitUntil(lambda: d.thread is None)
    assert backend.closed_on is not None
    assert d.result is None and d.inputs.take() is None and d.outputs.take() is None


@pytest.mark.parametrize("failure", ["model", "dependency", "inference"])
def test_detector_errors_do_not_stop_preview(detection_window, qtbot, failure):
    window = detection_window
    c, page = window.camera_controller, window.pages["live"]
    if failure != "inference":

        def broken(_config):
            if failure == "model":
                raise DetectionError("detection_model_missing")
            raise ImportError("Synthetic missing dependency")

        c.detection.factory = broken
        page.start_button.click()
        qtbot.waitUntil(lambda: c.state == "camera_active")
        page.detection_toggle.click()
    else:
        d = enable(window, qtbot)
        d.worker.detector.broken = True
    qtbot.waitUntil(lambda: c.detection.thread is None)
    assert c.detection.result is None and not c.detection.enabled
    assert "detection_" in c.detection.status and c.detection.status != "detection_off"
    assert c.state == "camera_active" and c.worker.backend.opened


@pytest.mark.parametrize("language", ["en", "ar"])
def test_detection_ui_rtl_controls_settings_and_overlay_geometry(detection_window, qtbot, language):
    window = detection_window
    window.save_preferences(Preferences(language, False))
    window.resize(1024, 768)
    page = window.pages["live"]
    d = enable(window, qtbot)
    assert page.minimumSizeHint().width() <= window.stack.currentWidget().viewport().width()
    assert page.layoutDirection() == (
        Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
    )
    assert "2" in page.detection_summary.text()
    assert tr("quality_blur", language) in page.quality_feedback.text()
    assert not page.detection_settings.isEnabled()
    rect = PreviewSurface.overlay_rect(
        FaceBox(10, 20, 30, 40, 0.9), QRect(20, 40, 200, 100), (400, 200)
    )
    assert (rect.x(), rect.y(), rect.width(), rect.height()) == (25, 50, 15, 20)
    d.disable()
    qtbot.waitUntil(lambda: d.thread is None)
    dialog = DetectionSettingsDialog(d.config, language)
    qtbot.addWidget(dialog)
    dialog.inputs["max_fps"].setValue(3)
    d.configure(dialog.values())
    assert d.config.max_fps == 3


def test_revoked_user_cannot_enable_detection(detection_window, campus, qtbot):
    c = detection_window.camera_controller
    c.start_camera(c.devices[0].identifier, c.devices[0].modes[0])
    qtbot.waitUntil(lambda: c.state == "camera_active")
    campus["auth"].logout(campus["handle"])
    with pytest.raises(SessionExpired):
        c.enable_detection(True)
    assert c.detection.thread is None


def test_disconnected_camera_stops_detection_and_clears_overlay(detection_window, qtbot):
    d = enable(detection_window, qtbot)
    c = detection_window.camera_controller
    c.worker.backend.devices = []
    c.worker.backend.devices_changed.emit()
    qtbot.waitUntil(lambda: c.state == "camera_error" and d.thread is None)
    assert c.error == "camera_disconnected"
    assert d.result is None and detection_window.pages["live"].preview.detection_result is None


def test_detector_cleanup_error_still_joins_thread(detection_window, qtbot):
    d = enable(detection_window, qtbot)

    def broken_close():
        raise RuntimeError("Synthetic close failure")

    d.worker.detector.close = broken_close
    d.disable()
    qtbot.waitUntil(lambda: d.thread is None)
    assert d.inputs.take() is None and d.outputs.take() is None


def test_stale_results_expire_and_pending_frames_are_bounded(detection_window, qtbot):
    d = enable(detection_window, qtbot)
    page = detection_window.pages["live"]
    page.frame_timer.stop()
    d.inputs.clear()
    qtbot.waitUntil(lambda: d.result is None, timeout=2000)
    assert page.preview.detection_result is None
    assert d.status == "detection_waiting"
    image = as_qimage(cartoon_pair())
    for _ in range(1000):
        d.submit(image)
    assert d.inputs.take()[0].width() == 800
    assert d.inputs.take() is None


def test_disable_during_slow_initialization_ignores_late_results(detection_window, qtbot):
    c = detection_window.camera_controller

    def slow(config):
        sleep(0.15)
        return FakeDetector(config)

    c.detection.factory = slow
    c.start_camera(c.devices[0].identifier, c.devices[0].modes[0])
    qtbot.waitUntil(lambda: c.state == "camera_active")
    c.enable_detection(True)
    thread = c.detection.thread
    c.enable_detection(False)
    c.enable_detection(True)
    assert c.detection.thread == thread and not c.detection.enabled
    qtbot.waitUntil(lambda: c.detection.thread is None)
    assert c.detection.result is None


def test_actual_model_worker_accepts_synthetic_multiple_face_frame(detection_window, qtbot):
    c = detection_window.camera_controller
    c.detection.factory = None
    c.start_camera(c.devices[0].identifier, c.devices[0].modes[0])
    qtbot.waitUntil(lambda: c.state == "camera_active")
    page = detection_window.pages["live"]
    page.frame_timer.stop()
    c.enable_detection(True)
    image = as_qimage(cartoon_pair())
    feeder = QTimer(detection_window)
    feeder.timeout.connect(lambda: c.detection.submit(image))
    feeder.start(35)
    qtbot.waitUntil(lambda: c.detection.result is not None, timeout=10000)
    assert len(c.detection.result.faces) == 2
    assert c.detection.result.latency_ms > 0
    feeder.stop()
