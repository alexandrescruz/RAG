import hashlib
import hmac
import secrets
import sqlite3
from pathlib import Path

PBKDF2_ITERATIONS = 310_000


def _connect(database_path: str | Path) -> sqlite3.Connection:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path: str | Path) -> None:
    with _connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating IN (-1, 1)),
                comment TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password: str, encoded_hash: str) -> bool:
    try:
        salt_hex, digest_hex = encoded_hash.split("$", maxsplit=1)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(actual_digest, expected_digest)


def create_user(
    username: str, password: str, database_path: str | Path
) -> int:
    username = username.strip()
    if len(username) < 3 or len(username) > 40:
        raise ValueError("O nome de usuário deve ter entre 3 e 40 caracteres.")
    if len(password) < 8:
        raise ValueError("A senha deve ter pelo menos 8 caracteres.")

    try:
        with _connect(database_path) as connection:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, _hash_password(password)),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as error:
        raise ValueError("Este nome de usuário já está em uso.") from error


def authenticate_user(
    username: str, password: str, database_path: str | Path
) -> dict[str, int | str] | None:
    with _connect(database_path) as connection:
        user = connection.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
    if user is None or not _verify_password(password, user["password_hash"]):
        return None
    return {"id": int(user["id"]), "username": str(user["username"])}


def save_feedback(
    user_id: int,
    question: str,
    answer: str,
    rating: int,
    comment: str,
    database_path: str | Path,
) -> None:
    if rating not in (-1, 1):
        raise ValueError("A avaliação deve ser positiva ou negativa.")
    with _connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO feedback (user_id, question, answer, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, question, answer, rating, comment.strip()),
        )
