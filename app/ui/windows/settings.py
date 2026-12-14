from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from app.core.config import AppConfig
from app.services.settings_service import Preferences
from app.ui.i18n import tr
from app.ui.widgets.common import Panel, label


class SettingsPage(QWidget):
    save_requested = Signal(object)

    def __init__(self, config: AppConfig, preferences: Preferences) -> None:
        super().__init__()
        self.preferences = preferences
        language = preferences.language
        body = QVBoxLayout(self)
        body.setContentsMargins(28, 24, 28, 24)
        body.setSpacing(20)
        body.addWidget(label(tr("settings", language), "title"))
        body.addWidget(label(tr("settings_sub", language), "subtitle"))
        interface = Panel()
        interface.body.addWidget(label(tr("interface", language), "section"))
        language_label = label(tr("language", language))
        interface.body.addWidget(language_label)
        self.language_combo = QComboBox()
        self.language_combo.setObjectName("languageCombo")
        self.language_combo.addItem("English", "en")
        self.language_combo.addItem("العربية", "ar")
        language_label.setBuddy(self.language_combo)
        self.language_combo.setAccessibleName(tr("language", language))
        self.language_combo.setMaximumWidth(320)
        interface.body.addWidget(self.language_combo)
        interface.body.addWidget(label(tr("language_help", language), "muted", True))
        interface.body.addSpacing(12)
        self.demo_checkbox = QCheckBox(tr("demo_toggle", language))
        self.demo_checkbox.setObjectName("demoCheckbox")
        interface.body.addWidget(self.demo_checkbox)
        interface.body.addWidget(label(tr("demo_help", language), "muted", True))
        actions = QHBoxLayout()
        actions.addStretch()
        revert = QPushButton(tr("revert", language))
        revert.setObjectName("revertButton")
        revert.clicked.connect(self.reset)
        actions.addWidget(revert)
        save = QPushButton(tr("save", language))
        save.setObjectName("saveButton")
        save.setProperty("role", "primary")
        save.clicked.connect(self._save)
        actions.addWidget(save)
        interface.body.addSpacing(8)
        interface.body.addLayout(actions)
        body.addWidget(interface)

        storage = Panel()
        storage.body.addWidget(label(tr("local_storage", language), "section"))
        storage.body.addWidget(label(tr("storage_detail", language), "muted", True))
        for key, path in (
            ("database_path", config.database_path),
            ("logs_path", config.log_dir),
            ("exports_path", config.export_dir),
        ):
            storage.body.addWidget(label(tr(key, language), "muted"))
            path_label = label(str(path), wrap=True)
            path_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            storage.body.addWidget(path_label)
        body.addWidget(storage)
        about = Panel()
        about.body.addWidget(label(tr("about", language), "section"))
        about.body.addWidget(label(tr("about_detail", language), "muted", True))
        body.addWidget(about)
        body.addStretch()
        self.reset()

    def reset(self) -> None:
        self.language_combo.setCurrentIndex(self.language_combo.findData(self.preferences.language))
        self.demo_checkbox.setChecked(self.preferences.demo_mode)

    def _save(self) -> None:
        self.save_requested.emit(
            Preferences(self.language_combo.currentData(), self.demo_checkbox.isChecked())
        )
