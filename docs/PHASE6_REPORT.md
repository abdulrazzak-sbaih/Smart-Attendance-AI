# Phase 6 — manual attendance, review and reports

**14 December 2026 · Windows · Python 3.12.16 · application 0.6.0**

**276 tests passed.** Manual attendance is operational in the native desktop app.
The production biometric event adapter rejects every request. No camera action creates
attendance, no biometric authorization was provisioned, and no Phase 7 work was started.

## What staff can do

| Workflow | Behavior |
| --- | --- |
| Open a register | Select a scheduled lecture on an active course, configure late and excused rules, then open one session for that lecture. |
| Take attendance | Select an enrolled student, verify their ID privately and enter local arrival time or a specific decision. |
| Review | Propose a mark without confirming it. Confirm the proposal, reject it with a reason, or select the correct student and state with a reason. |
| Close | End new check-ins. Unmarked students remain unmarked. Staff can finish pending reviews and correct existing records after closing. |
| Correct or void | Supply a reason of 1–500 characters. The previous version remains in History. A void removes the entry from reports without destroying the history. Correct the voided row to restore it. |
| Report | Filter by student, course, lecture, date range, text and detail status. Select column headers to sort. Page through 25 results at a time. Export the full filtered selection. |

Administrators have university-wide access. Instructors require both the current
course assignment and the lecture assignment. The service checks the authenticated
session on every operation. Reassignment removes the former instructor's access.
A new instructor cannot view attendance for a lecture taught by another instructor.
An administrator retains access to the history. The camera is never needed.

The dashboard shows scoped check-ins, pending reviews, the most recently opened
session and attendance rates for up to five recent lecture dates with counted
decisions. Its synthetic preview remains separate. Use Refresh for current totals.

### Rules and interpretation

- One session per lecture. Opening requires a scheduled lecture. Closing is final.
  The schedule, teaching assignment and cancellation are protected once attendance
  exists. Complete the lecture after closing the session.
- The default grace period is 10 minutes. Staff can choose 0–180 minutes when opening.
  Automatic classification applies only to a deliberately submitted check-in. Arrival
  through the boundary is Present, later is Late. Staff can explicitly choose Present,
  Late, Excused or Absent. The entered clock time uses the lecture's local calendar day.
  Decision, session and revision timestamps use UTC.
- The roster uses active enrollments and keeps rows with existing marks or pending
  requests visible for historical review. The service revalidates student status,
  enrollment, course and department activity before accepting a mark. Inactive
  students cannot receive a new affirmative decision. An invalid entry can still be
  voided and a pending request can still be rejected.
- Student percentage is **100 × (Present + Late) ÷ counted decisions**, rounded to
  two decimals. The denominator includes Present, Late and explicitly recorded Absent.
  Excused is excluded by default. The session checkbox includes Excused in the
  denominator without granting attendance credit. These defaults are implementation
  choices for university review. Pending, unmarked, rejected and voided entries do
  not count. No eligible denominator produces a dash in the UI and an empty export cell.
- Reports represent decisions and pending proposals. A student with no entry in the
  date range is visible in their lecture roster but has no fabricated report row.
  Summary mode disables the status filter to avoid misleading percentages.
  A high rate on a partially marked roster can reflect a small denominator.
  Inspect **Counted** and **Pending review** alongside the percentage.

## Screenshots and example reports

The sample workspace contains nine fictitious students, one course and four lectures.
All notices in the screenshots are manual proposals. No real webcam, face image,
biometric sample or production database was used to generate these files.

| View | English | Arabic RTL |
| --- | --- | --- |
| Roster | [English roster](screenshots/phase6/roster-en.png) | [Arabic roster](screenshots/phase6/roster-ar.png) |
| Review | [English queue](screenshots/phase6/review-en.png) | [Arabic queue](screenshots/phase6/review-ar.png) |
| Reports | [English results](screenshots/phase6/reports-en.png) | [Arabic results](screenshots/phase6/reports-ar.png) |
| Detail CSV | [35 rows](examples/phase6/synthetic-details-en.csv) | [35 rows](examples/phase6/synthetic-details-ar.csv) |
| Summary Excel | [9 students](examples/phase6/synthetic-summary-en.xlsx) | [9 students](examples/phase6/synthetic-summary-ar.xlsx) |

The independent check reopened both workbooks, verified worksheet direction, checked for
formula cells and recomputed every percentage from its corresponding CSV. Both languages
agree on 17 Present, 8 Late, 4 Excused, 4 Absent and 2 Pending. A further student-lecture
pair was deliberately left unmarked. For example, DEMO-002 has 1 Present, 2 Late and
1 Absent, giving 3 attended out of 4 counted, or **75%**.

## Database migration and transaction safety

[Revision 0004](../app/database/migrations/versions/0004_attendance_and_review.py)
adds five tables to the existing 0001 → 0002 → 0003 chain. No previous migration was
removed or edited. The only initial row is the single security revision counter.

| Table | Purpose and safeguards |
| --- | --- |
| `attendance_sessions` | Lecture primary key, opening and closing operators and timestamps, fixed per-session rules |
| `attendance_records` | Unique lecture/student pair, latest status, source, local arrival, UTC creation and update, responsible user, version |
| `attendance_changes` | Append-only decisions keyed by record and version, including operator, reason, time and source |
| `attendance_reviews` | Original proposal, optional student, request time and author, decision, reason, reviewer and resulting record. Partial uniqueness for pending lecture/student proposals and unique external event IDs |
| `security_epoch` | A monotonically incremented counter shared across instances for gallery and eligibility changes |

Attendance writes use the existing SQLite immediate write transaction. The database
serializes competing writers. Service checks, version updates, revision snapshots
and audit entries commit or roll back together. A second writer with an old revision
or resolved review must refresh first. Foreign keys restrict deletion. Triggers
protect history, limit session and review transitions, validate enrollment on insert
and guard lecture changes. Downgrading a database with attendance sessions is refused.
Local administrator recovery accepts revisions 0002, 0003 and 0004.

Migration tests used disposable databases. An existing revision 0003 fixture included
an encrypted synthetic template, consent, enrollment, lecture, accounts and audits.
Every original table's contents were compared before and after upgrading. The template
decrypted successfully afterward. **The normal application database was not migrated,
reset or seeded during these checks.** The next normal launch applies pending revisions.
Keep a consistent protected backup before upgrading a deployed workspace.

## Phase 5 security follow-up

Immediate in-process invalidation remains in place. Five SQLite triggers advance the
shared revision on consent insertions, template insertion or deletion, changes to a
student's identity or eligibility fields, and changes to department activation.
During authorized synthetic matching a read-only SQLite connection checks this revision,
the operator's username, administrator role, activation and password version against
the baseline at recognition start. The check runs on each nominal 33 ms GUI display
tick before accepting results, even if no new camera frames arrive. A mismatch,
missing account or failed read cancels the job, clears display labels and pending
buffers, and invalidates late worker generations. Ordinary detector operation is separate.

Two regression tests used a second Windows Python process with its own authentication
service and connection. One withdrew consent and the other revoked the active operator.
With frame delivery stopped, the next display poll cleared the prior label and rejected
a queued result whose timestamp was deliberately fresh. Withdrawal also removed the
template. This tests the invalidation path independently of normal frame expiry.
The display timer is not a hard real-time guarantee. A blocked GUI or OS scheduling
delay can postpone a repaint. An unrelated gallery change conservatively cancels
matching. The ordinary workspace session timer remains five seconds.

### Future biometric event interface

`ReviewNotice` contains only a UUID and a result category. There is no student
identity, photo, embedding, score or template field. Production `authorize_notice`
always denies input. There is no registration hook from the camera or recognition
worker and no runtime test switch. Automated tests alone substitute an isolated
producer. Unknown, uncertain and recognized test notices become unassigned pending
items. Direct confirmation is forbidden until an authorized person identifies an
eligible roster member, enters an explicit decision and supplies a reason. Staff
may reject instead. All live authorization and consent gates remain in place.

No actual webcam or real biometric attendance test was performed in Phase 6.
Real enrollment and recognition remain locked. No authorized dataset or institutional
deployment approval exists here. False acceptance and rejection remain unmeasured.

## Validation log

| Check | Observed outcome |
| --- | --- |
| Complete suite | **276 passed, 0 failed, 0 errors, 0 skipped in 240.28 seconds** |
| Regression coverage | All 244 previous tests retained. The schema assertion expects the new tables and head. Shared fixture setup was factored into a reusable function. |
| New tests | 24 service, concurrency, export and cross-process cases, 6 bilingual UI cases and 2 migration/export-race cases |
| Native Windows Qt | Startup and shutdown in the isolated smoke directory exited 0. All 6 attendance UI tests separately passed with the Windows plugin in 29.46 seconds. These six are already counted in 276. |
| Migration checks | 0001, 0002, 0003 and 0004 in order, repeated head, Alembic schema comparison, empty 0004 → 0003 → head, foreign keys, integrity, secure deletion and trigger counts passed |
| Static checks | Ruff lint passed and the final format check passed for all 130 files examined |
| Dependencies | pip check passed, all 26 distributions matched the lock and the inventory was refreshed |
| Export examples | Four synthetic files reopened and reconciled. Arabic workbook RTL and English LTR verified. No formula cells found. |

The first targeted UI run exposed two failures using programmatic row selection in
compact RTL tables. The fixture now clicks the visible table cell and the page reads
the active selection model. The bilingual tests passed after the fix. The final Arabic
count direction was visually verified and the native widget tests rerun after that change.

## Security and remaining limitations

- Signed approval and consent checks from Phase 5 remain separate from manual attendance.
  There is no automatic absence, consequential recognition decision or liveness claim.
- Access assumes a trusted local OS and application installation. SQLite academic data,
  correction reasons and exported files are readable to anyone with filesystem access.
  Database triggers and audit entries cannot defend against a privileged database owner.
  Existing Windows DPAPI and backup limitations remain in
  [Consent and security](CONSENT_AND_SECURITY.md).
- Reports exclude correction reasons, consent data, secrets and biometric payloads.
  CSV is UTF-8 with BOM, quoted fields and formula-prefix protection. Excel serializes
  user strings as text. Protect exported copies and follow institutional retention
  rules. Revoking the source session cannot recall a file.
- Export performs a second scoped query before publication and refuses changed results
  or existing filenames. Filesystem and SQLite commits are separate. A process or system
  crash can leave a partial file. Rendering currently happens in memory on the UI thread.
  Large exports may temporarily slow interaction. No production-scale load test or Excel
  desktop compatibility certification was performed. Validation used openpyxl and csv.
- The roster is live and the session does not freeze names or department assignments.
  Reports resolve current names, student numbers and course codes. Historical decisions
  retain stable IDs and their original values. Previously displayed non-biometric data
  refresh on navigation or Refresh. Writes and exports always reauthorize.
- The app retains the existing same-day lecture model and the workstation's local
  wall clock. No overnight or multi-time-zone scheduling was added. No production
  deployment, real student test or Phase 7 work was performed.

## Changed files

The project has no Git metadata. This inventory describes the changes made in place.

- **Startup and packages** — `app/main.py`, `pyproject.toml`, `requirements.txt`,
  `requirements-lock.txt`, `docs/dependency-inventory.json`. Added openpyxl 3.1.5 and
  its et_xmlfile 2.0.0 dependency.
- **Schema** — `app/database/models.py` and
  `app/database/migrations/versions/0004_attendance_and_review.py`.
- **Services** — `app/services/attendance_service.py`, `report_service.py`, `audit.py`,
  `lecture_service.py`, `dashboard_service.py`, `university_dashboard_service.py`,
  `admin_recovery.py` and `app/core/attendance_labels.py`.
- **Cross-instance display** — `app/biometrics/invalidation.py`, `app/vision/controller.py`.
  The camera capture pipeline and recognition model weights were left intact.
- **UI** — `app/ui/i18n.py`, `phase6_strings.py`, `resources/theme.qss`,
  `widgets/attendance_chart.py`, `windows/attendance.py`, `windows/reports.py`,
  `windows/main_window.py` and `windows/dashboard.py`.
- **Tests and evidence** — `app/tests/conftest.py`, `test_database.py`, `test_attendance.py`,
  `test_attendance_ui.py`, `test_phase6_migration.py`, `scripts/render_phase6.py`,
  `docs/screenshots/phase6/` and `docs/examples/phase6/`.
- **Guides** — `README.md` and the files in `docs/` named `PHASE6_REPORT.md`,
  `VALIDATION.md`, `ARCHITECTURE.md`, `ADMIN_RECOVERY.md`, `CONSENT_AND_SECURITY.md`,
  `DEPENDENCIES_AND_MODELS.md` and `IMPLEMENTATION_PLAN.md`.

## Run on Windows

In PowerShell, launch the existing installation with the same account and data directory.

```powershell
# Run in PowerShell from the project root.
.\.venv\Scripts\python.exe main.py
```

Sign in and select **Attendance**. Choose a scheduled lecture and open its session.
The **Reports** page works independently of Camera Preview.

To repeat the checks, use the following commands in the project directory. The renderer
regenerates the named synthetic files in the documentation folders using temporary data.

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.render_phase6
.\.venv\Scripts\python.exe main.py --data-dir .local/phase6-windows-smoke --smoke-test
```
