"""Small original line icons drawn natively; no remote fonts or icon dependency."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def icon(name: str, color: str = "#91a9d3", size: int = 22) -> QIcon:
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 24, size / 24)
    painter.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    if name == "dashboard":
        for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
            painter.drawRoundedRect(QRectF(x, y, 7, 7), 1.5, 1.5)
    elif name == "students":
        painter.drawEllipse(QRectF(8, 3, 7, 7))
        painter.drawArc(QRectF(4, 12, 16, 14), 0, 180 * 16)
        painter.drawArc(QRectF(15, 4, 7, 7), -90 * 16, 180 * 16)
    elif name in {"courses", "records"}:
        painter.drawRoundedRect(QRectF(4, 3, 16, 18), 2, 2)
        for y in (8, 12, 16):
            painter.drawLine(8, y, 16, y)
    elif name == "lectures":
        painter.drawRoundedRect(QRectF(3, 5, 18, 16), 2, 2)
        painter.drawLine(3, 10, 21, 10)
        painter.drawLine(8, 3, 8, 7)
        painter.drawLine(16, 3, 16, 7)
    elif name == "live":
        painter.drawRoundedRect(QRectF(3, 5, 13, 14), 2, 2)
        path = QPainterPath(QPointF(16, 10))
        path.lineTo(22, 7)
        path.lineTo(22, 17)
        path.lineTo(16, 14)
        painter.drawPath(path)
    elif name == "reports":
        painter.drawLine(3, 21, 21, 21)
        for x, y in ((6, 12), (12, 6), (18, 3)):
            painter.drawLine(x, y, x, 17)
    elif name == "settings":
        for y, x in ((5, 8), (12, 16), (19, 10)):
            painter.drawLine(3, y, 21, y)
            painter.setBrush(QColor("#0e1729"))
            painter.drawEllipse(QPointF(x, y), 2, 2)
    elif name == "refresh":
        painter.drawArc(QRectF(4, 4, 16, 16), 40 * 16, 290 * 16)
        painter.drawLine(20, 3, 20, 9)
        painter.drawLine(20, 9, 14, 9)
    else:
        path = QPainterPath(QPointF(12, 2))
        path.lineTo(21, 6)
        path.lineTo(19, 16)
        path.lineTo(12, 22)
        path.lineTo(5, 16)
        path.lineTo(3, 6)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(8, 12, 11, 15)
        painter.drawLine(11, 15, 16, 9)
    painter.end()
    return QIcon(pixmap)
