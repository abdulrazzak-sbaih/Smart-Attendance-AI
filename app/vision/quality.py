"""Image-quality heuristics only; these do not predict recognition success."""

import cv2
import numpy as np

from app.vision.types import FaceQuality


def assess_quality(frame, box, config):
    height, width = frame.shape[:2]
    x0, y0 = min(width, max(0, int(box.x))), min(height, max(0, int(box.y)))
    x1 = max(0, min(width, int(np.ceil(box.x + box.width))))
    y1 = max(0, min(height, int(np.ceil(box.y + box.height))))
    crop = frame[y0:y1, x0:x1]  # Temporary view, never returned or saved.
    if crop.size == 0:
        return FaceQuality(("quality_unclear",), 0.0, 0.0)
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    brightness = float(gray.mean())
    # A fixed 96x96 analysis size makes the sharpness scale less resolution-dependent.
    sample = cv2.resize(gray, (96, 96), interpolation=cv2.INTER_AREA)
    sharpness = float(cv2.Laplacian(sample, cv2.CV_64F).var())
    issues = []
    if min(x1 - x0, y1 - y0) < config.min_face_pixels:
        issues.append("quality_small")
    if brightness < config.min_brightness:
        issues.append("quality_dark")
    if brightness > config.max_brightness:
        issues.append("quality_bright")
    if sharpness < config.min_sharpness:
        issues.append("quality_blur")
    return FaceQuality(tuple(issues), round(brightness, 1), round(sharpness, 1))
