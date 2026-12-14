import secrets

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton

from app.core.config import AppConfig
from app.main import apply_theme
from app.services.auth_service import AuthService
from app.services.settings_service import Preferences, SettingsService
from app.ui.i18n import tr
from app.ui.windows.main_window import PAGES, MainWindow


@pytest.fixture
def window(qtbot, qapp, database, tmp_path):
    apply_theme(qapp)
    service = SettingsService(database)
    auth = AuthService(database)
    password = secrets.token_urlsafe(20)
    auth.setup_administrator("ui.admin", "Synthetic Administrator", password)
    handle = auth.login("ui.admin", password)
    window = MainWindow(AppConfig(tmp_path), database, service, auth=auth, handle=handle)

    def finish_camera(widget):
        widget.close()
        qtbot.waitUntil(lambda: widget.camera_controller.thread is None)

    qtbot.addWidget(window, before_close_func=finish_camera)
    window.show()
    yield window
    window.close()
    QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


def test_initial_dashboard_is_empty_and_preview_is_explicit(window):
    dashboard = window.pages["dashboard"]
    assert not dashboard.snapshot.is_demo
    assert dashboard.table.rowCount() == 0
    assert dashboard.empty_label.isVisible()
    assert dashboard.cards[0].value_label.text() == "0"


def test_preview_toggle_is_persistent_but_does_not_create_records(window, qtbot):
    qtbot.mouseClick(window.pages["dashboard"].preview_button, Qt.MouseButton.LeftButton)
    assert window.settings_service.load() == Preferences("en", True)
    assert window.pages["dashboard"].table.rowCount() == 4
    qtbot.mouseClick(window.pages["dashboard"].preview_button, Qt.MouseButton.LeftButton)
    assert not window.settings_service.load().demo_mode
    assert window.pages["dashboard"].table.rowCount() == 0


def test_activity_search_and_status_filter_combine(window, qtbot):
    window.save_preferences(Preferences("en", True))
    dashboard = window.pages["dashboard"]
    dashboard.search.setText("DEMO-002")
    assert dashboard.table.rowCount() == 1
    assert dashboard.table.item(0, 0).text() == "Omar Example"
    dashboard.status_filter.setCurrentIndex(dashboard.status_filter.findData("manual"))
    assert dashboard.table.rowCount() == 0
    qtbot.waitUntil(dashboard.empty_label.isVisible)
    dashboard.search.clear()
    assert dashboard.table.rowCount() == 1
    assert dashboard.table.item(0, 0).text() == "Lina Sample"


def test_settings_save_translates_and_mirrors_shell(window, qtbot):
    qtbot.mouseClick(window.nav_buttons["settings"], Qt.MouseButton.LeftButton)
    settings = window.pages["settings"]
    settings.language_combo.setCurrentIndex(settings.language_combo.findData("ar"))
    settings.demo_checkbox.setChecked(True)
    qtbot.mouseClick(settings.findChild(QPushButton, "saveButton"), Qt.MouseButton.LeftButton)
    assert window.settings_service.load() == Preferences("ar", True)
    assert window.active_page == "settings"
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert window.nav_buttons["dashboard"].text() == tr("dashboard", "ar")
    assert window.notice.text() == tr("saved", "ar")
    qtbot.waitUntil(
        lambda: window.centralWidget().findChild(QPushButton, "nav_dashboard").isVisible()
    )
    sidebar = window.centralWidget().findChild(QPushButton, "nav_dashboard")
    assert sidebar.mapTo(window, sidebar.rect().center()).x() > window.width() / 2


def test_revert_restores_saved_settings_without_saving(window, qtbot):
    window.navigate("settings")
    settings = window.pages["settings"]
    settings.language_combo.setCurrentIndex(1)
    settings.demo_checkbox.setChecked(True)
    qtbot.mouseClick(settings.findChild(QPushButton, "revertButton"), Qt.MouseButton.LeftButton)
    assert settings.language_combo.currentData() == "en"
    assert not settings.demo_checkbox.isChecked()
    assert window.settings_service.load() == Preferences()


def test_save_failure_keeps_existing_state_and_displays_error(window, monkeypatch):
    def fail(_preferences):
        raise OSError("Test disk failure")

    monkeypatch.setattr(window.settings_service, "save", fail)
    window.save_preferences(Preferences("ar", True))
    assert window.preferences == Preferences()
    assert window.settings_service.load() == Preferences()
    assert window.notice.isVisible()
    assert window.notice.text() == tr("save_error")


def test_database_failure_and_retry_are_visible(window, monkeypatch):
    monkeypatch.setattr(window.database, "is_available", lambda: False)
    window.refresh()
    assert window.notice.text() == tr("refresh_error")
    assert window.database_label.text() == tr("database_error")
    monkeypatch.setattr(window.database, "is_available", lambda: True)
    window.refresh()
    assert window.database_label.text() == tr("database_ready")
    assert window.notice.text() == tr("refreshed")


def test_sidebar_navigation_has_no_dead_buttons(window, qtbot):
    for key, _phase in PAGES:
        qtbot.mouseClick(window.nav_buttons[key], Qt.MouseButton.LeftButton)
        assert window.active_page == key
        assert window.stack.currentWidget().widget() is window.pages[key]
        assert window.nav_buttons[key].isChecked()


@pytest.mark.parametrize("language", ["en", "ar"])
def test_compact_window_reflows_without_horizontal_overflow(window, qtbot, language):
    window.save_preferences(Preferences(language, True))
    window.resize(1024, 768)
    qtbot.waitUntil(lambda: window.stack.currentWidget().viewport().width() >= 790)
    qtbot.waitUntil(lambda: window.pages["dashboard"]._columns == 3)
    dashboard = window.pages["dashboard"]
    viewport = window.stack.currentWidget().viewport()
    assert dashboard.minimumSizeHint().width() <= viewport.width()
    assert window.stack.currentWidget().horizontalScrollBar().maximum() == 0


def test_english_language_shortcut_restores_ltr(window, qtbot):
    window.save_preferences(Preferences("ar", False))
    qtbot.mouseClick(window.findChild(QPushButton, "languageButton"), Qt.MouseButton.LeftButton)
    assert window.settings_service.load().language == "en"
    assert window.layoutDirection() == Qt.LayoutDirection.LeftToRight
