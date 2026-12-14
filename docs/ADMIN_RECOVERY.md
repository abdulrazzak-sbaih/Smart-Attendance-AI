# Local administrator recovery

Run these commands in an interactive PowerShell console from the existing project:

```powershell
# Run in PowerShell from the project root.
.\.venv\Scripts\python.exe -m scripts.recover_admin --list
.\.venv\Scripts\python.exe -m scripts.recover_admin
```

The first command lists existing administrator usernames and activation status, never
passwords/hashes. The second asks for the account number, then a hidden new password and
confirmation. Passwords must be nonblank and 12–128 characters. No default credentials
are generated. Enter `q` at selection to cancel. Never pass a password as an argument,
pipe it to this command, or send it in chat. Redirected input and insecure echo fallbacks
are refused. Successful completion prints the selected username without the password.

Default storage matches the application: `%LOCALAPPDATA%\SmartAttendanceAI\attendance.db`,
with the same `.env` and `SMART_ATTENDANCE_DATA_DIR` overrides. The resolved path is printed.
If the app was launched with a custom directory, specify that same directory:

```powershell
.\.venv\Scripts\python.exe -m scripts.recover_admin --data-dir 'C:\path\to\existing-data'
.\.venv\Scripts\python.exe main.py --data-dir 'C:\path\to\existing-data'
```

For this installation's normal Windows data directory, explicitly target it with:

```powershell
.\.venv\Scripts\python.exe -m scripts.recover_admin --data-dir "$env:LOCALAPPDATA\SmartAttendanceAI"
.\.venv\Scripts\python.exe main.py --data-dir "$env:LOCALAPPDATA\SmartAttendanceAI"
```

Log in with the selected existing username and the password you just entered. A running
app rejects the account's old session at its next authorization check. Closing the app
first avoids confusion and concurrent writes. If locked after five failed logins, wait
for the existing five-minute lockout to expire; reset does not shorten it. Inactive
accounts stay inactive and require an authorized administrator to reactivate them.

The command changes only the selected administrator's password hash, session version and
update timestamp, and appends one `password.recovered` audit event (no authenticated actor;
reason `local_recovery`). All existing audit entries, consent history, academic records,
settings and other accounts remain unchanged. The write and audit append share one
transaction; an audit failure rolls both back. Concurrent account changes require a
fresh selection. Argon2id is the existing application implementation.

Recovery opens **existing** files only and never starts the application, creates accounts,
prepares data directories, or migrates/resets a database. It currently accepts schema
revisions `0002`, `0003` and `0004`. Missing, older, unknown or incompatible databases are refused. Check the
path and normal filesystem permissions on failure; do not initialize a replacement DB.

This is an offline administrative tool for a trusted OS user with database write access,
not a remote password-reset endpoint. Someone able to modify the application/SQLite file
already controls this installation. Protect the Windows account and file permissions.
Secrets remain in process memory only; Python does not guarantee secure memory erasure.

The recovery tests use temporary databases and synthetic accounts. They verify new
credentials through the real AuthService, old-password rejection, cross-instance session
revocation, atomic rollback, concurrent selection protection and complete record/schema
preservation. The real user's password has **not** been changed by development/testing.
