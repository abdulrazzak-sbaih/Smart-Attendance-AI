from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


def label(text: str, role: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setProperty("role", role)
    widget.setWordWrap(wrap)
    return widget


class Panel(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "panel")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 18, 20, 18)
        self.body.setSpacing(10)


class MetricCard(QFrame):
    def __init__(self, title: str, value: str, detail: str, accent: str) -> None:
        super().__init__()
        self.setProperty("role", "metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)
        layout.addWidget(label(title, "metricLabel", True))
        self.value_label = label(value, "metric")
        self.value_label.setStyleSheet(f"color: {accent};")
        layout.addWidget(self.value_label)
        layout.addWidget(label(detail, "muted", True))
        self.setMinimumHeight(120)
