"""Render real native widgets and drive attendance without entering Camera Preview."""

from datetime import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from app.core.config import AppConfig
from app.main import apply_theme
from app.services.settings_service import Preferences, SettingsService
from app.tests.test_attendance import lecture
from app.ui.i18n import tr
from app.ui.windows.main_window import MainWindow


@pytest.fixture(params=[("en", "instructor"), ("ar", "handle")])
def school(request, campus, database, tmp_path, qtbot, qapp):
    apply_theme(qapp)
    c = campus
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    lid = lecture(c)
    language, role = request.param
    window = MainWindow(
        AppConfig(tmp_path), database, SettingsService(database), auth=c["auth"], handle=c[role]
    )
    qtbot.addWidget(window)
    window.resize(1024, 768)
    window.show()
    window.save_preferences(Preferences(language, False))
    window.navigate("records")
    page = window.pages["records"]
    assert page.lectures.currentData() == lid
    assert page.table.rowCount() == 1
    page.grace.setValue(5)
    page.open_button.click()
    assert page.register["opened"] and page.register["grace_minutes"] == 5
    yield window, page
    window.close()
    QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


def dialog(page, action, qtbot):
    QApplication.processEvents()
    item = page.table.item(0, 0)
    page.table.scrollToItem(item)
    qtbot.mouseClick(
        page.table.viewport(),
        Qt.MouseButton.LeftButton,
        pos=page.table.visualItemRect(item).center(),
    )
    assert page.actions[action].isEnabled()
    form = page.make_dialog(action, page.selected())
    qtbot.addWidget(form)
    form.show()
    return form


def test_manual_review_and_correction_dialog(school, qtbot, monkeypatch):
    w, p = school
    flag = dialog(p, "flag", qtbot)
    flag.inputs["att_time"].setTime(time(9, 3))
    flag.save_button.click()
    assert flag.result() == 1, flag.error.text()
    p.review_button.click()
    assert p.reviewing and p.table.rowCount() == 1
    confirm = dialog(p, "confirm", qtbot)
    confirm.save()
    assert confirm.error.text() == tr("confirmation_required", p.language)
    confirm.inputs["att_confirm"].setChecked(True)
    confirm.save()
    assert confirm.result() == 1, confirm.error.text()
    p.roster_button.click()
    assert p.rows[0]["status"] == "present"
    correct = dialog(p, "correct", qtbot)
    correct.inputs["att_col_status"].setCurrentIndex(1)
    correct.save()
    assert correct.error.text() == tr("att_reason_required", p.language)
    correct.inputs["att_reason"].setPlainText("Desk verification")
    correct.save()
    assert correct.result() == 1, correct.error.text()
    p.reload()
    assert p.rows[0]["status"] == "late"
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    p.close_button.click()
    assert p.register["closed"]
    w.refresh()
    dashboard = w.pages["dashboard"].snapshot
    assert dashboard.confirmed == 1 and dashboard.attendance_rate == 100
    assert dashboard.weekly_rates == (100,)
    assert not w.camera_controller.running


def test_manual_check_and_bilingual_report_controls(school, qtbot, monkeypatch, tmp_path):
    w, p = school
    form = dialog(p, "check", qtbot)
    form.inputs["att_time"].setTime(time(9, 30))
    form.save()
    assert form.result() == 1, form.error.text()
    p.reload()
    assert p.rows[0]["status"] == "late"
    w.navigate("reports")
    page = w.pages["reports"]
    assert page.table.rowCount() == 1
    page.view.setCurrentIndex(1)
    assert page.table.item(0, 8).text() == "100%"
    page.search.setText("nobody")
    page.apply()
    assert page.table.rowCount() == 0
    page.reset()
    page.sort(1)
    assert page.table.rowCount() == 1
    target = tmp_path / "sample.xlsx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    page.export("xlsx")
    assert target.exists()
    assert not w.camera_controller.running


def test_compact_attendance_views(school, qtbot):
    w, p = school
    for key in ("records", "reports"):
        w.navigate(key)
        page = w.pages[key]
        QApplication.processEvents()
        assert page.isRightToLeft() == (page.language == "ar")
        assert w.stack.currentWidget().horizontalScrollBar().maximum() == 0
        assert page.minimumSizeHint().width() <= w.stack.currentWidget().viewport().width()
        if key == "records":
            p.review_button.click()
            QApplication.processEvents()
            assert w.stack.currentWidget().horizontalScrollBar().maximum() == 0
