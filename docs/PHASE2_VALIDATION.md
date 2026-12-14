# Phase 2 validation record

Executed locally on **2026-12-13**. Phase 2 is ready for acceptance review.
The original [Phase 1 validation record](PHASE1_VALIDATION.md) remains preserved.
This validates native management functionality, not biometric attendance accuracy.

## Environment

Windows 11 x64, build 10.0.26300; Python 3.12.16; SQLite 3.53.1;
PySide6-Essentials/Qt/Shiboken 6.12.1; SQLAlchemy 2.1.10 (pure-Python build);
Alembic 1.20.1; argon2-cffi 25.1.0; pytest 9.2.0; pytest-qt 4.5.0; Ruff 0.17.7.
See dependency-inventory.json and requirements-lock.txt for the 20 installed distributions.

## Complete test suite

`python -m pytest -q` → **77 passed in 87.13s (0:01:27)**, zero failures/skips.

The original 30 Phase 1 cases remain, with authentication added to the UI fixture
and expected schema/head updated for the additive migration. Forty-seven new cases
cover Phase 2. Earlier incremental runs passed 24 service cases, the first complete
54-case suite, and 22 integration/UI cases before explicit session-revocation coverage.

Coverage includes salted Argon2id verification and password validation; first-run
single use and concurrent setup; generic failed login/lockouts; inactive accounts;
password change, logout, explicit revocation across instances, idle/absolute expiry;
last-admin protection; direct unauthorized reads/writes and settings denial;
student CRUD/search/validation/archive; department and course duplicates/dependencies;
instructor course/student scope; lecture create/edit/cancel, time conflicts and completed
history protection; enrollment duplicates/withdrawal/reactivation/history; explicit
consent/refusal/withdrawal/version eligibility with biometric enrollment disabled;
audit event content, immutability and transaction rollback; foreign-key enforcement;
UI setup/login/logout/change password; all management forms; deletion confirmation;
English/Arabic compact layouts; stale cached-detail authorization; Phase 1 dashboard
preview, configuration, logs and startup failure regressions.

## Database migration checks

- Fresh temporary databases upgraded through 0001 and 0002 successfully.
- A populated 0001 settings row (`ar`, preview enabled) survived repeated upgrade to 0002.
- Alembic metadata comparison passed within the upgrade test.
- Native smoke database: `alembic current` → **0002 (head)**.
- Native smoke database: `alembic check` → **No new upgrade operations detected.**
- SQLite foreign-key check returned no violations; invalid references were rejected.
- Direct UPDATE/DELETE of consent and audit rows were rejected by triggers.
- A downgrade with Phase 2 records was rejected without removing records.
- No existing Phase 1 database was reset. All validation mutations used isolated data.

## Native Windows launch

With `QT_QPA_PLATFORM=windows`:

`python main.py --data-dir .local/phase2-windows-final --smoke-test` → **exit 0**.

The log recorded schema-ready startup and clean shutdown. The native Qt event loop
opened first-run setup and closed normally. The same Windows platform then ran
`python -m scripts.render_preview` → **exit 0**, printing `Qt platform: windows` and
rendering setup, login and the authenticated workspace against a temporary synthetic
database. Passwords were generated for that run and were not displayed or saved.

## Static and dependency checks

| Command | Result |
| --- | --- |
| `python -m ruff check .` | All checks passed |
| `python -m ruff format --check .` | 65 files already formatted |
| `python -m pip check` | No broken requirements found |
| `python -m scripts.dependency_inventory` | 20 distributions recorded |

## Screenshots and visual inspection

Nineteen actual Qt widget captures are in `screenshots/phase2/`. Both offscreen and
native Windows rendering succeeded; the delivered captures are from the Windows run.
Inspected setup/login, dashboard, student management, account management, courses,
lectures, consent history/form, audit and compact RTL layouts. Verified Arabic shaping,
right-side navigation, legible labels, scrollable forms/tables, compact action controls
and preserved dashboard composition. Screenshots contain only synthetic university data.

The original Phase 1 screenshots were not replaced. See PHASE2_REPORT.md for links.

## Known validation limits

No clean-machine installer, packaged executable, multi-monitor/high-DPI accessibility
matrix, external security audit, database encryption, backup restore drill, load benchmark
or camera/biometric tests. The application has no implemented camera/biometric pipeline.
Large university tables currently load authorized rows into memory; audit is paginated
at 500 rows. Records update on navigation/Refresh; the UI is not a live collaboration
client. The local SQLite/OS trust boundary is documented in CONSENT_AND_SECURITY.md.

There are no known failing checks or remaining requested Phase 2 implementation tasks.
User acceptance review and institution-specific deployment/legal review remain pending.
Phase 3 has not begun.
