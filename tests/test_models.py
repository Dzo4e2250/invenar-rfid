"""Tests for Pydantic models."""
import pytest
from pydantic import ValidationError

import os
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:test@localhost:5432/test_rfid")
os.environ.setdefault("PASSWORD_SALT", "test-salt")

from app.models import (
    LoginRequest, SearchRequest, ConfirmRequest,
    AddUnknownRequest, UndoRequest, RegisterRequest,
)


class TestLoginRequest:
    def test_valid(self):
        req = LoginRequest(email="test@test.com", password="pass123")
        assert req.email == "test@test.com"

    def test_missing_email(self):
        with pytest.raises(ValidationError):
            LoginRequest(password="pass123")


class TestSearchRequest:
    def test_defaults(self):
        req = SearchRequest()
        assert req.query == ""
        assert req.sifra_artikla == ""
        assert req.koda_artikla == ""

    def test_with_values(self):
        req = SearchRequest(query="ABC", sifra_artikla="589 999 98-1")
        assert req.query == "ABC"


class TestConfirmRequest:
    def test_valid(self):
        req = ConfirmRequest(garment_id=1, ocr_rfid="ABC123")
        assert req.garment_id == 1
        assert req.ocr_rfid == "ABC123"

    def test_default_ocr_rfid(self):
        req = ConfirmRequest(garment_id=1)
        assert req.ocr_rfid == ""


class TestAddUnknownRequest:
    def test_valid(self):
        req = AddUnknownRequest(rfid_code="ABC123")
        assert req.rfid_code == "ABC123"

    def test_empty_code_rejected(self):
        with pytest.raises(ValidationError):
            AddUnknownRequest(rfid_code="")


class TestUndoRequest:
    def test_valid(self):
        req = UndoRequest(garment_id=42)
        assert req.garment_id == 42


class TestRegisterRequest:
    def test_valid(self):
        req = RegisterRequest(email="new@test.com", password="secure123")
        assert req.email == "new@test.com"

    def test_short_password(self):
        with pytest.raises(ValidationError):
            RegisterRequest(email="new@test.com", password="12345")
