"""Administration commands: `python -m app.cli <command>`."""

import argparse
import getpass
import json
import os
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.permissions import SUPER_ADMIN
from app.core.security import hash_password, password_problem
from app.modules import registry  # noqa: F401  (registers all models)
from app.modules.users.models import Role, User
from app.seed import seed


def cmd_seed(_: argparse.Namespace) -> None:
    with SessionLocal.begin() as db:
        seed(db)
    print("Seed: OK")


def cmd_create_admin(args: argparse.Namespace) -> None:
    # Never a command-line argument: those end up in shell history and process lists.
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Parol: ")
    username = args.username.strip().lower()
    problem = password_problem(password, username)
    if problem:
        sys.exit(problem)
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).where(User.username == username)):
            sys.exit("Bu login band")
        role = db.scalar(select(Role).where(Role.code == SUPER_ADMIN))
        if role is None:
            sys.exit("Avval `python -m app.cli seed` ni bajaring")
        db.add(
            User(
                username=username,
                full_name=args.full_name,
                password_hash=hash_password(password),
                roles=[role],
            )
        )
    print(f"Bosh administrator yaratildi: {username}")


def cmd_run_jobs(_: argparse.Namespace) -> None:
    from app.jobs import run_all

    print(run_all())


def cmd_openapi(args: argparse.Namespace) -> None:
    from app.main import app

    Path(args.output).write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(required=True)

    sub.add_parser("seed", help="ma'lumotnomalarni yaratish").set_defaults(func=cmd_seed)

    admin = sub.add_parser("create-admin", help="bosh administrator yaratish")
    admin.add_argument("username")
    admin.add_argument("--full-name", default="Bosh administrator")
    admin.set_defaults(func=cmd_create_admin)

    sub.add_parser("run-jobs", help="fon ishlarni bir marta bajarish").set_defaults(func=cmd_run_jobs)

    openapi = sub.add_parser("openapi", help="OpenAPI sxemasini faylga yozish")
    openapi.add_argument("output")
    openapi.set_defaults(func=cmd_openapi)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
