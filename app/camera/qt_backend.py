"""Qt camera adapter. Construct and use on the capture worker's event loop."""

from threading import Lock
from time import monotonic

from PySide6.QtCore import QObject, Qt, Signal, Slot
from PySide6.QtGui import QTransform
from PySide6.QtMultimedia import (
    QCamera,
    QMediaCaptureSession,
    QMediaDevices,
    QVideoFrame,
    QVideoSink,
)

from app.camera.types import CameraDevice, CameraError, CameraMode


def mode_of(value):
    size = value.resolution()
    return CameraMode(
        size.width(),
        size.height(),
        value.minFrameRate(),
        value.maxFrameRate(),
        value.pixelFormat().value,
    )


class QtCameraBackend(QObject):
    failed = Signal(str)
    devices_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.media = QMediaDevices(self)
        self.media.videoInputsChanged.connect(self.devices_changed)
        self.camera = self.session = self.sink = None
        self._lock = Lock()
        self._latest = None
        self._accept = False
        self._count = 0

    def discover(self):
        result = []
        for device in QMediaDevices.videoInputs():
            name = device.description()
            modes = tuple(dict.fromkeys(mode_of(f) for f in device.videoFormats()))
            builtin = any(
                word in name.casefold()
                for word in (
                    "integrated",
                    "built-in",
                    "builtin",
                    "internal",
                    "user facing",
                    "facetime",
                    "wide vision",
                )
            )
            result.append(
                CameraDevice(bytes(device.id()).hex(), name, modes, device.isDefault(), builtin)
            )
        return sorted(result, key=lambda d: (not d.likely_builtin, not d.is_default, d.name))

    def open(self, identifier, mode):
        self.close()
        device = next(
            (d for d in QMediaDevices.videoInputs() if bytes(d.id()).hex() == identifier), None
        )
        if device is None:
            raise CameraError("camera_unavailable")
        native_mode = next((f for f in device.videoFormats() if mode_of(f) == mode), None)
        if native_mode is None:
            raise CameraError("camera_unsupported")
        self.camera = QCamera(device, self)
        self.session = QMediaCaptureSession(self)
        self.sink = QVideoSink(self)
        # Direct callback only replaces a raw frame under a lock. Conversion happens
        # on the worker timer, avoiding an unbounded queue of frame signals.
        self.sink.videoFrameChanged.connect(self._receive, Qt.ConnectionType.DirectConnection)
        self.camera.errorOccurred.connect(self._error)
        self.session.setCamera(self.camera)
        self.session.setVideoSink(self.sink)
        self.camera.setCameraFormat(native_mode)
        with self._lock:
            self._accept, self._count = True, 0
        self.camera.start()

    @Slot(QVideoFrame)
    def _receive(self, frame):
        with self._lock:
            if self._accept and frame.isValid():
                self._count += 1
                self._latest = (QVideoFrame(frame), self._count, monotonic())

    @Slot(object, str)
    def _error(self, error, _message):
        if self._accept and error != QCamera.Error.NoError:
            self.failed.emit("camera_unavailable")

    def take_frame(self):
        with self._lock:
            packet, self._latest = self._latest, None
        if packet is None:
            return None
        frame, count, timestamp = packet
        image = frame.toImage()
        if image.isNull():
            raise CameraError("camera_frame_error")
        rotation = frame.rotationAngle().value
        if rotation:
            image = image.transformed(QTransform().rotate(rotation))
        if frame.mirrored():
            image = image.mirrored(True, False)
        return image.copy(), count, timestamp

    def close(self):
        with self._lock:
            self._accept = False
            self._latest = None
        if self.camera:
            self.camera.stop()
        if self.session:
            self.session.setCamera(None)
            self.session.setVideoSink(None)
        for obj in (self.camera, self.sink, self.session):
            if obj:
                obj.deleteLater()
        self.camera = self.sink = self.session = None
