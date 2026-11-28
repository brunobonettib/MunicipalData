"""Safely create or rotate one local demonstration user."""

import argparse
import getpass
import os

from sqlalchemy import select

from municipaldata.core.config import get_settings
from municipaldata.database.models.security import UserRecord
from municipaldata.database.session import SessionLocal
from municipaldata.schemas.security import UserCreate, validate_password
from municipaldata.services.security import SecurityService, password_hash


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--role", required=True, choices=("ADMIN", "ANALYST", "VIEWER"))
    parser.add_argument(
        "--rotate-password",
        action="store_true",
        help="Replace the password when the e-mail already exists.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    password = os.environ.get("MUNICIPALDATA_NEW_USER_PASSWORD") or getpass.getpass(
        "Password (not echoed): "
    )
    validate_password(password)
    payload = UserCreate(
        email=args.email,
        full_name=args.name,
        password=password,
        role=args.role,
    )
    with SessionLocal() as session:
        existing = session.scalar(
            select(UserRecord).where(UserRecord.email == payload.email)
        )
        if existing is not None:
            if not args.rotate_password:
                raise SystemExit(
                    "User already exists. Use --rotate-password to replace its password."
                )
            existing.password_hash = password_hash.hash(payload.password)
            existing.token_version += 1
            session.commit()
            print(f"Password rotated for local user {payload.email}.")
            return
        SecurityService(session, get_settings()).create_user(**payload.model_dump())
        session.commit()
    print(f"Local {payload.role} user {payload.email} created.")


if __name__ == "__main__":
    main()
