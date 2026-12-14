# SQLite schema

[Application overview](../README.md) · [Architecture](ARCHITECTURE.md) · [SQLAlchemy definitions](../app/database/models.py) · [Migration history](../app/database/migrations/versions/)

The desktop app owns a local `attendance.db` file. At Alembic revision `0004`, the application has **15 tables** plus Alembic's version table. The diagrams group the same schema by workflow. A circle means optional, a bar means one, and a fork means many. Repeated table names refer to the same table.

## Academic records

```mermaid
erDiagram
    departments ||--o{ students : groups
    departments ||--o{ courses : offers
    users |o--o{ courses : teaches
    users ||--o{ lectures : leads
    courses ||--o{ lectures : schedules
    students ||--o{ enrollments : has
    courses ||--o{ enrollments : accepts
    students {
        int id PK
        string student_number UK
        int department_id FK
    }
    courses {
        int id PK
        string code UK
        int department_id FK
        int instructor_id FK
    }
    enrollments {
        int id PK
        int course_id FK
        int student_id FK
        datetime withdrawn_at
    }
```

Each student and course pair has one enrollment row. Withdrawal preserves that row. An instructor may be assigned to a course later, while every scheduled lecture requires an instructor. Attendance requires an active enrollment and a staff member authorized for that lecture.

## Sessions and decisions

```mermaid
erDiagram
    lectures ||--o| attendance_sessions : opens
    attendance_sessions ||--o{ attendance_records : contains
    attendance_sessions ||--o{ attendance_reviews : queues
    students ||--o{ attendance_records : receives
    students |o--o{ attendance_reviews : concerns
    attendance_records |o--o{ attendance_reviews : resolves
    attendance_records ||--|{ attendance_changes : preserves
    attendance_sessions {
        int lecture_id PK, FK
        int grace_minutes
        boolean count_excused
        datetime closed_at
    }
    attendance_records {
        int id PK
        int lecture_id FK
        int student_id FK
        string status
        string source
        int version
    }
    attendance_reviews {
        int id PK
        int lecture_id FK
        int student_id FK
        int record_id FK
        string decision
    }
    attendance_changes {
        int id PK
        int record_id FK
        int version
        int changed_by FK
    }
```

A lecture has at most one session. The database enforces uniqueness for `(lecture_id, student_id)` and `(record_id, version)`. Opening and closing a session, recording a mark, creating or deciding a review and changing a record all reference staff accounts in `users`. The diagram omits these staff links for readability.

A pending review is a proposal. Confirmation or correction writes a mark and an audit entry in one transaction. Rejection does not produce a mark. Voiding retains previous decisions. Closing a session leaves unmarked students unmarked.

## Consent, auditing and settings

```mermaid
erDiagram
    users |o--o{ audit_events : acts
    users ||--o{ consent_records : records
    students ||--o{ consent_records : decides
    users ||--o{ biometric_templates : enrolls
    students ||--o| biometric_templates : limits
    consent_records ||--o| biometric_templates : authorizes
    app_settings {
        int id PK
        string language
        boolean demo_mode
    }
    security_epoch {
        int id PK
        int revision
    }
```

`app_settings` and `security_epoch` each have a single allowed row ID. Other running instances check the shared security revision to invalidate stale display results. Database triggers protect consent and audit history. An unsuccessful sign-in may have no known user.

The template table is part of the existing authorization-gated design. The repository contains no enrolled students, account database or institutional key. The newest consent decision for the same purpose invalidates a previous template. Consent alone cannot authorize biometric use.

## Evolution and tests

| Revision | Change |
| --- | --- |
| [0001](../app/database/migrations/versions/0001_display_settings.py) | Language and demo preferences |
| [0002](../app/database/migrations/versions/0002_university_auth_consent.py) | Accounts, university records, consent and audit trails |
| [0003](../app/database/migrations/versions/0003_biometric_templates.py) | Protected template storage and consent cleanup |
| [0004](../app/database/migrations/versions/0004_attendance_and_review.py) | Attendance, review, revisions and cross-instance invalidation |

Startup upgrades only the selected workspace. For a safe schema exercise from the project root, run the migration tests with temporary data.

```powershell
.\.venv\Scripts\python.exe -m pytest -q app/tests/test_database.py app/tests/test_phase2_integration.py app/tests/test_phase6_migration.py
```

The [Windows guide](WINDOWS_GUIDE.md) explains how the application and Alembic resolve their data directories. Keep backups outside the repository. Never run a downgrade as a demonstration against a populated workspace.
