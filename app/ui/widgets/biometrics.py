"""Explicit admin actions alongside the existing preview. No camera ownership here."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.biometrics.policy import authorize
from app.core.errors import ServiceError
from app.services.consent_service import ConsentService
from app.services.student_service import StudentService
from app.ui.i18n import STRINGS, tr
from app.ui.widgets.common import Panel, label


def match_label(match, language):
    return match.identity if match.state == "bio_recognized" else tr(match.state, language)


class BiometricControls(QWidget):
    roster = Signal()
    failure = Signal(str)

    def __init__(self, controller, language, admin):
        super().__init__()
        self.controller = controller
        self.d = controller.detection
        self.service = self.d.biometrics
        self.language = language
        self.admin = admin
        self.student_service = StudentService(self.service.auth, self.service.handle)
        self.consent = ConsentService(self.service.auth, self.service.handle)
        body = QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(6)
        actions = QHBoxLayout()
        self.toggle = QCheckBox(tr("bio_recognition", language))
        self.toggle.setObjectName("enableRecognition")
        self.toggle.toggled.connect(self.toggle_recognition)
        self.manage = QPushButton(tr("bio_controls", language))
        self.manage.setCheckable(True)
        self.manage.toggled.connect(self.expand)
        self.manual = QPushButton(tr("bio_manual", language))
        self.manual.clicked.connect(self.show_manual)
        actions.addWidget(self.toggle)
        actions.addStretch()
        actions.addWidget(self.manage)
        actions.addWidget(self.manual)
        body.addLayout(actions)
        self.status = label(tr("bio_disabled_hint", language), "muted", True)
        self.results = label("", "section", True)
        self.results.hide()
        body.addWidget(self.status)
        body.addWidget(self.results)
        self.panel = Panel()
        self.panel.hide()
        body.addWidget(self.panel)
        self.panel.body.setContentsMargins(12, 10, 12, 10)
        self.panel.body.addWidget(label(tr("bio_enroll_hint", language), "muted", True))
        grid = QGridLayout()
        self.students = QComboBox()
        self.students.setAccessibleName(tr("bio_select", language))
        self.students.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.students.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.students.currentIndexChanged.connect(self.inspect_selection)
        grid.addWidget(self.students, 0, 0, 1, 3)
        self.enroll = QPushButton(tr("bio_enroll", language))
        self.review = QPushButton(tr("bio_review", language))
        self.remove = QPushButton(tr("bio_delete", language))
        for i, (button, handler) in enumerate(
            (
                (self.enroll, self.capture),
                (self.review, self.review_template),
                (self.remove, self.delete_template),
            )
        ):
            grid.addWidget(button, 1, i)
            button.clicked.connect(handler)
        self.panel.body.addLayout(grid)
        self.info = label("", "muted", True)
        self.panel.body.addWidget(self.info)
        self.eligible = False
        if not admin:
            self.manage.hide()
            self.toggle.hide()
            self.status.hide()
        self.d.biometric_status.connect(self.report)
        self.d.biometric_invalidated.connect(self.clear_selection)
        self.d.changed.connect(self.refresh)
        self.refresh()

    def clear_selection(self):
        if self.students.count():
            self.students.setCurrentIndex(0)

    def show_manual(self):
        self.controller.stop_camera()
        dialog = QMessageBox(self)
        dialog.setWindowTitle(tr("bio_manual", self.language))
        dialog.setText(tr("bio_manual_text", self.language))
        button = dialog.addButton(
            tr("bio_open_roster", self.language), QMessageBox.ButtonRole.AcceptRole
        )
        dialog.addButton(tr("close", self.language), QMessageBox.ButtonRole.RejectRole)
        dialog.exec()
        if dialog.clickedButton() == button:
            self.roster.emit()

    def confirm(self, key, **values):
        dialog = QMessageBox(self)
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setWindowTitle(tr("bio_controls" if values else "bio_recognition", self.language))
        dialog.setText(tr(key, self.language, **values))
        yes = dialog.addButton(tr("bio_confirm", self.language), QMessageBox.ButtonRole.AcceptRole)
        cancel = dialog.addButton(tr("cancel", self.language), QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(cancel)
        dialog.exec()
        return dialog.clickedButton() == yes

    def perform(self, action):
        try:
            action()
        except ServiceError as exc:
            self.report(exc.code)
        except (SQLAlchemyError, OSError):
            self.report("storage_error")
        self.refresh()

    def report(self, code):
        self.status.setText(tr(code if code in STRINGS else "bio_failed", self.language))
        if code in {"bio_enrolled", "bio_exists"}:
            self.eligible = False
            self.info.setText(tr("bio_exists", self.language))
        if code in {"session_expired", "permission_denied"}:
            self.clear_selection()
            self.failure.emit(code)
        if code in {"bio_no_approval", "bio_no_consent"}:
            self.eligible = False
            if self.students.currentData() is not None:
                self.info.setText(self.status.text())
        self.refresh()

    def expand(self, enabled):
        self.panel.setVisible(enabled and self.admin)
        if not enabled:
            if self.d.job and self.d.job.request:
                self.d.cancel_biometrics()
            self.students.clear()
            self.info.clear()
            return

        def populate():
            self.students.clear()
            self.students.addItem(tr("bio_select", self.language), None)
            for s in self.student_service.list(include_archived=True):
                self.students.addItem(f"{s['full_name']} · {s['student_number']}", s["id"])

        self.perform(populate)

    def inspect_selection(self):
        self.eligible = False
        self.info.clear()
        student = self.students.currentData()
        if student is not None:

            def inspect():
                eligibility = self.consent.eligibility(student)
                self.eligible = eligibility.enrollment_enabled
                self.info.setText(tr(eligibility.reason, self.language))

            self.perform(inspect)
        self.refresh()

    def review_template(self):
        def review():
            data = self.service.review(self.students.currentData())
            if not data:
                self.info.setText(tr("bio_no_template", self.language))
                return
            self.info.setText(
                tr(
                    "bio_info",
                    self.language,
                    when=data["enrolled_at"].strftime("%Y-%m-%d %H:%M"),
                    grant=data["consent_id"],
                    actor=data["enrolled_by"],
                    approval=data["approval_ref"],
                )
            )

        self.perform(review)

    def delete_template(self):
        if self.confirm("bio_confirm_delete", name=self.students.currentText()):
            student = self.students.currentData()

            def remove():
                self.service.remove(student, confirmed=True)
                self.report("bio_deleted")
                self.students.setCurrentIndex(self.students.findData(student))

            self.perform(remove)

    def capture(self):
        if self.d.job:
            self.d.cancel_biometrics()
            return
        student = self.students.currentData()
        if student is None or not self.eligible:
            return
        if self.confirm("bio_confirm_enroll", name=self.students.currentText()):
            if student != self.students.currentData():
                self.report("bio_expired")
                return
            self.perform(lambda: self.d.start_biometrics(student_id=student, confirmed=True))

    def toggle_recognition(self, enabled):
        if not enabled:
            self.d.cancel_biometrics()
        else:

            def start():
                principal = self.service.auth.current(self.service.handle)
                authorize(self.service.database.path.parent, principal.username, recognition=True)
                if self.confirm("bio_confirm_recognition"):
                    self.d.start_biometrics(confirmed=True)

            self.perform(start)
        self.refresh()

    def refresh(self):
        if not self.admin:
            return
        job = self.d.job
        recognizing = bool(job and job.approval)
        capturing = bool(job and job.request)
        live = self.d.enabled and self.d.status == "detection_active"
        self.toggle.blockSignals(True)
        self.toggle.setChecked(recognizing)
        self.toggle.blockSignals(False)
        self.toggle.setEnabled(
            recognizing or (live and not capturing and not self.manage.isChecked())
        )
        self.manage.setEnabled(not recognizing)
        selected = self.students.currentData() is not None
        self.students.setEnabled(not capturing)
        self.enroll.setEnabled(capturing or (live and selected and self.eligible and job is None))
        self.enroll.setText(tr("bio_cancel" if capturing else "bio_enroll", self.language))
        self.review.setEnabled(selected and job is None)
        self.remove.setEnabled(selected and job is None)
        result = self.d.result
        lines = []
        if recognizing:
            point = job.approval.point
            text = (
                tr("bio_running", self.language)
                + "  "
                + tr(
                    "bio_thresholds",
                    self.language,
                    score=point.threshold,
                    margin=point.margin,
                    frames=point.frames,
                )
            )
            if result and result.generation == job.generation:
                lines = [
                    tr(
                        "bio_label",
                        self.language,
                        track=track,
                        state=match_label(match, self.language),
                    )
                    for track, match in result.matches.items()
                ]
                text += "  " + tr("bio_latency", self.language, ms=result.recognition_ms)
            self.status.setText(text)
        self.results.setText("  •  ".join(lines))
        self.results.setVisible(bool(lines))
