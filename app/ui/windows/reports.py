"""Bilingual, permission-scoped reports with server-side sorting and pagination."""

from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
)

from app.services.attendance_service import STATES
from app.services.course_service import CourseService
from app.services.enrollment_service import EnrollmentService
from app.services.report_service import ReportFilter, ReportService
from app.ui.widgets.common import Panel, label
from app.ui.windows.attendance import RegisterPage, lecture_text


class ReportsPage(RegisterPage):
    PAGE_SIZE = 25

    def __init__(self, auth, handle, language, export_dir):
        super().__init__(auth, handle, language, "att_reports")
        self.reports = ReportService(auth, handle)
        self.courses = CourseService(auth, handle)
        self.enrollments = EnrollmentService(auth, handle)
        self.export_dir = export_dir
        self.page = 1
        self.order = None
        self.descending = False
        self.columns = ()
        self.heading.addWidget(self.button("att_csv", lambda: self.export("csv")))
        self.heading.addWidget(self.button("att_excel", lambda: self.export("xlsx"), True))
        self.body.addWidget(label(self.t("att_summary_hint"), "muted", True))
        panel = Panel()
        panel.body.setContentsMargins(14, 12, 14, 12)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.view = self.combo("att_view")
        self.view.addItem(self.t("att_detail"), False)
        self.view.addItem(self.t("att_summary"), True)
        self.course = self.combo("att_col_course")
        self.lecture = self.combo("att_col_lecture")
        self.student = self.combo("student_id")
        self.status = self.combo("status")
        self.status.addItem(self.t("all_statuses"), None)
        for state in (*STATES, "pending"):
            self.status.addItem(self.word(state), state)
        self.search = QLineEdit()
        self.search.setMaxLength(160)
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText(self.t("att_report_search"))
        self.search.setAccessibleName(self.t("att_report_search"))
        grid.addWidget(self.view, 0, 0)
        grid.addWidget(self.course, 0, 1)
        grid.addWidget(self.lecture, 0, 2, 1, 2)
        grid.addWidget(self.student, 1, 0, 1, 2)
        grid.addWidget(self.status, 1, 2)
        grid.addWidget(self.search, 1, 3)
        dates = QHBoxLayout()
        for key, default in [
            ("att_from", date.today() - timedelta(days=30)),
            ("att_to", date.today()),
        ]:
            check = QCheckBox(self.t(key))
            field = QDateEdit(default)
            field.setDisplayFormat("yyyy-MM-dd")
            field.setCalendarPopup(True)
            field.setEnabled(False)
            field.setAccessibleName(self.t(key))
            check.toggled.connect(field.setEnabled)
            dates.addWidget(check)
            dates.addWidget(field)
            if key == "att_from":
                self.from_enabled, self.start = check, field
            else:
                self.to_enabled, self.end = check, field
        dates.addStretch()
        dates.addWidget(self.button("att_reset", self.reset))
        dates.addWidget(self.button("att_apply", self.apply, True))
        grid.addLayout(dates, 2, 0, 1, 4)
        for i in range(4):
            grid.setColumnStretch(i, 1 if i != 3 else 2)
        panel.body.addLayout(grid)
        self.body.addWidget(panel)
        self.body.addWidget(label(self.t("att_sort"), "muted", True))
        self.body.addWidget(self.message)
        self.body.addWidget(self.table, 1)
        header = self.table.horizontalHeader()
        header.setSectionsClickable(True)
        header.sectionClicked.connect(lambda index: self.run(lambda: self.sort(index)))
        footer = QHBoxLayout()
        self.previous = self.button("previous", lambda: self.turn(-1))
        self.next = self.button("next", lambda: self.turn(1))
        self.counter = label("", "section")
        footer.addWidget(self.counter, 1)
        footer.addWidget(self.previous)
        footer.addWidget(self.next)
        self.body.addLayout(footer)
        self.course.currentIndexChanged.connect(self.populate)
        self.search.returnPressed.connect(lambda: self.run(self.apply))
        self.view.currentIndexChanged.connect(lambda: self.run(self.change_view))

    def reload(self):
        self.table.setRowCount(0)
        self.course.blockSignals(True)
        self.course.clear()
        try:
            self.course.addItem(self.t("att_all_courses"), None)
            self.available = self.service.lectures()
            self.students = self.enrollments.list()
            for item in self.courses.list():
                self.course.addItem(f"{item['code']} · {item['name']}", item["id"])
        finally:
            self.course.blockSignals(False)
        self.populate()
        self.apply()

    def populate(self):
        cid = self.course.currentData()
        self.lecture.clear()
        self.lecture.addItem(self.t("att_all_lectures"), None)
        for item in self.available:
            if not cid or item["course_id"] == cid:
                self.lecture.addItem(lecture_text(item), item["id"])
        self.student.clear()
        self.student.addItem(self.t("att_all_students"), None)
        choices = {
            s["student_id"]: f"{s['student_number']} · {s['student']}"
            for s in self.students
            if not cid or s["course_id"] == cid
        }
        for sid, name in sorted(choices.items(), key=lambda pair: pair[1]):
            self.student.addItem(name, sid)

    def reset(self):
        for field in (self.course, self.status, self.student, self.lecture):
            field.setCurrentIndex(0)
        self.search.clear()
        self.from_enabled.setChecked(False)
        self.to_enabled.setChecked(False)
        self.order = None
        self.descending = False
        self.apply()

    def change_view(self):
        self.status.setCurrentIndex(0)
        self.status.setEnabled(not self.view.currentData())
        self.order = None
        self.descending = False
        self.apply()

    def filters(self):
        return ReportFilter(
            course_id=self.course.currentData(),
            lecture_id=self.lecture.currentData(),
            student_id=self.student.currentData(),
            status=self.status.currentData(),
            summary=self.view.currentData(),
            search=self.search.text(),
            start=self.start.date().toPython() if self.from_enabled.isChecked() else None,
            end=self.end.date().toPython() if self.to_enabled.isChecked() else None,
            sort=self.order,
            descending=self.descending,
        )

    def apply(self):
        self.page = 1
        self.show_page()

    def sort(self, index):
        key = self.columns[index]
        self.descending = not self.descending if self.order == key else False
        self.order = key
        self.apply()

    def turn(self, delta):
        self.page += delta
        self.show_page()

    def show_page(self):
        self.notice("")
        self.table.setRowCount(0)
        self.previous.setEnabled(False)
        self.next.setEnabled(False)
        self.counter.clear()
        filters = self.filters()
        data = self.reports.page(filters, page=self.page, size=self.PAGE_SIZE)
        pages = max(1, (data["total"] + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        if self.page > pages:
            self.page = pages
            data = self.reports.page(filters, page=self.page, size=self.PAGE_SIZE)
        self.columns = data["columns"]
        self.fill(self.columns, data["rows"])
        header = self.table.horizontalHeader()
        key = self.order or ("name" if filters.summary else "date")
        direction = Qt.SortOrder.DescendingOrder if self.descending else Qt.SortOrder.AscendingOrder
        header.setSortIndicator(self.columns.index(key), direction)
        header.setSortIndicatorShown(True)
        if not data["total"]:
            self.notice(self.t("empty_records"))
        self.counter.setText(self.t("att_page", total=data["total"], page=self.page, pages=pages))
        self.previous.setEnabled(self.page > 1)
        self.next.setEnabled(self.page < pages)

    def export(self, ext):
        self.apply()
        if not self.table.rowCount():
            return
        filters = self.filters()
        file, _ = QFileDialog.getSaveFileName(
            self,
            self.t("att_excel" if ext == "xlsx" else "att_csv"),
            str(self.export_dir / f"attendance-{date.today()}.{ext}"),
            f"{ext.upper()} (*.{ext})",
        )
        if file:
            path = Path(file)
            if path.suffix.lower() != "." + ext:
                path = Path(str(path) + "." + ext)
            try:
                count = self.reports.export(path, filters, language=self.language)
            except OSError:
                self.notice(self.t("att_export_error"), True)
                return
            self.notice(self.t("att_exported", count=count))
