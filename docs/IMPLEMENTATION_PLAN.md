# Windows desktop roadmap

| Milestone | Status | Evidence |
| --- | --- | --- |
| 1 · Native shell, preferences and migrations | Implemented | [Foundation checks](PHASE1_VALIDATION.md) |
| 2 · Accounts, academic records and consent | Implemented | [Management](PHASE2_REPORT.md) |
| 3 · Camera preview | Implemented | [Hardware report](PHASE3_REPORT.md) |
| 4 · Offline detection and short-lived tracking | Implemented | [Detection checks](PHASE4_REPORT.md) |
| 5 · Protected templates and matching | Synthetic workflow tested, real use locked | [Security and limits](PHASE5_REPORT.md) |
| 6 · Manual attendance, review and exports | Implemented | [Workflow and reports](PHASE6_REPORT.md) |
| 7 · Packaging and operational readiness | Planned, unstarted | [Current validation](VALIDATION.md) |

## Phase 2 — implementation sequence completed

1. Inspect the existing source, dependencies, README, validation record, schema,
   migration history and UI conventions. Continue the existing project in place.
2. Extend the schema with additive migration 0002, constraints and indexes; retain
   0001 and test upgrade from populated Phase 1 preferences without data loss.
3. Implement secure first-run setup, Argon2id authentication, revocable sessions,
   account activation and service-layer administrator/instructor authorization.
4. Add transactional university CRUD, roster/history management, scheduling
   validation, immutable consent decisions and non-sensitive audit events.
5. Extend the existing native shell with login, reusable management tables/forms,
   account actions, English/Arabic translations and RTL support.
6. Test direct unauthorized service calls, invalid input, atomicity, revocation,
   migrations, real native form workflows and compact bilingual layouts.
7. Run the full suite, lint/dependency checks and actual Windows startup; inspect
   rendered main screens and document results, limitations and run instructions.

The scope includes Phase 6 manual attendance. Real biometric deployment remains locked.

## Phase 3 — camera preview completed

1. Inspect the existing shell, services, tests, migration history and validation records.
2. Add Qt Multimedia discovery, advertised formats and a mockable camera adapter.
3. Keep capture/conversion on one worker and limit application frame buffers to latest frames.
4. Add native Start/Stop, device/resolution/FPS selection, status, errors and RTL strings.
5. Release ownership on stop, error, navigation, logout and close; require explicit reconnect.
6. Exercise mocks and the actual HP Wide Vision HD Camera on Windows; preserve privacy
   by saving only metadata and screenshots with the preview stopped.
7. Run all regressions, document exact results and remaining physical-device validation.

## Phase 4 — implementation and validation

1. Inspect and preserve the camera worker, lifecycle, service permissions, UI and migrations.
2. Pin the local YuNet model, source checksum and MIT license; keep inference CPU/offline.
3. Add a separate detector worker with bounded input/output buffers and FPS limiting.
4. Add size/light/blur heuristics, temporary IoU tracks and monotonic expiry without identity.
5. Add native controls, aspect-correct overlays, metrics and English/Arabic RTL strings.
6. Test real-model single/multiple detections on original synthetic drawings, unit failure
   cases, independent thread performance, session/camera lifecycle cleanup and stale results.
7. Exercise the real HP camera on Windows without saving real frames; document exact
   results, limitations, safe screenshots and the complete regression suite.

## Phase 5 — offline matching and encrypted templates

1. Preserve existing capture, YuNet and migration history. Add the pinned SFace model.
2. Enforce administrator, active consent, signed approval and recognition validation checks.
3. Add per-template AES-GCM encryption and Windows current-user DPAPI in revision 0003.
4. Integrate opt-in controls, quality feedback, expiry and withdrawal cleanup in both languages.
5. Verify the Windows hardware lock separately from synthetic matching and encryption.

See [Phase 5 results](PHASE5_REPORT.md). Real biometric deployment and real-world
validation remain blocked pending university authorization and consented data.

## Phase 6 — attendance, review and exports

Manual lecture sessions, auditable decisions, pending review, student summaries,
Excel and CSV exports and cross-instance invalidation are described in
[the implementation and validation report](PHASE6_REPORT.md). No camera is required.

## Later phases — not implemented

| Phase | Deliverables | Acceptance gate |
| --- | --- | --- |
| 7 | Integration, performance, privacy, backup/restore, PyInstaller Windows build | Real-device QA, retention/deletion tests, license notices and replaceable Qt DLLs, clean Windows install test |

Liveness and anti-spoofing have not been implemented or validated.
