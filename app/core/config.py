"""Validated startup configuration; never stores credentials or biometric data."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppConfig:
    data_dir: Path
    log_level: str = "INFO"
    language: str = "en"
    demo_mode: bool = False

    def __post_init__(self) -> None:
        if self.language not in {"en", "ar"}:
            raise ValueError("SMART_ATTENDANCE_LANGUAGE must be en or ar.")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("SMART_ATTENDANCE_LOG_LEVEL is invalid.")
        if not self.data_dir.is_absolute():
            raise ValueError("The application data directory must be absolute.")

    @property
    def database_path(self) -> Path:
        return self.data_dir / "attendance.db"

    @property
    def log_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def export_dir(self) -> Path:
        return self.data_dir / "exports"

    def prepare_directories(self) -> None:
        for directory in (self.data_dir, self.log_dir, self.export_dir):
            directory.mkdir(parents=True, exist_ok=True)


def load_config(
    env_file: Path | None = None, environ: Mapping[str, str] | None = None
) -> AppConfig:
    """Read project .env, then environment overrides, without mutating os.environ."""
    environment = os.environ if environ is None else environ
    values = {**dotenv_values(env_file or PROJECT_ROOT / ".env"), **environment}
    local_root = environment.get("LOCALAPPDATA")
    default_dir = (
        Path(local_root) / "SmartAttendanceAI"
        if local_root
        else Path.home() / ".local" / "share" / "SmartAttendanceAI"
    )
    raw_dir = values.get("SMART_ATTENDANCE_DATA_DIR")
    data_dir = Path(raw_dir).expanduser() if raw_dir else default_dir
    if not data_dir.is_absolute():
        data_dir = PROJECT_ROOT / data_dir
    raw_demo = (values.get("SMART_ATTENDANCE_DEMO_MODE") or "false").strip().lower()
    if raw_demo not in {"true", "false"}:
        raise ValueError("SMART_ATTENDANCE_DEMO_MODE must be true or false.")
    return AppConfig(
        data_dir=data_dir.resolve(),
        log_level=(values.get("SMART_ATTENDANCE_LOG_LEVEL") or "INFO").strip().upper(),
        language=(values.get("SMART_ATTENDANCE_LANGUAGE") or "en").strip().lower(),
        demo_mode=raw_demo == "true",
    )
