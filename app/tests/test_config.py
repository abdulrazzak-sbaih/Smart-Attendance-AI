from pathlib import Path

import pytest

from app.core.config import PROJECT_ROOT, AppConfig, load_config


def test_environment_overrides_dotenv_without_mutation(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SMART_ATTENDANCE_LANGUAGE=ar\nSMART_ATTENDANCE_DEMO_MODE=true\n")
    environment = {"SMART_ATTENDANCE_LANGUAGE": "en", "LOCALAPPDATA": str(tmp_path)}
    config = load_config(env_file, environment)
    assert config.language == "en"
    assert config.demo_mode is True
    assert config.data_dir == tmp_path / "SmartAttendanceAI"
    assert "SMART_ATTENDANCE_DEMO_MODE" not in environment


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("SMART_ATTENDANCE_LANGUAGE", "fr"),
        ("SMART_ATTENDANCE_DEMO_MODE", "maybe"),
        ("SMART_ATTENDANCE_LOG_LEVEL", "verbose"),
    ],
)
def test_invalid_configuration_is_rejected(tmp_path, key, value):
    with pytest.raises(ValueError):
        load_config(tmp_path / "missing.env", {key: value})


def test_relative_data_directory_is_project_relative(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(tmp_path / "missing.env", {"SMART_ATTENDANCE_DATA_DIR": ".local"})
    assert config.data_dir == PROJECT_ROOT / ".local"


def test_default_is_empty_and_directories_are_created(tmp_path):
    config = AppConfig(tmp_path / "new")
    config.prepare_directories()
    assert config.demo_mode is False
    assert config.log_dir.is_dir()
    assert config.export_dir.is_dir()
    assert not config.database_path.exists()


def test_config_requires_absolute_path():
    with pytest.raises(ValueError):
        AppConfig(Path("relative"))
