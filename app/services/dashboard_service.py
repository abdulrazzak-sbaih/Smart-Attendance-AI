"""Read-only dashboard presentation data, isolated from attendance writes.

Synthetic examples are never inserted into SQLite and never represent recognition.
No absent status is inferred from missing recognition or unresolved observations.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Activity:
    student_id: str
    name_en: str
    name_ar: str
    course: str
    time: str
    status: str


@dataclass(frozen=True)
class DashboardSnapshot:
    is_demo: bool = False
    total_students: int = 0
    active_courses: int = 0
    lecture: str | None = None
    roster_size: int = 0
    present: int = 0
    late: int = 0
    manually_verified: int = 0
    pending_reviews: int = 0
    weekly_rates: tuple[int, ...] = ()
    rate_labels: tuple[str, ...] = ()
    activities: tuple[Activity, ...] = ()

    @property
    def confirmed(self) -> int:
        return self.present + self.late + self.manually_verified

    @property
    def attendance_rate(self) -> int:
        return round(100 * self.confirmed / self.roster_size) if self.roster_size else 0


class DashboardService:
    def snapshot(self, demo_mode: bool) -> DashboardSnapshot:
        if not demo_mode:
            return DashboardSnapshot()
        return DashboardSnapshot(
            is_demo=True,
            total_students=248,
            active_courses=12,
            lecture="CS 301",
            roster_size=60,
            present=46,
            late=4,
            manually_verified=2,
            pending_reviews=3,
            weekly_rates=(82, 90, 85, 94, 87),
            activities=(
                Activity("DEMO-001", "Maya Sample", "مايا التجريبية", "CS 301", "09:14", "present"),
                Activity("DEMO-002", "Omar Example", "عمر التجريبي", "CS 301", "09:13", "late"),
                Activity("DEMO-003", "Lina Sample", "لينا التجريبية", "CS 301", "09:12", "manual"),
                Activity("DEMO-004", "Adam Example", "آدم التجريبي", "CS 301", "09:11", "present"),
            ),
        )
