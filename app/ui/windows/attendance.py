"""Lecture roster and staff review, independent of the camera subsystem."""

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.attendance_labels import REPORT_LABELS
from app.core.errors import ServiceError
from app.services.attendance_service import STATES, AttendanceService
from app.ui.dialogs.record_dialog import Field, RecordDialog
from app.ui.i18n import tr
from app.ui.widgets.common import Panel, label

COLORS = {
    "present": "#57d4b0",
    "confirmed": "#57d4b0",
    "corrected": "#8cb5ff",
    "late": "#f9c877",
    "pending": "#f9c877",
    "absent": "#ff919d",
    "rejected": "#ff919d",
    "excused": "#8cb5ff",
    "voided": "#a4afc3",
    "unmarked": "#a4afc3",
}


def lecture_text(item):
    return (
        f"{item['course']}   ·   {item['date']}   ·   {item['start']:%H:%M} "
        f"– {item['end']:%H:%M}   ·   {item['room']}   ·   #{item['id']}"
    )


class RegisterPage(QWidget):
    failure = Signal(str)

    def __init__(self, auth, handle, language, title):
        super().__init__()
        self.language = language
        self.service = AttendanceService(auth, handle)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(26, 22, 26, 22)
        self.body.setSpacing(14)
        self.heading = QHBoxLayout()
        self.heading.addWidget(label(self.t(title), "title"), 1)
        self.body.addLayout(self.heading)
        self.message = label("", "warning", True)
        self.message.hide()
        self.table = QTableWidget()
        self.table.setAccessibleName(self.t(title))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.horizontalHeader().setMinimumSectionSize(82)
        self.table.setMinimumHeight(228)
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def t(self, key, **kwargs):
        return tr(key, self.language, **kwargs)

    def word(self, value):
        if not value:
            return "—"
        return self.t(("att_col_" if value in REPORT_LABELS else "att_") + value)

    def combo(self, key):
        box = QComboBox()
        box.setAccessibleName(self.t(key))
        box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(7)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        return box

    def button(self, key, fn, primary=False):
        b = QPushButton(self.t(key).replace("&", "&&"))
        b.setObjectName(key)
        if primary:
            b.setProperty("role", "primary")
        b.clicked.connect(lambda: self.run(fn))
        return b

    def notice(self, message, error=False):
        self.message.setStyleSheet("color: #ffadb6;" if error else "color: #57d4b0;")
        self.message.setText(message)
        self.message.setVisible(bool(message))

    def run(self, fn):
        self.notice("")
        try:
            fn()
        except ServiceError as err:
            self.notice(self.t(err.code), True)
            if err.code in {"session_expired", "permission_denied", "not_found"}:
                self.table.setRowCount(0)
                self.failure.emit(err.code)
        except (OSError, SQLAlchemyError):
            self.notice(self.t("storage_error"), True)

    def display(self, key, value):
        if value is None:
            return "—"
        if key in ("status", "decision", "source", "proposed", "case"):
            return self.word(value)
        if key == "attendance_time":
            return value.strftime("%H:%M:%S")
        if key == "created":
            return value.strftime("%Y-%m-%d %H:%M")
        if key == "rate":
            return f"{value:g}%"
        return str(value)

    def fill(self, columns, rows):
        table = self.table
        table.clearSelection()
        table.setCurrentCell(-1, -1)
        table.setColumnCount(len(columns))
        table.setHorizontalHeaderLabels([self.word(k) for k in columns])
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, key in enumerate(columns):
                value = row.get(key)
                text = self.display(key, value)
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                if key in ("status", "decision") and value in COLORS:
                    item.setForeground(QColor(COLORS[value]))
                table.setItem(i, j, item)
        header = table.horizontalHeader()
        for j, key in enumerate(columns):
            header.setSectionResizeMode(j, QHeaderView.ResizeMode.Interactive)
            width = max(92, table.fontMetrics().horizontalAdvance(self.word(key)) + 44)
            table.setColumnWidth(
                j,
                max(
                    width,
                    {
                        "status": 156,
                        "decision": 145,
                        "number": 120,
                        "created": 182,
                        "name": 195,
                        "operator": 145,
                        "case": 122,
                        "date": 126,
                    }.get(key, 96),
                ),
            )
        if "name" in columns:
            j = columns.index("name")
            header.setMinimumSectionSize(88)
            if header.length() - header.sectionSize(j) + 160 < table.viewport().width():
                header.setSectionResizeMode(j, QHeaderView.ResizeMode.Stretch)


class AttendancePage(RegisterPage):
    def __init__(self, auth, handle, language):
        super().__init__(auth, handle, language, "att_title")
        self.badge = label("", "badge")
        self.heading.addWidget(self.badge)
        self.heading.addWidget(self.button("refresh", self.reload))
        self.body.addWidget(label(self.t("att_intro"), "muted", True))
        panel = Panel()
        panel.body.setContentsMargins(16, 14, 16, 14)
        top = QHBoxLayout()
        self.lectures = self.combo("att_col_lecture")
        top.addWidget(self.lectures, 1)
        self.open_button = self.button("att_open_action", self.open_register, True)
        self.close_button = self.button("att_close_action", self.close_register)
        top.addWidget(self.open_button)
        top.addWidget(self.close_button)
        panel.body.addLayout(top)
        rules = QHBoxLayout()
        self.grace = QSpinBox()
        self.grace.setRange(0, 180)
        self.grace.setAccessibleName(self.t("att_grace"))
        rules.addWidget(label(self.t("att_grace"), "muted"))
        rules.addWidget(self.grace)
        self.excused = QCheckBox(self.t("att_excused_credit"))
        rules.addSpacing(12)
        rules.addWidget(self.excused)
        rules.addStretch()
        self.totals = label("", "success", True)
        rules.addWidget(self.totals)
        panel.body.addLayout(rules)
        self.body.addWidget(panel)
        nav = QHBoxLayout()
        self.roster_button = self.button("att_roster", lambda: self.switch(False))
        self.review_button = self.button("att_cases", lambda: self.switch(True))
        for button in (self.roster_button, self.review_button):
            button.setCheckable(True)
            button.setProperty("role", "segment")
            nav.addWidget(button)
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("att_search"))
        self.search.setAccessibleName(self.t("att_search"))
        self.search.setClearButtonEnabled(True)
        nav.addWidget(self.search, 1)
        self.body.addLayout(nav)
        self.reviewing = False
        self.register = None
        self.rows = []
        self.cases = []
        self.actions = {}
        actionbar = QHBoxLayout()
        self.roster_actions = ("check", "flag", "correct", "remove", "history")
        for key in (*self.roster_actions, "confirm", "resolve", "reject", "remarks"):
            b = self.button(
                "att_" + key, lambda action=key: self.act(action), key in ("check", "confirm")
            )
            self.actions[key] = b
            actionbar.addWidget(b)
        actionbar.addStretch()
        self.hint = label("", "muted", True)
        self.body.addWidget(self.hint)
        self.body.addWidget(self.table, 1)
        self.body.addLayout(actionbar)
        self.body.addWidget(self.message)
        self.lectures.currentIndexChanged.connect(lambda: self.run(self.load))
        self.search.textChanged.connect(self.render)
        self.table.itemSelectionChanged.connect(self.update_actions)

    def reload(self):
        selected = self.lectures.currentData()
        self.lectures.blockSignals(True)
        self.lectures.clear()
        try:
            for row in self.service.lectures():
                self.lectures.addItem(lecture_text(row), row["id"])
            index = self.lectures.findData(selected)
            if index >= 0:
                self.lectures.setCurrentIndex(index)
        finally:
            self.lectures.blockSignals(False)
        self.notice("")
        self.load()

    def load(self):
        lid = self.lectures.currentData()
        self.register = None
        self.cases = []
        self.rows = []
        self.table.setRowCount(0)
        if lid is None:
            self.notice(self.t("att_none"), True)
        else:
            self.register = self.service.roster(lid)
            self.cases = self.service.reviews(lid)
        reg = self.register or {}
        opened, closed = reg.get("opened", False), reg.get("closed", False)
        self.open_button.setVisible(not opened)
        self.open_button.setEnabled(lid is not None)
        self.close_button.setVisible(opened and not closed)
        self.badge.setText(
            self.t("att_closed_label" if closed else "att_open" if opened else "att_ready")
        )
        self.grace.setValue(reg.get("grace_minutes", 10))
        self.excused.setChecked(reg.get("count_excused", False))
        for field in (self.grace, self.excused):
            field.setEnabled(not opened and lid is not None)
        rows = reg.get("rows", [])
        total = sum(r["status"] in ("present", "late") for r in rows)
        self.totals.setText(f"{self.t('att_count')}  \u2066{total} / {len(rows)}\u2069")
        count = sum(r["decision"] == "pending" for r in self.cases)
        self.review_button.setText(f"{self.t('att_cases')}  ·  {count}")
        self.render()

    def switch(self, reviewing):
        self.reviewing = reviewing
        self.search.clear()
        self.load()

    def render(self):
        self.roster_button.setChecked(not self.reviewing)
        self.review_button.setChecked(self.reviewing)
        match = self.search.text().strip().casefold()
        rows = self.cases if self.reviewing else (self.register or {}).get("rows", [])
        self.rows = [r for r in rows if match in (r["number"] + " " + r["name"]).casefold()]
        if self.reviewing:
            view = [
                dict(
                    r,
                    case=r["kind"],
                    name=r["name"] or self.t("att_unassigned"),
                    created=r["created_at"],
                )
                for r in self.rows
            ]
            self.fill(
                ("number", "name", "case", "proposed", "attendance_time", "decision", "created"),
                view,
            )
        else:
            view = [
                dict(
                    r,
                    name=r["name"] if r["eligible"] else f"{r['name']} · {self.t('att_inactive')}",
                )
                for r in self.rows
            ]
            self.fill(("number", "name", "status", "attendance_time", "source", "operator"), view)
        hint = "att_review_note" if self.reviewing else "att_mark_hint"
        if not self.rows:
            hint = (
                "empty_records"
                if match
                else ("att_no_reviews" if self.reviewing else "att_empty_roster")
            )
        self.hint.setText(self.t(hint))
        self.update_actions()

    def selected(self):
        # A selection can change before Qt updates currentRow, especially in RTL.
        selected = self.table.selectionModel().selectedRows()
        if len(selected) == 1 and 0 <= selected[0].row() < len(self.rows):
            return self.rows[selected[0].row()]
        return None

    def update_actions(self):
        row = self.selected() or {}
        reg = self.register or {}
        fresh = (
            reg.get("opened")
            and not reg["closed"]
            and row.get("eligible")
            and row.get("status") == "unmarked"
        )
        pending = row.get("decision") == "pending"
        enabled = dict(
            check=fresh,
            flag=fresh,
            correct=row.get("record_id") and row.get("eligible"),
            remove=row.get("record_id") and row.get("status") != "voided",
            history=row.get("record_id"),
            confirm=pending and row.get("student_id"),
            reject=pending,
            resolve=pending,
            remarks=bool(row),
        )
        for key, button in self.actions.items():
            button.setVisible((key in self.roster_actions) != self.reviewing)
            button.setEnabled(bool(enabled[key]))

    def open_register(self):
        self.service.open_session(
            self.lectures.currentData(),
            grace_minutes=self.grace.value(),
            count_excused=self.excused.isChecked(),
        )
        self.load()

    def close_register(self):
        lid = self.lectures.currentData()
        if (
            QMessageBox.question(
                self,
                self.t("att_close_action"),
                self.t("att_close_prompt"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.service.close_session(lid)
            self.load()

    def act(self, action):
        row = self.selected()
        if not row:
            raise ServiceError("select_record")
        if action in ("history", "remarks"):
            self.show_history(row)
            return
        if self.make_dialog(action, row).exec() == QDialog.DialogCode.Accepted:
            self.load()
            self.notice(self.t("att_done"))

    def make_dialog(self, action, row):
        lid = self.lectures.currentData()
        fields = []
        if action == "resolve":
            options = [(None, self.t("att_assign"))] + [
                (s["student_id"], f"{s['number']} · {s['name']}")
                for s in self.register["rows"]
                if s["eligible"]
                and (s["status"] == "unmarked" or s["student_id"] == row["student_id"])
            ]
            fields.append(Field("student_id", "choice", tuple(options), row["student_id"]))
        if action in ("check", "flag", "correct", "resolve"):
            states = ("auto", *STATES) if action == "check" else STATES
            current = row.get("proposed") or row.get("status")
            fields.extend(
                [
                    Field(
                        "att_col_status",
                        "choice",
                        tuple((s, self.word(s)) for s in states),
                        current if current in states else states[0],
                    ),
                    Field(
                        "att_time",
                        "time",
                        default=row.get("attendance_time") or datetime.now().time(),
                    ),
                ]
            )
        if action in ("remove", "correct", "resolve", "reject"):
            fields.append(Field("att_reason", "multiline", maximum=500))
        if action == "confirm":
            fields.append(Field("att_confirm", "bool", default=False))

        def submit(values):
            svc = self.service
            reason = values.get("att_reason", "")
            state, arrival = values.get("att_col_status"), values.get("att_time")
            if action == "check":
                svc.check_in(lid, row["student_id"], state, attendance_time=arrival)
            elif action == "flag":
                svc.request_review(lid, row["student_id"], state, attendance_time=arrival)
            elif action == "correct":
                svc.correct(
                    row["record_id"], row["version"], state, reason, attendance_time=arrival
                )
            elif action == "remove":
                svc.void(row["record_id"], row["version"], reason)
            elif action == "confirm":
                if not values["att_confirm"]:
                    raise ServiceError("confirmation_required")
                svc.decide(row["id"], "confirmed")
            elif action == "reject":
                svc.decide(row["id"], "rejected", reason=reason)
            elif action == "resolve":
                svc.decide(
                    row["id"],
                    "corrected",
                    student_id=values["student_id"],
                    status=state,
                    reason=reason,
                    attendance_time=arrival,
                )

        who = row["name"] or self.t("att_unassigned")
        hint = self.word(row.get("proposed") or row.get("status"))
        text = f"{self.lectures.currentText()}\n{who}   {row['number']}   ·   {hint}"
        if row.get("attendance_time"):
            text += f"   ·   {row['attendance_time']:%H:%M:%S}"
        if any(f.key == "att_reason" for f in fields):
            text += "\n" + self.t("att_reason_hint")
        dialog = RecordDialog(
            self.t("att_" + action), fields, self.language, submit, explanation=text, parent=self
        )
        dialog.resize(580, 240 + len(fields) * 68)
        return dialog

    def show_history(self, row):
        lines = []
        if self.reviewing:
            cases = self.service.reviews(self.lectures.currentData())
            item = next(c for c in cases if c["id"] == row["id"])
            lines.append(
                f"#{item['id']}   {self.word(item['decision'])}   ·   {item['creator']}"
                f"   {item['created_at']:%Y-%m-%d %H:%M} UTC"
            )
            if item["decided_at"]:
                lines.append(
                    f"{item['operator']}   ·   {item['decided_at']:%Y-%m-%d %H:%M} UTC"
                    f"\n{item['reason']}"
                )
            if item["resolved_student_id"]:
                lines.extend(
                    f"{s['number']}   {s['name']}"
                    for s in self.register["rows"]
                    if s["student_id"] == item["resolved_student_id"]
                )
        if row["record_id"]:
            for h in self.service.history(row["record_id"]):
                lines.append(
                    f"#{h['version']}   {self.word(h['status'])}   ·   "
                    f"{self.display('attendance_time', h['attendance_time'])}   ·   "
                    f"{self.word(h['source'])}\n{h['operator']}   ·   "
                    f"{h['changed_at']:%Y-%m-%d %H:%M} UTC\n{h['reason']}"
                )
        dialog = QMessageBox(self)
        dialog.setWindowTitle(self.t("att_history"))
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setText("\n\n".join(lines))
        dialog.exec()
