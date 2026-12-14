# Validation

## Publication checks · 14 December 2026

Windows x64, Python 3.12.16, build 0.6.0. The publication work did not add application
features, touch the normal workspace or change the schema.

| Check | Result |
| --- | --- |
| Complete existing suite | **276 passed in 252.36 seconds**, zero failures, errors or skips. Qt offscreen and simulated camera. |
| Isolated Git snapshot | Copied only indexed files to a temporary directory and reused the existing interpreter. Startup, lint and format checks passed. The same **276 tests passed in 239.87 seconds**, zero failures, errors or skips. |
| Publication safeguards | 202 files checked, 41 asset hashes matched, 29 sensitive path examples ignored. Six simulated secret or path patterns and a broken link triggered warnings without printing the matched text. |
| Ruff | Lint passed. All 136 files examined passed formatting. |
| Dependency checks | `pip check` passed in both the project environment and a new disposable Windows environment. The 26 installed distributions matched the lock and the license inventory. |
| Windows CI | All 9 workflow steps parsed and the YAML passed a local [GitHub workflow schema](https://www.schemastore.org/github-workflow.json) check. No hosted run was requested. |
| Fresh installation | Windows Application Control blocked the optional SQLAlchemy wheel extension on import. The documented pure-Python installation passed offscreen startup and all 9 cases from `test_database.py` and `test_phase6_migration.py` in 4.49 seconds. These nine are included in the 276. |
| Disposable schema | Upgraded 0001 → 0002 → 0003 → 0004. Repeated head, metadata comparison, foreign keys, integrity, secure deletion, 3 biometric triggers and 5 revision triggers passed. An empty scratch database also passed 0004 → 0003 → head. |
| Examples | Both languages matched 35 detail rows to 9 student summaries, including rates. Neither workbook contained formulas or external links. |
| Bundled models | Both files matched upstream LFS object digests and sizes. Both license texts matched. See [notices](DEPENDENCIES_AND_MODELS.md). |

The install test used a fresh virtual environment on this laptop. A clean operating
system and GitHub-hosted Windows jobs remain unverified. No real camera was opened
for these checks. Historical hardware tests and earlier timings are preserved below.
See [publication checks and limitations](PUBLICATION.md).

## Phase 6 implementation run

**14 December 2026 · Windows · Python 3.12.16 · v0.6.0**

The full suite completed with **276 passed, 0 failures, 0 errors and 0 skips in
240.28 seconds**. All 244 previous tests remain. Phase 6 adds 24 attendance,
review, reporting and cross-process cases, 6 native UI cases and 2 migration and
concurrent export checks.

- Native Windows startup and shutdown exited 0 in `.local/phase6-windows-smoke`.
  All six bilingual attendance widget tests also passed using the Windows Qt plugin
  in 29.46 seconds. The initial RTL programmatic selection issue was corrected and
  the tests exercised real cell clicks.
- The disposable migration run verified 0001 → 0002 → 0003 → 0004, repeated head,
  Alembic metadata checks, foreign keys, integrity, trigger counts, and an empty
  0004 → 0003 → head cycle. A populated Phase 5 fixture retained every previous
  table's data, including a decryptable synthetic template. A downgrade with
  attendance history was blocked.
- Competing opens, check-ins, decisions and corrections each produced one winner.
  A forced audit failure rolled back the decision, mark and history together.
  Instructor scope, revocation and stale exports were checked at the service boundary.
- Separate Windows Python processes withdrew consent and revoked the operator.
  With frame input stopped, the next display poll removed the synthetic match
  and rejected a queued result. Repaint timing remains subject to GUI scheduling.
- Ruff lint passed and all 130 files examined passed the final format check. pip check
  passed. The 26 installed packages matched the lock.
- Both synthetic Excel summaries were reopened and checked against their 35-row CSV
  details. All nine student rates in each language matched. No formulas were found.

No actual webcam or real student biometrics were used for Phase 6. Production
recognition input remains disabled and real-world error rates are unmeasured.
Only isolated databases were upgraded during validation.

[Full report](PHASE6_REPORT.md) · [English roster](screenshots/phase6/roster-en.png) ·
[Arabic review](screenshots/phase6/review-ar.png) · [Excel example](examples/phase6/synthetic-summary-en.xlsx) ·
[Arabic CSV example](examples/phase6/synthetic-details-ar.csv)

# Phase 5 validation record

**14 December 2026 · Europe/Istanbul · Windows · Python 3.12.16**

The complete suite passed with **244 passed, 0 failed, 0 errors and 0 skipped**
in 182.55 seconds after the final UI change. The preceding full run also passed in
182.27 seconds. The suite includes all 183 prior cases and 61 Phase 5 cases. The schema
expectation now includes revision 0003. The first run exposed five teardown timeouts
in the new UI fixture. Waiting for worker shutdown before Qt widget disposal resolved
them. All ten Phase 5 UI cases also passed independently.

| Validation | Outcome |
| --- | --- |
| Windows DPAPI and AES-256-GCM | Real current-user round trip and fresh process succeeded. Corruption, changed context and simulated key failure were rejected. No plaintext synthetic vector was found in SQLite or its WAL |
| Permissions and revocation | Signed scope, administrator-only services, inactive and expired sessions, password changes, revocation, logout and approval loss checked |
| Consent | Withdrawal deleted the encrypted row and cleared labels before the next local frame. A delayed frame could not restore them. Audit failure rolled back the change |
| Migrations | Temporary 0001 → 0002 → 0003, populated 0002 preservation, repeated head, empty rollback and re-upgrade, metadata comparison, integrity, secure_delete, trigger and foreign-key checks passed |
| Tooling | Ruff lint and formatting passed across 117 files. pip check passed and 24 distributions matched the lock |
| Native launch | Windows Qt startup and shutdown exited 0 with `main.py --data-dir .local/phase5-windows-smoke --smoke-test` |
| UI review | Native synthetic window and enrollment panel inspected. Automated Qt actions and English and Arabic RTL screenshots verified the drawing-only workflow |

The real **HP Wide Vision HD Camera** ran preview and YuNet at 640 × 480 and
1280 × 720. Median detection rates were 7.88 and 8.00 FPS. The absent-approval
check blocked recognition. Instrumentation recorded **0 embedding calls and 0 templates**.
Only aggregate measurements were saved. Both workers joined.

Separately, a repeated geometric drawing and one temporary encrypted template yielded
7.98 FPS over 49 samples, mean matching 44.06 ms, p95 47.00 ms, total processing
59.08 ms and mean whole-app CPU 5.40%. **Real enrollment and recognition remain
locked. Real-world false acceptance and false rejection are unmeasured.** No approved
dataset or university deployment authorization is available. No attendance was recorded.

[Phase 5 report and launch instructions](PHASE5_REPORT.md) ·
[HP test](phase5-hardware-test.json) · [Synthetic benchmark](phase5-synthetic-benchmark.json) ·
[Enrollment](screenshots/phase5/enrollment-en.png) ·
[English](screenshots/phase5/recognition-en.png) · [Arabic RTL](screenshots/phase5/recognition-ar.png)

# Phase 4 validation record

Validated **2026-12-14 (Europe/Istanbul)** on Windows. The complete suite passed:
**183 passed in 128.12s**, comprising the unchanged 102 Phase 1–3 tests, 38 recovery tests
and 43 new Phase 4 tests. Ruff lint/format checks and `pip check` passed. Native Windows
`main.py --data-dir .local/phase4-windows-smoke --smoke-test` exited 0.

Real **HP Wide Vision HD Camera** capture and YuNet detection were exercised at 640×480
and 1280×720. Final measurements: 8.0 detection FPS at both, mean processing latency
27.35/22.89 ms, whole-app CPU 3.69%/3.94% of total capacity, and 4/79 and 19/79 samples
with a reported face. Low-light/blur warnings were observed; this is not an accuracy
certification. Cleanup/restart passed; both threads joined. No real frames were saved.

See [the full Phase 4 report](PHASE4_REPORT.md), [aggregate measurements](phase4-hardware-test.json),
and [safe screenshots](screenshots/phase4/synthetic-en.png) for evidence and remaining limitations.
No production database migration/reset or Phase 5 work occurred.

The historical Phase 3 record is preserved below.

# Phase 3 validation record

Validated **2026-12-14 (Europe/Istanbul)** on the existing Windows laptop.
Phase 1 and Phase 2 records remain in PHASE1_VALIDATION.md and PHASE2_VALIDATION.md.

## Complete automated suite

`python -m pytest -q` → **102 passed in 89.40s (0:01:29)**, zero failures/skips.

All 77 existing Phase 1/2 tests remain. Twenty-five new camera cases cover:

- Real worker-thread ownership with mocked capture; start/stop/restart and double-start rejection.
- One-frame mailbox replacement, no backlog, clearing on stop and errors.
- Ownership protection between workers and a real second Windows process using named mutexes.
- Open failure, no-frame timeout, frame conversion failure, unsupported formats and missing device.
- Disconnect/reconnect with explicit restart; stalled stream release.
- Revoked-session denial at the service boundary.
- Empty-device UI; advertised resolution/FPS profiles including a mock 15 FPS mode.
- Start/Stop controls, preview frame presentation, English/Arabic RTL and compact layout.
- Stop on navigation, language change, logout, revocation and closing while active.
- Event-loop responsiveness and cleanup after backend initialization failure.

Every automated test uses a fake camera by default. Subprocess startup tests never
enter the camera page or start capture. These tests do not open the user's webcam.

## Actual HP webcam on Windows

Separate command, outside the device-restricted sandbox:

`python -m scripts.check_camera_hardware` → **exit 0**.

Device: **HP Wide Vision HD Camera**. Qt platform: **windows**.
The test ran the actual authenticated MainWindow and CameraPage, selected the real
HP device and clicked the native controls through Qt. It used a temporary database
and random credentials, not the user's normal accounts/data.

| Cycle | Requested format | Measured received FPS | Frames presented in visible preview |
| --- | --- | --- | --- |
| Initial start | 640×480, up to 30 FPS | 29.6 | 65 |
| Stop, change resolution, restart | 1280×720, up to 30 FPS | 30.0 | 72 |
| Stop, restart again | 640×480, up to 30 FPS | 29.6 | 74 |

Stop cleared the preview/mailbox. Closing while actively receiving frames completed
and the worker joined. The UI's 50 ms heartbeat continued; its largest observed gap
was **0.375 seconds**, including shell language rebuilding and resizing.

The device advertised six distinct resolutions: 176×144, 320×240, 352×288, 640×360,
640×480 and 1280×720. All advertised profiles on this device were 30 FPS.
Multiple pixel formats explain repeated resolution entries in the raw metadata.

Raw result: [phase3-hardware-test.json](phase3-hardware-test.json).
The JSON timestamp is UTC (2026-12-13 22:59); this was 2026-12-14 01:59 in Istanbul.

This is a **programmatically driven real-hardware UI test**, not a claim that a human
manually assessed picture quality, lighting, orientation or the physical webcam LED.
No real camera frame was saved or uploaded. Screenshots were taken with capture off
and the preview cleared. The built-in device was not physically unplugged; physical
USB disconnection/reconnection and OS privacy denial remain untested on real hardware.
Their software handling passed mocked tests.

## Normal Windows launch

`QT_QPA_PLATFORM=windows` and:

`python main.py --data-dir .local/phase3-windows-smoke --smoke-test` → **exit 0**.

The log recorded schema-ready startup and clean shutdown. No capture started.
`python -m scripts.check_camera_hardware --screenshots-only` also exited 0 and refreshed
English/Arabic stopped-page screenshots without starting capture.

## Static, dependency and migration checks

| Check | Result |
| --- | --- |
| `python -m ruff check .` | All checks passed |
| `python -m ruff format --check .` | 82 files already formatted |
| `python -m pip check` | No broken requirements found |
| Dependency inventory | 21 installed distributions; Addons matches Qt 6.12.1 |
| Existing migration hashes against pre-Phase-3 snapshot | Both files byte-for-byte unchanged |
| Alembic current / check on Windows smoke database | 0002 (head); no new upgrade operations detected |
| Phase 1/2 migration and data-preservation regressions | Passed in the complete suite |

Phase 3 adds no database migration, camera-frame column or image directory. Head
remains 0002. Normal application data was not seeded, removed or reset.

## Visual inspection

The English and compact Arabic stopped-camera screens (retained locally) were rendered by
native Windows Qt and inspected. Verified dark/navy-blue styling, translated controls,
mirrored navigation, correct width×height reading order, visible device/format selection,
privacy explanation, Start/Stop state and scrollable compact layout.

## Remaining validation and known limitations

- Physical external USB unplug/replug, USB camera hardware variants, Windows privacy
  denial/shutter behavior, sleep/resume and human image-quality/LED checks remain outstanding.
- Only this Windows laptop and Python 3.12.16/Qt 6.12.1 environment were exercised.
- FPS selection is limited to advertised Qt camera formats; arbitrary exact FPS is not
  promised. Capture settings are session-only; reconnect requires explicit Start.
- A driver that itself hangs could delay resource release. The UI uses asynchronous
  shutdown and never forcibly terminates a hardware-owning thread.
- No face detection/recognition, biometric enrollment, recording, microphone, image
  upload or attendance writing exists. Phase 4 has not started.

All requested Phase 3 implementation work is complete. User acceptance and the
remaining physical/human checks above are not claimed complete.
