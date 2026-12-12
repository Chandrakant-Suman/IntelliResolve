import argparse
from getpass import getpass
from typing import Literal, get_args

from argon2 import PasswordHasher
from pydantic import BaseModel, Field, SecretStr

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("role", choices=get_args(Role))
    args = parser.parse_args()
    create_user(
        Store(Settings()),
        Login(name=args.name, password=getpass("Password (12-128 characters): ")),
        args.role,
    )
