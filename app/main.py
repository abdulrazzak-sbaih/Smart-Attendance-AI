"""Application lifecycle. Camera/detection start only on request; no external services."""

import argparse
import logging
import os
import sys
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.config import PROJECT_ROOT, load_config
from app.core.logger import LOGGER_NAME, configure_logging
from app.database.connection import Database
from app.services.auth_service import AuthService
from app.ui.controller import DesktopController


def apply_theme(application: QApplication) -> None:
    # Qt's offscreen plugin does not enumerate Windows system fonts. Load installed
    # fonts for representative headless QA; no font files are copied or distributed.
    if os.name == "nt" and application.platformName() == "offscreen":
        font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        for family, filename in (("Segoe UI", "segoeui.ttf"), ("Tahoma", "tahoma.ttf")):
            if family not in QFontDatabase.families():
                QFontDatabase.addApplicationFont(str(font_dir / filename))
    application.setStyle("Fusion")
    application.setFont(QFont("Segoe UI", 10))
    application.setStyleSheet(
        (PROJECT_ROOT / "app/ui/resources/theme.qss").read_text(encoding="utf-8")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smart Attendance AI native desktop")
    parser.add_argument(
        "--data-dir", type=Path, help="Override the local application data directory"
    )
    parser.add_argument("--demo", action="store_true", help="Open a synthetic dashboard preview")
    parser.add_argument(
        "--smoke-test", action="store_true", help="Open, process events, then close"
    )
    args = parser.parse_args(argv)
    application = QApplication([sys.argv[0]])
    application.setApplicationName("Smart Attendance AI")
    application.setOrganizationName("SmartAttendanceAI")
    application.setApplicationVersion("0.6.0")
    database = None
    try:
        config = load_config()
        if args.data_dir:
            config = replace(config, data_dir=args.data_dir.expanduser().resolve())
        config.prepare_directories()
        logger = configure_logging(config.log_dir, config.log_level)
        apply_theme(application)
        database = Database(config.database_path)
        database.migrate()
        if not database.is_available():
            raise OSError("Database is not ready")
        auth = AuthService(database)
        controller = DesktopController(config, database, auth, preview_override=args.demo)
        controller.show_login()
        logger.info("Desktop application started; schema ready; no camera or AI active")
    except Exception as error:
        logging.getLogger(LOGGER_NAME).error("Startup failed (%s)", type(error).__name__)
        if database is not None:
            database.close()
        message = (
            "Smart Attendance AI could not start. Check configuration, dependencies, "
            "disk space and data-directory permissions. No data was reset."
        )
        if args.smoke_test:
            print(f"{message} Error type: {type(error).__name__}", file=sys.stderr)
        else:
            QMessageBox.critical(None, "Startup error", message)
        return 1

    def cleanup() -> None:
        database.close()
        logger.info("Desktop application closed")

    application.aboutToQuit.connect(cleanup)
    if args.smoke_test:
        QTimer.singleShot(800, controller.close)
    return application.exec()
