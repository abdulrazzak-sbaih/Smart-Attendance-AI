"""GUI-thread facade; camera handles and frame conversion stay on the worker."""

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal, Slot

from app.camera.qt_backend import QtCameraBackend
from app.camera.types import LatestFrame
from app.camera.worker import CameraWorker
from app.services.camera_service import CameraService
from app.vision.controller import DetectionController


class CameraController(QObject):
    devices_changed = Signal(object)
    state_changed = Signal(str)
    error_changed = Signal(str)
    metrics_changed = Signal(object)
    closed = Signal()
    _command = Signal(str, object)

    def __init__(self, auth, handle, parent=None, backend_factory=None, timeout=8.0):
        super().__init__(parent)
        self.access = CameraService(auth, handle)
        self.detection = DetectionController(self.access, self)
        self.detection.closed.connect(self._maybe_closed)
        self.factory, self.timeout = backend_factory or QtCameraBackend, timeout
        self.mailbox = LatestFrame()
        self.thread = self.worker = None
        self.devices = []
        self.state = "camera_stopped"
        self.error = ""
        self.metrics = {}
        self._wanted = self._closing = False

    def discover(self):
        self.access.authorize()
        if self._closing:
            return
        if self.thread is None:
            self.thread = QThread(self)
            self.thread.setObjectName("LocalCameraCapture")
            self.worker = CameraWorker(self.factory, self.mailbox, self.timeout)
            self.worker.moveToThread(self.thread)
            self._command.connect(self.worker.command)
            self.thread.started.connect(self.worker.initialize)
            self.worker.devices.connect(self._devices)
            self.worker.state.connect(self._state)
            self.worker.error.connect(self._error)
            self.worker.metrics.connect(self._metrics)
            self.worker.finished.connect(self.worker.deleteLater)
            self.worker.finished.connect(self.thread.quit, Qt.ConnectionType.DirectConnection)
            self.thread.finished.connect(self._finished)
            self.thread.start()
        else:
            self._command.emit("discover", None)

    def start_camera(self, identifier, mode):
        self.access.authorize()
        if (
            self._closing
            or not self.thread
            or self.state in {"camera_opening", "camera_active", "camera_stopping"}
        ):
            return
        self._wanted = True
        self.error, self.metrics = "", {}
        self.error_changed.emit("")
        self._state("camera_opening")
        self._command.emit("start", (identifier, mode))

    def stop_camera(self):
        self._wanted = False
        self.detection.disable()
        self.mailbox.clear()
        if self.thread and self.state in {"camera_opening", "camera_active", "camera_stopping"}:
            self._state("camera_stopping")
            self._command.emit("stop", None)

    def shutdown(self):
        self._closing = True
        self.stop_camera()
        if self.thread:
            self._command.emit("shutdown", None)
        else:
            self._maybe_closed()

    @property
    def running(self):
        return self.thread is not None or self.detection.thread is not None

    def enable_detection(self, enabled):
        if enabled and self.state == "camera_active" and not self._closing:
            self.detection.enable()
        elif not enabled:
            self.detection.disable()

    @Slot()
    def _maybe_closed(self):
        if self._closing and not self.running:
            self.closed.emit()

    @Slot(object)
    def _devices(self, devices):
        self.devices = devices
        self.devices_changed.emit(devices)

    @Slot(str)
    def _state(self, state):
        if state in {"camera_opening", "camera_active"} and not self._wanted:
            return
        self.state = state
        if state in {"camera_stopped", "camera_error"}:
            self._wanted = False
            self.mailbox.clear()
            self.detection.disable()
        self.state_changed.emit(state)

    @Slot(str)
    def _error(self, code):
        self.error = code
        self.error_changed.emit(code)

    @Slot(object)
    def _metrics(self, metrics):
        if self._wanted:
            self.metrics = metrics
            self.metrics_changed.emit(metrics)

    @Slot()
    def _finished(self):
        # finished can precede native thread-local cleanup. Never block the GUI
        # waiting for it, and never destroy a QThread before wait(0) confirms exit.
        if not self.thread.wait(0):
            QTimer.singleShot(10, self._finished)
            return
        thread, self.thread = self.thread, None
        self.worker = None
        self.mailbox.clear()
        thread.deleteLater()
        self._maybe_closed()
