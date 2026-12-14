# Smart Attendance AI.

[العربية](README.ar.md) · [Windows guide](docs/WINDOWS_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [Schema](docs/DATABASE.md) · [Validation](docs/VALIDATION.md)

A bilingual **Windows desktop application** for running a lecture, reviewing attendance decisions and exporting reports. Built with Python and PySide6 as an educational portfolio project. Everything runs locally after installation. No hosting, server, subscription, GPU or camera is required for attendance.

![English attendance roster showing manual check-in, student statuses and review actions with synthetic records](docs/screenshots/phase6/roster-en.png)

> **Privacy boundary**
> Staff make attendance decisions. A missing detection or an unmarked row never creates an absence. Real biometric enrollment and recognition remain disabled pending university authorization, privacy review and validation with an approved dataset. The screenshots and sample reports use fictional records and synthetic drawings.

## Try it on Windows

Start in the downloaded project folder with 64-bit Python 3.12 and PowerShell. The first install needs access to PyPI. If the `py` launcher is unavailable, use `python` after checking that `python --version` reports 3.12.

```powershell
py -3.12 -m venv .venv
$env:DISABLE_SQLALCHEMY_CEXT = '1'
.\.venv\Scripts\python.exe -m pip install --no-binary SQLAlchemy -r requirements-dev.txt -c requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py --data-dir .local/portfolio --demo
```

The commands use the pure-Python SQLAlchemy build tested on Windows. They leave system security settings unchanged. The [Windows guide](docs/WINDOWS_GUIDE.md) covers existing installs, troubleshooting, configuration and camera controls.

1. Create the first administrator with a username, full name and a password of 12–128 characters. There are no default credentials. Sign in and choose **العربية** or **English**.
2. Explore the labeled sample dashboard. `--demo` only changes the dashboard after login. It does not seed the database. Exit the preview to see your own totals.
3. To try the workflow, add a fictional instructor, department, student and course. Assign the instructor, enroll the student and schedule a lecture.
4. Open **Attendance**, select the lecture and open its session. Check a student in or send the decision for review. Close the session and open **Reports**.

For the next launch, use `.\.venv\Scripts\python.exe main.py --data-dir .local/portfolio` to return to the same accounts. Running `main.py` without a data override uses `%LOCALAPPDATA%\SmartAttendanceAI` by default. Startup applies pending Alembic migrations to the selected workspace. Keep demo data separate from any existing database.

## Explore the workflow

| Area | What you can do |
| --- | --- |
| Accounts | Sign in with Argon2id password verification, manage instructor access, revoke sessions and inspect audit history. |
| Academic records | Maintain departments, students, assigned courses, lecture times, enrollments and consent history. |
| Attendance | Record present, late, excused and absent decisions. A configurable grace period can classify a manually entered arrival time. |
| Review | Confirm, correct or reject pending proposals. Reasons and prior versions remain available for corrections and voids. |
| Reports | Filter by student, course, lecture or date. Sort, page and export all matching rows to CSV or Excel within the signed-in user's scope. |
| Optional vision | Start a local Qt Multimedia preview. YuNet detects faces on the CPU and reports size, blur and light quality. Track IDs expire and have no identity meaning. |

| Review queue · English | Reports · Arabic RTL |
| --- | --- |
| [![Pending attendance proposals](docs/screenshots/phase6/review-en.png)](docs/screenshots/phase6/review-en.png) | [![Arabic reports with right-to-left controls](docs/screenshots/phase6/reports-ar.png)](docs/screenshots/phase6/reports-ar.png) |

[Arabic roster](docs/screenshots/phase6/roster-ar.png) · [English reports](docs/screenshots/phase6/reports-en.png) · [Detection on drawings](docs/screenshots/phase4/synthetic-en.png) · [Settings](docs/screenshots/phase2/settings-demo-en.png)

**Sample exports** · [CSV details](docs/examples/phase6/synthetic-details-en.csv) and [Excel summary](docs/examples/phase6/synthetic-summary-en.xlsx) cover 35 rows for nine fictional students. The numerator counts present and late marks. Unmarked, pending and voided rows stay out of the denominator. Each session determines whether excused marks count.

## Design

```mermaid
flowchart TB
    UI["PySide6 desktop · English and Arabic"] --> S["Services · sessions, permissions and validation"]
    S --> D["SQLAlchemy transactions · SQLite · Alembic"]
    S --> R["Authorized CSV and Excel reports"]
    C["Opt-in camera worker"] --> F["Latest frame in memory"]
    F --> V["Optional YuNet worker"]
    F --> P["Preview and overlays"]
    V --> P
    P --> UI
```

The [service layer](app/services/) enforces access independently of the interface. Administrators manage all courses. Instructors can take attendance and export results for their assigned courses and lectures. The camera pipeline cannot write attendance.

The [database](docs/DATABASE.md) links each session to one lecture, enforces one record per student and lecture, and stores review decisions and revisions separately. Changes and their audit events commit together. See the [architecture notes](docs/ARCHITECTURE.md) and [model definitions](app/database/models.py).

## Verification

**Version 0.6.0 · Windows x64 · Python 3.12.16 · 14 December 2026**
The full local run passed **276 tests** with zero failures or skips. The same suite passed from a separate copy containing only Git-indexed files. It used temporary databases, a mocked camera and synthetic images. [Detailed results](docs/VALIDATION.md) distinguish those tests from earlier hardware checks.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
```

The [Windows workflow](.github/workflows/windows-ci.yml) runs these checks on a standard runner for public repositories. It includes a separate startup smoke test and requires no camera, cloud credentials or deployment target.

## Scope and roadmap

| Status | Work |
| --- | --- |
| Implemented | [Desktop foundation](docs/PHASE1_VALIDATION.md), [accounts and university records](docs/PHASE2_REPORT.md), [camera preview](docs/PHASE3_REPORT.md), [offline detection](docs/PHASE4_REPORT.md) and [manual attendance, review and reporting](docs/PHASE6_REPORT.md). |
| Tested with synthetic inputs only | [Phase 5 matching and template safeguards](docs/PHASE5_REPORT.md). No institutional approval, real student templates or validated thresholds are supplied. |
| Planned, unstarted | Additional privacy and retention checks, managed backup and restore, and Windows packaging. See the [roadmap](docs/IMPLEMENTATION_PLAN.md). |

This is a local educational build. SQLite and exported reports are readable files. Protect them with Windows account and file permissions. A user who controls the files can bypass application controls. Quality feedback cannot prove identity or liveness. Real-world false acceptance and rejection rates are unmeasured. Read [security guidance](SECURITY.md) before using the project.

## License

Original application code is distributed under the [MIT License](LICENSE). The bundled YuNet and SFace weights have [separate licenses and provenance](docs/DEPENDENCIES_AND_MODELS.md). Qt, OpenCV and the other Python dependencies retain their own terms.
