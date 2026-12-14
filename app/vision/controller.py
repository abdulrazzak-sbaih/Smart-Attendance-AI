"""GUI facade for optional, session-only detection; never queues camera frames as signals."""

import sqlite3
from dataclasses import replace
from time import monotonic

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QImage

from app.biometrics.invalidation import DisplayGuard, subscribe
from app.camera.types import LatestFrame
from app.core.errors import ServiceError
from app.services.biometric_service import BiometricService
from app.vision.biometric_job import BiometricJob
from app.vision.types import MAX_RESULT_AGE, DetectionConfig
from app.vision.worker import DetectionWorker


class DetectionController(QObject):
    changed = Signal()
    closed = Signal()
    _stop = Signal()
    biometric_status = Signal(str)
    biometric_invalidated = Signal()

    def __init__(self, access, parent=None, factory=None):
        super().__init__(parent)
        self.access, self.factory = access, factory
        self.biometrics = BiometricService(access.auth, access.handle)
        self.job = None
        self.display_guard = None
        self.generation = 0
        self.config = DetectionConfig()
        self.inputs, self.outputs = LatestFrame(), LatestFrame()
        self.thread = self.worker = self.result = None
        self.enabled = False
        self.status = "detection_off"
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self.poll)
        self.biometric_invalidated.connect(self._invalidate)
        subscribe(self.biometrics.database.path, self)

    def configure(self, config):
        self.access.authorize()
        if self.thread is not None or not isinstance(config, DetectionConfig):
            raise ValueError("Disable detection before changing settings")
        self.config = config

    def enable(self):
        self.access.authorize()
        if self.thread is not None:
            return
        self.enabled, self.status, self.result = True, "detection_starting", None
        self.thread = QThread(self)
        self.thread.setObjectName("LocalFaceDetection")
        self.worker = DetectionWorker(self.config, self.inputs, self.outputs, self.factory)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.initialize)
        self._stop.connect(self.worker.shutdown)
        self.worker.state.connect(self._state)
        self.worker.biometric_finished.connect(self._biometric_finished)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.finished.connect(self.thread.quit, Qt.ConnectionType.DirectConnection)
        self.thread.finished.connect(self._finished)
        self.thread.start()
        self.timer.start()
        self.changed.emit()

    def disable(self):
        self.cancel_biometrics()
        self.enabled = False
        self.result = None
        self.inputs.clear()
        self.outputs.clear()
        self.timer.stop()
        self.status = "detection_stopping" if self.thread is not None else "detection_off"
        if self.thread is not None:
            self._stop.emit()
        self.changed.emit()

    def submit(self, image):
        if self.enabled and not image.isNull():
            # QImage is implicitly shared and read-only here; conversion happens on the worker.
            self.inputs.put((QImage(image), monotonic(), self.job))

    def start_biometrics(self, *, confirmed, student_id=None):
        if not self.enabled or self.job is not None or self.status != "detection_active":
            raise ServiceError("bio_need_detection")
        if student_id is None:
            service = self.biometrics
            principal = service.auth.current(service.handle)
            if principal.role != "administrator":
                # Preserve the authoritative denial and audit in the service.
                service.begin_recognition(confirmed=confirmed)
            try:
                guard = DisplayGuard(service.database.path, principal.id)
            except sqlite3.Error:
                raise ServiceError("storage_error") from None
            try:
                approval = service.begin_recognition(confirmed=confirmed)
                if not guard.current():
                    raise ServiceError("bio_expired")
            except Exception:
                guard.close()
                raise
            self.display_guard = guard
            request = None
        else:
            request = self.biometrics.prepare(student_id, confirmed=confirmed)
            approval = None
        self.generation += 1
        self.job = BiometricJob(self.generation, self.biometrics, approval, request)
        self.biometric_status.emit("bio_capturing" if request else "bio_running")
        self.changed.emit()

    @Slot()
    def _invalidate(self):
        if self.job:
            self.cancel_biometrics()
            self.biometric_status.emit("bio_expired")

    def cancel_biometrics(self):
        if self.display_guard:
            self.display_guard.close()
            self.display_guard = None
        if self.job is not None:
            self.job.cancelled.set()
            self.biometrics.cancel_capture()
            self.job = None
            self.generation += 1
            self.inputs.clear()
            self.outputs.clear()
            if self.result:
                self.result = replace(self.result, matches={}, recognition_ms=0, generation=0)
            self.biometric_status.emit("bio_off")
            self.changed.emit()

    @Slot(int, str)
    def _biometric_finished(self, generation, status):
        if self.job and generation == self.generation:
            self.cancel_biometrics()
            self.biometric_status.emit(status)

    @Slot()
    def poll(self):
        if not self.enabled:
            return
        if self.job and self.job.request and monotonic() - self.job.request.requested_at > 5:
            self._biometric_finished(self.generation, "bio_expired")
        result = self.outputs.take()
        if self.display_guard and not self.display_guard.current():
            self._invalidate()
            return
        if result is not None:
            if result.generation and (not self.job or result.generation != self.generation):
                result = replace(result, matches={}, recognition_ms=0, generation=0)
            self.result = result
            self.status = "detection_active"
        if self.result and monotonic() - self.result.captured_at > MAX_RESULT_AGE:
            self.result = None
            self.status = "detection_waiting"
        self.changed.emit()

    @Slot(str)
    def _state(self, status):
        if self.enabled:
            self.status = status
            if status not in {"detection_waiting", "detection_starting"}:
                self.cancel_biometrics()
                self.enabled = False
                self.result = None
                self.timer.stop()
            self.changed.emit()

    @Slot()
    def _finished(self):
        self.cancel_biometrics()
        if not self.thread.wait(0):
            QTimer.singleShot(10, self._finished)
            return
        thread, self.thread, self.worker = self.thread, None, None
        thread.deleteLater()
        self.enabled, self.result = False, None
        self.inputs.clear()
        self.outputs.clear()
        self.timer.stop()
        if self.status == "detection_stopping":
            self.status = "detection_off"
        self.changed.emit()
        self.closed.emit()
