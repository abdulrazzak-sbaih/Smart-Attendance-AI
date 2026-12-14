"""Real Qt controls and workers driven only by a geometric drawing."""

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from app.biometrics import policy, vault
from app.biometrics.embedding import SFace
from app.core.config import AppConfig
from app.main import apply_theme
from app.services.settings_service import Preferences, SettingsService
from app.tests.biometric_support import DrawingCamera, SyntheticIssuer
from app.ui.i18n import tr
from app.ui.windows.main_window import MainWindow


@pytest.fixture
def live(campus, database, tmp_path, qtbot, qapp, request):
    apply_theme(qapp)
    role, language = getattr(request, "param", ("handle", "en"))
    window = MainWindow(
        AppConfig(tmp_path),
        database,
        SettingsService(database),
        auth=campus["auth"],
        handle=campus[role],
    )
    controller = window.camera_controller
    controller.factory = DrawingCamera
    if language == "ar":
        window.save_preferences(Preferences(language, False))
    window.resize(1050, 750)

    def cleanup(widget):
        widget.close()
        qtbot.waitUntil(lambda: not controller.running, timeout=8000)

    # Drain both Qt threads before pytest-qt schedules QObject deletion.
    qtbot.addWidget(window, before_close_func=cleanup)
    try:
        window.show()
        window.navigate("live")
        qtbot.waitUntil(lambda: bool(controller.devices) and controller.state == "camera_stopped")
        page = window.pages["live"]
        page.start_button.click()
        qtbot.waitUntil(lambda: controller.state == "camera_active")
        page.detection_toggle.click()
        qtbot.waitUntil(
            lambda: bool(controller.detection.result and controller.detection.result.faces)
        )
        yield window, page, page.biometric, controller.detection
    finally:
        QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)


def dialog_click(control, *, accept=True):
    clicked = []

    def choose():
        dialog = QApplication.activeModalWidget()
        if not isinstance(dialog, QMessageBox):
            return
        role = QMessageBox.ButtonRole.AcceptRole if accept else QMessageBox.ButtonRole.RejectRole
        for button in dialog.buttons():
            if dialog.buttonRole(button) == role:
                clicked.append(True)
                button.click()
                return
        dialog.reject()

    QTimer.singleShot(30, choose)
    control.click()
    assert clicked


def select_student(bio, campus):
    bio.manage.click()
    bio.students.setCurrentIndex(bio.students.findData(campus["student_id"]))


def setup_authorized(bio, campus, monkeypatch, tmp_path, qtbot):
    issuer = SyntheticIssuer(tmp_path, "admin.test")
    monkeypatch.setattr(policy, "PUBLIC_KEY", issuer.public)
    campus["consent"].record(campus["student_id"], "granted", explicit=True)
    select_student(bio, campus)
    assert bio.enroll.isEnabled()
    dialog_click(bio.enroll, accept=False)
    assert not bio.d.job
    dialog_click(bio.enroll)
    qtbot.waitUntil(lambda: not bio.d.job, timeout=5000)
    assert bio.status.text() == tr("bio_enrolled", bio.language)
    assert not bio.enroll.isEnabled()
    bio.review.click()
    assert "SFace" in bio.info.text()
    return issuer


@pytest.mark.parametrize("live", [("handle", "en"), ("handle", "ar")], indirect=True)
def test_locked_ui_cannot_call_embeddings(live, campus, monkeypatch, qtbot):
    _, page, bio, d = live
    calls = []

    def reject(*args):
        calls.append(True)
        raise AssertionError

    monkeypatch.setattr(SFace, "embed", reject)
    assert page.isRightToLeft() == (bio.language == "ar")
    campus["consent"].record(campus["student_id"], "granted", explicit=True)
    select_student(bio, campus)
    assert not bio.enroll.isEnabled() and bio.info.text() == tr("bio_no_approval", bio.language)
    bio.manage.click()
    bio.toggle.click()
    assert not bio.toggle.isChecked() and bio.status.text() == tr("bio_no_approval", bio.language)
    sample = d.result.completed_at
    qtbot.waitUntil(lambda: d.result is not None and d.result.completed_at > sample)
    assert not calls and not d.job and not d.result.matches
    assert d.biometrics.review(campus["student_id"]) is None


@pytest.mark.parametrize("event", ["withdraw", "remove", "revoke", "disable", "logout"])
def test_immediate_clear_and_reject_late_frame(live, campus, monkeypatch, tmp_path, qtbot, event):
    _, page, bio, d = live
    setup_authorized(bio, campus, monkeypatch, tmp_path, qtbot)
    bio.manage.click()
    dialog_click(bio.toggle)
    qtbot.waitUntil(lambda: "SYN-001" in bio.results.text(), timeout=5000)
    old = d.result
    job = d.job
    assert old.matches and page.preview.detection_result.matches
    sid = campus["student_id"]
    if event == "withdraw":
        campus["consent"].record(sid, "withdrawn")
        assert d.biometrics.review(sid) is None
    elif event == "remove":
        d.biometrics.remove(sid, confirmed=True)
    elif event == "revoke":
        campus["users"].revoke_sessions(campus["auth"].actor_id(campus["handle"]))
    elif event == "logout":
        campus["auth"].logout(campus["handle"])
    else:
        bio.toggle.click()
    # No Qt wait or additional frame allowed before this assertion.
    assert not d.job and job.cancelled.is_set() and not bio.results.text()
    assert not page.preview.detection_result.matches and not bio.toggle.isChecked()
    d.outputs.put(old)
    d.poll()
    assert not d.result.matches and not bio.results.text()


def test_unreadable_key_stops_recognition_and_ui_removal_still_works(
    live, campus, monkeypatch, tmp_path, qtbot
):
    _, _, bio, d = live
    issuer = setup_authorized(bio, campus, monkeypatch, tmp_path, qtbot)
    bio.manage.click()

    def fail(*_args, **_kwargs):
        raise OSError("private diagnostic")

    monkeypatch.setattr(vault, "_dpapi", fail)
    dialog_click(bio.toggle)
    qtbot.waitUntil(lambda: not d.job)
    assert bio.status.text() == tr("bio_key_error", "en")
    assert not bio.results.text() and d.enabled
    issuer.public.unlink()
    select_student(bio, campus)
    dialog_click(bio.remove, accept=False)
    assert d.biometrics.review(campus["student_id"])
    dialog_click(bio.remove)
    assert d.biometrics.review(campus["student_id"]) is None
    assert not bio.enroll.isEnabled()


@pytest.mark.parametrize("live", [("instructor", "en"), ("handle", "ar")], indirect=True)
def test_manual_roster_stops_camera_without_matching(live, qtbot):
    window, _, bio, d = live
    if not bio.admin:
        assert bio.manage.isHidden() and bio.toggle.isHidden()
    dialog_click(bio.manual)
    assert window.active_page == "enrollments" and not d.job
    qtbot.waitUntil(lambda: window.camera_controller.state == "camera_stopped")
