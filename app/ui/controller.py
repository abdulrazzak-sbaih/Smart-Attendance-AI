"""Own login/workspace transitions without recreating the database or application."""

from dataclasses import replace

from PySide6.QtCore import QObject
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import AppConfig
from app.core.errors import ServiceError
from app.database.connection import Database
from app.services.auth_service import AuthService, SessionHandle
from app.services.settings_service import Preferences, SettingsService
from app.ui.windows.login import LoginWindow
from app.ui.windows.main_window import MainWindow


class DesktopController(QObject):
    def __init__(
        self,
        config: AppConfig,
        database: Database,
        auth: AuthService,
        preview_override: bool = False,
    ) -> None:
        super().__init__()
        self.config, self.database, self.auth = config, database, auth
        self.defaults = Preferences(config.language, config.demo_mode)
        self.language = SettingsService(database, self.defaults).load().language
        self.preview_override = preview_override
        self.workspace = None
        self.login_window = None

    def show_login(self) -> None:
        old = self.workspace
        if old:
            self.language = old.preferences.language
        self.login_window = LoginWindow(self.auth, self.language)
        self.login_window.authenticated.connect(self.open_workspace)
        self.login_window.show()
        self.workspace = None
        if old:
            old.close()
            old.deleteLater()

    def open_workspace(self, handle: SessionHandle) -> None:
        self.language = self.login_window.language
        settings = SettingsService(self.database, self.defaults, self.auth, handle)
        try:
            self.workspace = MainWindow(
                self.config,
                self.database,
                settings,
                preview_override=self.preview_override,
                auth=self.auth,
                handle=handle,
            )
        except (ServiceError, SQLAlchemyError, OSError) as error:
            try:
                self.auth.logout(handle)
            except (SQLAlchemyError, OSError):
                pass  # The in-memory handle is revoked before the audit write.
            self.login_window.failed(
                error.code if isinstance(error, ServiceError) else "storage_error"
            )
            return
        if self.workspace.preferences.language != self.language:
            self.workspace.preferences = replace(self.workspace.preferences, language=self.language)
            self.workspace._build_shell()
        self.workspace.logout_requested.connect(self.show_login)
        self.workspace.show()
        self.login_window.hide()
        self.login_window.deleteLater()
        self.login_window = None

    def close(self) -> None:
        if self.workspace:
            self.workspace.close()
        if self.login_window:
            self.login_window.close()
