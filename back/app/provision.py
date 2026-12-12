"""Explicit local provisioning for privileged users. Run from the backend directory."""
import argparse
from getpass import getpass

from pydantic import EmailStr, TypeAdapter, ValidationError

from .domain.entities.user import User, UserRole
from .infrastructure.database import UserRepositoryImpl
from .application.use_cases.register_user import hash_password


def provision(repo, role: UserRole, username: str, email: str, password: str) -> User:
    if not 3 <= len(username) <= 50 or any(character.isspace() for character in username):
        raise ValueError("Username must be 3–50 characters without whitespace.")
    email = TypeAdapter(EmailStr).validate_python(email)
    if len(email) > 100:
        raise ValueError("Email must fit in the user record.")
    if len(password) < 15 or len(password.encode("utf-8")) > 72:
        raise ValueError("Use at least 15 characters and at most 72 UTF-8 bytes.")
    if repo.find_by_username(username) or repo.find_by_email(email):
        raise ValueError("The username or email is already registered.")
    return repo.create(User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=role,
        face_registered=False,
    ))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=["admin", "auditor"])
    parser.add_argument("username")
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass("New password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords do not match.")
    try:
        provision(UserRepositoryImpl(), UserRole(args.role), args.username, args.email, password)
    except ValidationError:
        parser.error("Enter a valid email address.")
    except ValueError as error:
        parser.error(str(error))
    print("Account provisioned.")


if __name__ == "__main__":
    main()
