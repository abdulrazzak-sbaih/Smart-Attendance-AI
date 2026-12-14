"""One event-driven capture worker; no widgets, recording or network operations."""

from time import monotonic

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from app.camera.lease import CameraLease
from app.camera.types import CameraError


class CameraWorker(QObject):
    devices = Signal(object)
    state = Signal(str)
    error = Signal(str)
    metrics = Signal(object)
    finished = Signal()

    def __init__(self, backend_factory, mailbox, timeout=8.0):
        super().__init__()
        self.factory, self.mailbox, self.timeout = backend_factory, mailbox, timeout
        self.backend = self.timer = self.lease = None
        self.selected = None
        self.mode = None
        self.active = False
        self.closing = False

    @Slot()
    def initialize(self):
        try:
            self.backend = self.factory()
            self.backend.setParent(self)
            self.backend.failed.connect(self.fail)
            self.backend.devices_changed.connect(self.discover)
            self.timer = QTimer(self)
            self.timer.setInterval(15)
            self.timer.timeout.connect(self.poll)
            self.discover()
        except Exception:
            self.error.emit("camera_backend_error")
            self.state.emit("camera_error")

    @Slot(str, object)
    def command(self, name, argument):
        if self.closing:
            return
        if name == "start":
            self.start(*argument)
        elif name == "discover":
            self.discover()
        elif name == "stop":
            self.stop()
        elif name == "shutdown":
            self.closing = True
            self.stop()
            self.finished.emit()

    @Slot()
    def discover(self):
        if self.backend is None:
            self.error.emit("camera_backend_error")
            return
        try:
            devices = self.backend.discover()
            self.devices.emit(devices)
            if self.selected and self.selected not in {d.identifier for d in devices}:
                self.fail("camera_disconnected")
        except Exception:
            self.fail("camera_discovery_error")

    def start(self, identifier, mode):
        if self.selected or self.backend is None:
            self.error.emit("camera_busy" if self.selected else "camera_backend_error")
            return
        try:
            device = next((d for d in self.backend.discover() if d.identifier == identifier), None)
            if device is None:
                raise CameraError("camera_unavailable")
            if mode not in device.modes:
                raise CameraError("camera_unsupported")
            self.lease = CameraLease(identifier)
            self.lease.acquire()
            self.selected, self.mode = identifier, mode
            self.active = False
            self.last_frame = self.last_report = self.started = monotonic()
            self.report_count = 0
            self.state.emit("camera_opening")
            self.backend.open(identifier, mode)
            if self.selected:
                self.timer.start()
        except CameraError as error:
            self.fail(str(error))
        except Exception:
            self.fail("camera_unavailable")

    @Slot()
    def poll(self):
        if not self.selected:
            return
        try:
            packet = self.backend.take_frame()
            now = monotonic()
            if packet:
                image, count, timestamp = packet
                if {image.width(), image.height()} != {self.mode.width, self.mode.height}:
                    raise CameraError("camera_unsupported")
                self.last_frame = now
                self.mailbox.put(image)
                first = not self.active
                if first:
                    self.active = True
                    self.state.emit("camera_active")
                if first or now - self.last_report >= 1:
                    elapsed = max(0.001, timestamp - self.last_report)
                    self.metrics.emit(
                        dict(
                            width=image.width(),
                            height=image.height(),
                            fps=round((count - self.report_count) / elapsed, 1),
                            frames=count,
                            target_fps=self.mode.max_fps,
                        )
                    )
                    self.report_count, self.last_report = count, timestamp
            elif now - self.last_frame > self.timeout:
                self.fail("camera_stalled" if self.active else "camera_open_timeout")
        except CameraError as error:
            self.fail(str(error))
        except Exception:
            self.fail("camera_frame_error")

    def stop(self):
        if self.timer:
            self.timer.stop()
        self.selected, self.active = None, False
        try:
            if self.backend:
                self.backend.close()
        except Exception:
            self.error.emit("camera_backend_error")
        finally:
            if self.lease:
                self.lease.release()
                self.lease = None
            self.mailbox.clear()
            self.state.emit("camera_stopped")

    @Slot(str)
    def fail(self, code):
        self.stop()
        self.error.emit(code)
        self.state.emit("camera_error")
