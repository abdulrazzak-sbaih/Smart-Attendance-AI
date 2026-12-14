"""Reusable native data-entry form; services perform authoritative validation."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, time

from PySide6.QtCore import QDate, Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ServiceError
from app.ui.i18n import tr
from app.ui.widgets.common import label


@dataclass
class Field:
    key: str
    kind: str = "text"
    options: tuple = ()
    default: object = ""
    maximum: int = 160


class RecordDialog(QDialog):
    def __init__(
        self,
        title: str,
        fields: list[Field],
        language: str,
        submit: Callable[[dict], object],
        values: dict | None = None,
        explanation: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.language, self.submit, self.fields = language, submit, fields
        self.setWindowTitle(title)
        self.setMinimumWidth(520)
        self.resize(600, min(760, 170 + 55 * len(fields)))
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
        )
        body = QVBoxLayout(self)
        body.setContentsMargins(24, 24, 24, 24)
        body.addWidget(label(title, "section"))
        if explanation:
            body.addWidget(label(explanation, "muted", True))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        form.setSpacing(12)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.inputs = {}
        for field in fields:
            value = (values or {}).get(field.key, field.default)
            if field.kind == "choice":
                widget = QComboBox()
                for option_value, title_text in field.options:
                    widget.addItem(title_text, option_value)
                match = widget.findData(value)
                if match >= 0:
                    widget.setCurrentIndex(match)
            elif field.kind == "bool":
                widget = QCheckBox()
                widget.setChecked(bool(value))
            elif field.kind == "int":
                widget = QSpinBox()
                widget.setRange(1, 8)
                widget.setValue(int(value or 1))
            elif field.kind == "date":
                widget = QDateEdit()
                widget.setCalendarPopup(True)
                widget.setDisplayFormat("yyyy-MM-dd")
                value = value or date.today()
                widget.setDate(QDate(value.year, value.month, value.day))
            elif field.kind == "time":
                widget = QTimeEdit()
                widget.setDisplayFormat("HH:mm")
                value = value or time(9)
                widget.setTime(QTime(value.hour, value.minute))
            elif field.kind == "multiline":
                widget = QPlainTextEdit(str(value or ""))
                widget.setMaximumHeight(110)
            else:
                widget = QLineEdit(str(value or ""))
                widget.setMaxLength(field.maximum)
                if field.kind == "password":
                    widget.setEchoMode(QLineEdit.EchoMode.Password)
            widget.setObjectName(f"field_{field.key}")
            widget.setAccessibleName(tr(field.key, language))
            self.inputs[field.key] = widget
            field_label = label(tr(field.key, language), wrap=True)
            field_label.setBuddy(widget)
            form.addRow(field_label, widget)
        scroll.setWidget(content)
        body.addWidget(scroll)
        self.error = label("", "warning", True)
        self.error.setObjectName("formError")
        body.addWidget(self.error)
        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton(tr("cancel", language))
        cancel.clicked.connect(self.reject)
        self.save_button = QPushButton(tr("save_record", language))
        self.save_button.setObjectName("submitRecord")
        self.save_button.setProperty("role", "primary")
        self.save_button.clicked.connect(self.save)
        actions.addWidget(cancel)
        actions.addWidget(self.save_button)
        body.addLayout(actions)

    def values(self) -> dict:
        result = {}
        for field in self.fields:
            widget = self.inputs[field.key]
            if field.kind == "choice":
                value = widget.currentData()
            elif field.kind == "bool":
                value = widget.isChecked()
            elif field.kind == "int":
                value = widget.value()
            elif field.kind == "date":
                value = widget.date().toPython()
            elif field.kind == "time":
                value = widget.time().toPython()
            elif field.kind == "multiline":
                value = widget.toPlainText()
                if len(value) > field.maximum:
                    raise ServiceError("invalid_input")
            else:
                value = widget.text()
            result[field.key] = value
        return result

    def save(self) -> None:
        try:
            self.submit(self.values())
        except ServiceError as error:
            self.error.setText(tr(error.code, self.language))
            return
        except (SQLAlchemyError, OSError):
            self.error.setText(tr("storage_error", self.language))
            return
        for field in self.fields:
            if field.kind == "password":
                self.inputs[field.key].clear()
        self.accept()
