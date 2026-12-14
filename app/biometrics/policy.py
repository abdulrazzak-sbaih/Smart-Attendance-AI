"""Offline institutional authorization and validation gates. No default operating point."""

import ctypes
import json
import math
import os
import platform
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.core.errors import ServiceError

MODEL_HASH = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"
MODEL_VERSION = "sface-2021dec:" + MODEL_HASH
POLICY_VERSION = "1.0"
PURPOSE = "attendance_face_recognition"


def _trusted_key() -> Path | None:
    """Resolve the protected Program Files folder independently of process variables."""
    if os.name != "nt":
        return None
    buf = ctypes.create_unicode_buffer(260)
    try:
        # CSIDL_PROGRAM_FILES, current path. No user-writable fallback.
        if ctypes.WinDLL("shell32").SHGetFolderPathW(None, 0x26, None, 0, buf) != 0:
            return None
    except (AttributeError, OSError):
        return None
    directory = Path(buf.value)
    if not directory.is_absolute():
        return None
    return directory / "SmartAttendanceAI" / "university-ed25519.pub"


PUBLIC_KEY = _trusted_key()


@dataclass(frozen=True)
class OperatingPoint:
    threshold: float
    margin: float
    frames: int

    def __post_init__(self):
        for value in (self.threshold, self.margin):
            if type(value) not in (float, int) or not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError("Invalid operating point")
        if type(self.frames) is not int or not 2 <= self.frames <= 60:
            raise ValueError("Consecutive frames required")


@dataclass(frozen=True)
class Approval:
    reference: str
    point: OperatingPoint | None
    gallery_limit: int = 0


def authorize(directory: Path, operator: str, *, recognition=False) -> Approval:
    try:
        path = directory / "biometric-approval.json"
        if PUBLIC_KEY is None or path.stat().st_size > 65536:
            raise ValueError
        payload = path.read_bytes()
        key = Ed25519PublicKey.from_public_bytes(PUBLIC_KEY.read_bytes())
        key.verify(path.with_suffix(".json.sig").read_bytes(), payload)
        doc = json.loads(payload)
        now = datetime.now(UTC)
        if not (
            re.fullmatch(r"[A-Za-z0-9._-]{1,80}", doc["reference"])
            and doc["purpose"] == PURPOSE
            and doc["policy_version"] == POLICY_VERSION
            and doc["model_sha256"] == MODEL_HASH
            and doc["host"] == platform.node()
            and Path(doc["directory"]) == directory.resolve()
            and type(doc["administrators"]) is list
            and operator in doc["administrators"]
            and datetime.fromisoformat(doc["valid_from"])
            <= now
            < datetime.fromisoformat(doc["expires"])
            and doc["recognition" if recognition else "enrollment"] is True
        ):
            raise ValueError
    except Exception:
        raise ServiceError("bio_no_approval") from None
    if not recognition:
        return Approval(doc["reference"], None)
    try:
        evidence = doc["validation"]
        if (
            evidence["consented"] is not True
            or evidence["held_out"] is not True
            or not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", evidence["dataset_ref"])
            or evidence["model_sha256"] != MODEL_HASH
        ):
            raise ValueError
        for key in ("genuine_trials", "impostor_trials", "gallery_size"):
            if type(evidence[key]) is not int or evidence[key] < 1:
                raise ValueError
        for count, total in (
            ("false_accepts", "impostor_trials"),
            ("false_rejects", "genuine_trials"),
        ):
            if type(evidence[count]) is not int or not 0 <= evidence[count] < evidence[total]:
                raise ValueError
        point = OperatingPoint(**evidence["operating_point"])
        return Approval(doc["reference"], point, evidence["gallery_size"])
    except Exception:
        raise ServiceError("bio_no_validation") from None
