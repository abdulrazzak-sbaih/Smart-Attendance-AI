"""Exercise real native forms, authentication transitions and Arabic layouts."""

import secrets

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QMessageBox

from app.core.config import AppConfig
from app.core.errors import AccessDenied
from app.main import apply_theme
from app.services.auth_service import AuthService
from app.services.settings_service import Preferences, SettingsService
from app.ui.controller import DesktopController
from app.ui.dialogs.record_dialog import RecordDialog
from app.ui.i18n import tr
from app.ui.windows.login import LoginWindow
from app.ui.windows.main_window import MainWindow
from app.ui.windows.management import SERVICES


@pytest.fixture
def workspace(campus, database, tmp_path, qtbot, qapp):
    apply_theme(qapp)
    c = campus
    window = MainWindow(
        AppConfig(tmp_path), database, SettingsService(database), auth=c["auth"], handle=c["handle"]
    )
    qtbot.addWidget(window)
    window.show()
    yield window
    window.close()
    QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


def set_input(dialog, key, value):
    widget = dialog.inputs[key]
    if hasattr(widget, "findData"):
        widget.setCurrentIndex(widget.findData(value))
    elif hasattr(widget, "setChecked"):
        widget.setChecked(value)
    elif hasattr(widget, "setText"):
        widget.setText(value)
    else:
        widget.setValue(value)


def save_form(page, qtbot, values, editing=False):
    dialog = page.make_dialog(editing)
    qtbot.addWidget(dialog)
    dialog.show()
    for key, value in values.items():
        set_input(dialog, key, value)
    qtbot.mouseClick(dialog.save_button, Qt.MouseButton.LeftButton)
    assert dialog.result() == QDialog.DialogCode.Accepted, dialog.error.text()
    page.reload()
    return dialog


def test_first_run_form_creates_only_chosen_account(database, qtbot, qapp):
    apply_theme(qapp)
    auth = AuthService(database)
    window = LoginWindow(auth, "ar")
    qtbot.addWidget(window)
    window.show()
    assert window.setup_mode and window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert not window.inputs["username"].text()
    assert window.inputs["password"].echoMode() == QLineEdit.EchoMode.Password
    password = secrets.token_urlsafe(20)
    for key, value in {
        "username": "chosen.admin",
        "full_name": "مسؤول تجريبي",
        "password": password,
        "confirm_password": "mismatch",
    }.items():
        window.inputs[key].setText(value)
    window.submit()
    assert window.error.text() == tr("password_mismatch", "ar")
    assert auth.needs_setup()
    window.inputs["confirm_password"].setText(password)
    with qtbot.waitSignal(window.authenticated, timeout=10000) as emitted:
        qtbot.mouseClick(window.submit_button, Qt.MouseButton.LeftButton)
    assert auth.current(emitted.args[0]).username == "chosen.admin"
    assert all(not widget.text() for widget in window.inputs.values())
    auth.logout(emitted.args[0])


def test_login_failure_then_login_and_logout_transition(campus, database, qtbot, tmp_path):
    c = campus
    controller = DesktopController(AppConfig(tmp_path), database, c["auth"])
    controller.show_login()
    login = controller.login_window
    qtbot.addWidget(login)
    assert not login.setup_mode
    login.inputs["username"].setText("admin.test")
    login.inputs["password"].setText("wrong")
    login.submit()
    qtbot.waitUntil(lambda: not login.busy, timeout=10000)
    assert login.error.text() == tr("invalid_credentials")
    assert not login.inputs["password"].text()
    login.inputs["password"].setText(c["password"])
    login.submit()
    qtbot.waitUntil(lambda: controller.workspace is not None, timeout=10000)
    window = controller.workspace
    qtbot.addWidget(window)
    assert window.isVisible() and controller.login_window is None
    handle = window.handle
    window.request_logout()
    assert not c["auth"].is_valid(handle)
    assert controller.login_window.isVisible() and controller.workspace is None
    qtbot.addWidget(controller.login_window)
    controller.close()


def test_native_management_forms_write_and_edit_records(workspace, campus, qtbot):
    c = campus
    pages = workspace.pages
    save_form(pages["departments"], qtbot, {"name": "UI Engineering"})
    department = next(r["id"] for r in c["departments"].list() if r["name"] == "UI Engineering")
    save_form(
        pages["users"],
        qtbot,
        {
            "username": "ui.teacher",
            "full_name": "مدرّس تجريبي",
            "password": secrets.token_urlsafe(20),
        },
    )
    instructor = next(r["id"] for r in c["users"].list() if r["username"] == "ui.teacher")
    save_form(
        pages["students"],
        qtbot,
        {
            "student_number": "UI-001",
            "full_name": "طالب تجريبي",
            "department_id": department,
            "academic_year": 2,
        },
    )
    student = c["students"].list("UI-001")[0]["id"]
    save_form(
        pages["courses"],
        qtbot,
        {
            "code": "UI-101",
            "name": "UI Course",
            "department_id": department,
            "instructor_id": instructor,
        },
    )
    course = c["courses"].list("UI-101")[0]["id"]
    save_form(
        pages["lectures"],
        qtbot,
        {"course_id": course, "instructor_id": instructor, "classroom": "UI Hall"},
    )
    save_form(pages["enrollments"], qtbot, {"student_id": student, "course_id": course})
    save_form(
        pages["privacy"], qtbot, {"student_id": student, "status": "granted", "explicit": True}
    )
    assert c["consent"].eligibility(student).valid_consent
    assert not c["consent"].eligibility(student).enrollment_enabled
    pages["students"].search.setText("UI-001")
    pages["students"].table.selectRow(0)
    save_form(pages["students"], qtbot, {"full_name": "Updated Student"}, editing=True)
    assert c["students"].details(student)["full_name"] == "Updated Student"
    workspace.refresh()
    assert workspace.pages["dashboard"].snapshot.total_students == 2


def test_form_errors_and_delete_confirmation_preserve_records(
    workspace, campus, qtbot, monkeypatch
):
    page = workspace.pages["students"]
    page.reload()
    dialog = page.make_dialog()
    qtbot.addWidget(dialog)
    dialog.save()
    assert dialog.error.text() == tr("invalid_input")
    assert len(campus["students"].list()) == 1
    page.table.selectRow(0)
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    page.remove_record()
    assert len(campus["students"].list()) == 1
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    page.remove_record()
    assert not campus["students"].list()


@pytest.mark.parametrize("language", ["en", "ar"])
def test_management_pages_and_forms_fit_compact_bilingual_window(workspace, qtbot, language):
    workspace.save_preferences(Preferences(language, False))
    workspace.resize(1024, 768)
    direction = (
        Qt.LayoutDirection.RightToLeft if language == "ar" else Qt.LayoutDirection.LeftToRight
    )
    for key in SERVICES:
        workspace.navigate(key)
        page = workspace.pages[key]
        QApplication.processEvents()
        viewport = workspace.stack.currentWidget().viewport()
        assert page.layoutDirection() == direction
        assert page.minimumSizeHint().width() <= viewport.width(), key
        assert workspace.stack.currentWidget().horizontalScrollBar().maximum() == 0, key
        if key != "audit":
            dialog = page.make_dialog()
            qtbot.addWidget(dialog)
            dialog.show()
            QApplication.processEvents()
            assert dialog.layoutDirection() == direction
            assert all(widget.accessibleName() for widget in dialog.inputs.values())
            dialog.close()


def test_instructor_ui_and_cached_details_follow_current_assignment(
    campus, database, qtbot, tmp_path
):
    c = campus
    c["enrollments"].enroll(c["student_id"], c["course_id"])
    window = MainWindow(
        AppConfig(tmp_path),
        database,
        SettingsService(database),
        auth=c["auth"],
        handle=c["instructor"],
    )
    qtbot.addWidget(window)
    window.show()
    assert not {"users", "departments", "privacy", "audit", "settings"} & window.pages.keys()
    assert "add" not in window.pages["students"].actions
    assert "add" in window.pages["lectures"].actions
    window.navigate("students")
    page = window.pages["students"]
    page.table.selectRow(0)
    c["courses"].save(
        identifier=c["course_id"],
        code="SYN-101",
        name="Reassigned",
        department_id=c["department_id"],
        academic_year=1,
    )
    with pytest.raises(AccessDenied):
        page.selected()
    c["users"].save(
        identifier=c["instructor_id"],
        username="instructor.test",
        full_name="Instructor",
        active=False,
    )
    with qtbot.waitSignal(window.logout_requested):
        window.check_session()
    assert not window.isVisible()
    window.close()


def test_change_password_dialog_revokes_workspace(workspace, campus, qtbot):
    password = secrets.token_urlsafe(20)

    def fill():
        dialog = workspace.findChild(RecordDialog)
        set_input(dialog, "old_password", campus["password"])
        set_input(dialog, "new_password", password)
        set_input(dialog, "confirm_password", password)
        dialog.save()

    QTimer.singleShot(0, fill)
    with qtbot.waitSignal(workspace.logout_requested, timeout=10000):
        workspace.change_password()
    assert not campus["auth"].is_valid(workspace.handle)
    assert campus["auth"].login("admin.test", password)
