"""First-run setup and login. Password work runs outside the GUI thread."""

from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal, Slot
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ServiceError
from app.services.auth_service import AuthService
from app.ui.i18n import tr
from app.ui.icons import icon
from app.ui.widgets.common import Panel, label


class TaskSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)


class AuthTask(QRunnable):
    def __init__(self, operation: Callable) -> None:
        super().__init__()
        self.operation = operation
        self.signals = TaskSignals()

    @Slot()
    def run(self) -> None:
        try:
            result = self.operation()
        except ServiceError as error:
            self.signals.failed.emit(error.code)
        except (SQLAlchemyError, OSError):
            self.signals.failed.emit("storage_error")
        else:
            self.signals.finished.emit(result)
        finally:
            self.operation = None


class LoginWindow(QMainWindow):
    authenticated = Signal(object)

    def __init__(self, auth: AuthService, language: str = "en") -> None:
        super().__init__()
        self.auth, self.language = auth, language
        self.busy = False
        self.setWindowTitle("Smart Attendance AI")
        self.setWindowIcon(icon("privacy", "#81a7ff", 32))
        self.resize(780, 780)
        self.setMinimumSize(660, 680)
        self.build()

    def build(self) -> None:
        storage_error = False
        try:
            self.setup_mode = self.auth.needs_setup()
        except (SQLAlchemyError, OSError):
            self.setup_mode = False
            storage_error = True
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft
            if self.language == "ar"
            else Qt.LayoutDirection.LeftToRight
        )
        root = QWidget()
        body = QVBoxLayout(root)
        body.setContentsMargins(72, 36, 72, 36)
        body.addStretch()
        panel = Panel()
        panel.body.setContentsMargins(32, 28, 32, 28)
        panel.body.addWidget(label(tr("brand", self.language), "brand"))
        panel.body.addWidget(
            label(
                tr("setup_title" if self.setup_mode else "login_title", self.language),
                "section",
                True,
            )
        )
        panel.body.addWidget(
            label(
                tr("setup_help" if self.setup_mode else "login_help", self.language), "muted", True
            )
        )
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        form.setSpacing(8)
        self.inputs = {}
        fields = (
            ["username", "full_name", "password", "confirm_password"]
            if self.setup_mode
            else ["username", "password"]
        )
        for key in fields:
            widget = QLineEdit()
            widget.setObjectName(f"auth_{key}")
            widget.setAccessibleName(tr(key, self.language))
            widget.setMaxLength(128 if "password" in key else 64 if key == "username" else 160)
            if "password" in key:
                widget.setEchoMode(QLineEdit.EchoMode.Password)
            widget.returnPressed.connect(self.submit)
            form.addRow(tr(key, self.language), widget)
            self.inputs[key] = widget
        panel.body.addLayout(form)
        if self.setup_mode:
            panel.body.addWidget(label(tr("password_help", self.language), "muted", True))
        self.error = label("", "warning", True)
        if storage_error:
            self.error.setText(tr("storage_error", self.language))
        self.error.setObjectName("authError")
        panel.body.addWidget(self.error)
        self.submit_button = QPushButton(tr("setup" if self.setup_mode else "login", self.language))
        self.submit_button.setObjectName("authSubmit")
        self.submit_button.setProperty("role", "primary")
        self.submit_button.clicked.connect(self.submit)
        panel.body.addWidget(self.submit_button)
        self.language_combo = QComboBox()
        self.language_combo.addItem("English", "en")
        self.language_combo.addItem("العربية", "ar")
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.language))
        self.language_combo.currentIndexChanged.connect(self.switch_language)
        panel.body.addWidget(self.language_combo)
        body.addWidget(panel)
        body.addWidget(label(tr("phase_three", self.language), "muted"))
        body.addStretch()
        self.setCentralWidget(root)

    def switch_language(self) -> None:
        self.language = self.language_combo.currentData()
        self.build()

    def submit(self) -> None:
        if self.busy:
            return
        values = {key: widget.text() for key, widget in self.inputs.items()}
        if self.setup_mode and values["password"] != values["confirm_password"]:
            self.error.setText(tr("password_mismatch", self.language))
            return
        self.busy = True
        self.submit_button.setEnabled(False)
        self.language_combo.setEnabled(False)
        self.error.setText(tr("working", self.language))
        setup_mode = self.setup_mode

        def operation():
            if setup_mode:
                self.auth.setup_administrator(
                    values["username"], values["full_name"], values["password"]
                )
            return self.auth.login(values["username"], values["password"])

        self.task = AuthTask(operation)
        self.task.signals.finished.connect(self.success)
        self.task.signals.failed.connect(self.failed)
        QThreadPool.globalInstance().start(self.task)

    def success(self, handle) -> None:
        for widget in self.inputs.values():
            widget.clear()
        self.busy = False
        self.submit_button.setEnabled(True)
        self.language_combo.setEnabled(True)
        self.authenticated.emit(handle)

    def failed(self, code: str) -> None:
        self.busy = False
        for key, widget in self.inputs.items():
            if "password" in key:
                widget.clear()
        self.submit_button.setEnabled(True)
        self.language_combo.setEnabled(True)
        if code == "setup_completed":
            self.build()
        self.error.setText(tr(code, self.language))

    def closeEvent(self, event) -> None:
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)
