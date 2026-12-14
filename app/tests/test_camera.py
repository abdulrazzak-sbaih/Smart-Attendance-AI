import os
import subprocess
import sys

import pytest
from PySide6.QtCore import Qt, QThread, QTimer
from PySide6.QtWidgets import QApplication

from app.camera.controller import CameraController
from app.camera.lease import CameraLease
from app.camera.types import CameraError, CameraMode, LatestFrame
from app.core.config import PROJECT_ROOT, AppConfig
from app.core.errors import SessionExpired
from app.main import apply_theme
from app.services.settings_service import Preferences, SettingsService
from app.tests.fake_camera import DEVICE, MODE, SMALL_MODE, FakeCamera
from app.ui.windows.main_window import MainWindow


@pytest.fixture
def capture(campus, qtbot):
    c = CameraController(campus["auth"], campus["handle"], backend_factory=FakeCamera, timeout=0.2)
    c.discover()
    qtbot.waitUntil(lambda: bool(c.devices))
    yield c
    c.shutdown()
    qtbot.waitUntil(lambda: c.thread is None)


def start(capture, qtbot):
    capture.start_camera(DEVICE.identifier, MODE)
    qtbot.waitUntil(lambda: capture.state == "camera_active")


def test_camera_opens_on_worker_and_double_start_is_ignored(capture, qtbot):
    start(capture, qtbot)
    capture.start_camera(DEVICE.identifier, MODE)
    backend = capture.worker.backend
    assert backend.open_count == 1
    assert backend.created_on == backend.opened_on == capture.thread
    assert backend.opened_on != QThread.currentThread()
    assert capture.mailbox.take().size().width() == 640
    capture.stop_camera()
    qtbot.waitUntil(lambda: capture.state == "camera_stopped")
    assert not backend.opened and backend.closed_on == capture.thread
    assert capture.mailbox.take() is None
    start(capture, qtbot)
    assert backend.open_count == 2


def test_latest_frame_mailbox_is_bounded():
    box = LatestFrame()
    for index in range(1000):
        box.put(index)
    assert box.take() == 999 and box.take() is None
    box.put(1)
    box.clear()
    assert box.take() is None


def test_camera_lease_failed_acquisition_cannot_release_other_owner():
    first, second, third = [CameraLease("ownership-test") for _ in range(3)]
    first.acquire()
    try:
        with pytest.raises(CameraError, match="camera_busy"):
            second.acquire()
        second.release()
        with pytest.raises(CameraError, match="camera_busy"):
            third.acquire()
    finally:
        first.release()
    third.acquire()
    third.release()


def test_second_controller_cannot_open_owned_camera(capture, campus, qtbot):
    start(capture, qtbot)
    second = CameraController(campus["auth"], campus["handle"], backend_factory=FakeCamera)
    second.discover()
    qtbot.waitUntil(lambda: bool(second.devices))
    try:
        second.start_camera(DEVICE.identifier, MODE)
        qtbot.waitUntil(lambda: second.state == "camera_error")
        assert second.error == "camera_busy"
        assert capture.worker.backend.opened
        assert not second.worker.backend.opened
    finally:
        second.shutdown()
        qtbot.waitUntil(lambda: second.thread is None)


@pytest.mark.parametrize("failure", ["open", "no_frames", "read", "unsupported", "missing"])
def test_capture_errors_release_resources(capture, qtbot, failure):
    backend = capture.worker.backend
    mode, identifier = MODE, DEVICE.identifier
    if failure == "open":
        backend.open_error = "camera_unavailable"
    elif failure == "no_frames":
        backend.frames_enabled = False
    elif failure == "read":
        backend.frame_error = True
    elif failure == "unsupported":
        mode = CameraMode(123, 456, 999, 999, 1)
    elif failure == "missing":
        identifier = "missing"
    capture.start_camera(identifier, mode)
    qtbot.waitUntil(lambda: capture.state == "camera_error")
    assert not backend.opened and capture.worker.lease is None
    assert capture.mailbox.take() is None
    assert (
        capture.error
        == {
            "open": "camera_unavailable",
            "no_frames": "camera_open_timeout",
            "read": "camera_frame_error",
            "unsupported": "camera_unsupported",
            "missing": "camera_unavailable",
        }[failure]
    )


def test_disconnect_and_reconnect_require_explicit_start(capture, qtbot):
    start(capture, qtbot)
    backend = capture.worker.backend
    backend.devices = []
    backend.devices_changed.emit()
    qtbot.waitUntil(lambda: capture.error == "camera_disconnected")
    assert not backend.opened and not capture.devices
    backend.devices = [DEVICE]
    backend.devices_changed.emit()
    qtbot.waitUntil(lambda: bool(capture.devices))
    assert not backend.opened
    start(capture, qtbot)
    assert backend.open_count == 2


def test_stalled_camera_times_out_and_releases(capture, qtbot):
    start(capture, qtbot)
    capture.worker.backend.frames_enabled = False
    qtbot.waitUntil(lambda: capture.state == "camera_error")
    assert capture.error == "camera_stalled" and capture.worker.lease is None


def test_revoked_session_cannot_start_capture(capture, campus):
    campus["auth"].logout(campus["handle"])
    with pytest.raises(SessionExpired):
        capture.start_camera(DEVICE.identifier, MODE)
    assert not capture.worker.backend.opened


@pytest.fixture
def camera_window(campus, database, tmp_path, qtbot, qapp):
    apply_theme(qapp)
    window = MainWindow(
        AppConfig(tmp_path),
        database,
        SettingsService(database),
        auth=campus["auth"],
        handle=campus["handle"],
    )

    def finish_camera(widget):
        widget.close()
        qtbot.waitUntil(lambda: widget.camera_controller.thread is None)

    qtbot.addWidget(window, before_close_func=finish_camera)
    window.show()
    window.navigate("live")
    qtbot.waitUntil(lambda: bool(window.camera_controller.devices))
    yield window
    window.close()
    qtbot.waitUntil(lambda: window.camera_controller.thread is None)
    QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


@pytest.mark.parametrize("language", ["en", "ar"])
def test_camera_page_live_preview_controls_and_rtl(camera_window, qtbot, language):
    window = camera_window
    window.save_preferences(Preferences(language, False))
    window.resize(1024, 768)
    page = window.pages["live"]
    QApplication.processEvents()
    assert page.minimumSizeHint().width() <= window.stack.currentWidget().viewport().width()
    assert page.layoutDirection() == (
        Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
    )
    assert page.fps.currentData() == MODE
    qtbot.mouseClick(page.start_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: page.preview.displayed_frames > 1)
    assert not page.preview.image.isNull()
    assert not page.devices.isEnabled() and not page.start_button.isEnabled()
    assert page.stop_button.isEnabled()
    qtbot.mouseClick(page.stop_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.camera_controller.state == "camera_stopped")
    assert page.preview.image.isNull()
    page.resolutions.setCurrentIndex(page.resolutions.findData("320x240"))
    assert page.fps.currentData() == SMALL_MODE


@pytest.mark.parametrize("action", ["navigate", "language", "close", "logout", "revoke"])
def test_ui_lifecycle_releases_camera(camera_window, campus, qtbot, action):
    window = camera_window
    c = window.camera_controller
    start(c, qtbot)
    backend = c.worker.backend
    if action == "navigate":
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
    qtbot.waitUntil(lambda: not backend.opened)
    qtbot.waitUntil(lambda: c.mailbox.take() is None)


def test_gui_remains_responsive_during_capture(camera_window, qtbot):
    ticks = []
    timer = QTimer(camera_window)
    timer.setInterval(10)
    timer.timeout.connect(lambda: ticks.append(1))
    timer.start()
    start(camera_window.camera_controller, qtbot)
    qtbot.waitUntil(lambda: len(ticks) >= 10)
    assert camera_window.camera_controller.worker.backend.count >= 1


def test_stop_while_opening_cancels_without_waiting_for_frames(capture, qtbot):
    capture.worker.backend.frames_enabled = False
    capture.start_camera(DEVICE.identifier, MODE)
    capture.stop_camera()
    qtbot.waitUntil(lambda: capture.state == "camera_stopped")
    assert capture.worker.lease is None and not capture.worker.backend.opened
    assert not capture.error


def test_missing_device_disables_start(camera_window, qtbot):
    c = camera_window.camera_controller
    c.worker.backend.devices = []
    c.worker.backend.devices_changed.emit()
    qtbot.waitUntil(lambda: not c.devices)
    page = camera_window.pages["live"]
    assert not page.start_button.isEnabled()
    assert not page.fps.count()


def test_advertised_alternate_fps_mode_is_applied(capture, qtbot):
    capture.start_camera(DEVICE.identifier, SMALL_MODE)
    qtbot.waitUntil(lambda: capture.state == "camera_active")
    assert capture.worker.backend.mode == SMALL_MODE
    assert capture.metrics["target_fps"] == 15
    assert capture.metrics["width"] == 320 and capture.metrics["height"] == 240


def test_backend_initialization_failure_still_shuts_down(campus, qtbot):
    def broken():
        raise RuntimeError("Synthetic initialization failure")

    controller = CameraController(campus["auth"], campus["handle"], backend_factory=broken)
    controller.discover()
    qtbot.waitUntil(lambda: controller.state == "camera_error")
    assert controller.error == "camera_backend_error"
    controller.shutdown()
    qtbot.waitUntil(lambda: controller.thread is None)


@pytest.mark.skipif(os.name != "nt", reason="Windows named mutex integration")
def test_windows_camera_lease_excludes_another_process():
    code = (
        "from app.camera.lease import CameraLease\n"
        "from app.camera.types import CameraError\n"
        "lease=CameraLease('cross-process-test')\n"
        "try:\n    lease.acquire()\n"
        "except CameraError:\n    raise SystemExit(23)\n"
        "lease.release()\n"
    )
    lease = CameraLease("cross-process-test")
    lease.acquire()
    try:
        blocked = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, timeout=10)
        assert blocked.returncode == 23
    finally:
        lease.release()
    allowed = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, timeout=10)
    assert allowed.returncode == 0
