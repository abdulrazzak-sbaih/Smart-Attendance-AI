"""Deterministic camera adapter. Produces plain colored pixels, never accesses hardware."""

from time import monotonic

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QColor, QImage

from app.camera.types import CameraDevice, CameraError, CameraMode

MODE = CameraMode(640, 480, 30.0, 30.0, 1)
SMALL_MODE = CameraMode(320, 240, 15.0, 15.0, 1)
DEVICE = CameraDevice("mock-camera", "Synthetic laptop webcam", (MODE, SMALL_MODE), True, True)


class FakeCamera(QObject):
    failed = Signal(str)
    devices_changed = Signal()

    def __init__(self):
        super().__init__()
        self.devices = [DEVICE]
        self.open_error = None
        self.frame_error = False
        self.frames_enabled = True
        self.opened = False
        self.open_count = self.close_count = self.count = 0
        self.created_on = QThread.currentThread()
        self.opened_on = self.closed_on = None

    def discover(self):
        return self.devices

    def open(self, identifier, mode):
        self.opened_on = QThread.currentThread()
        self.open_count += 1
        if self.open_error:
            raise CameraError(self.open_error)
        self.mode, self.count, self.opened = mode, 0, True
        self.last_frame = 0

    def take_frame(self):
        if self.frame_error:
            raise CameraError("camera_frame_error")
        now = monotonic()
        if (
            not self.opened
            or not self.frames_enabled
            or now - self.last_frame < 1 / self.mode.max_fps
        ):
            return None
        self.count += 1
        self.last_frame = now
        image = QImage(self.mode.width, self.mode.height, QImage.Format.Format_RGB32)
        image.fill(QColor("#23466d"))
        return image, self.count, now

    def close(self):
        self.closed_on = QThread.currentThread()
        self.close_count += 1
        self.opened = False
