# Phase 5 report — local face matching and encrypted enrollment

**14 December 2026 · Windows laptop · Python 3.12.16 · application 0.5.0**

**Software checks passed. Real biometric use remains locked.** The university has supplied
neither deployment authorization nor an approved validation dataset. No live face was
enrolled, embedded or matched during the hardware checks. No permission, credential,
private signing key or operational threshold was installed. There is no attendance
writer, absence decision or Phase 6 implementation.

## What works

- The existing camera page retains YuNet detection, temporary tracks and quality warnings.
  The English and Arabic interfaces add enrollment, metadata review, removal, matching
  and a manual check-in option. Camera and detection start separately. Both are off at login.
- The service verifies an active administrator session, scope of the signed approval,
  latest explicit grant for the biometric purpose and policy, student and department
  status, and absence of a previous template. Every enrollment requires confirmation
  and a single-use request. It expires after five seconds and takes one new sample.
  Zero or multiple faces, low quality, cancellation and stale or changed grants fail.
- Administrators may review metadata or confirm removal even after the approval or
  encryption key becomes unavailable. Instructors can preview, detect and consult
  assigned rosters. Biometric service calls by instructors are denied and audited.
- Recognition requires a separate signed validation profile and explicit operator
  confirmation. The gallery contains only currently eligible students whose grant,
  approval reference and model match. An empty or oversized gallery stops matching.
- Each usable probe is compared by cosine similarity against the authorized gallery.
  A weak candidate is Unknown. Close best and second-best scores, unusable faces,
  insufficient consecutive evidence and duplicate winners are Uncertain. Only a
  consistent qualifying track reveals a name and student ID. Single-candidate galleries
  have no runner-up. Similarity is not a probability. The percentage in each box is
  the **YuNet detection** confidence.
- A generation number rejects results from cancelled jobs. Camera stop, page exit,
  language change, logout, role or session loss and worker errors clear active results.
  Background inference does not extend idle sessions. The worker uses fresh SQLAlchemy
  sessions and a single pending frame, with no persistent plaintext gallery.
- **Manual check-in** stops the camera and offers to open Enrollments for private ID
  verification. The university's existing manual process remains available without
  a camera, consent or an automatic match. The app records no attendance.

## Validation results

| Check | Result |
| --- | --- |
| Complete pytest suite | **244 passed, 0 failed, 0 errors, 0 skipped** in 182.55 s |
| Existing tests | 102 Phases 1–3 + 38 recovery + 43 Phase 4 = 183 |
| Phase 5 | 51 model, policy, storage, migration and service cases + 10 Qt workflow cases = 61 |
| Static and dependency checks | Ruff lint passed, 117 Python files formatted, pip check clean, all 24 installed distributions matched the lockfile |
| Native Windows startup | Qt windows plugin, isolated data directory, startup and shutdown logged, exit 0 |
| Migration checks | 0001 → 0002 → 0003, repeated head, Alembic schema comparison, integrity, foreign keys, secure deletion and three triggers passed |
| Windows key protection | Real DPAPI wrap and unwrap, reopening in a new process under the same Windows account, randomized encryption and tamper rejection passed |
| Withdrawal | Template and wrapped key deleted, deletion audit appended and UI cleared before the next frame in the same application |
| HP webcam | Real preview, detection, authorization denial and cleanup passed at both resolutions. Zero embedding calls and zero templates |
| Real enrollment, identification, false acceptance and false rejection | **Unmeasured**. No authorized study or deployment |

All automated tests used temporary databases and a mocked camera. The previous schema
test now expects the additional table and revision 0003. No earlier test was removed.
An initial complete run encountered five teardown timeouts in the new Qt tests.
The fixture now drains both workers before pytest-qt deletes the window. All ten UI
tests then passed separately. The complete suite passed in 182.27 seconds and passed
again after the final camera styling change in 182.55 seconds.

### UI review

The native Windows review used `--manual` with an isolated temporary administrator,
a synthetic student and a drawing-only camera. The camera page and enrollment panel
were inspected with deployment locked. The native window opened and exited normally.
The positive path was exercised programmatically in the real Qt widgets with synthetic
records and a temporary test-only signer. This included confirmation and rejection
dialogs, metadata review, manual removal with an unavailable key, withdrawal during
matching, stale-result rejection, revocation, the roster route and Arabic RTL rendering.
The visual review also caught a misleading active color on the disabled Start button.
The camera stylesheet now dims Start and highlights Stop while streaming.

The three reviewed screenshots contain only a geometric drawing. Any operating points
shown are test fixtures, with no empirical validity for a real person.

[Enrollment in English](screenshots/phase5/enrollment-en.png) ·
[Matching in English](screenshots/phase5/recognition-en.png) ·
[Matching in Arabic RTL](screenshots/phase5/recognition-ar.png)

### Actual Windows hardware

The HP Wide Vision HD Camera supplied real frames to the Qt preview and YuNet only.
The script used an unsigned temporary installation, attempted the recognition control
and checked the locked message. A guard at the embedding entry point would block and
count any attempted call without retaining its arguments. It observed **zero calls**.
No frames were saved. Stop cleared the preview, a second mode opened, and both workers
joined on close. [Aggregate hardware record](phase5-hardware-test.json)

| HP mode | Camera FPS at sample end | Median detection FPS | Mean processing | Whole-app CPU | Samples |
| --- | ---: | ---: | ---: | ---: | ---: |
| 640 × 480 | 30.0 | 7.88 | 28.71 ms | 4.20% | 41 |
| 1280 × 720 | 16.5 | 8.00 | 23.20 ms | 4.64% | 41 |

Delivered camera rates vary. No recognition performance or accuracy is inferred from
the HP run. No external USB camera or second physical machine was tested in Phase 5.

### Synthetic workload

A separate process supplied one repeated 400 × 400 drawing, one temporary template and
the real YuNet and SFace CPU models. After warm-up, 49 samples yielded **7.98 FPS**,
44.06 ms mean matching time, 47.00 ms matching p95, 59.08 ms mean total worker
processing and 5.40% whole-process CPU. The detector was configured for up to 8 FPS.
CPU is process time divided by elapsed time and logical CPU count. Matching includes
authorization, database access, DPAPI, embedding and scoring. Worker time also includes
conversion, detection, tracking and quality. Neither duration measures sensor-to-display
latency. The benchmark excludes startup and does not represent a classroom or a large
gallery. [Synthetic benchmark record](phase5-synthetic-benchmark.json)

## Model provenance and architecture

Detection remains the original MIT-licensed YuNet 2023mar. The embedding model is
**OpenCV Zoo SFace 2021dec**, MobileFaceNet ONNX, run through CPU FaceRecognizerSF.
The model-specific [upstream README](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/README.md)
applies [Apache-2.0](https://github.com/opencv/opencv_zoo/blob/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface/LICENSE)
to all files in that directory, including the weights. The license and
[manifest](../assets/models/sface-manifest.json) are bundled. The local 38,696,353-byte
file matches SHA-256 `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79`.
The application checks the hash on load. There is no network inference or runtime
download. The license alone establishes neither training-data rights nor approval for
student use.

The existing camera worker hands the latest frame to the GUI, which submits it to
the existing vision worker. Only an authorized job requests alignment landmarks.
For enrollment the service repeats YuNet and quality checks using fixed defaults
independent of the preview settings. SFace aligns the sample and produces a normalized
128-element vector in memory. The worker returns display labels and timings without
pixels or vectors. The matching job reuses the model, decrypts the current gallery on
each sample and resets consecutive evidence after a gallery change or stale track.

## Migration, keys and revocation

Revision `0003_biometric_templates.py` extends `0002` with one table, unique student
and grant references, restrictive foreign keys and binary length checks. SQLite
triggers require a current grant, forbid in-place template updates and atomically
delete superseded templates with an audit entry. A simulated audit failure rolled the
withdrawal back. Removing a template keeps consent and audit history. Downgrade refuses
a nonempty template table. Only a disposable empty database was downgraded in testing.
A populated 0002 fixture retained all existing table contents and administrator login
after upgrade. Recovery accepts 0002 and 0003. The normal user database was never
opened for migration, reset or seeded by these checks. Normal startup applies pending
migrations in the selected workspace.

A fresh AES-256-GCM key per template is wrapped with current-user Windows DPAPI.
A random 12-byte nonce and authenticated metadata bind the 528-byte encrypted payload
to its student, grant, model, operator, time and approval. Tests rejected altered keys,
nonces, ciphertext and metadata, checked that the synthetic plaintext vector was absent
from the database and WAL, and confirmed that key failures cannot fall back to plaintext.
The UI allows metadata review without returning the vector. Audit events record the
administrative action and internal IDs without names, images, scores, secrets or vectors.

**Security and operational limits**

- [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)
  generally requires the same Windows user and computer. Another Windows user and
  another computer were not tested. Application accounts sharing a Windows login
  share that OS protection boundary. Same-user malware and local administrators are risks.
- Database metadata, university records and logs are outside the template cipher.
  SQLite deletion cannot guarantee erasure from WAL history, backups, SSDs or snapshots.
  Memory copies, swap and crash dumps can persist. Managed backup, key escrow, rotation
  and disaster recovery remain unavailable. A database-only restore may be unreadable.
- The local app clears the UI on successful withdrawal. Another process revalidates
  on inference and can briefly retain a previously rendered label. Results expire
  after 0.8 seconds with a responsive event loop. There is no cross-process push channel.
- A signed profile authenticates institutional declarations. It cannot prove that a
  study took place, prevent local code or clock tampering, or verify everyone in view
  consented. Trust-anchor provisioning, protected installation, offline revocation,
  retention rules and legal/privacy review are university responsibilities.
- There is no validated liveness or anti-spoofing defense. Printed photos, replays,
  occlusions and track swaps remain risks. Large galleries incur repeated decryption
  and comparison costs. No independent security assessment or human acceptance study
  has been performed.

See [consent, deployment and key-management procedures](CONSENT_AND_SECURITY.md)
for provisioning, backup, withdrawal and recovery limits.

## Incomplete validation

**Real-world FAR and FRR are both unmeasured.** There is no approved dataset, deployment
authorization or calibrated operating point. The repeated drawing and mock vectors
exercise software paths only. The synthetic signer's schema values are fictitious.
No real-world reliability, fairness or spoof-resistance claim follows.

Before any operational evaluation, obtain university and privacy approvals and a
consented validation protocol. Use separate development and held-out identities with
independent enrollment and probe sessions. Freeze the model, quality rules, threshold,
runner-up margin, consecutive-frame rule and gallery size before held-out evaluation.
Count each independent encounter once. Report false accepts over unknown-person
encounters and genuine encounters without a correct acceptance over genuine encounters.
Break out wrong-identity matches, quality failures and manual-review outcomes, with
denominators, uncertainty intervals, capture conditions and appropriate subgroup checks.
Publish no images or templates. Keep real deployment locked until the institution
reviews the results and approves the exact operating conditions.

## Files added or changed across Phase 5

This inventory covers the work carried forward and the completion changes. The workspace
has no Git metadata for an independent comparison with the earlier 33-file snapshot.

| Area | Paths |
| --- | --- |
| Application and dependencies | `.gitignore`, `pyproject.toml`, `requirements.txt`, `requirements-lock.txt`, `app/main.py`, `docs/dependency-inventory.json` |
| Local models | `assets/models/face_recognition_sface_2021dec.onnx`, `SFACE_LICENSE.txt`, `sface-manifest.json` in the same folder |
| Biometrics | `app/biometrics/` — `__init__.py`, `policy.py`, `embedding.py`, `matching.py`, `vault.py`, `invalidation.py` |
| Database | `app/database/connection.py`, `models.py`, `migrations/versions/0003_biometric_templates.py` |
| Services | `app/services/` — `base.py`, `auth_service.py`, `admin_recovery.py`, `user_service.py`, `student_service.py`, `department_service.py`, `consent_service.py`, `biometric_service.py` |
| Vision | `app/vision/` — `biometric_job.py`, `controller.py`, `detector.py`, `types.py`, `worker.py` |
| Native UI | `app/ui/` — `i18n.py`, `phase5_strings.py`, `resources/theme.qss`, `widgets/biometrics.py`, `windows/camera.py`, `windows/main_window.py`, `windows/management.py` |
| Tests and tools | `app/tests/biometric_support.py`, `test_biometrics.py`, `test_biometric_ui.py`, `test_database.py`, `scripts/check_phase5_camera.py`, `scripts/check_synthetic_recognition.py` |
| Documentation | `README.md` and `docs/` — `ADMIN_RECOVERY.md`, `ARCHITECTURE.md`, `CONSENT_AND_SECURITY.md`, `DEPENDENCIES_AND_MODELS.md`, `IMPLEMENTATION_PLAN.md`, `PHASE5_REPORT.md`, `VALIDATION.md` |
| Evidence | `docs/phase5-hardware-test.json`, `docs/phase5-synthetic-benchmark.json`, `docs/screenshots/phase5/{enrollment-en,recognition-en,recognition-ar}.png` |

## Launch and reproduce

Run the existing installation in PowerShell using the normal configured data directory.

```powershell
# Run in PowerShell from the project root.
.\.venv\Scripts\python.exe main.py
```

Sign in with your existing account. Open **Camera preview** and explicitly start the
camera if preview is wanted. Detection is optional. Enrollment and recognition remain
locked here. For a drawing-only manual review without the normal database, run the
first command below. Its temporary window closes after five minutes or on exit.

```powershell
.\.venv\Scripts\python.exe -m scripts.check_synthetic_recognition --manual
.\.venv\Scripts\python.exe -m scripts.check_synthetic_recognition
.\.venv\Scripts\python.exe -m pytest -q --tb=short
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py --data-dir .local/phase5-windows-smoke --smoke-test
```

Only the separate hardware command below **activates the actual HP camera** for
the isolated preview and denial test. It writes aggregate measurements only.

```powershell
.\.venv\Scripts\python.exe -m scripts.check_phase5_camera
```
