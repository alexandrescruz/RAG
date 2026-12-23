import sqlite3

import pytest

from rag_system.auth import (
    authenticate_user,
    create_user,
    initialize_database,
    save_feedback,
)


def test_registration_authentication_and_case_insensitive_username(tmp_path):
    database = tmp_path / "auth.sqlite"
    initialize_database(database)

    user_id = create_user("alice", "secure-pass-123", database)
    authenticated = authenticate_user("ALICE", "secure-pass-123", database)

    assert authenticated == {"id": user_id, "username": "alice"}
    assert authenticate_user("alice", "wrong-password", database) is None


def test_registration_rejects_duplicate_user_and_short_password(tmp_path):
    database = tmp_path / "auth.sqlite"
    initialize_database(database)
    create_user("alice", "secure-pass-123", database)

    with pytest.raises(ValueError, match="já está em uso"):
        create_user("ALICE", "secure-pass-123", database)
    with pytest.raises(ValueError, match="pelo menos 8"):
        create_user("bob", "short", database)


def test_feedback_is_saved_for_authenticated_user(tmp_path):
    database = tmp_path / "auth.sqlite"
    initialize_database(database)
    user_id = create_user("alice", "secure-pass-123", database)

    save_feedback(user_id, "question", "answer", 1, " useful ", database)

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT user_id, rating, comment FROM feedback"
        ).fetchone()
    assert row == (user_id, 1, "useful")
