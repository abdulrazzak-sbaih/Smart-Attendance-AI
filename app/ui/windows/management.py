"""Reusable native tables backed by independently authorized domain services."""

from datetime import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ServiceError
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService, SessionHandle
from app.services.consent_service import POLICY_VERSION, PURPOSE, ConsentService
from app.services.course_service import CourseService
from app.services.department_service import DepartmentService
from app.services.enrollment_service import EnrollmentService
from app.services.lecture_service import LectureService
from app.services.student_service import StudentService
from app.services.user_service import UserService
from app.ui.dialogs.record_dialog import Field, RecordDialog
from app.ui.i18n import tr
from app.ui.widgets.common import label

SERVICES = {
    "users": UserService,
    "departments": DepartmentService,
    "students": StudentService,
    "courses": CourseService,
    "lectures": LectureService,
    "enrollments": EnrollmentService,
    "privacy": ConsentService,
    "audit": AuditService,
}
COLUMNS = {
    "users": ("username", "full_name", "role", "active"),
    "departments": ("name", "active"),
    "students": (
        "student_number",
        "full_name",
        "department",
        "academic_year",
        "status",
        "archived",
    ),
    "courses": ("code", "name", "department", "academic_year", "instructor", "active"),
    "lectures": (
        "id",
        "course",
        "instructor",
        "lecture_date",
        "start_time",
        "end_time",
        "classroom",
        "status",
    ),
    "enrollments": ("student_number", "student", "course", "active", "enrolled_at", "withdrawn_at"),
    "privacy": (
        "student_number",
        "status",
        "purpose",
        "policy_version",
        "recorded_at",
        "recorded_by",
    ),
    "audit": ("timestamp", "actor", "action", "entity_type", "entity_id"),
}
TRANSLATED = {
    "administrator",
    "instructor",
    "active",
    "inactive",
    "graduated",
    "scheduled",
    "completed",
    "cancelled",
    "granted",
    "refused",
    "withdrawn",
}


class ManagementPage(QWidget):
    failure = Signal(str)
    related_requested = Signal(str, int)

    def __init__(self, key: str, auth: AuthService, handle: SessionHandle, language: str) -> None:
        super().__init__()
        self.key, self.auth, self.handle, self.language = key, auth, handle, language
        self.service = SERVICES[key](auth, handle)
        self.admin = auth.current(handle).role == "administrator"
        self.records: list[dict] = []
        self.offset = 0
        self.setObjectName(f"{key}Page")
        body = QVBoxLayout(self)
        body.setContentsMargins(28, 24, 28, 24)
        body.setSpacing(16)
        header = QHBoxLayout()
        header.addWidget(label(tr(key, language), "title"), 1)
        self.count_label = label("", "badge")
        header.addWidget(self.count_label)
        body.addLayout(header)
        body.addWidget(
            label(
                tr(
                    "audit_hint"
                    if key == "audit"
                    else "manage_hint"
                    if self.admin
                    else "readonly_hint",
                    language,
                ),
                "muted",
                True,
            )
        )
        if key == "privacy":
            body.addWidget(label(tr("consent_explanation", language), "muted", True))
        toolbar = QGridLayout()
        self.actions = {}
        editable = self.admin or key == "lectures"
        if key != "audit" and editable:
            self._button(toolbar, "add", self.edit_record)
            if key not in {"enrollments", "privacy"}:
                self._button(toolbar, "edit", lambda: self.edit_record(True))
            if key == "users":
                self._button(toolbar, "revoke_sessions", self.remove_record)
            if key in {"students", "courses", "departments"}:
                self._button(toolbar, "delete", self.remove_record)
            if key == "lectures":
                self._button(toolbar, "cancel_lecture", self.remove_record)
            if key == "enrollments":
                self._button(toolbar, "remove_enrollment", self.remove_record)
            if key == "privacy":
                self._button(toolbar, "withdraw_consent", self.remove_record)
                self._button(toolbar, "eligibility", self.check_eligibility)
        self._button(toolbar, "details", self.details)
        if key in {"students", "courses"}:
            self._button(
                toolbar, "course_history" if key == "students" else "course_roster", self.related
            )
        self._button(toolbar, "refresh", self.reload)
        body.addLayout(toolbar)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("record_search", language))
        self.search.setObjectName("recordSearch")
        self.search.setAccessibleName(tr("record_search", language))
        self.search.textChanged.connect(self.filter_rows)
        filters.addWidget(self.search, 1)
        self.filters: dict[str, QComboBox] = {}
        filter_keys = {
            "students": ("department", "academic_year"),
            "courses": ("department", "academic_year"),
            "lectures": ("course", "status"),
            "enrollments": ("course", "student_number"),
            "privacy": ("student_number", "status"),
        }.get(key, ())
        for field in filter_keys:
            combo = QComboBox()
            combo.setObjectName(f"filter_{field}")
            combo.setAccessibleName(tr(field, language))
            combo.currentIndexChanged.connect(self.filter_rows)
            self.filters[field] = combo
            filters.addWidget(combo)
        self.archived_toggle = QCheckBox(tr("archived", language))
        if key == "students":
            self.archived_toggle.stateChanged.connect(self.filter_rows)
            filters.addWidget(self.archived_toggle)
        body.addLayout(filters)
        self.message = label("", "warning", True)
        body.addWidget(self.message)
        self.table = QTableWidget(0, len(COLUMNS[key]))
        self.table.setObjectName("recordsTable")
        self.table.setHorizontalHeaderLabels([tr(k, language) for k in COLUMNS[key]])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMinimumHeight(350)
        self.table.itemDoubleClicked.connect(lambda _item: self.details())
        body.addWidget(self.table, 1)
        if key == "audit":
            paging = QHBoxLayout()
            self._button(paging, "previous", lambda: self.turn_page(-1))
            self._button(paging, "next", lambda: self.turn_page(1))
            paging.addStretch()
            body.addLayout(paging)

    def _button(self, layout, key: str, action) -> None:
        button = QPushButton(tr(key, self.language))
        button.setObjectName(f"action_{key}")
        button.clicked.connect(lambda checked=False: self.safe(action))
        if isinstance(layout, QGridLayout):
            position = layout.count()
            layout.addWidget(button, position // 3, position % 3)
        else:
            layout.addWidget(button)
        self.actions[key] = button

    def safe(self, operation) -> None:
        try:
            operation()
        except ServiceError as error:
            self.message.setText(tr(error.code, self.language))
            self.failure.emit(error.code)
        except (SQLAlchemyError, OSError):
            self.message.setText(tr("storage_error", self.language))

    def reload(self) -> None:
        if self.key == "students":
            records = self.service.list(include_archived=True)
        elif self.key == "audit":
            records = self.service.list(offset=self.offset)
        else:
            records = self.service.list()
        self.records = records
        for field, combo in self.filters.items():
            previous = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem(f"{tr(field, self.language)} · {tr('all', self.language)}", None)
            for value in sorted({r[field] for r in records}, key=str):
                combo.addItem(self.display(value), value)
            match = combo.findData(previous)
            combo.setCurrentIndex(max(0, match))
            combo.blockSignals(False)
        self.filter_rows()

    def display(self, value: object) -> str:
        if value is None:
            return "—"
        if isinstance(value, bool):
            return tr("active" if value else "inactive", self.language)
        if isinstance(value, str) and value in TRANSLATED:
            return tr(value, self.language)
        if value == PURPOSE:
            return tr("attendance_purpose", self.language)
        if hasattr(value, "isoformat"):
            return value.isoformat().replace("T", " ")[:19]
        return str(value)

    def filter_rows(self) -> None:
        query = self.search.text().strip().casefold()
        rows = [
            r
            for r in self.records
            if (not query or query in " ".join(str(v) for v in r.values()).casefold())
            and all(
                combo.currentData() is None or r[field] == combo.currentData()
                for field, combo in self.filters.items()
            )
            and (self.key != "students" or self.archived_toggle.isChecked() or not r["archived"])
        ]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            for column, key in enumerate(COLUMNS[self.key]):
                value = row[key]
                if key == "archived":
                    text = tr("archived", self.language) if value else "—"
                else:
                    text = self.display(value)
                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, row["id"])
                self.table.setItem(index, column, item)
        self.table.setSortingEnabled(True)
        self.count_label.setText(str(len(rows)))
        self.message.setText("" if rows else tr("empty_records", self.language))

    def selected(self) -> dict:
        # Recheck the session even for cached detail views.
        self.auth.current(self.handle)
        row = self.table.currentRow()
        if row < 0:
            raise ServiceError("select_record")
        identifier = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        # Resolve from a newly authorized query: assignments can change while a
        # table is open in another process. Cached rows never grant access.
        if self.key == "students":
            return self.service.details(identifier)
        records = (
            self.service.list(offset=self.offset) if self.key == "audit" else self.service.list()
        )
        row = next((r for r in records if r["id"] == identifier), None)
        if row is None:
            raise ServiceError("permission_denied")
        return row

    def choices(self, key: str) -> tuple:
        service = SERVICES[key](self.auth, self.handle)
        rows = service.list()
        if key == "users":
            rows = [r for r in rows if r["role"] == "instructor"]
        titles = {
            "users": "full_name",
            "departments": "name",
            "courses": "code",
            "students": "full_name",
        }
        return tuple(
            (r["id"], f"{r[titles[key]]} · {r.get('student_number', r['id'])}") for r in rows
        )

    def make_dialog(self, editing: bool = False) -> RecordDialog:
        values = self.selected() if editing else {}
        identifier = values.get("id")
        f = Field
        lang = self.language

        def choice(key, items):
            return f(key, "choice", tuple((item, tr(item, lang)) for item in items))

        fields = []
        explanation = ""
        if self.key == "users":
            fields = [
                f("username", maximum=64),
                f("full_name"),
                choice("role", ("instructor", "administrator")),
                f("active", "bool", default=True),
            ]
            if not editing:
                fields += [f("password", "password", maximum=128)]
            explanation = tr("password_help", lang)
        elif self.key == "departments":
            fields = [f("name"), f("active", "bool", default=True)]
        elif self.key == "students":
            fields = [
                f("student_number", maximum=40),
                f("full_name"),
                f("email", maximum=254),
                f("department_id", "choice", self.choices("departments")),
                f("academic_year", "int", default=1),
                choice("status", ("active", "inactive", "graduated")),
            ]
        elif self.key == "courses":
            fields = [
                f("code", maximum=40),
                f("name"),
                f("department_id", "choice", self.choices("departments")),
                f("academic_year", "int", default=1),
                f("instructor_id", "choice", ((None, "—"),) + self.choices("users")),
                f("active", "bool", default=True),
                f("description", "multiline", maximum=2000),
            ]
        elif self.key == "lectures":
            principal = self.auth.current(self.handle)
            instructors = (
                self.choices("users") if self.admin else ((principal.id, principal.full_name),)
            )
            fields = [
                f("course_id", "choice", self.choices("courses")),
                f("instructor_id", "choice", instructors),
                f("lecture_date", "date"),
                f("start_time", "time", default=time(9)),
                f("end_time", "time", default=time(10)),
                f("classroom", maximum=80),
                choice("status", ("scheduled", "completed", "cancelled")),
            ]
        elif self.key == "enrollments":
            fields = [
                f("student_id", "choice", self.choices("students")),
                f("course_id", "choice", self.choices("courses")),
            ]
        elif self.key == "privacy":
            fields = [
                f("student_id", "choice", self.choices("students")),
                choice("status", ("refused", "granted")),
                f("purpose", "choice", ((PURPOSE, tr("attendance_purpose", lang)),)),
                f("policy_version", default=POLICY_VERSION, maximum=40),
                f("explicit", "bool", default=False),
                f("notes", "multiline", maximum=1000),
            ]
            explanation = tr("consent_explanation", lang)

        def submit(data: dict) -> None:
            if self.key == "enrollments":
                self.service.enroll(**data)
            elif self.key == "privacy":
                self.service.record(**data)
            else:
                self.service.save(**data, identifier=identifier)

        return RecordDialog(
            tr("edit" if editing else "add", lang) + " · " + tr(self.key, lang),
            fields,
            lang,
            submit,
            values,
            explanation,
            self,
        )

    def edit_record(self, editing: bool = False) -> None:
        dialog = self.make_dialog(editing)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.reload()
            self.message.setText(tr("record_saved", self.language))

    def remove_record(self) -> None:
        row = self.selected()
        answer = QMessageBox.question(
            self,
            tr("confirm_title", self.language),
            tr("confirm_revoke" if self.key == "users" else "confirm_delete", self.language),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        if self.key == "users":
            self.service.revoke_sessions(row["id"])
        elif self.key == "students":
            self.service.delete(row["id"], confirmed=True)
        elif self.key == "lectures":
            self.service.cancel(row["id"])
        elif self.key == "enrollments":
            self.service.remove(row["id"])
        elif self.key == "privacy":
            self.service.record(row["student_id"], "withdrawn", purpose=row["purpose"])
        else:
            self.service.delete(row["id"])
        self.reload()

    def details(self) -> None:
        row = self.selected()
        if self.key == "students":
            row = self.service.details(row["id"])
        self.show_details(row)

    def show_details(self, row: dict) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("details", self.language))
        dialog.resize(620, 600)
        body = QVBoxLayout(dialog)
        content = QWidget()
        fields = QVBoxLayout(content)
        for key, value in row.items():
            fields.addWidget(label(tr(key, self.language), "muted"))
            fields.addWidget(label(self.display(value), wrap=True))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        body.addWidget(scroll)
        button = QPushButton(tr("close", self.language))
        button.clicked.connect(dialog.accept)
        body.addWidget(button)
        dialog.exec()

    def check_eligibility(self) -> None:
        row = self.selected()
        result = self.service.eligibility(
            row["student_id"], purpose=row["purpose"], policy_version=row["policy_version"]
        )
        decision = "consent_valid" if result.valid_consent else "consent_invalid"
        message = tr(decision, self.language)
        if result.valid_consent:
            message += "  " + tr(result.reason, self.language)
        self.message.setText(message)

    def turn_page(self, change: int) -> None:
        self.offset = max(0, self.offset + change * 500)
        self.reload()

    def related(self) -> None:
        self.related_requested.emit(self.key, self.selected()["id"])

    def filter_related(self, source: str, identifier: int) -> None:
        self.search.clear()
        for combo in self.filters.values():
            combo.setCurrentIndex(0)
        rows = [
            r
            for r in self.records
            if r["student_id" if source == "students" else "course_id"] == identifier
        ]
        field = "student_number" if source == "students" else "course"
        combo = self.filters[field]
        if rows:
            combo.setCurrentIndex(combo.findData(rows[0][field]))
        else:
            self.search.setText("NO-MATCH-" + str(identifier))
