import os
import subprocess
import sys

from app.core.config import PROJECT_ROOT


def launch_smoke(data_dir, *arguments):
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen", SMART_ATTENDANCE_LANGUAGE="en")
    environment["SMART_ATTENDANCE_DEMO_MODE"] = "false"
    environment["SMART_ATTENDANCE_LOG_LEVEL"] = "INFO"
    return subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "main.py"),
            "--data-dir",
            str(data_dir),
            "--smoke-test",
            *arguments,
        ],
        cwd=data_dir.parent,
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
    )


def test_application_starts_and_restarts_from_another_working_directory(tmp_path):
    data_dir = tmp_path / "workspace"
    first = launch_smoke(data_dir)
    assert first.returncode == 0, first.stderr
    second = launch_smoke(data_dir, "--demo")
    assert second.returncode == 0, second.stderr
    assert (data_dir / "attendance.db").exists()
    log = (data_dir / "logs/application.log").read_text(encoding="utf-8")
    assert log.count("Desktop application started") == 2
    assert log.count("Desktop application closed") == 2


def test_startup_failure_returns_nonzero_without_resetting_data(tmp_path):
    invalid_directory = tmp_path / "keep-me.txt"
    invalid_directory.write_text("preserve this file", encoding="utf-8")
    result = launch_smoke(invalid_directory)
    assert result.returncode == 1
    assert "could not start" in result.stderr
    assert invalid_directory.read_text(encoding="utf-8") == "preserve this file"
