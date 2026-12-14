"""Composition root for native pages. Business services are explicitly injected."""

import logging
from dataclasses import replace

from PySide6.QtCore import QFile, QIODevice, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.camera.controller import CameraController
from app.core.config import PROJECT_ROOT, AppConfig
from app.core.errors import AccessDenied, ServiceError, SessionExpired
from app.core.logger import LOGGER_NAME
from app.database.connection import Database
from app.services.auth_service import AuthService, SessionHandle
from app.services.dashboard_service import DashboardService
from app.services.settings_service import Preferences, SettingsService
from app.services.university_dashboard_service import UniversityDashboardService
from app.ui.dialogs.record_dialog import Field, RecordDialog
from app.ui.i18n import tr
from app.ui.icons import icon
from app.ui.widgets.common import label
from app.ui.windows.attendance import AttendancePage
from app.ui.windows.camera import CameraPage
from app.ui.windows.dashboard import DashboardPage
from app.ui.windows.management import SERVICES, ManagementPage
from app.ui.windows.planned import PlannedPage
from app.ui.windows.reports import ReportsPage
from app.ui.windows.settings import SettingsPage

PAGES = (
    ("dashboard", 1),
    ("students", 2),
    ("departments", 2),
    ("courses", 2),
    ("lectures", 2),
    ("enrollments", 2),
    ("users", 2),
    ("live", 3),
    ("records", 6),
    ("reports", 6),
    ("settings", 1),
    ("privacy", 2),
    ("audit", 2),
)


class MainWindow(QMainWindow):
    logout_requested = Signal()

    def __init__(
        self,
        config: AppConfig,
        database: Database,
        settings: SettingsService,
        preview_override: bool = False,
        auth: AuthService | None = None,
        handle: SessionHandle | None = None,
    ) -> None:
        super().__init__()
        if auth is None or handle is None:
            raise SessionExpired()
        self.auth, self.handle = auth, handle
        self.principal = auth.current(handle)
        self.settings_service = settings
        self.settings_service.auth, self.settings_service.handle = auth, handle
        self.config = config
        self.database = database
        self.settings_service = settings
        self.dashboard_service = DashboardService()
        self.preferences = settings.load()
        if preview_override:
            self.preferences = replace(self.preferences, demo_mode=True)
        self.active_page = "dashboard"
        self.logger = logging.getLogger(LOGGER_NAME)
        self.setWindowTitle("Smart Attendance AI · Windows Desktop")
        self.setWindowIcon(icon("privacy", "#6796ff", 32))
        self.setMinimumSize(960, 640)
        self.resize(1440, 960)
        self.camera_controller = CameraController(auth, handle, self)
        self._camera_exit = None
        self.camera_controller.closed.connect(self._camera_closed)
        self._build_shell()
        self.session_timer = QTimer(self)
        self.session_timer.setInterval(5000)
        self.session_timer.timeout.connect(self.check_session)
        self.session_timer.start()

    def _build_shell(self) -> None:
        self.camera_controller.stop_camera()
        self.principal = self.auth.current(self.handle)
        self.available_pages = tuple(
            (key, phase)
            for key, phase in PAGES
            if self.principal.role == "administrator"
            or key
            in {
                "dashboard",
                "students",
                "courses",
                "lectures",
                "enrollments",
                "live",
                "records",
                "reports",
            }
        )
        if self.active_page not in dict(self.available_pages):
            self.active_page = "dashboard"
        language = self.preferences.language
        direction = (
            Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
        )
        QApplication.setLayoutDirection(direction)
        self.setLayoutDirection(direction)
        resource = QFile(str(PROJECT_ROOT / "app/ui/resources/main_window.ui"))
        if not resource.open(QIODevice.OpenModeFlag.ReadOnly):
            raise OSError("Cannot load the desktop layout resource.")
        try:
            loader = QUiLoader()
            # Load without a QMainWindow parent: Qt otherwise auto-adopts the
            # resource as its central widget before the old shell is detached.
            shell = loader.load(resource)
            if shell is None:
                raise RuntimeError("Invalid desktop layout resource.")
        finally:
            resource.close()
        previous_shell = self.takeCentralWidget()
        if previous_shell is not None:
            previous_shell.setParent(None)
            previous_shell.deleteLater()
        self.setCentralWidget(shell)
        sidebar = shell.findChild(QVBoxLayout, "sidebarLayout")
        brand_row = QHBoxLayout()
        brand_icon = label("")
        brand_icon.setPixmap(icon("privacy", "#81a7ff", 28).pixmap(28, 28))
        brand_row.addWidget(brand_icon)
        brand_row.addWidget(label(tr("brand", language), "brand"), 1)
        sidebar.addLayout(brand_row)
        sidebar.addWidget(label(tr("brand_sub", language), "eyebrow"))
        sidebar.addSpacing(26)
        sidebar.addWidget(label(tr("workspace", language), "eyebrow"))
        sidebar.addSpacing(6)
        self.nav_buttons: dict[str, QPushButton] = {}
        nav_scroll = QScrollArea()
        nav_scroll.setWidgetResizable(True)
        nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        nav_content = QWidget()
        navigation = QVBoxLayout(nav_content)
        navigation.setContentsMargins(0, 0, 0, 0)
        navigation.setSpacing(3)
        for key, phase in self.available_pages:
            if key == "settings":
                navigation.addSpacing(10)
            button = QPushButton(tr(key, language).replace("&", "&&"))
            button.setObjectName(f"nav_{key}")
            button.setProperty("role", "nav")
            button.setProperty("rtl", language == "ar")
            button.setCheckable(True)
            button.setIcon(icon(key))
            button.setIconSize(QSize(19, 19))
            if phase > 6:
                button.setToolTip(tr("planned", language, phase=phase))
            button.clicked.connect(lambda checked=False, name=key: self.navigate(name))
            navigation.addWidget(button)
            self.nav_buttons[key] = button
        navigation.addStretch()
        nav_scroll.setWidget(nav_content)
        sidebar.addWidget(nav_scroll, 1)
        sidebar.addWidget(label(tr("local_first", language), "eyebrow"))
        sidebar.addWidget(label(tr("local_detail", language), "muted"))
        sidebar.addSpacing(8)
        sidebar.addWidget(label(tr("phase_six", language), "badge"))

        topbar = shell.findChild(QHBoxLayout, "topbarLayout")
        topbar.addWidget(label(tr("desktop", language), "muted", True), 1)
        self.database_label = label(tr("database_ready", language), "success")
        topbar.addWidget(self.database_label)
        language_button = QPushButton("English" if language == "ar" else "العربية")
        language_button.setObjectName("languageButton")
        language_button.setAccessibleName(
            "Switch to English" if language == "ar" else "التبديل إلى العربية"
        )
        language_button.clicked.connect(
            lambda: self.save_preferences(
                replace(self.preferences, language="en" if language == "ar" else "ar")
            )
        )
        topbar.addWidget(language_button)
        account = QPushButton(tr(self.principal.role, language))
        account.setToolTip(self.principal.full_name + " · " + self.principal.username)
        account.setObjectName("accountMenu")
        menu = QMenu(account)
        menu.addAction(tr("change_password", language), self.change_password)
        menu.addAction(tr("logout", language), self.request_logout)
        account.setMenu(menu)
        topbar.addWidget(account)
        self.notice = label("", wrap=True)
        self.notice.setObjectName("notification")
        self.notice.hide()
        shell.findChild(QVBoxLayout, "workspaceLayout").insertWidget(1, self.notice)

        self.stack = shell.findChild(QStackedWidget, "pageStack")
        self.pages: dict[str, QWidget] = {}
        for key, phase in self.available_pages:
            if key == "dashboard":
                page = DashboardPage(
                    self.dashboard_service.snapshot(True)
                    if self.preferences.demo_mode
                    else UniversityDashboardService(self.auth, self.handle).snapshot(),
                    language,
                )
                page.preview_requested.connect(
                    lambda enabled: self.save_preferences(
                        replace(self.preferences, demo_mode=enabled)
                    )
                )
                page.refresh_requested.connect(self.refresh)
            elif key == "records":
                page = AttendancePage(self.auth, self.handle, language)
                page.failure.connect(self.service_failure)
            elif key == "reports":
                page = ReportsPage(self.auth, self.handle, language, self.config.export_dir)
                page.failure.connect(self.service_failure)
            elif key == "live":
                page = CameraPage(
                    self.camera_controller, language, admin=self.principal.role == "administrator"
                )
                page.biometric.roster.connect(lambda: self.navigate("enrollments"))
                page.failure.connect(self.service_failure)
            elif key == "settings":
                page = SettingsPage(self.config, self.preferences)
                page.save_requested.connect(self.save_preferences)
            elif key in SERVICES:
                page = ManagementPage(key, self.auth, self.handle, language)
                page.failure.connect(self.service_failure)
                page.related_requested.connect(self.show_enrollments)
            else:
                page = PlannedPage(key, phase, language)
                page.dashboard_requested.connect(lambda: self.navigate("dashboard"))
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages[key] = page
        self.navigate(self.active_page)
        if self.isVisible():
            shell.show()

    def navigate(self, key: str) -> None:
        try:
            self.auth.current(self.handle)
            if key not in dict(self.available_pages):
                raise AccessDenied("permission_denied")
            page = self.pages[key]
            if isinstance(page, (ManagementPage, AttendancePage, ReportsPage)):
                page.reload()
        except ServiceError as error:
            self.service_failure(error.code)
            return
        except (SQLAlchemyError, OSError):
            self.notify("storage_error", error=True)
            return
        self.active_page = key
        self.stack.setCurrentIndex([page[0] for page in self.available_pages].index(key))
        for name, button in self.nav_buttons.items():
            button.setChecked(name == key)

    def notify(self, key: str, error: bool = False) -> None:
        self.notice.setText(tr(key, self.preferences.language))
        self.notice.setStyleSheet(
            "padding: 12px 28px; background: #3d232d; color: #ffc1c8;"
            if error
            else "padding: 12px 28px; background: #12382f; color: #8ce4c5;"
        )
        self.notice.setAccessibleName(self.notice.text())
        self.notice.show()

    def save_preferences(self, preferences: Preferences) -> None:
        try:
            principal = self.auth.current(self.handle)
            if principal.role == "administrator":
                self.settings_service.save(preferences)
            # Instructors may change their current display language/preview only;
            # global application settings remain administrator-only.
        except ServiceError as error:
            self.service_failure(error.code)
            return
        except (SQLAlchemyError, OSError) as error:
            self.logger.error("Preferences save failed (%s)", type(error).__name__)
            self.notify("save_error", error=True)
            return
        self.preferences = preferences
        self._build_shell()
        self.notify("saved" if principal.role == "administrator" else "display_updated")
        self.logger.info("Display preferences updated")

    def refresh(self) -> None:
        try:
            self.auth.current(self.handle)
            if not self.database.is_available():
                raise OSError("Local database unavailable")
        except ServiceError as error:
            self.service_failure(error.code)
            return
        except (SQLAlchemyError, OSError) as error:
            self.logger.error("Workspace refresh failed (%s)", type(error).__name__)
            self.database_label.setText(tr("database_error", self.preferences.language))
            self.notify("refresh_error", error=True)
            return
        self._build_shell()
        self.notify("refreshed")

    def closeEvent(self, event: QCloseEvent) -> None:
        self.session_timer.stop()
        if self.camera_controller.running:
            event.ignore()
            self._camera_exit = "close"
            self.camera_controller.shutdown()
            return
        try:
            self.auth.logout(self.handle)
        except (SQLAlchemyError, OSError):
            self.logger.error("Could not persist logout audit event")
        super().closeEvent(event)

    def service_failure(self, code: str) -> None:
        if code == "session_expired":
            self.request_logout()
        else:
            self.notify(code, error=True)

    def check_session(self) -> None:
        try:
            if not self.auth.is_valid(self.handle):
                self.request_logout()
        except (SQLAlchemyError, OSError):
            # Fail closed if we cannot verify account activation/version.
            self.request_logout()

    def request_logout(self) -> None:
        self.session_timer.stop()
        for dialog in self.findChildren(QDialog):
            dialog.reject()
        try:
            self.auth.logout(self.handle)
        except (SQLAlchemyError, OSError):
            self.logger.error("Could not persist logout audit event")
        self.hide()
        if self.camera_controller.running:
            self._camera_exit = "logout"
            self.camera_controller.shutdown()
        else:
            self.logout_requested.emit()

    def _camera_closed(self) -> None:
        action, self._camera_exit = self._camera_exit, None
        if action == "logout":
            self.logout_requested.emit()
        elif action == "close":
            self.close()

    def change_password(self) -> None:
        def submit(values: dict) -> None:
            if values["new_password"] != values["confirm_password"]:
                raise ServiceError("password_mismatch")
            self.auth.change_password(self.handle, values["old_password"], values["new_password"])

        dialog = RecordDialog(
            tr("change_password", self.preferences.language),
            [
                Field(key, "password", maximum=128)
                for key in ("old_password", "new_password", "confirm_password")
            ],
            self.preferences.language,
            submit,
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.request_logout()

    def show_enrollments(self, source: str, identifier: int) -> None:
        self.navigate("enrollments")
        self.pages["enrollments"].filter_related(source, identifier)
