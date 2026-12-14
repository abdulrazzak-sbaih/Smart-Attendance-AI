"""Render actual Qt widgets with isolated synthetic records for visual QA.

Run from the repository root: python -m scripts.render_preview
No screen capture, camera access or real student data is involved.
"""

import os
import secrets
from datetime import date, time
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.core.config import PROJECT_ROOT, AppConfig  # noqa: E402
from app.database.connection import Database  # noqa: E402
from app.main import apply_theme  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402
from app.services.consent_service import ConsentService  # noqa: E402
from app.services.course_service import CourseService  # noqa: E402
from app.services.department_service import DepartmentService  # noqa: E402
from app.services.enrollment_service import EnrollmentService  # noqa: E402
from app.services.lecture_service import LectureService  # noqa: E402
from app.services.settings_service import Preferences, SettingsService  # noqa: E402
from app.services.student_service import StudentService  # noqa: E402
from app.services.user_service import UserService  # noqa: E402
from app.ui.windows.login import LoginWindow  # noqa: E402
from app.ui.windows.main_window import MainWindow  # noqa: E402


def main() -> None:
    application = QApplication([])
    apply_theme(application)
    print(f"Qt platform: {application.platformName()}")
    output = PROJECT_ROOT / "docs/screenshots"
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="smart-attendance-preview-") as temporary:
        config = AppConfig(Path(temporary))
        database = Database(config.database_path)
        database.migrate()
        auth = AuthService(database)
        output = output / "phase2"
        output.mkdir(exist_ok=True)

        def capture(widget, filename):
            widget.show()
            for _ in range(8):
                application.processEvents()
            assert widget.isVisible() and widget.winId()
            path = output / filename
            if not widget.grab().save(str(path)):
                raise RuntimeError(f"Could not save {path.name}")
            print(path.name)

        login = LoginWindow(auth)
        capture(login, "setup-en.png")
        login.language = "ar"
        login.build()
        capture(login, "setup-ar.png")
        password = secrets.token_urlsafe(24)
        auth.setup_administrator("preview.admin", "Synthetic Administrator", password)
        login.language = "en"
        login.build()
        capture(login, "login-en.png")
        login.close()
        handle = auth.login("preview.admin", password)
        teacher = UserService(auth, handle).save(
            username="preview.teacher",
            full_name="مدرّس تجريبي / Demo Instructor",
            password=secrets.token_urlsafe(24),
        )
        department = DepartmentService(auth, handle).save("Engineering · قسم تجريبي")
        course = CourseService(auth, handle).save(
            code="DEMO-101",
            name="Synthetic Computing",
            department_id=department,
            academic_year=2,
            instructor_id=teacher,
            description="Synthetic records for visual validation only.",
        )
        students = StudentService(auth, handle)
        consent = ConsentService(auth, handle)
        for index, name in enumerate(("طالب تجريبي ١", "Demo Student Two", "طالبة تجريبية ٣"), 1):
            student = students.save(
                student_number=f"DEMO-00{index}",
                full_name=name,
                department_id=department,
                academic_year=2,
            )
            EnrollmentService(auth, handle).enroll(student, course)
            consent.record(student, "granted" if index != 2 else "refused", explicit=True)
            if index == 3:
                consent.record(student, "withdrawn")
        LectureService(auth, handle).save(
            course_id=course,
            instructor_id=teacher,
            lecture_date=date(2027, 1, 5),
            start_time=time(9),
            end_time=time(10),
            classroom="Demo B-204",
        )
        service = SettingsService(database, auth=auth, handle=handle)
        service.save(Preferences("en", True))
        # Settings prints absolute paths. Only the UI gets a fictional display root,
        # while every actual database operation stays in the temporary directory.
        display = AppConfig(Path("C:/Demo/SmartAttendanceAI" if os.name == "nt" else "/demo/app"))
        window = MainWindow(display, database, service, auth=auth, handle=handle)
        window.show()
        for language, page, width, height, filename in (
            ("en", "dashboard", 1440, 1040, "dashboard-en.png"),
            ("ar", "dashboard", 1440, 1040, "dashboard-ar.png"),
            ("en", "dashboard", 1024, 768, "dashboard-compact.png"),
            ("en", "students", 1440, 960, "students-en.png"),
            ("ar", "students", 1440, 960, "students-ar.png"),
            ("ar", "students", 1024, 768, "students-ar-compact.png"),
            ("en", "departments", 1280, 900, "departments-en.png"),
            ("en", "users", 1440, 960, "users-en.png"),
            ("en", "courses", 1440, 960, "courses-en.png"),
            ("en", "lectures", 1440, 960, "lectures-en.png"),
            ("en", "enrollments", 1440, 960, "enrollments-en.png"),
            ("en", "privacy", 1440, 960, "consent-en.png"),
            ("ar", "privacy", 1024, 768, "consent-ar-compact.png"),
            ("en", "audit", 1440, 960, "audit-en.png"),
            ("en", "settings", 1280, 900, "settings-demo-en.png"),
        ):
            window.save_preferences(Preferences(language, False))
            window.notice.hide()
            window.navigate(page)
            window.resize(width, height)
            capture(window, filename)
        window.save_preferences(Preferences("ar", False))
        dialog = window.pages["privacy"].make_dialog()
        capture(dialog, "consent-form-ar.png")
        dialog.close()
        window.close()
        application.processEvents()
        database.close()


if __name__ == "__main__":
    main()
