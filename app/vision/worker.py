"""Independent inference worker. Only one pending input and one image-free result."""

import os
from time import monotonic, process_time

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot

from app.vision.tracking import TemporaryTracker
from app.vision.types import DetectionError, DetectionResult, TrackedFace


class DetectionWorker(QObject):
    state = Signal(str)
    finished = Signal()
    biometric_finished = Signal(int, str)

    def __init__(self, config, inputs, outputs, factory=None):
        super().__init__()
        self.config, self.inputs, self.outputs, self.factory = config, inputs, outputs, factory
        self.detector = self.timer = None
        self.closing = False
        self.tracker = TemporaryTracker(config.track_timeout, config.match_iou)

    @Slot()
    def initialize(self):
        try:
            from app.vision.detector import YuNetDetector, image_to_bgr
            from app.vision.quality import assess_quality

            self.to_array, self.assess = image_to_bgr, assess_quality
            self.detector = (self.factory or YuNetDetector)(self.config)
            self.timer = QTimer(self)
            self.timer.setTimerType(Qt.TimerType.PreciseTimer)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.process)
            self.started = self.report_at = monotonic()
            self.cpu_started = process_time()
            self.count = 0
            self.fps = self.cpu_percent = 0.0
            self.state.emit("detection_waiting")
            self.timer.start(0)
        except ImportError:
            self.fail("detection_dependency_missing")
        except DetectionError as error:
            self.fail(str(error))
        except Exception:
            self.fail("detection_error")

    @Slot()
    def process(self):
        if self.closing:
            return
        started = monotonic()
        packet = self.inputs.take()
        try:
            self.tracker.expire(started)
            if packet is not None:
                image, captured_at, job = packet
                if started - captured_at < 0.5:
                    frame = self.to_array(image)
                    landmarks = {}
                    if job and job.approval and not job.cancelled.is_set():
                        boxes, landmarks = self.detector.detect_aligned(frame)
                    else:
                        boxes = self.detector.detect(frame)
                    visible = self.tracker.update(boxes, captured_at)
                    faces = tuple(
                        TrackedFace(key, box, self.assess(frame, box, self.config))
                        for key, box in visible
                    )
                    matches, recognition_ms, generation = {}, 0.0, 0
                    if job and not job.cancelled.is_set():
                        generation = job.generation
                        matches, recognition_ms = job.process(
                            frame, visible, landmarks, captured_at, self.biometric_finished.emit
                        )
                        if job.cancelled.is_set():
                            matches = {}
                    now = monotonic()
                    self.count += 1
                    duration = max(now - self.report_at, 0.001)
                    if duration >= 1:
                        self.fps = self.count / duration
                        self.cpu_percent = min(
                            100.0,
                            100
                            * (process_time() - self.cpu_started)
                            / duration
                            / max(1, os.cpu_count() or 1),
                        )
                        self.count, self.report_at, self.cpu_started = 0, now, process_time()
                    self.outputs.put(
                        DetectionResult(
                            faces,
                            (image.width(), image.height()),
                            captured_at,
                            now,
                            (now - started) * 1000,
                            self.fps,
                            self.cpu_percent,
                            generation,
                            matches,
                            recognition_ms,
                        )
                    )
                    # These local references are released on returning; no images in results.
            delay = max(1, round(1000 * (1 / self.config.max_fps - (monotonic() - started))))
            self.timer.start(delay)
        except Exception:
            self.fail("detection_error")

    def fail(self, code):
        self.state.emit(code)
        self.shutdown()

    @Slot()
    def shutdown(self):
        if self.closing:
            return
        self.closing = True
        if self.timer:
            self.timer.stop()
        try:
            if self.detector:
                self.detector.close()
        except Exception:
            self.state.emit("detection_error")
        finally:
            self.detector = None
            self.inputs.clear()
            self.outputs.clear()
            self.tracker.reset()
            self.finished.emit()
