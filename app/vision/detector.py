"""Pinned local YuNet model using OpenCV CPU inference; no network or file outputs."""

import hashlib
import math
from pathlib import Path

import cv2
import numpy as np
from PySide6.QtGui import QImage

from app.core.config import PROJECT_ROOT
from app.vision.tracking import suppress_duplicates
from app.vision.types import DetectionError, FaceBox

MODEL_PATH = PROJECT_ROOT / "assets/models/face_detection_yunet_2023mar.onnx"
MODEL_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"


def image_to_bgr(image):
    if image.isNull():
        raise DetectionError("detection_frame_error")
    converted = image.convertToFormat(QImage.Format.Format_BGR888)
    data = np.frombuffer(converted.constBits(), dtype=np.uint8)
    # Respect Qt's row padding; detach before the temporary QImage leaves scope.
    return (
        data.reshape(converted.height(), converted.bytesPerLine())[:, : converted.width() * 3]
        .reshape(converted.height(), converted.width(), 3)
        .copy()
    )


class YuNetDetector:
    def __init__(self, config, model_path: Path = MODEL_PATH):
        if not model_path.is_file():
            raise DetectionError("detection_model_missing")
        if hashlib.sha256(model_path.read_bytes()).hexdigest() != MODEL_SHA256:
            raise DetectionError("detection_model_invalid")
        self.config = config
        cv2.setNumThreads(1)
        cv2.ocl.setUseOpenCL(False)
        try:
            self.model = cv2.FaceDetectorYN.create(
                str(model_path),
                "",
                (320, 320),
                config.confidence,
                0.3,
                500,
                cv2.dnn.DNN_BACKEND_OPENCV,
                cv2.dnn.DNN_TARGET_CPU,
            )
        except cv2.error:
            raise DetectionError("detection_model_invalid") from None

    def detect(self, frame):
        return self._detect(frame, None)

    def detect_aligned(self, frame):
        """Return source-coordinate landmarks only to the in-memory SFace caller."""
        rows = {}
        boxes = self._detect(frame, rows)
        return boxes, {box: rows[box] for box in boxes if box in rows}

    def _detect(self, frame, rows):
        if frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8 or not frame.size:
            raise DetectionError("detection_frame_error")
        height, width = frame.shape[:2]
        scale = min(1.0, self.config.input_size / max(width, height))
        sw, sh = max(1, round(width * scale)), max(1, round(height * scale))
        small = cv2.resize(frame, (sw, sh), interpolation=cv2.INTER_AREA)
        iw, ih = math.ceil(sw / 32) * 32, math.ceil(sh / 32) * 32
        padded = cv2.copyMakeBorder(small, 0, ih - sh, 0, iw - sw, cv2.BORDER_CONSTANT)
        self.model.setInputSize((iw, ih))
        _, faces = self.model.detect(padded)
        boxes = []
        if faces is not None:
            for row in faces:
                x, y, w, h, score = [float(row[i]) for i in (0, 1, 2, 3, 14)]
                if not all(math.isfinite(v) for v in (x, y, w, h, score)):
                    continue
                if not self.config.confidence <= score <= 1 or w <= 0 or h <= 0:
                    continue
                left, top = max(0.0, x * width / sw), max(0.0, y * height / sh)
                right = min(float(width), (x + w) * width / sw)
                bottom = min(float(height), (y + h) * height / sh)
                if right > left and bottom > top:
                    box = FaceBox(left, top, right - left, bottom - top, score)
                    boxes.append(box)
                    if rows is not None and np.isfinite(row[:15]).all():
                        aligned = np.array(row[:15], dtype=np.float32, copy=True)
                        aligned[0:14:2] *= width / sw
                        aligned[1:14:2] *= height / sh
                        aligned[:4] = left, top, right - left, bottom - top
                        rows[box] = aligned
        return suppress_duplicates(boxes)

    def close(self):
        self.model = None
