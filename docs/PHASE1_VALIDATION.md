# Phase 1 validation record

Executed locally on **2026-12-13**. This is a Windows desktop foundation, not a
validated attendance or biometric system.

## Environment

- Windows 11, build 10.0.26300, x64.
- Python 3.12.16; SQLite 3.53.1.
- PySide6-Essentials / Qt / Shiboken 6.12.1.
- SQLAlchemy 2.1.10 (supported pure-Python build), Alembic 1.20.1.
- pytest 9.2.0, pytest-qt 4.5.0, Ruff 0.17.7.
- Exact installed versions/licenses: `dependency-inventory.json`.

## Executed checks

| Check | Actual result |
| --- | --- |
| `python -m pytest -q` | **30 passed in 24.95s** |
| `python -m ruff check .` | **All checks passed** |
| `python -m ruff format --check .` | **41 files already formatted** |
| `python -m pip check` | **No broken requirements found** |
| `python -m alembic upgrade head` then `python -m alembic current` on an isolated local path | **0001 (head)**, both commands exited 0 |
| Windows platform + `main.py --data-dir .local/windows-smoke --demo --smoke-test` | **Exit 0**; startup/schema-ready and clean-close events recorded |
| `python -m scripts.render_preview` | Four actual Qt widget renders generated and visually inspected |

The first 17 core tests passed before UI integration. The final suite includes
17 core tests, 11 Qt UI cases and 2 subprocess startup cases.

## Coverage

- Configuration validation, environment precedence, stable project-relative paths,
  empty first-run defaults and directory creation.
- Initial/repeated migrations without data loss, foreign keys/WAL, persistence
  across connections, rollback and database constraints.
- Synthetic totals: 46 on-time + 4 late + 2 manually verified = 52 confirmed out of
  60 (87% rounded). Three pending reviews are not inferred absences.
- Synthetic fixtures do not populate the database; no domain tables exist yet.
- Log rotation and prevention of duplicate handlers.
- Navigation, preview toggle, combined search/status filters, empty results,
  preference save/revert/persistence and save failure notifications.
- Arabic translation, RTL/right-side sidebar, and return to English/LTR.
- Compact 1024×768 reflow without horizontal overflow in both languages.
- Database failure notification and successful refresh retry.
- Entry-point launch/relaunch from another working directory.
- Startup failure returns nonzero and preserves a file at an invalid data path.

## Visual inspection

Inspected English/Arabic dashboards at 1440×1040, the English compact dashboard at
1024×768, and settings at 1280×900. Checked text rendering, Arabic shaping, mirrored
placement, LTR numeric ratio, chart labels, table alignment, card reflow and settings
controls. Longer pages scroll vertically.

Qt's offscreen plugin does not enumerate Windows fonts. Headless rendering loads
installed Segoe UI/Tahoma fonts; no font files are bundled. Native Windows startup
was checked separately using the `windows` platform plugin.

## Resolved issues

- Windows Application Control blocked SQLAlchemy's optional compiled extension.
  Installed the same version with its documented pure-Python build, without
  changing OS security policy.
- Fixed stale widgets after language changes by detaching the old shell before
  replacement and showing the new shell.
- Registered installed fonts for headless QA after initial screenshots had missing
  glyphs and incorrect width estimates. Compact layout checks now pass.
- Reduced full PySide6 to Essentials, restored shared minimal-wheel files after
  uninstalling add-ons, and reran all tests successfully.

## Limits

No camera, detection, tracking, embeddings, matching, liveness, accounts, roles,
student/course CRUD, consent storage, attendance writer, review workflow, reports,
encryption, secure backups or packaged executable. There is no model benchmark,
GPU test or recognition accuracy measurement. Multi-monitor, high-DPI and screen
reader QA remain future work. Other Python versions and clean Windows installations
have not been executed. No GitHub CI run occurred.

Phase 1 is ready for review. Phase 2 remains unstarted.
