"""Dashboard presentation only. All sample records are immutable and read-only."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QBoxLayout,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.dashboard_service import DashboardSnapshot
from app.ui.i18n import tr
from app.ui.icons import icon
from app.ui.widgets.attendance_chart import AttendanceChart
from app.ui.widgets.common import MetricCard, Panel, label


class DashboardPage(QWidget):
    preview_requested = Signal(bool)
    refresh_requested = Signal()

    def __init__(self, snapshot: DashboardSnapshot, language: str) -> None:
        super().__init__()
        self.snapshot = snapshot
        self.language = language
        self._columns = 0
        self.setObjectName("dashboardPage")
        body = QVBoxLayout(self)
        body.setContentsMargins(28, 24, 28, 24)
        body.setSpacing(20)
        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(6)
        titles.addWidget(label(tr("overview", language), "title"))
        titles.addWidget(label(tr("overview_sub", language), "subtitle", True))
        heading.addLayout(titles, 1)
        refresh = QPushButton(tr("refresh", language))
        refresh.setObjectName("refreshButton")
        refresh.setIcon(icon("refresh"))
        refresh.clicked.connect(self.refresh_requested)
        heading.addWidget(refresh, 0, Qt.AlignmentFlag.AlignTop)
        body.addLayout(heading)

        banner = QFrame()
        banner.setProperty("role", "banner")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(16, 12, 16, 12)
        banner_text = QVBoxLayout()
        if snapshot.is_demo:
            banner_text.addWidget(label(tr("preview_badge", language), "eyebrow"))
        banner_text.addWidget(
            label(tr("demo_notice" if snapshot.is_demo else "empty_notice", language), wrap=True)
        )
        banner_layout.addLayout(banner_text, 1)
        self.preview_button = QPushButton(
            tr("exit_preview" if snapshot.is_demo else "enable_preview", language)
        )
        self.preview_button.setObjectName("previewButton")
        self.preview_button.clicked.connect(
            lambda: self.preview_requested.emit(not self.snapshot.is_demo)
        )
        banner_layout.addWidget(self.preview_button)
        body.addWidget(banner)

        self.metric_grid = QGridLayout()
        self.metric_grid.setSpacing(12)
        metric_data = [
            ("total_students", str(snapshot.total_students), "sample_roster", "#f0f5ff"),
            ("active_courses", str(snapshot.active_courses), "sample_courses", "#f0f5ff"),
            ("current_lecture", snapshot.lecture or "—", "sample_lecture", "#94b4ff"),
            ("present_students", str(snapshot.present), "on_time", "#57d4b0"),
            ("pending_reviews", str(snapshot.pending_reviews), "requires_review", "#eec479"),
            ("attendance_rate", f"{snapshot.attendance_rate}%", "confirmed_roster", "#94b4ff"),
        ]
        self.cards = []
        for key, value, detail, accent in metric_data:
            if not snapshot.is_demo:
                detail = {
                    "total_students": "registered_students",
                    "active_courses": "registered_courses",
                    "current_lecture": "att_current",
                    "present_students": "on_time",
                    "pending_reviews": "requires_review",
                    "attendance_rate": "att_scope",
                }.get(key, "no_data")
                if key == "attendance_rate" and not snapshot.roster_size:
                    value = "—"
                if key == "present_students":
                    key = "att_on_time"
                if key == "current_lecture":
                    key = "att_current"
                    detail = "att_local"
            card = MetricCard(
                tr(key, language),
                value,
                tr(detail, language),
                accent,
            )
            card.setObjectName(key)
            self.cards.append(card)
        body.addLayout(self.metric_grid)
        self._arrange_metrics(3)

        self.overview_row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.overview_row.setSpacing(16)
        chart_panel = Panel()
        chart_heading = QHBoxLayout()
        chart_heading.addWidget(label(tr("attendance_overview", language), "section"), 1)
        chart_heading.addWidget(
            label(
                tr(
                    "example_week"
                    if snapshot.is_demo
                    else ("att_day_labels" if snapshot.weekly_rates else "no_data"),
                    language,
                ),
                "badge",
            )
        )
        chart_panel.body.addLayout(chart_heading)
        chart_panel.body.addWidget(
            AttendanceChart(snapshot.weekly_rates, language, snapshot.rate_labels)
        )
        if snapshot.is_demo:
            ratio = f"\u2066{snapshot.confirmed} / {snapshot.roster_size}\u2069"
            detail = f"{ratio} · {tr('confirmed_roster', language)}"
        else:
            ratio = f"\u2066{snapshot.confirmed} / {snapshot.roster_size}\u2069"
            detail = tr("att_scope", language) + f"   {ratio}"
        chart_panel.body.addWidget(label(detail, "muted", True))
        self.overview_row.addWidget(chart_panel, 3)

        camera = Panel()
        camera_header = QHBoxLayout()
        camera_header.addWidget(label(tr("camera_preview", language), "section"), 1)
        camera_header.addWidget(label("○", "muted"))
        camera.body.addLayout(camera_header)
        camera_icon = label("")
        camera_icon.setPixmap(icon("live", "#607caa", 38).pixmap(38, 38))
        camera_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        camera.body.addStretch()
        camera.body.addWidget(camera_icon)
        camera_title = label(tr("camera_title", language), "section", True)
        camera_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        camera.body.addWidget(camera_title)
        camera_detail = label(tr("camera_detail", language), "muted", True)
        camera_detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        camera.body.addWidget(camera_detail)
        camera.body.addStretch()
        camera.body.addWidget(label(tr("camera_available", language), "eyebrow"))
        self.overview_row.addWidget(camera, 2)
        body.addLayout(self.overview_row)

        activity_panel = Panel()
        activity_header = QHBoxLayout()
        activity_header.addWidget(label(tr("recent_activity", language), "section"), 1)
        activity_header.addWidget(
            label(tr("sample_rows" if snapshot.is_demo else "att_recent", language), "muted")
        )
        activity_panel.body.addLayout(activity_header)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setObjectName("activitySearch")
        self.search.setPlaceholderText(tr("search", language))
        self.search.setAccessibleName(tr("search", language))
        filters.addWidget(self.search, 1)
        self.status_filter = QComboBox()
        self.status_filter.setObjectName("statusFilter")
        self.status_filter.setAccessibleName(tr("status", language))
        for key in ("all_statuses", "present", "late", "manual"):
            self.status_filter.addItem(tr(key, language), key)
        filters.addWidget(self.status_filter)
        activity_panel.body.addLayout(filters)
        self.table = QTableWidget(0, 5)
        self.table.setObjectName("activityTable")
        self.table.setAccessibleName(tr("recent_activity", language))
        self.table.setHorizontalHeaderLabels(
            [tr(key, language) for key in ("student", "student_id", "course", "time", "status")]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(230)
        activity_panel.body.addWidget(self.table)
        self.empty_label = label("", "muted", True)
        self.empty_label.setObjectName("activityEmpty")
        self.empty_label.setMinimumHeight(90)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        activity_panel.body.addWidget(self.empty_label)
        body.addWidget(activity_panel)
        self.search.textChanged.connect(self._filter_activity)
        self.status_filter.currentIndexChanged.connect(self._filter_activity)
        self._filter_activity()

        review = Panel()
        review.body.addWidget(label(tr("review_title", language), "section"))
        review.body.addWidget(label(tr("review_detail", language), "muted", True))
        body.addWidget(review)
        body.addStretch()

    def _filter_activity(self) -> None:
        query = self.search.text().strip().casefold()
        status = self.status_filter.currentData()
        records = [
            row
            for row in self.snapshot.activities
            if (status == "all_statuses" or row.status == status)
            and query in f"{row.name_en} {row.name_ar} {row.student_id}".casefold()
        ]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(records))
        colors = {"present": "#57d4b0", "late": "#eec479", "manual": "#94b4ff"}
        for index, row in enumerate(records):
            values = (
                row.name_ar if self.language == "ar" else row.name_en,
                row.student_id,
                row.course,
                row.time,
                tr(row.status, self.language),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in (1, 2, 3):
                    item.setData(
                        Qt.ItemDataRole.TextAlignmentRole, int(Qt.AlignmentFlag.AlignCenter)
                    )
                if column == 4:
                    item.setForeground(QColor(colors[row.status]))
                self.table.setItem(index, column, item)
        self.table.setSortingEnabled(True)
        self.table.setVisible(bool(records))
        self.empty_label.setVisible(not records)
        self.empty_label.setText(
            tr("no_matches" if self.snapshot.is_demo else "activity_empty", self.language)
        )

    def _arrange_metrics(self, columns: int) -> None:
        if columns == self._columns:
            return
        for card in self.cards:
            self.metric_grid.removeWidget(card)
        for column in range(6):
            self.metric_grid.setColumnStretch(column, 1 if column < columns else 0)
        for index, card in enumerate(self.cards):
            self.metric_grid.addWidget(card, index // columns, index % columns)
        self._columns = columns

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrange_metrics(6 if self.width() >= 1100 else 3)
        self.overview_row.setDirection(
            QBoxLayout.Direction.TopToBottom
            if self.width() < 760
            else QBoxLayout.Direction.LeftToRight
        )
