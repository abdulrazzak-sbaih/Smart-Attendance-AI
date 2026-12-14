from sqlalchemy import text

from app.services.dashboard_service import DashboardService


def test_empty_dashboard_does_not_invent_attendance():
    snapshot = DashboardService().snapshot(False)
    assert not snapshot.is_demo
    assert snapshot.lecture is None
    assert snapshot.confirmed == snapshot.attendance_rate == 0
    assert snapshot.activities == snapshot.weekly_rates == ()


def test_demo_totals_have_a_defined_denominator_and_no_absence_inference(database):
    snapshot = DashboardService().snapshot(True)
    assert snapshot.is_demo
    assert snapshot.confirmed == 52
    assert snapshot.roster_size == 60
    assert snapshot.attendance_rate == 87
    assert snapshot.pending_reviews == 3
    assert all(row.student_id.startswith("DEMO-") for row in snapshot.activities)
    assert all(row.status != "absent" for row in snapshot.activities)
    with database.engine.connect() as connection:
        assert connection.scalar(text("SELECT COUNT(*) FROM app_settings")) == 0
