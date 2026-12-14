from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from app.ui.i18n import tr
from app.ui.icons import icon
from app.ui.widgets.common import Panel, label


class PlannedPage(QWidget):
    dashboard_requested = Signal()

    def __init__(self, key: str, phase: int, language: str) -> None:
        super().__init__()
        body = QVBoxLayout(self)
        body.setContentsMargins(28, 24, 28, 24)
        body.addWidget(label(tr(key, language), "title"))
        body.addSpacing(24)
        panel = Panel()
        symbol = label("")
        symbol.setPixmap(icon(key, "#7a9fef", 40).pixmap(40, 40))
        panel.body.addWidget(symbol)
        panel.body.addWidget(label(tr("planned", language, phase=phase), "section"))
        panel.body.addWidget(label(tr("future_detail", language), "muted", True))
        if key == "privacy":
            panel.body.addWidget(label(tr("privacy_detail", language), "muted", True))
        button = QPushButton(tr("back_dashboard", language))
        button.clicked.connect(self.dashboard_requested)
        panel.body.addWidget(button, 0, Qt.AlignmentFlag.AlignLeading)
        body.addWidget(panel)
        body.addStretch()
