"""Accessible native chart drawn with QPainter; does not depend on Qt Charts."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.ui.i18n import tr


class AttendanceChart(QWidget):
    def __init__(self, rates: tuple[int, ...], language: str, labels=()) -> None:
        super().__init__()
        self.rates = rates
        self.language = language
        self.days = labels or tr("weekdays", language).split(",")
        self.setMinimumSize(300, 176)
        description = ", ".join(
            f"{day}: {rate}%" for day, rate in zip(self.days, rates, strict=False)
        )
        self.setAccessibleName(tr("attendance_overview", language))
        self.setAccessibleDescription(description or tr("chart_empty", language))
        self.setToolTip(description or tr("chart_empty", language))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont("Segoe UI", 9))
        plot = QRectF(34, 22, self.width() - 48, self.height() - 52)
        for value in (0, 50, 100):
            y = plot.bottom() - plot.height() * value / 100
            painter.setPen(QPen(QColor("#26344c"), 1, Qt.PenStyle.DashLine))
            painter.drawLine(plot.left(), y, plot.right(), y)
            painter.setPen(QColor("#7e91b0"))
            painter.drawText(QRectF(0, y - 8, 27, 16), Qt.AlignmentFlag.AlignRight, str(value))
        if not self.rates:
            painter.setPen(QColor("#a6b6d0"))
            painter.drawText(
                plot.adjusted(24, 0, -24, 0),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                tr("chart_empty", self.language),
            )
        else:
            days = self.days
            values = list(zip(days, self.rates, strict=True))
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
                values.reverse()
            slot = plot.width() / len(values)
            width = min(38, slot * 0.42)
            for index, (day, rate) in enumerate(values):
                x = plot.left() + slot * (index + 0.5) - width / 2
                height = plot.height() * rate / 100
                bar = QRectF(x, plot.bottom() - height, width, height)
                gradient = QLinearGradient(bar.topLeft(), bar.bottomLeft())
                gradient.setColorAt(0, QColor("#709cff"))
                gradient.setColorAt(1, QColor("#315cbd"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(gradient)
                painter.drawRoundedRect(bar, 5, 5)
                painter.setPen(QColor("#b8c9e6"))
                painter.drawText(
                    QRectF(x - 15, bar.top() - 20, width + 30, 17),
                    Qt.AlignmentFlag.AlignCenter,
                    f"{rate}%",
                )
                painter.setPen(QColor("#8599b9"))
                painter.drawText(
                    QRectF(x - slot / 2 + width / 2, plot.bottom() + 9, slot, 20),
                    Qt.AlignmentFlag.AlignCenter,
                    day,
                )
        painter.end()
