"""Secure CLI script to create an administrator account without hardcoded credentials."""

import argparse
import getpass
import sys
from pathlib import Path

# Allow running directly as `python scripts/create_admin.py` from backend/
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database.session import SessionLocal
from app.repositories.admin_repository import AdminRepository


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create an administrator account for V Nalini Vidyalaya CMS."
    )
    parser.add_argument("--email", required=True, help="Administrator email address")
    parser.add_argument("--username", required=True, help="Administrator username")
    parser.add_argument("--full-name", required=True, help="Administrator full name")
    parser.add_argument(
        "--role",
        default="SUPER_ADMIN",
        choices=["SUPER_ADMIN", "ADMIN"],
        help="Administrator role",
    )
    parser.add_argument(
        "--password",
        default=None,
        help="Optional password (omit to enter interactively via secure prompt)",
    )
    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass("Enter administrator password (min 8 chars): ")
        confirm = getpass.getpass("Confirm administrator password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    if len(password) < 8:
        print("Error: Password must be at least 8 characters long.", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        repo = AdminRepository(db)
        if repo.get_by_identifier(args.email) or repo.get_by_identifier(args.username):
            print(
                f"Administrator with email '{args.email}' or username '{args.username}' already exists.",
                file=sys.stderr,
            )
            return 1

        admin = repo.create(
            email=args.email,
            username=args.username,
            full_name=args.full_name,
            password_hash=hash_password(password),
            role=args.role,
        )
        print(f"Created administrator: username={admin.username}, email={admin.email}, id={admin.id}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
