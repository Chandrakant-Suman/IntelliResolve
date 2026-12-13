import argparse
from getpass import getpass
from typing import Literal, get_args

from argon2 import PasswordHasher
from pydantic import BaseModel, Field, SecretStr, ValidationError

from app.config import Settings
from app.store import Store

Role = Literal["requester", "pm", "engineer", "approver", "admin"]
hasher = PasswordHasher()


class Login(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9_-]{2,40}$")
    password: SecretStr = Field(min_length=12, max_length=128)


def create_user(db, credentials: Login, role: Role):
    if credentials.name in {"shared", "assistant", "agent"} or role not in get_args(
        Role
    ):
        raise ValueError("Invalid account")
    db.put(
        "users",
        credentials.name,
        {
            "name": credentials.name,
            "role": role,
            "hash": hasher.hash(credentials.password.get_secret_value()),
        },
    )


def reset_password(db, credentials: Login) -> None:
    """Replace an existing account's password hash.

    Only the Argon2 hash is stored. Nothing about the value, or the reset
    itself, is written to the audit trail or runtime logs.
    """
    users = db.find("users", key=credentials.name)
    if not users:
        raise ValueError("No such account")
    user = users[0]
    user["hash"] = hasher.hash(credentials.password.get_secret_value())
    db.put("users", credentials.name, user, replace=True)


def ask_password(prompt: str = "New password (12-128 characters): ") -> str:
    """Read a password twice with hidden typing."""
    first = getpass(prompt)
    if getpass("Type it again: ") != first:
        raise SystemExit("The two passwords do not match. Nothing was changed.")
    return first


def main(argv: list[str] | None = None, db=None) -> str:
    parser = argparse.ArgumentParser(
        description="Create an account, or reset an existing account's password."
    )
    parser.add_argument("name")
    parser.add_argument("role", nargs="?", choices=get_args(Role))
    parser.add_argument(
        "--reset",
        action="store_true",
        help="change the password of an existing account",
    )
    args = parser.parse_args(argv)
    if args.reset == bool(args.role):
        parser.error(
            "give a ROLE to create an account, or --reset to change a password"
        )
    db = db or Store(Settings())
    try:
        credentials = Login(name=args.name, password=ask_password())
    except ValidationError:
        raise SystemExit("Use 12-128 characters. Nothing was changed.") from None
    if args.reset:
        reset_password(db, credentials)
        return f"Password changed for {args.name}. Sign in again with the new password."
    create_user(db, credentials, args.role)
    return f"Created {args.name} ({args.role})."


if __name__ == "__main__":
    try:
        print(main())
    except ValueError as exc:
        raise SystemExit(f"{exc}. Nothing was changed.") from None
