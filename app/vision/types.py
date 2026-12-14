"""Bounded configuration and image-free detection results."""

import math
from dataclasses import dataclass, field


class DetectionError(Exception):
    """Safe translation key; never contains pixels or detector exception details."""


@dataclass(frozen=True)
class DetectionConfig:
    confidence: float = 0.75
    max_fps: float = 8.0
    input_size: int = 640
    min_face_pixels: int = 70
    min_brightness: float = 55.0
    max_brightness: float = 220.0
    min_sharpness: float = 80.0
    track_timeout: float = 1.2
    match_iou: float = 0.25

    def __post_init__(self):
        limits = {
            "confidence": (0.3, 0.99),
            "max_fps": (1, 15),
            "input_size": (160, 960),
            "min_face_pixels": (20, 400),
            "min_brightness": (0, 150),
            "max_brightness": (151, 255),
            "min_sharpness": (0, 2000),
            "track_timeout": (0.2, 5),
            "match_iou": (0.05, 0.9),
        }
        for name, (low, high) in limits.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (float, int)):
                raise ValueError("Invalid detection setting")
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError("Invalid detection setting")
        if type(self.input_size) is not int or type(self.min_face_pixels) is not int:
            raise ValueError("Pixel dimensions must be integers")


@dataclass(frozen=True)
class FaceBox:
    x: float
    y: float
    width: float
    height: float
    confidence: float


@dataclass(frozen=True)
class FaceQuality:
    issues: tuple[str, ...]
    brightness: float
    sharpness: float


@dataclass(frozen=True)
class TrackedFace:
    track_id: int
    box: FaceBox
    quality: FaceQuality


@dataclass(frozen=True)
class DetectionResult:
    faces: tuple[TrackedFace, ...]
    frame_size: tuple[int, int]
    captured_at: float
    completed_at: float
    latency_ms: float
    fps: float
    cpu_percent: float
    generation: int = 0
    matches: dict = field(default_factory=dict, repr=False)
    recognition_ms: float = 0


MAX_FACES = 64
MAX_RESULT_AGE = 0.8
