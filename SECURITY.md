# Security and privacy

Smart Attendance AI 0.6 is an educational Windows project. Use synthetic data. No institutional deployment, legal assessment or recognition accuracy validation is claimed.

## Trust boundaries

- First run creates a local administrator. The application hashes passwords with Argon2id, checks account state and enforces permissions at the service boundary. The [offline recovery tool](docs/ADMIN_RECOVERY.md) assumes a trusted Windows operator with database write access.
- The SQLite file, exported reports and ordinary local files are readable by users who have file access. Audit triggers cannot defend against a database owner. Protect the Windows account, backups and directories. A repository ignore rule cannot secure a file on disk.
- Camera preview is opt-in. Live frames and temporary tracks stay in memory. The application has no live attendance adapter. Students can be checked in manually without a camera or biometric consent.
- Real enrollment and recognition remain disabled. There is no institutional signing key, approval, validated profile or real dataset in this project. Synthetic tests generate short-lived keys and exercise AES-GCM and current-user Windows DPAPI. These controls protect the template payload and key material only. Compromise of the same Windows account or application is outside that protection.
- Consent alone is insufficient. See the [consent and security review](docs/CONSENT_AND_SECURITY.md) for withdrawal behavior, display invalidation, residual data and other limitations.

## Reporting a problem

Use GitHub's private vulnerability reporting option if the repository owner has enabled it. If no private contact is available, request a private channel without posting exploit details. Include the affected version, Windows and Python versions, steps using synthetic data, expected behavior and observed impact.

Never send student data, database files, authentication material, biometric samples, real camera frames, approval files, full logs or unredacted screenshots. If a secret is exposed, revoke or rotate it before investigating the repository history. Review the [publication checklist](docs/PUBLICATION.md) before sharing changes.
