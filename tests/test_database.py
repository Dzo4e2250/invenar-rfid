"""Tests for database helper functions (unit tests that don't need DB)."""
import os
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:test@localhost:5432/test_rfid")
os.environ.setdefault("PASSWORD_SALT", "test-salt")

from app.database import hash_password, verify_password


class TestHashPassword:
    def test_hash_and_verify(self):
        h = hash_password("test123")
        assert verify_password("test123", h)

    def test_different_passwords(self):
        h1 = hash_password("password1")
        h2 = hash_password("password2")
        assert h1 != h2

    def test_hash_format(self):
        h = hash_password("test")
        # bcrypt hash starts with $2b$ or PBKDF2 hex (64 chars)
        assert h.startswith('$2b$') or len(h) == 64

    def test_wrong_password_fails(self):
        h = hash_password("correct")
        assert not verify_password("wrong", h)
