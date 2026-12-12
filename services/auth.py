import hashlib
import hmac
import secrets

from .common import db


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return f"{salt}${digest}"


def verify_password(password, stored):
    salt, digest = stored.split("$", 1)
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()
    return hmac.compare_digest(check, digest)


def register(email, name, password):
    email = email.strip().lower()
    name = name.strip()
    if "@" not in email:
        raise ValueError("Unesi ispravan email.")
    if not name:
        raise ValueError("Unesi ime.")
    if len(password) < 8:
        raise ValueError("Lozinka mora imati najmanje 8 znakova.")

    with db() as cursor:
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            raise ValueError("Taj email je vec registrovan.")
        cursor.execute(
            "INSERT INTO users (email, name, password_hash) VALUES (%s, %s, %s)",
            (email, name, hash_password(password)),
        )
        user_id = cursor.lastrowid
    return (user_id, name)


def login(email, password):
    with db() as cursor:
        cursor.execute(
            "SELECT id, name, password_hash FROM users WHERE email = %s",
            (email.strip().lower(),),
        )
        row = cursor.fetchone()

    if row is None or not verify_password(password, row[2]):
        raise ValueError("Pogrešan email ili lozinka.")
    return row[0], row[1]