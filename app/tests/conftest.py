import os
import secrets

import pytest

from app.database.connection import Database
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.consent_service import ConsentService
from app.services.course_service import CourseService
from app.services.department_service import DepartmentService
from app.services.enrollment_service import EnrollmentService
from app.services.lecture_service import LectureService
from app.services.student_service import StudentService
from app.services.user_service import UserService

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def mocked_camera_hardware(monkeypatch):
    # The entire automated suite must remain isolated from the user's real webcam.
    from app.tests.fake_camera import FakeCamera

    monkeypatch.setattr("app.camera.controller.QtCameraBackend", FakeCamera)


@pytest.fixture
def database(tmp_path):
    database = Database(tmp_path / "attendance.db")
    database.migrate()
    yield database
    database.close()


@pytest.fixture
def campus(database):
    return make_campus(database)


def make_campus(database):
    password = secrets.token_urlsafe(20)
    auth = AuthService(database)
    auth.setup_administrator("admin.test", "Synthetic Administrator", password)
    handle = auth.login("admin.test", password)
    users = UserService(auth, handle)
    instructor_id = users.save(
        username="instructor.test", full_name="Synthetic Instructor", password=password
    )
    instructor = auth.login("instructor.test", password)
    departments = DepartmentService(auth, handle)
    department_id = departments.save("Synthetic Engineering")
    students = StudentService(auth, handle)
    student_id = students.save(
        student_number="SYN-001",
        full_name="Synthetic Student",
        department_id=department_id,
        academic_year=1,
    )
    courses = CourseService(auth, handle)
    course_id = courses.save(
        code="SYN-101",
        name="Synthetic Computing",
        department_id=department_id,
        academic_year=1,
        instructor_id=instructor_id,
    )
    return dict(
        auth=auth,
        handle=handle,
        instructor=instructor,
        password=password,
        instructor_id=instructor_id,
        department_id=department_id,
        student_id=student_id,
        course_id=course_id,
        students=students,
        departments=departments,
        users=users,
        courses=courses,
        enrollments=EnrollmentService(auth, handle),
        consent=ConsentService(auth, handle),
        lectures=LectureService(auth, handle),
        audit=AuditService(auth, handle),
    )
