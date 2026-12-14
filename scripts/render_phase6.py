"""Render a synthetic instructor workspace and export non-biometric demonstration reports."""

import os
import secrets
from datetime import date, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication

from app.core.config import PROJECT_ROOT, AppConfig
from app.database.connection import Database
from app.main import apply_theme
from app.services.attendance_service import AttendanceService
from app.services.auth_service import AuthService
from app.services.course_service import CourseService
from app.services.department_service import DepartmentService
from app.services.enrollment_service import EnrollmentService
from app.services.lecture_service import LectureService
from app.services.report_service import ReportFilter, ReportService
from app.services.settings_service import Preferences, SettingsService
from app.services.student_service import StudentService
from app.services.user_service import UserService
from app.ui.windows.main_window import MainWindow


def seed(database):
    secret = secrets.token_urlsafe(24)
    auth = AuthService(database)
    auth.setup_administrator("qa.admin", "Test Administrator", secret)
    admin = auth.login("qa.admin", secret)
    teacher = UserService(auth, admin).save(
        username="demo.instructor", full_name="Test Instructor", password=secret
    )
    dep = DepartmentService(auth, admin).save("Synthetic Science")
    course = CourseService(auth, admin).save(
        code="CS 214",
        name="Data Structures",
        department_id=dep,
        academic_year=2,
        instructor_id=teacher,
    )
    ids = []
    for i, name in enumerate(
        (
            "Amal Demo",
            "Daniel Sample",
            "Hala Test",
            "Iris Example",
            "Jana Demo",
            "Karim Sample",
            "Mariam Test",
            "Nora Example",
            "Sam Demo",
        ),
        1,
    ):
        student = StudentService(auth, admin).save(
            student_number=f"DEMO-{i:03d}", full_name=name, department_id=dep, academic_year=2
        )
        EnrollmentService(auth, admin).enroll(student, course)
        ids.append(student)
    handle = auth.login("demo.instructor", secret)
    attendance = AttendanceService(auth, handle)
    for day in range(4):
        lid = LectureService(auth, handle).save(
            course_id=course,
            instructor_id=teacher,
            lecture_date=date(2026, 12, 1) + timedelta(days=day * 3),
            start_time=time(9),
            end_time=time(10, 30),
            classroom="Lab 04",
        )
        attendance.open_session(lid)
        for i, sid in enumerate(ids):
            if day == 3 and i >= 4:
                if i == 8:
                    continue
                case = attendance.request_review(
                    lid, sid, "present", attendance_time=time(9, i + 2)
                )
                if i == 6:
                    attendance.decide(case, "confirmed")
                if i == 7:
                    attendance.decide(
                        case,
                        "corrected",
                        student_id=sid,
                        status="late",
                        attendance_time=time(9, 18),
                        reason="Verified arrival at the desk",
                    )
            else:
                state = (
                    "present",
                    "late",
                    "excused",
                    "absent",
                    "present",
                    "present",
                    "present",
                    "late",
                    "present",
                )[(i + day * 2) % 9 if day < 3 else i]
                attendance.check_in(
                    lid, sid, state, attendance_time=time(9, 16 if state == "late" else i)
                )
        if day < 3:
            attendance.close_session(lid)
    auth.logout(admin)
    return auth, handle


def main():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication([])
    apply_theme(app)
    output = PROJECT_ROOT / "docs/screenshots/phase6"
    samples = PROJECT_ROOT / "docs/examples/phase6"
    for folder in (output, samples):
        folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        config = AppConfig(Path(folder))
        db = Database(config.database_path)
        db.migrate()
        auth, handle = seed(db)
        window = MainWindow(config, db, SettingsService(db), auth=auth, handle=handle)
        window.resize(1450, 960)
        window.show()
        reports = ReportService(auth, handle)
        for language in ("en", "ar"):

            def shot(screen, language=language):
                app.processEvents()
                app.processEvents()
                assert not window.camera_controller.running
                assert window.grab().save(str(output / f"{screen}-{language}.png"))

            window.save_preferences(Preferences(language, False))
            window.notice.setText("SYNTHETIC DATA   /   بيانات تجريبية")
            window.navigate("records")
            page = window.pages["records"]
            page.table.setCurrentCell(8, 0)
            assert page.actions["check"].isEnabled()
            shot("roster")
            page.review_button.click()
            page.table.setCurrentCell(0, 0)
            assert page.actions["confirm"].isEnabled()
            shot("review")
            window.navigate("reports")
            page = window.pages["reports"]
            page.view.setCurrentIndex(1)
            assert page.table.rowCount() == 9
            shot("reports")
            for ext, summary in (("csv", False), ("xlsx", True)):
                name = f"synthetic-{'summary' if summary else 'details'}-{language}.{ext}"
                dest = Path(folder) / name
                count = reports.export(dest, ReportFilter(summary=summary), language=language)
                (samples / name).write_bytes(dest.read_bytes())
                print(name, count)
        window.close()
        db.close()


if __name__ == "__main__":
    main()
