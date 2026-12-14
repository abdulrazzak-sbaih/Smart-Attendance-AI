# Phase 3 completion report — real webcam integration

Completed in the existing project on **2026-12-14 (Europe/Istanbul)**. The native
PySide6/SQLAlchemy/SQLite/Alembic architecture and Phase 1/2 features remain.
No database reset, migration replacement, face recognition or Phase 4 work occurred.

## Implemented features

| Area | Result |
| --- | --- |
| Discovery | Device names, stable IDs and advertised formats through Qt Multimedia; likely-built-in preference, device selection and Refresh |
| Native preview | Real in-app feed, explicit Start/Stop, persistent active indicator, selected camera, actual dimensions and measured FPS |
| Settings | Device-advertised resolution and FPS profiles; settings locked during capture; unsupported formats fail safely |
| Capture worker | Dedicated QThread owns camera lifecycle and image conversion; bounded latest-frame exchange to GUI |
| Reliability | Open/read errors, startup/no-frame timeout, stalled stream detection, hotplug discovery, explicit reconnect/restart |
| Exclusivity | Process guard and Windows named mutex prevent two app workers/instances opening the same device |
| Cleanup | Stop/release on leaving page, changing language, logout, revocation and close; asynchronous worker join |
| Privacy | Local transient RAM preview only; no recording, still-image export, upload, microphone, detection, embeddings or attendance |
| Authorization | Existing service-layer session validation; administrator and instructor preview; no consent bypass for biometric collection |
| UI | Existing `live` navigation slot becomes Camera preview; navy/blue design, Arabic/English, RTL, compact layout and clear errors |

The built-in HP device is preferred by a documented name heuristic. “Likely built-in”
is intentionally qualified: generic device names do not reliably reveal physical
connection type. External USB devices use the same adapter/discovery path.

## Automated test results

**102 passed in 89.40 seconds**, zero failures/skips. This includes all 77 existing
Phase 1/2 tests and 25 new camera tests. The suite uses mocked camera pixels; no real
webcam is opened by pytest.

Ruff lint passed, formatting passed for 82 files, and `pip check` found no broken
requirements. Existing migration files 0001 and 0002 match their pre-Phase-3 SHA-256
hashes byte-for-byte. No Phase 3 migration was needed.

See [VALIDATION.md](VALIDATION.md) for detailed coverage and commands.

## Actual HP Wide Vision HD Camera result

**Real hardware test passed**, using the native Windows application UI:

| Exercise | Observed result |
| --- | --- |
| Discover laptop device | HP Wide Vision HD Camera found |
| Initial preview | 640×480, 29.6 FPS; 65 frames presented |
| Stop and change resolution | Preview cleared; reopened at 1280×720, 30.0 FPS; 72 frames presented |
| Stop and restart | Reopened at 640×480, 29.6 FPS; 74 frames presented |
| Close while active | Camera stopped, preview references cleared, worker joined |
| UI event loop | Continued responding; maximum recorded 50 ms heartbeat gap 0.375 s, including layout rebuild |
| Process result | Exit 0 |

The test was **programmatically driven on the actual laptop camera**, using Qt controls
in the authenticated app. It was not a human visual inspection or a physical unplug
experiment. The recorded source is [phase3-hardware-test.json](phase3-hardware-test.json).

The camera advertised six resolutions, all at 30 FPS. A mock 15 FPS profile verifies
the alternate-rate setting path; a real non-30-FPS device was not available to test.
Normal Windows startup/shutdown also passed separately with exit 0.

## Camera-page screenshots

The hardware check captured the stopped page after frame buffers were cleared.
Those machine-specific screenshots stay local. The later synthetic preview illustrates
the controls in [English](screenshots/phase4/synthetic-en.png) and
[Arabic](screenshots/phase4/synthetic-ar.png).

## Files changed

The workspace is not a Git checkout. This list was compared with a source hash manifest
recorded before Phase 3 edits; previous Phase 1/2 work was preserved in place.

| Added files | Purpose |
| --- | --- |
| `app/camera/__init__.py`, `types.py` | Camera metadata, errors and bounded transient mailbox |
| `app/camera/qt_backend.py` | Qt device enumeration, capture and frame conversion adapter |
| `app/camera/worker.py` | Worker lifecycle, watchdog, errors, metrics and cleanup |
| `app/camera/controller.py` | Authorized UI facade and asynchronous thread ownership |
| `app/camera/lease.py` | Thread/process and Windows instance exclusivity |
| `app/services/camera_service.py` | Existing service-layer permission boundary for preview |
| `app/ui/windows/camera.py` | Native controls and aspect-preserving preview |
| `app/ui/phase3_strings.py` | English/Arabic camera messages and phase labels |
| `app/tests/fake_camera.py`, `test_camera.py` | Isolated mocked camera tests and Windows mutex integration |
| `scripts/check_camera_hardware.py` | Opt-in actual-device test and stopped-screen rendering |
| `docs/PHASE2_VALIDATION.md` | Preserved Phase 2 validation record |
| `docs/PHASE3_REPORT.md`, `phase3-hardware-test.json` | This report and actual hardware measurements |
| `docs/screenshots/phase3/camera-en-stopped.png`, `camera-ar-stopped.png` | Native Windows stopped-page captures |

| Extended files | Purpose |
| --- | --- |
| `app/ui/windows/main_window.py` | Existing navigation, capture lifecycle on rebuild/logout/close |
| `app/ui/windows/dashboard.py` | Camera tile now points to available preview |
| `app/ui/windows/login.py`, `app/main.py`, `pyproject.toml` | Phase/version text updated to 0.3.0 |
| `app/ui/i18n.py` | Load camera translations |
| `app/tests/conftest.py` | Default mock hardware isolation for automated tests |
| `app/tests/test_ui.py` | Wait for asynchronous cleanup before pytest-qt deletes windows |
| `requirements.txt`, `requirements-lock.txt` | Matching PySide6-Addons 6.12.1 dependency |
| `README.md` | Launch, camera controls, troubleshooting and validation instructions |
| `docs/ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `CONSENT_AND_SECURITY.md` | Worker design, phase boundary and transient-preview privacy scope |
| `docs/DEPENDENCIES_AND_MODELS.md`, `dependency-inventory.json`, `VALIDATION.md` | Updated dependency notices and actual results |

No database models, migrations, account CRUD, enrollment rules or consent history
semantics were changed for Phase 3.

## Incomplete checks and known limitations

No requested Phase 3 implementation task or automated failure remains. The following
acceptance/physical checks remain incomplete and are not claimed passed:

1. Human confirmation of image quality/orientation and the physical camera LED.
2. Physical unplug/replug with an external USB camera. Mock disconnect/reconnect passed;
   the built-in HP camera was stopped/reopened in software, not physically disconnected.
3. Actual Windows privacy denial, shutter cover, sleep/resume, and other camera models.
4. Clean-install, high-DPI/multi-monitor and prolonged capture/load testing.

FPS controls select supported device formats; arbitrary exact frame rates are not
promised. The HP device exposes only 30 FPS profiles. Camera settings are not persisted.
A third-party driver hang may delay release; the GUI never blocks on a thread join or
force-terminates a capture thread. The application-level mutex coordinates this app's
instances, while conflicts with other camera apps depend on driver/OS access behavior.

Qt Multimedia is provided by the matching Addons wheel. No OpenCV, face model or GPU
inference runtime was introduced. Existing database encryption/recovery/packaging
limitations from Phase 2 are unchanged.

## Exact launch instructions

From PowerShell:

```powershell
# Run in PowerShell from the project root.
.\.venv\Scripts\python.exe main.py
```

Sign in (or create your administrator on the existing first-run screen), choose
**Camera preview → HP Wide Vision HD Camera → resolution/FPS → Start camera**.
Use **Stop camera** before changing settings. If unavailable, close competing camera
apps and check Windows camera privacy settings, then Refresh.

The current workspace environment already includes the new dependency. For another
installation, use the existing README installation steps with the updated requirements.

```powershell
# Mocked regression suite; no webcam access:
.\.venv\Scripts\python.exe -m pytest -q

# Explicitly activates the real HP webcam for the short hardware exercise:
.\.venv\Scripts\python.exe -m scripts.check_camera_hardware

# Refresh stopped-page screenshots without activating capture:
.\.venv\Scripts\python.exe -m scripts.check_camera_hardware --screenshots-only
```

Hardware testing must run in normal Windows camera-access context. The restricted
sandbox could not enumerate the camera; authorized native access succeeded. Test
scripts use temporary accounts/databases and never reset normal application data.

Phase 3 is ready for user acceptance. Do not start Phase 4 automatically.
