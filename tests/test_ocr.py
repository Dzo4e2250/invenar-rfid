"""Tests for OCR service functions."""
import os
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:test@localhost:5432/test_rfid")
os.environ.setdefault("PASSWORD_SALT", "test-salt")

from app.services.ocr import extract_label_data, levenshtein, normalize_sifra


class TestExtractLabelData:
    def test_extracts_rfid_hex(self):
        text = "RFID: ABCDEF0123456789ABCDEF01"
        result = extract_label_data(text)
        assert result["serijska_rfid"] == "ABCDEF0123456789ABCDEF01"

    def test_extracts_sifra_artikla(self):
        text = "Art: 589 999 98-1"
        result = extract_label_data(text)
        assert result["sifra_artikla"] is not None
        assert "589" in result["sifra_artikla"]

    def test_extracts_koda_artikla(self):
        text = "Code 1V6882 here"
        result = extract_label_data(text)
        assert result["koda_artikla"] == "1V6882"

    def test_extracts_size(self):
        for size in ["S", "M", "L", "XL", "XXL"]:
            result = extract_label_data(f"Size: {size}")
            assert result["velikost"] == size

    def test_empty_text(self):
        result = extract_label_data("")
        assert result["serijska_rfid"] is None
        assert result["sifra_artikla"] is None
        assert result["koda_artikla"] is None
        assert result["velikost"] is None

    def test_raw_text_preserved(self):
        text = "some raw text"
        result = extract_label_data(text)
        assert result["raw_text"] == text


class TestLevenshtein:
    def test_identical_strings(self):
        assert levenshtein("abc", "abc") == 0

    def test_one_difference(self):
        assert levenshtein("abc", "adc") == 1

    def test_empty_strings(self):
        assert levenshtein("", "") == 0

    def test_one_empty(self):
        assert levenshtein("abc", "") == 3

    def test_insertion(self):
        assert levenshtein("abc", "abcd") == 1

    def test_deletion(self):
        assert levenshtein("abcd", "abc") == 1

    def test_rfid_similarity(self):
        rfid1 = "ABCDEF0123456789ABCD"
        rfid2 = "ABCDEF0123456789ABCE"
        assert levenshtein(rfid1, rfid2) == 1

    def test_rfid_too_different(self):
        rfid1 = "ABCDEF0123456789ABCD"
        rfid2 = "1234567890ABCDEF1234"
        assert levenshtein(rfid1, rfid2) > 2


class TestNormalizeSifra:
    def test_removes_spaces_and_dashes(self):
        assert normalize_sifra("589 999 98-1") == "58999998-1".replace("-", "").upper()
        assert normalize_sifra("589 999 98-1") == "589999981"

    def test_uppercase(self):
        assert normalize_sifra("abc") == "ABC"

    def test_already_normalized(self):
        assert normalize_sifra("589999981") == "589999981"
