"""In-memory detector tuning, available while detection is disabled."""

from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QSpinBox,
    QVBoxLayout,
)

from app.ui.i18n import tr
from app.ui.widgets.common import label


class DetectionSettingsDialog(QDialog):
    def __init__(self, config, language, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle(tr("detection_settings", language))
        self.setMinimumWidth(490)
        self.setLayoutDirection(
            Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
        )
        body = QVBoxLayout(self)
        body.addWidget(label(tr("detection_settings_hint", language), "muted", True))
        form = QFormLayout()
        self.inputs = {}
        fields = (
            ("confidence", 0.3, 0.99, 0.05),
            ("max_fps", 1.0, 15.0, 1.0),
            ("input_size", 160, 960, 32),
            ("min_face_pixels", 20, 400, 10),
            ("min_brightness", 0.0, 150.0, 5.0),
            ("max_brightness", 151.0, 255.0, 5.0),
            ("min_sharpness", 0.0, 2000.0, 10.0),
            ("track_timeout", 0.2, 5.0, 0.1),
            ("match_iou", 0.05, 0.9, 0.05),
        )
        for key, minimum, maximum, step in fields:
            widget = QSpinBox() if isinstance(minimum, int) else QDoubleSpinBox()
            widget.setRange(minimum, maximum)
            widget.setSingleStep(step)
            widget.setValue(getattr(config, key))
            widget.setAccessibleName(tr("detection_" + key, language))
            self.inputs[key] = widget
            form.addRow(label(tr("detection_" + key, language)), widget)
        body.addLayout(form)
        buttons = QDialogButtonBox()
        buttons.addButton(tr("cancel", language), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton(tr("save_record", language), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        body.addWidget(buttons)

    def values(self):
        return replace(self.config, **{key: widget.value() for key, widget in self.inputs.items()})
