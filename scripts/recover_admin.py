"""Run from the project directory: python -m scripts.recover_admin [--list]."""

import argparse
import getpass
import sys
import warnings
from pathlib import Path

from app.core.config import load_config
from app.core.errors import ServiceError
from app.services.admin_recovery import RecoveryError, list_administrators, reset_administrator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Recover an existing local administrator without creating or migrating data."
    )
    parser.add_argument("--list", action="store_true", help="List administrator usernames only.")
    parser.add_argument(
        "--data-dir", type=Path, help="Existing data directory, matching main.py --data-dir."
    )
    args = parser.parse_args(argv)
    try:
        path = (
            args.data_dir.expanduser().resolve() / "attendance.db"
            if args.data_dir is not None
            else load_config().database_path
        )
        print(f"Database: {path}")
        accounts = list_administrators(path)
        if not accounts:
            raise RecoveryError("No administrator accounts exist. Recovery creates no accounts.")
        for index, account in enumerate(accounts, 1):
            status = "active" if account.active else "inactive"
            print(f"  {index}. {account.username} ({status})")
        if args.list:
            return 0
        if not sys.stdin.isatty() or not sys.stderr.isatty():
            raise RecoveryError(
                "Run in an interactive PowerShell console; redirected password input is refused."
            )
        print("Only the selected password and session version will change; recovery is audited.")
        print("Existing activation and five-minute login lockout rules remain in effect.")
        choice = input("Select an administrator number (or q to cancel): ").strip()
        if choice.lower() == "q":
            print("Recovery cancelled. No changes made.")
            return 0
        if not choice.isascii() or not choice.isdecimal() or not 1 <= int(choice) <= len(accounts):
            raise RecoveryError("Invalid selection. No changes made.")
        selected = accounts[int(choice) - 1]
        print(f"Resetting password for: {selected.username}")
        password = confirmation = None
        try:
            # Fail closed if getpass cannot disable echo; never fall back to visible input.
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                password = getpass.getpass("New password (12-128 characters, hidden): ")
                confirmation = getpass.getpass("Confirm new password (hidden): ")
            if password != confirmation:
                raise RecoveryError("Passwords do not match. No changes made.")
            reset_administrator(path, selected, password)
        finally:
            # Drop references promptly; Python cannot guarantee secure memory erasure.
            password = confirmation = None
        print(f"Password reset for {selected.username}. All its previous sessions are invalidated.")
        print("Sign in using that username and your new password. Other accounts are unchanged.")
        print("Inactive accounts stay inactive; an existing lockout must expire before login.")
        return 0
    except RecoveryError as error:
        print(str(error), file=sys.stderr)
    except ServiceError:
        print("Password must be nonblank and 12-128 characters. No changes made.", file=sys.stderr)
    except getpass.GetPassWarning:
        print("Secure hidden input is unavailable. No changes made.", file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print(
            "\nRecovery interrupted. If saving had started, rerun to confirm the outcome.",
            file=sys.stderr,
        )
    except Exception:
        # SQL errors may contain bound credentials; never print exception text or tracebacks.
        print(
            "Recovery could not complete. Check the data directory, database permissions/schema, "
            "and close other app instances if the database is busy. No success was confirmed.",
            file=sys.stderr,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
