# Native desktop architecture — Phase 6

[Project overview and diagram](../README.md) · [SQLite schema](DATABASE.md) · [Security](../SECURITY.md)

```mermaid
flowchart TD
    A["Startup and incremental migrations"] --> B["DesktopController"]
    B --> C["First run or login"]
    C --> D["Authorized workspace"]
    D --> E["Service checks for role, session and assignment"]
    E --> F["Academic records and consent"]
    E --> G["Manual attendance and review"]
    E --> H["Report query and export"]
    F --> I["SQLAlchemy and local SQLite"]
    G --> I
    H --> I
    H --> J["CSV or XLSX"]
    D --> K["Explicit camera start"]
    K --> L["Capture worker"]
    L --> M["Newest frame in memory"]
    M --> N["Optional detection, quality and temporary tracking"]
    M --> O["Qt preview"]
    N --> O
```

Closing the preview releases capture resources. The visual processing path has no
connection to attendance writes. No real biometric authorization is supplied.

`main.py → app.main → configuration / logs / Alembic → DesktopController → LoginWindow → MainWindow`

Phase 1's Qt Designer resource, theme, dashboard widgets, configuration and logging
remain. The controller owns login/workspace transitions and one database lifetime.
Login hashing runs in a Qt thread-pool task; each operation owns its SQLAlchemy session.

## Responsibilities

- `core/security.py`: bounded validation and Argon2id password hashing. No UI imports.
- `core/errors.py`: stable localizable error codes with no secret/database values.
- `database/models.py` holds the relational schema through revision `0004`.
- `database/connection.py`: SQLite foreign keys, WAL, five-second busy timeout,
  transactional sessions, and `BEGIN IMMEDIATE` for atomic check-and-write operations.
- `services/auth_service.py`: first-run setup, lockouts, authentication, password changes,
  random in-memory sessions, idle/absolute expiration and persistent account session versions.
- `services/base.py`: centralized permission/transaction boundary. Read queries are
  scoped to course assignment; denied operations create separate safe audit events.
- Domain services: accounts, departments, students, courses, lectures, enrollments,
  consent, audit and scoped dashboard counts. Authoritative validation lives here.
- `ui/dialogs/record_dialog.py`: typed native forms and localized validation messages.
- `ui/windows/management.py`: reusable tables, search/filters, confirmed mutations,
  detail/history views, pagination for audit, and localized consent explanation.
- `ui/windows/main_window.py`: existing shell with role-aware navigation and session
  checks; original synthetic preview remains separate from persisted records.

## Authorization and sessions

No service accepts a caller-supplied role as authority. It resolves the random
SessionHandle against AuthService, then checks the database account's activation,
role and session version. Handles cannot survive application restart. Password/role
changes, deactivation and explicit administrator revocation invalidate old versions
in every application instance. Logout removes its handle before the audit write.
Checks fail closed if the account cannot be verified. Polling does not extend idle time.

Global settings writes require administrator authentication once any account exists.
Display settings can be read before login, and first-run compatibility permits only
non-sensitive preference writes before accounts exist. No university data is exposed
through that path. Instructor display choices are temporary.

## Transaction and history rules

Mutations, validation and their audit event commit together. SQLite's immediate write
transaction serializes first-run setup, enrollment duplicate checks, scheduling
conflict checks and last-administrator protection across application instances.
A failed audit insert rolls back the domain change. Permission-denial audit entries
are committed after the rejected domain transaction is rolled back.

Foreign keys use RESTRICT for historical relationships. Students with enrollment or
consent history are archived; unreferenced students may be deleted after confirmation.
Departments/courses with references cannot be deleted. IDs for deletable entities use
SQLite AUTOINCREMENT so a later entity cannot reuse an audited ID. Users are deactivated,
lectures cancelled, and enrollments withdrawn rather than deleted. Re-enrollment uses
the same student/course row; its first date and separate transition audit events remain.

Consent decisions are append-only events. The newest decision for a student/purpose,
the current policy version, and active student/department determine consent validity.
Enrollment also requires signed institutional authorization. UPDATE/DELETE triggers guard
consent and audit tables. These guards do not defend against a database owner.

## Time, display and future scope

Account, consent and audit timestamps are stored as UTC and labeled in the UI.
Lecture dates/times represent the institution's local wall clock; overnight,
recurring and multi-time-zone scheduling are outside this phase. Schedule validation
rejects overlapping rooms, instructors or courses, excluding cancelled lectures.

English/Arabic strings and RTL layouts cover authentication and management. Tables
may scroll horizontally for long records; pages/forms scroll vertically when compact.
Records refresh on navigation or Refresh. Domain operations always reauthorize.

Local detection remains independent of approval-gated matching. Attendance depends
on explicit staff actions. No camera path can write attendance.


## Phase 3 camera boundary

`CameraPage → CameraController → CameraWorker/QThread → QtCameraBackend → QCamera/QVideoSink`

The existing `live` navigation slot now shows a camera page. The dashboard and all
Phase 2 domain services remain intact. `CameraService` reuses the service permission
boundary; both authenticated roles may preview. It grants no biometric or attendance
capability. Login itself never activates a camera.

`QtCameraBackend` is created on the worker event loop and enumerates device names,
opaque IDs and supported formats with QMediaDevices. A device-name heuristic prefers
likely laptop cameras; otherwise system default/name ordering is used. Phase 3 introduced
no OpenCV/NumPy or network camera input; Phase 4 adds local analysis separately below.

A direct QVideoSink callback only replaces a single raw frame under a lock. The worker
converts the latest frame to an independent QImage and replaces a one-frame mailbox.
The GUI polls that mailbox at 33 ms and paints an aspect-preserving preview. No per-frame
queued signal backlog, image serialization, recorder, microphone or file sink exists.
FPS is calculated from delivered frame sequence/timestamps and reported about once per
second. The format's advertised maximum is shown separately from measured delivery.

A process lock plus Windows named mutex keyed by a device-ID hash protects ownership.
The worker that acquires the mutex also releases it. Device discovery does not open
capture. Stop, error, disconnect and an eight-second no-frame watchdog release the
camera and clear application frame references. Reconnection updates the device list
but requires an explicit Start action.

Camera stop and shutdown are queued to the worker. Window closure waits asynchronously
for worker completion; a zero-time QThread wait confirms native thread cleanup before
its object is deleted. The GUI does not block on a driver read or thread join. An
unresponsive third-party driver could still delay resource release; the application
never force-terminates a thread that owns hardware.

Language changes rebuild the existing shell after stopping capture. Page hide,
logout, session expiry/revocation and close also stop it. Settings are session-only;
the two existing database migrations remain unchanged. Tests inject FakeCamera to
exercise lifecycle/failure paths without touching hardware. The separate opt-in
hardware script uses the real application UI and saves only metadata/stopped screens.

## Phase 4 detection boundary

`CameraWorker → latest QImage → CameraPage → detection input mailbox → DetectionWorker/QThread`

`YuNet CPU → clipped boxes → IoU tracker → quality heuristics → result mailbox → GUI overlay`

CameraWorker, QtCameraBackend and CameraLease remain unchanged. The GUI hands a shared,
read-only QImage reference to the detector only when explicitly enabled. Conversion to
BGR and all inference/quality calculations occur on `LocalFaceDetection`, separate from
capture and UI threads. One pending input replaces older inputs; one metadata-only output
replaces older results. Images are never carried through queued per-frame Qt signals.

The single-shot precise timer limits detection to 8 FPS by default; slow inference skips
incoming frames rather than accumulating jobs. OpenCV uses one CPU thread, no OpenCL,
no inference network access, and a checksum-verified, pinned local YuNet model. Resize
preserves aspect ratio, pads the right/bottom to multiples of 32, and scales/clips boxes
back to source coordinates. YuNet landmarks are discarded; no appearance features exist.

Quality uses original face-side pixel size, mean grayscale brightness and Laplacian
variance on a normalized 96×96 crop. Crops exist only during the calculation. Scores are
heuristics and depend on lighting, texture, compression and resolution; they predict no
recognition accuracy. Confidence is a model score, not a calibrated identity probability.

Tracking uses confidence-ordered overlap suppression, one-to-one greedy IoU association,
monotonic expiry and bounded rectangle/timestamp metadata. Only detections matched in the
current sample are displayed/counted. Lost tracks expire even without new input. Counters
reset when detection restarts. Tracks may switch at crossings/occlusions; they are never
associated with accounts, students, consent records, lectures or attendance.

All detection settings are process-local. A service authorization check guards enabling
and configuration; the existing session checks stop capture/detection on revocation.
Disable, camera error/disconnection, navigation, language switch, logout and close clear
buffers/results and asynchronously shut down inference. The camera controller's `running`
property and `closed` signal cover both workers. Thread completion is checked with wait(0)
before deletion. A model inference already underway finishes before cleanup; UI/capture
never wait synchronously or force-terminate a native thread.

Results carry image dimensions/timing but no pixels. The renderer scales through the
aspect-fit preview rectangle, never mirrors geometry for RTL, and suppresses overlays
older than 0.8 seconds. Displayed boxes sample the stream, so fast motion can visibly lag.
Processing latency includes conversion/inference/tracking/quality; sample age begins at
the GUI-to-detector handoff, not at the camera sensor. CPU is whole-process CPU time over
wall time divided by logical CPU count; it is not detector-only utilization.

No database models/migrations or academic services are changed by Phase 4. Runtime errors
surface fixed translation keys without pixel content or detector exception text.

## Phase 5 authorization, encryption and display

The existing camera worker still publishes only the latest frame. The GUI attaches
an optional cancellable job when handing a frame to the existing vision worker.
Ordinary YuNet detection drops landmarks. A confirmed enrollment repeats detection
with fixed quality requirements. For matching, the worker requests landmarks in
source coordinates. SFace aligns and normalizes each usable sample on the CPU.

`BiometricService` owns the role, session, approval and gallery checks. It decrypts
the eligible gallery anew per sample, rechecks before returning names and resets
track evidence after a gallery change. Polling and inference never refresh idle time.
The GUI rejects stale generations and expired samples. A local commit can invalidate
the job without waiting for another frame. Separate processes recheck the database
at inference boundaries and independently on the GUI's 33 ms timer. An individual
job failure leaves ordinary detection available.

`0003` adds a single immutable encrypted row per enrolled student and grant.
Insertion requires current consent. Superseding consent deletes the row and appends
an audit event atomically. See [key management and deployment constraints](CONSENT_AND_SECURITY.md).

## Phase 6 attendance

The existing records and reports navigation entries instantiate native pages. Instructors
must hold the current course and lecture assignment. Open and close are single transitions
on a session keyed by lecture. SQLite serializes writes with BEGIN IMMEDIATE. A unique
lecture/student constraint, an expected record version and a partial unique index on
pending proposals protect against duplicates and stale submissions. Every attendance
revision has an immutable snapshot. Voids preserve the record key and history.

Review cases store proposals separately. Confirmation or correction writes the resulting
mark and both audits in the same transaction. Rejection ends the review without a mark.
The future notice interface accepts no identity, score or pixels. Its production adapter
denies every call. No worker emits attendance events.

Reports share scoped SQL projections with the dashboard. The local query limits pages before
materializing rows. Export re-runs authorization and compares the result set under the
write lock after rendering. Files are created exclusively. See [Phase 6](PHASE6_REPORT.md)
for data handling and recovery limitations.

The read-only display guard compares the committed security revision, administrator
account version and username with the baseline captured before starting recognition.
Consent, student eligibility, department activity and gallery changes advance the
revision transactionally. A mismatch, missing account or read error clears results
and invalidates pending generations even when the frame stream stalls.

## Local administrator recovery

`scripts/recover_admin.py` is a separate, interactive OS-local recovery entry point.
`services/admin_recovery.py` opens existing files with SQLite mode=ro/rw, never creates a
database or invokes migrations. It reuses Argon2id, rechecks the selected administrator
under BEGIN IMMEDIATE, increments the persistent session version and appends one safe
audit event atomically. Activation/lockout and all other records are preserved. It is not
an unauthenticated application UI/service endpoint; see ADMIN_RECOVERY.md for its OS trust boundary.
