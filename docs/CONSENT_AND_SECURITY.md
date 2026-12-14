# Consent and security scope — Phases 2–6

This build records administrative consent decisions. Phase 3 provides transient local
webcam preview; Phase 4 optionally detects faces, evaluates image quality and associates
short-lived geometric tracks in memory. Phase 5 adds separate administrator-only
operations for encrypted enrollment and local matching. No deployment authority or
validated thresholds are installed here. A consent grant alone cannot enable either
operation. No images are saved or uploaded. Phase 6 attendance is manual and does
not depend on camera access, biometric enrollment or a biometric consent decision.

Preview requires an authenticated user and explicit Start; page exit, logout and close
stop capture. Device reconnection never starts it silently. The normal app has no frame
export path. Hardware QA saves screenshots only after the feed is stopped and cleared.

## Intended processing and consent history

The intended purpose is local face matching for classroom attendance.
Before recording a decision, the university must explain the specific purpose,
processing, retention, access, withdrawal process and a usable non-biometric
alternative. Do not enter face data, authentication secrets or sensitive unrelated
information in administrative notes.

The desktop consent form defaults to refusal, leaves affirmative agreement unchecked,
and displays the explanation in English or Arabic. A grant requires explicit agreement.
Each event records the student, decision, purpose, policy version, UTC decision time,
applicable grant/withdrawal time and recording account. Withdrawal appends a new event;
the previous decision is preserved. Refusal after a grant also makes the latest decision
non-granted. New versions do not silently inherit a grant for an older version.

Eligibility resolves the latest event for a student/purpose and the requested policy
version, then checks student/department activation and archival status. The shipped
service policy is 1.0. The eligibility result also checks institutional permission
and whether a template already exists.

**Consent is not by itself a determination that processing is lawful or authorized.**
University authorization, applicable privacy law, an appropriate legal basis,
necessity/proportionality, institutional power imbalance, alternatives, retention,
access/deletion obligations and any required impact assessment must be reviewed before
real biometric deployment. Applicable jurisdiction and institutional policy have not
been specified or legally assessed by this implementation. This document records a
review requirement, not a legal-compliance certification.

## Local authentication and audit boundary

- No default administrator or seeded production account. First-run setup is serialized.
- Passwords use salted Argon2id through argon2-cffi: 64 MiB, three iterations, four lanes.
  Password length is bounded to 12–128 characters; whitespace-only passwords fail.
- Five failed attempts cause a persisted five-minute lockout. Unknown, inactive,
  locked and incorrect-credential responses are generic; unknown users use dummy
  hash verification. Passwords/tokens are never written to audit or operational logs.
- Session tokens are random and in memory only. Idle timeout is 30 minutes; absolute
  timeout eight hours. Periodic validity checks do not refresh idle time.
- Administrator revocation, deactivation, role changes and password changes invalidate
  the account session version across instances. Logout removes its local token.
- Role checks live in services, with course assignment checked for instructor reads
  and lecture operations. Administrative writes cannot be authorized by UI state.
- Domain changes and audit writes share a transaction. Audit metadata is allowlisted
  and excludes passwords, hashes, tokens, raw images, embeddings and consent notes.
- Consent and audit records reject SQL UPDATE/DELETE through SQLite triggers.
- Local administrator recovery requires the trusted OS user's database access. It uses
  hidden interactive prompts, existing Argon2id/session rules and an atomic recovery audit
  append. It does not reactivate accounts, clear lockouts or create default credentials.

Only the template payload receives application-level encryption. SQLite metadata,
academic data and operational logs remain readable. These controls assume a trusted OS
account/application installation. Someone able to modify the database or program can
remove triggers, replace hashes or bypass application permissions. No cryptographic
audit chain, external log sink, managed backup/restore, SSO or MFA is included.
The offline recovery procedure is documented in ADMIN_RECOVERY.md. Keep OS access restricted and follow institutional
backup/access policies. Formal security testing and deployment approval remain separate.

## Detection and temporary tracking

Both authenticated roles may enable local detection, separately from camera Start. No
camera/detection is enabled automatically. Temporary IDs indicate rectangle continuity,
not identity or proof that the same person remains visible. Detection alone generates no
face descriptors or database associations. Quality is approximate and does not establish
suitability or permission for recognition.

Frames, transient crops and tracker metadata are memory-only and cleared on disable/stop,
error, page exit or session end. No inference inputs/outputs are logged. The opt-in hardware
QA script saves aggregate performance/counts only and captures screenshots after clearing
the preview. Automated positive-model tests and overlay screenshots use original geometric
drawings generated in memory, not photos of real people. OS paging/crash dumps and external
screen-capture software are outside the application's memory-retention guarantees.

## Institutional authorization

The normal application ships without an approval, private signing key or default matching
threshold. An administrator can still review metadata and remove templates if a key or
authorization becomes unavailable. The instructor role has no biometric service access.
Manual check-in stops capture and opens the authorized roster for private university ID
verification. Staff may record the manual decision on the Attendance page.

The offline verifier in `app/biometrics/policy.py` expects all of the following.

- A raw 32-byte Ed25519 public key in `SmartAttendanceAI/university-ed25519.pub`
  under the Windows Program Files folder resolved through the shell. The university
  must authenticate and protect this trust anchor, the installation and its ACLs.
  Keep signing keys off this machine. No public key is installed by the application.
- The exact bytes of `biometric-approval.json` in the data directory, up to 64 KiB,
  signed by the university with a detached raw signature in `biometric-approval.json.sig`.
  Missing, altered, invalid, expired or out-of-scope documents fail closed.
- The signed document binds `reference`, `purpose` (`attendance_face_recognition`),
  `policy_version` (`1.0`), `model_sha256`, `host`, absolute `directory`,
  `administrators` (normalized usernames), time-zone-aware `valid_from` and `expires`,
  and separate Boolean `enrollment` and `recognition` permissions.
- For recognition, signed `validation` includes `consented`, `held_out`, `dataset_ref`,
  `model_sha256`, `genuine_trials`, `impostor_trials`, `false_accepts`, `false_rejects`,
  `gallery_size` and the `operating_point` fields `threshold`, `margin`, `frames`.
  The app checks the signed declarations and numeric bounds. It cannot verify the
  underlying study, determine an acceptable error rate or independently certify consent.
  A different signing key, installation, approval reference or model requires review.

Hostnames, usernames, directory paths and local time depend on trusted administration.
Offline verification lacks online revocation and rollback protection. Remove withdrawn
authority locally and protect against restoration of superseded profiles. The temporary
issuer used in automated tests signs fictitious schema fixtures for a temporary directory.
Those values have no empirical meaning. They are never loaded by the normal UI.

## Key protection and disposal

Each accepted sample produces one normalized 128-component float32 vector. A fresh
256-bit AES key and 96-bit random nonce protect its 512 bytes with
[AES-GCM](https://cryptography.io/en/latest/hazmat/primitives/aead/#cryptography.hazmat.primitives.ciphers.aead.AESGCM).
The 528-byte ciphertext includes the authentication tag. Associated data binds the
format, student and consent IDs, model version, approval reference, operator and time.
The key is wrapped using [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)
under the current Windows user with UI forbidden. Machine-wide protection is never
requested. The wrapped key, nonce, encrypted payload and metadata reside together in
SQLite. A failure to protect or decrypt stops the operation. No plaintext fallback exists.

DPAPI depends on Windows profile key material and normally on the original computer.
Application accounts under the same Windows profile do not have separate OS keys.
Processes with equivalent Windows privileges may unwrap keys. In-process secrets, page
files, crash dumps and screen capture remain risks. Native DPAPI buffers are cleared,
but Python, NumPy and OpenCV memory copies cannot be guaranteed to be zeroized.

Use institutionally protected, consistent SQLite backups including any live WAL state.
A database copy alone cannot guarantee decryption. No key escrow, rotation service or
cross-device recovery has been implemented. An application password reset does not
recover a lost Windows profile. If authorized recovery fails, remove the unusable row,
re-verify identity, obtain fresh consent and approval, and explicitly re-enroll only
after deployment is permitted. Never substitute a plaintext key.

Any new consent decision for this purpose deletes the previous template and wrapped key
in the same SQLite transaction as the decision and deletion audit entry. Manual removal,
student archival, deactivation and student number changes also delete the template.
Inactive departments exclude their students from the gallery. Local notifications clear
active results and invalidate queued frames. Other instances check the shared revision
and account version at the next 33 ms display tick, including without fresh frames.
The 0.8 second result expiry remains an additional guard. Repaint depends on the event
loop and OS scheduling. SQLite `secure_delete` is enabled. Logical deletion
cannot guarantee erasure from SSDs, WAL history, snapshots, backups or external captures.
Apply retention and withdrawal rules to all copies and reconcile withdrawals before
restoring a backup to service.

No presentation-attack detection or validated liveness check exists. A photo or replay
can mislead matching. A human must enforce the controlled field of view and verify that
everyone in it opted in. The software cannot establish bystander consent from pixels.
Never use results to decide attendance, absence, discipline or access.

## Attendance privacy

Attendance, review and correction history are university records. Keep reasons minimal
and omit medical details, biometric material and authentication secrets. Reports omit
reasons, consent and biometric data. They still include identifying academic information.
CSV and Excel exports are plaintext, independent copies subject to the institution's
storage, access, retention and disposal rules. Revocation blocks later exports but
cannot recall copies. The application never opens exported files automatically.
