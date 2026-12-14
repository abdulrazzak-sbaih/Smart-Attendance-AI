# Phase 4 implementation and validation report

Validated **2026-12-14, Europe/Istanbul**, on the existing Windows laptop using Python
3.12.16, PySide6 6.12.1, OpenCV headless 4.14.0.94 and NumPy 2.5.5.

Phase 4 is implemented and ready for user review. It performs detection only. No
identification, embeddings, biometric enrollment, attendance recording, absence decisions
or Phase 5 implementation was added. Existing Phase 1–3 functionality and the local
administrator-recovery work are retained. Production data was not reset or migrated.

## Implemented features

| Area | Result |
| --- | --- |
| Detection | Offline YuNet CPU inference, multiple faces, clipped boxes, confidence threshold and enable/disable control |
| Quality | Source face size, low light, overexposure and normalized blur/detail heuristics, configurable thresholds and visual feedback |
| Tracking | Temporary sequential IDs, duplicate suppression, one-to-one IoU association, configurable lost-track timeout, bounded memory |
| UI | Integrated Camera Preview controls, boxes/IDs/confidence, current face count, quality warnings, FPS/latency/CPU, English/Arabic RTL |
| Performance | Separate capture, detection and GUI execution; 8 FPS default cap; one pending frame and one metadata-only result; stale overlays cleared |
| Cleanup | Disable leaves preview running; camera stop/error/disconnection, page exit, language switch, logout/revocation and close stop detection and clear memory |
| Privacy | No runtime network, frame/crop saving, embedding creation, identity mapping or inference logging; synthetic-only active screenshots |
| Persistence | No schema changes or migrations; settings/tracks remain process-local; existing revisions `0001` and `0002` preserved |

Camera capture, format negotiation and camera ownership remain in the existing
`CameraWorker`, `QtCameraBackend` and `CameraLease`; these files were not modified.
The camera controller coordinates optional detection and waits asynchronously for both
workers before window teardown. See [architecture](ARCHITECTURE.md) for the data flow.

## Model provenance

**YuNet 2023mar** from [official OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet),
licensed under [MIT](https://github.com/opencv/opencv_zoo/blob/f12e12798e8314f7c074a6656816c048dcc95b7a/models/face_detection_yunet/LICENSE).

- Local file: `assets/models/face_detection_yunet_2023mar.onnx` (232,589 bytes).
- Pinned upstream commit: `f12e12798e8314f7c074a6656816c048dcc95b7a`.
- SHA-256: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`.
- License and exact URL/hash are retained in `YUNET_LICENSE.txt` and `yunet-manifest.json`.
- OpenCV FaceDetectorYN uses the local file with its CPU backend; OpenCL is disabled
  and OpenCV worker count is one. No ONNX Runtime, recognition model or face dataset was installed.
- Hash mismatch, missing model or missing dependency stops detection with a localized
  error while preserving preview. The application never downloads a replacement model.

## Full automated results

| Check | Observed result |
| --- | --- |
| `python -m pytest -q` | **183 passed in 128.12s (2:08), zero failures/skips** |
| Original Phase 1–3 tests | **All 102 retained and passed** |
| Existing recovery additions | **38 passed**, included above; temporary accounts only |
| New Phase 4 tests | **43 passed**, included above |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed; all Python files formatted |
| `python -m pip check` | No broken requirements |
| Native `main.py --data-dir .local/phase4-windows-smoke --smoke-test`, Windows Qt platform | **Exit 0**; startup and clean-close log entries |
| `python -m scripts.render_detection_preview` | **Passed**; real YuNet on synthetic drawings, both languages |

New tests exercise actual YuNet single/multiple detections on original geometric drawings,
no-face input, confidence changes, checksum/missing-model failures, invalid detector outputs,
stride-safe QImage conversion, quality thresholds, bounded tracks, duplication, matching,
expiry, restart, real Qt worker separation, slow-inference responsiveness, safe errors,
camera disconnection, session revocation, all close paths, stale outputs, RTL/compact layout
and repeated enable/disable. Automated tests do not access the physical camera.

The prior recovery baseline was **140 passed in 109.83s** before Phase 4. The original
Phase 3 validation record remains in [VALIDATION.md](VALIDATION.md).

## Actual HP webcam results

The final test ran through the real native Windows application UI using **HP Wide Vision
HD Camera**, real Qt capture and the real local detector. It used an isolated temporary
database and synthetic administrator credentials; no production account was changed.
Each resolution included two seconds of warmup followed by approximately ten seconds of
samples. Dates in the machine-readable artifacts are UTC; the local test date is December 14.

| Measurement | 640×480 | 1280×720 |
| --- | ---: | ---: |
| Measured camera delivery at end of cycle | 10.0 FPS | 10.0 FPS |
| Advertised camera profile | 30 FPS | 30 FPS |
| Median detection throughput | **8.0 FPS** | **8.0 FPS** |
| Mean processing time | **27.35 ms** | **22.89 ms** |
| 95th percentile processing time | 31.00 ms | 32.00 ms |
| Mean whole-app CPU, fraction of total capacity | **3.69%** | **3.94%** |
| Mean displayed sample age | 140.53 ms | 138.24 ms |
| Detection samples collected | 79 | 79 |
| Samples in which the model reported a face | **4** | **19** |
| Maximum simultaneous reported faces | 1 | 1 |

All reported face samples triggered **low-light and blur/detail warnings**. At 720p,
14 consecutive single-face sample pairs retained the same temporary ID. This is an
observed association result, not evidence of identity or a calibrated tracking-accuracy score.
No ground-truth annotation or human visual accuracy assessment was performed.

The 50 ms UI monitoring timer's largest steady-detection gap was **63 ms** (95th percentile
63 ms). Its largest gap over the entire run, including initialization and UI transitions,
was **438 ms**. The latter is retained in the record rather than claiming a zero-delay UI.
CPU is the whole Python process, normalized by logical CPU count; it is not detector-only
CPU. Sample age starts at GUI-to-detector handoff, not sensor exposure.

Passed on real hardware: preview plus detection at both resolutions; disabling detection
while retaining preview; re-enabling detection; stopping and clearing preview/results;
Arabic page rebuild; closing with capture/detection active; both workers joining cleanly.
No live-camera image, face crop, coordinates or track ID was persisted.

The initial run also passed the pipeline, reporting 0/79 face samples at 640×480 and
22/79 at 720p. The final run added steady-state timing instrumentation and used the final
precise detection timer. Both records are retained:
[final measurements](phase4-hardware-test.json), [initial measurements](phase4-hardware-test-initial.json).

## Safe screenshots

The active overlays below come from **original geometric drawings**, processed by the real
model through a synthetic camera adapter. They are not photos or screenshots of real people.

![English synthetic detection preview](screenshots/phase4/synthetic-en.png)

![Arabic RTL synthetic detection preview](screenshots/phase4/synthetic-ar.png)

Real-device pages were captured **only after camera stop and preview clearing**.
Those screenshots stay local. The two examples above use drawings.

## Files changed

| Files | Purpose |
| --- | --- |
| `app/vision/__init__.py`, `types.py`, `detector.py`, `quality.py`, `tracking.py`, `worker.py`, `controller.py` | New detection/quality/tracking subsystem and bounded Qt worker lifecycle |
| `app/camera/controller.py` | Optional detector ownership, stopping and combined worker completion |
| `app/ui/windows/camera.py` | Enable/settings controls, metrics/quality feedback, aspect-correct overlays |
| `app/ui/dialogs/detection_settings.py` | Session-only threshold and performance controls |
| `app/ui/phase4_strings.py`, `app/ui/i18n.py` | English/Arabic detection strings and catalog extension |
| `app/ui/windows/main_window.py` | Phase label and waiting for both workers on close/logout |
| `app/main.py`, `pyproject.toml` | Version 0.4.0; Python floor aligned to the new NumPy requirement |
| `requirements.txt`, `requirements-lock.txt`, `docs/dependency-inventory.json` | Pinned OpenCV/NumPy and installed environment inventory |
| `.gitignore`, `assets/models/face_detection_yunet_2023mar.onnx`, `assets/models/YUNET_LICENSE.txt`, `assets/models/yunet-manifest.json` | Bundled, versionable verified local model and provenance |
| `app/tests/synthetic_faces.py`, `test_detection.py`, `test_detection_ui.py` | Synthetic material and 43 detection regressions |
| `scripts/check_detection_hardware.py`, `scripts/render_detection_preview.py` | Opt-in real-camera QA and separate synthetic screenshots |
| `docs/phase4-hardware-test.json`, `docs/phase4-hardware-test-initial.json`, `docs/screenshots/phase4/*.png` | Actual aggregate evidence and safe screenshots |
| `README.md`, `docs/ARCHITECTURE.md`, `CONSENT_AND_SECURITY.md`, `DEPENDENCIES_AND_MODELS.md`, `IMPLEMENTATION_PLAN.md`, `VALIDATION.md`, `PHASE4_REPORT.md` | Current usage, architecture, scope, provenance and validation |
| `docs/ADMIN_RECOVERY.md` | Documents the recovery work already present before Phase 4 |

The pre-existing modified files `app/services/admin_recovery.py`, `scripts/recover_admin.py`
and `app/tests/test_admin_recovery.py` were preserved. No original Phase 1–3 test was removed
or rewritten, and no migration was added/edited/deleted. This workspace has no `.git`
directory, so this inventory describes the inspected/edited files rather than a Git diff.

## Known limitations and incomplete validation

- **Detection is not identification.** Temporary IDs may switch on crossings, fast motion
  or occlusion. Tracks are not globally unique, persist nowhere, and restart at 1 when re-enabled.
- Quality thresholds are initial heuristics. Low detail, skin texture, compression, pose,
  resolution and lighting affect them. No recognition-success guarantee or fairness/accuracy
  certification is made. Well-lit human accuracy evaluation remains outstanding.
- Real-hardware simultaneous multiple people, challenging occlusions and long-duration
  stability were not tested. Multi-face operation is covered with the real model on synthetic
  drawings; physical multi-person validation remains a separate task.
- Camera delivery was about 10 FPS despite the advertised 30 FPS profile in these test
  conditions. The cause was not isolated; the low-light warnings are observations, not proof
  of the cause. Realistic classroom lighting/motion tests remain outstanding.
- Physical USB unplug/replug and an external webcam are still untested. Mocked disconnect
  and all software lifecycle cases pass. Capture compatibility is retained from Phase 3.
- Overlays use sampled frames and may lag fast movement; overlays older than 0.8 seconds
  are hidden. No motion interpolation, re-identification or persistent track history is used.
- A native driver or inference call that never returns can delay final shutdown. The UI does
  not synchronously wait or forcibly kill a worker that owns native resources.
- Detection settings are not saved between launches. No model downloads occur in the app.
  The chosen NumPy version requires **Python 3.12+**; only this Windows/Python 3.12 installation
  was tested. A packaged executable and separate platform validation are not included.
- User acceptance review remains outstanding. **Phase 5 has not started.**

## Exact launch and validation commands

Use the existing installation and existing data directory:

```powershell
# Run in PowerShell from the project root.
.\.venv\Scripts\python.exe main.py
```

Sign in, open **Camera preview**, select **HP Wide Vision HD Camera**, click **Start camera**,
then **Enable face detection**. Disable detection to adjust **Detection settings**.
The app never starts capture/detection on its own. If needed, use the existing
[local administrator recovery procedure](ADMIN_RECOVERY.md); no real password was changed by QA.

For a fresh dependency setup, preserve the existing virtual environment/data and run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pip check
```

Explicit hardware validation activates the real camera; synthetic rendering does not:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_detection_hardware
.\.venv\Scripts\python.exe -m scripts.render_detection_preview
```

Both QA scripts use temporary databases. The hardware script's successful exit means
capture/inference/lifecycle checks passed; inspect `faces_observed` and sample counts to
determine whether the detector actually reported any faces during that run.
