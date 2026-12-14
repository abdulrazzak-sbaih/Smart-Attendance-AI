"""Camera descriptions and bounded transient frame exchange."""

from dataclasses import dataclass
from threading import Lock


class CameraError(Exception):
    pass


@dataclass(frozen=True)
class CameraMode:
    width: int
    height: int
    min_fps: float
    max_fps: float
    pixel_format: int


@dataclass(frozen=True)
class CameraDevice:
    identifier: str
    name: str
    modes: tuple[CameraMode, ...]
    is_default: bool = False
    likely_builtin: bool = False


class LatestFrame:
    """One frame, replaced rather than queued; frames never leave process memory."""

    def __init__(self):
        self._lock = Lock()
        self._value = None

    def put(self, value):
        with self._lock:
            self._value = value

    def take(self):
        with self._lock:
            value, self._value = self._value, None
            return value

    def clear(self):
        self.put(None)
