# Windows user guide

[Project overview](../README.md) · [العربية](../README.ar.md)

Native university management using Python, PySide6, SQLAlchemy, SQLite and Alembic.
**Phase 6 adds manual attendance, review and reporting. Real biometric use remains locked.**
The Phase 1 Designer shell, dashboard, configuration, logging and migration are retained.
No approval or validated operating point ships with the application. Preview and detection
remain available independently. The camera saves no photographs and never records attendance.

![Phase 2 native dashboard](screenshots/phase2/dashboard-en.png)

[Phase 6 report](PHASE6_REPORT.md) · [Phase 5 report](PHASE5_REPORT.md) ·
[Phase 4 report](PHASE4_REPORT.md) · [Phase 3 camera report](PHASE3_REPORT.md) ·
[Phase 2 report](PHASE2_REPORT.md) ·
[Validation](VALIDATION.md) ·
[Arabic RTL students](screenshots/phase2/students-ar-compact.png) ·
[Consent history](screenshots/phase2/consent-en.png)

## Run the existing installation

From this project directory in PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
```

On first launch, choose a username, full name and your own administrator password.
There are **no default credentials**. Passwords must be nonblank and 12–128 characters.
Usernames use 3–64 Latin letters/digits and optional dots, hyphens or underscores;
Arabic names and university records are supported. Subsequent launches show login.

The account menu at the top provides **Change password** and **Sign out**. Password
changes revoke every session for that account. Administrators can also select an
account under **Instructors & accounts → Revoke sessions** or deactivate it.
Five failed login attempts lock an account for five minutes. Sessions expire after
30 minutes without an authorized service operation, or eight hours in total.

Forgot the administrator username or password? Use the
[local recovery command](ADMIN_RECOVERY.md). It lists existing administrators,
prompts for a hidden replacement password, and revokes only the selected account's sessions.

Use **Departments → Instructors & accounts → Courses → Students → Enrollments**
to establish university records. Assign an active instructor before scheduling a
lecture. Lecture times must be on the same day; room, instructor and course
collisions are rejected. Cancel scheduled lectures before reassigning their course.

Student deletion asks for confirmation. Students with enrollment or consent history
are archived and their active enrollments withdrawn. Referenced departments and
courses cannot be deleted. Deactivation and archival preserve historical records.

**Consent & privacy** records explicit agreement, refusal and withdrawal as new
history events. A grant requires an affirmative checkbox. Every replacement decision for
the same biometric purpose deletes the previous template in the same transaction.
University authorization and applicable privacy law require separate review before real use.

## Take attendance without a camera

1. Sign in as an administrator or the instructor assigned to the course and lecture.
   Create an active course, enroll students and schedule a lecture if necessary.
2. Open **Attendance** and select the lecture. Set the grace period (0–180 minutes,
   default 10) and decide whether excused entries should count in the denominator.
   These rules are fixed when you select **Open session**.
3. Select a student and **Check in**. Check the local arrival time. The automatic
   option uses only this entered time and the lecture start. An arrival exactly at
   the grace limit is on time. Present, Late, Excused and Absent can also be chosen
   explicitly. An unmarked student never becomes absent automatically.
4. **Send for review** creates a proposal. In **Review**, verify identity privately
   before confirming, correcting or rejecting. Correcting or rejecting needs a reason.
5. **Close session** stops new check-ins. Unresolved reviews remain available.
   **Correct**, **Void record** and **History** preserve earlier decisions. Use
   Correct on a voided row to restore it with a reason. No session is reopened.
6. In **Reports**, choose lecture details or a student summary. Filter by student,
   course, lecture, search text or inclusive dates, then select **Apply filters**.
   Select a column heading to sort and use Previous/Next for 25-row pages.
   Excel and CSV include every matching page. Choose a new filename in a protected
   directory. The files contain readable student information.

The attendance percentage is 100 × (Present + Late) / counted marks. Counted marks
include Present, Late, Absent and any Excused entries explicitly included by session
rule. Pending, rejected, voided and unmarked entries do not count. An empty denominator
displays a dash. Review [synthetic reports and screenshots](PHASE6_REPORT.md).

## Use the laptop webcam

Sign in and open **Camera preview** in the sidebar. Select your available camera,
choose a resolution/FPS profile, and click **Start camera**. The active
indicator and measured resolution/FPS appear above/below the live feed. Click **Stop
camera** before changing settings. No camera starts automatically on login or page entry.

The actual HP camera was tested on Windows at **640×480 (29.6 FPS)** and
**1280×720 (30.0 FPS)**, followed by a successful restart. Start/stop, cleared preview,
and close-while-active cleanup passed. See the [hardware record](phase3-hardware-test.json).
This was a programmatically driven real-hardware UI test, not a human image-quality
assessment. A physical USB unplug/replug test remains outstanding.

See the [synthetic preview](screenshots/phase4/synthetic-en.png) for an example of the camera controls.

- Discovery uses device names/IDs and advertised formats, supporting built-in and USB
  webcams. “Likely built-in” is a name heuristic, not a physical connection guarantee.
- This HP device advertises six resolutions and only 30 FPS. Other cameras can offer
  different FPS profiles. Qt chooses the maximum rate of the selected format; measured
  delivery can vary with the driver, lighting and system load.
- Camera operations and frame conversion run in a worker thread. Only the newest frame
  is handed to the UI; frames do not accumulate in an unbounded queue.
- Leaving the page, changing language, signing out, session revocation or closing the
  window stops capture. Disconnect/error/stall releases the device. Reconnect, refresh
  and explicitly press Start; reconnection does not silently reactivate the camera.
- Frames stay transiently in RAM. There is no image/video save, upload, microphone
  or attendance-writing operation.
- Windows named mutexes prevent two instances of this app from opening the same
  camera. If another camera app occupies it, close that app and retry.

If no camera appears or opening fails, check the privacy shutter, device connection,
Windows **Settings → Privacy & security → Camera**, and desktop-app camera access.
Then click **Refresh cameras**. The application does not change Windows privacy settings.

Camera choices are session-only; no schema migration or database reset is needed.
Both authenticated roles can use preview. Biometric operations require separate authorization.

## Enable local face detection

Start the camera, then check **Enable face detection**. Detection is off by default
and must be re-enabled after stopping, leaving the page, changing language or signing out.
Green/amber boxes show detection confidence and temporary track IDs. The page reports
face count, quality warnings, detection FPS, processing latency and approximate whole-app
CPU usage as a percentage of total logical CPU capacity.

Disable detection to open **Detection settings**. Defaults: 0.75 confidence, at most
8 detection FPS, a 640-pixel inference edge, 70-pixel minimum face side, brightness
55–220, sharpness variance 80, and 1.2-second lost-track expiry. Settings last until
the app closes; they do not alter the database. Preview continues if detection fails.

The pinned **YuNet 2023mar** ONNX file and MIT license are in `assets/models/`.
Inference uses CPU-only OpenCV with a separate worker and bounded frame buffers.
There are no runtime downloads. Missing/corrupted models disable detection with a
clear message. Install dependencies once with `python -m pip install -r requirements.txt`
if setting up another machine, and distribute the included model and its license.

Quality thresholds are heuristics, not a guarantee of recognition. Track IDs describe
short-lived rectangle associations, not people. They can change or swap during motion,
occlusion or crossings; lost tracks are not counted as currently visible faces.
Detection alone stores no images, crops, landmarks, embeddings, identities or tracking history.

![Detection on original synthetic drawings, not a webcam photograph](screenshots/phase4/synthetic-en.png)

[Arabic RTL synthetic preview](screenshots/phase4/synthetic-ar.png)

The real Windows HP webcam was exercised with YuNet at 640×480 and 1280×720.
Exact face counts, performance, cleanup results and limitations are in the
[Phase 4 report](PHASE4_REPORT.md) and [aggregate hardware record](phase4-hardware-test.json).
These are programmatic hardware checks, not a human accuracy assessment.

## Phase 5 controls

In **Camera preview**, administrators can open **Biometric enrollment**, select a
student and inspect eligibility. **Review template** shows metadata only. **Remove
template** requires confirmation and remains available when authorization lapses.
Enrollment requires explicit current consent, signed university permission, detection
and a confirmed fresh sample. **Enable recognition** additionally requires a signed,
validated matching profile. Neither permission has been provisioned here.

**Manual check-in** stops the camera and links to Enrollments. Verify a university ID
privately and use **Attendance** for the manual workflow.

For an isolated Windows review, run the first command below. It opens the locked UI
with a drawing and temporary records. The second command runs the complete synthetic
workflow offline with a temporary test signing key. Neither uses the physical camera.

```powershell
.\.venv\Scripts\python.exe -m scripts.check_synthetic_recognition --manual
.\.venv\Scripts\python.exe -m scripts.check_synthetic_recognition
```

See [security and storage](CONSENT_AND_SECURITY.md) and
[validation results](PHASE5_REPORT.md). Test settings have no operational validity.

## Roles and interface

| Capability | Administrator | Instructor |
| --- | --- | --- |
| Accounts, departments, students, courses, enrollments | Manage | Assigned course/student/roster reads only |
| Lectures | Manage all | Create/edit/cancel within assigned courses |
| Consent history, audit log, global settings | Manage/view | Denied by services |
| Dashboard | University totals | Totals scoped to assigned courses |
| Local camera preview and optional detection | Available | Available |
| Template review and removal | Available | Denied |
| Enrollment and recognition | Separately gated, locked here | Denied |
| Attendance, review and exports | All courses | Assigned courses and lectures only |

Permissions are enforced on every domain service call. Hiding a button does not
grant access. Activation, role changes and session revocation are checked against
SQLite, including sessions in another running instance. Open windows check their
session every five seconds; domain operations validate it immediately.

Use **العربية / English** for translated LTR/RTL layouts. Administrator display
preferences persist; instructor language/preview choices affect only that session.
The original synthetic dashboard preview remains optional and clearly labeled.
Preview records stay in memory and do not become attendance or university records.
`main.py --demo` selects that preview **after authentication**, never bypassing login.

## Fresh installation on Windows

Use 64-bit Python 3.12–3.15 (the Phase 4 NumPy pin requires 3.12+). This workspace was validated with Python 3.12.16 on
Windows 11. Other Python versions and clean Windows installations are untested.
No Node.js or GPU is needed.

```powershell
py -3.12 -m venv .venv
$env:DISABLE_SQLALCHEMY_CEXT = '1'
.\.venv\Scripts\python.exe -m pip install --no-binary SQLAlchemy -r requirements-dev.txt -c requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

For runtime only use `requirements.txt`. Optionally copy `.env.example` to `.env`
if `.env` does not already exist. Preserve customized configuration. The lock file
records resolved versions, not wheel hashes or a cross-platform guarantee.
PySide6-Essentials includes Qt Widgets/UiTools. The matching PySide6-Addons 6.12.1
provides Qt Multimedia for camera discovery and capture; no WebEngine APIs are used.

This computer's Application Control blocked SQLAlchemy's optional compiled
extension. The existing environment uses the supported pure-Python build. If the
same error occurs on another installation:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = '1'
.\.venv\Scripts\python.exe -m pip install --force-reinstall --no-binary SQLAlchemy --no-deps SQLAlchemy==2.1.10
Remove-Item Env:\DISABLE_SQLALCHEMY_CEXT
```

This changes the package build, not Windows security settings. See the
[SQLAlchemy installation documentation](https://docs.sqlalchemy.org/en/21/intro.html#building-the-cython-extensions).

## Configuration, data and migrations

| Variable | Default | Purpose |
| --- | --- | --- |
| `SMART_ATTENDANCE_DATA_DIR` | `%LOCALAPPDATA%/SmartAttendanceAI` | Database, logs, exports |
| `SMART_ATTENDANCE_LOG_LEVEL` | `INFO` | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `SMART_ATTENDANCE_LANGUAGE` | `en` | Initial en/ar preference |
| `SMART_ATTENDANCE_DEMO_MODE` | `false` | Initial synthetic preview preference |

Environment values override the project `.env`; saved display preferences override
language/demo defaults. A CLI `--data-dir .local/development` override affects only
that launch. Use the same data directory to access the same local accounts.

```text
<data directory>/
  attendance.db          # settings, accounts, university, attendance, consent and audit
  logs/application.log   # rotating operational log, 1 MiB with three backups
  exports/               # suggested destination for user-requested reports
```

Startup incrementally upgrades `0001 → 0002 → 0003 → 0004` before opening login. It does not reset
existing data. `0001_display_settings.py` is unchanged. `0002` adds eight domain
tables, foreign keys, uniqueness/check constraints, search indexes and immutable
consent/audit triggers. Downgrade is blocked once Phase 2 contains records.
`0003` adds encrypted templates, grant checks and withdrawal cleanup. It seeds no records.
`0004` adds attendance sessions, decisions, revisions, review requests and a shared
security revision. The migration refuses to downgrade if attendance sessions exist.
Use a consistent, protected backup before upgrading a deployed database.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Explicit Alembic commands use the environment-selected directory, not a previous
`main.py --data-dir` argument. Do not change or remove migration history.
SQLite may create WAL/SHM files. Do not treat a copy of a live database file as a
verified backup. A supported backup/restore workflow is future work; local administrator
password recovery is documented in [ADMIN_RECOVERY.md](ADMIN_RECOVERY.md).

Passwords are salted Argon2id hashes (64 MiB, three iterations, four lanes), never
plaintext. Session tokens stay in process memory. SQLite itself is **not encrypted**;
local OS account and file permissions form part of the trust boundary. An OS user
who can modify the database or application can bypass application-level controls.
Audit triggers prevent accidental history edits; they are not cryptographic tamper proofing.

## Validation and screenshots

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
```

Tests use temporary databases and Qt's offscreen platform. The original Phase 1
regressions remain covered. See [actual results and coverage](VALIDATION.md).

```powershell
# Render real Qt widgets with temporary synthetic university data:
.\.venv\Scripts\python.exe -m scripts.render_preview

# Native Windows launch/shutdown, isolated from normal application data:
$env:QT_QPA_PLATFORM = 'windows'
.\.venv\Scripts\python.exe main.py --data-dir .local/windows-smoke --smoke-test
Remove-Item Env:\QT_QPA_PLATFORM
```

The render script writes `docs/screenshots/phase2/`, generates random temporary
credentials, and closes its temporary database. It never seeds the normal workspace.
The original Phase 1 dashboard examples and [validation record](PHASE1_VALIDATION.md)
are preserved. See the [management gallery](PHASE2_REPORT.md) and
[attendance and reporting gallery](PHASE6_REPORT.md). Review generated files
before updating [public asset hashes](public-assets.sha256).

## Architecture and scope

See [architecture](ARCHITECTURE.md), [implementation plan](IMPLEMENTATION_PLAN.md),
[consent/privacy scope](CONSENT_AND_SECURITY.md) and
[dependency/model notices](DEPENDENCIES_AND_MODELS.md).

The Designer resource remains `app/ui/resources/main_window.ui`; services have no
Qt imports. Phase 5 extends `app/vision/` with opt-in jobs and adds `app/biometrics/`
for authorization, SFace, matching and encryption. The YuNet and SFace weights
are bundled with their licenses. Phase 6 adds attendance and reports through the
same permission boundary. Managed backups and executable packaging remain outside this release.

## Repeat camera validation

Automated tests use mocked cameras and never open the real webcam:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The following separate command **activates the real HP camera** for short preview
cycles in an isolated temporary workspace. It saves metadata and stopped-page
screenshots only, never real camera images:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_camera_hardware
```

Phase 4 hardware validation also **activates the real HP camera** and local detector.
It uses a temporary test database and saves only aggregate metrics and stopped screens:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_detection_hardware
```

This Phase 5 check **activates the HP webcam** in an isolated workspace. It tests
the authorization lock and counts and blocks any attempt to embed a real frame.

```powershell
.\.venv\Scripts\python.exe -m scripts.check_phase5_camera
```

To render detection screenshots without opening any camera:

```powershell
.\.venv\Scripts\python.exe -m scripts.render_detection_preview
```

For screenshots and discovery without activating capture:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_camera_hardware --screenshots-only
```

Hardware must be tested from a normal Windows process with camera access. The Codex
sandbox returned no devices; the real hardware test used authorized native Windows
access. Existing application data, accounts and migrations are not touched by these scripts.
