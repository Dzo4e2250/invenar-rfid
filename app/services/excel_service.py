import json
import logging
import re
import unicodedata
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

from app.config import (
    DATA_DIR, GREEN_FILL, RED_FILL, ORANGE_FILL, BLUE_FILL, HEADER_FILL, HEADER_FONT,
)
from app.database import db_query, db_execute, get_db, release_db

logger = logging.getLogger(__name__)

BORDER = Border(
    left=Side(style='thin'), right=Side(style='thin'),
    top=Side(style='thin'), bottom=Side(style='thin'),
)

EXPORT_HEADERS = [
    "ID", "RFID koda (Excel)", "OCR prebrano", "Ujemanje", "Analiza",
    "Oseba", "Artikel", "Art.Nr", "Vel.", "Stranka", "Status", "Skenirano",
]
EXPORT_WIDTHS = [6, 30, 30, 14, 28, 22, 28, 10, 6, 12, 12, 20]


# Known column patterns for auto-detection (scan first 10 data rows)
_RFID_PATTERN = re.compile(r'^[0-9A-Fa-f]{16,}$')
_SIZE_PATTERN = re.compile(r'^(XXS|XS|S|M|L|XL|XXL|XXXL|\d{2,3})$', re.IGNORECASE)
_ARTCODE_PATTERN = re.compile(r'^[0-9][A-Z][0-9]{3,}$|^\d{4,6}$')


def normalize_person_name(name: str) -> str:
    """Normalize person name for diacritics-insensitive matching.

    'ČREŠNAR ANDREJ' → 'andrej cresnar' (no diacritics, sorted words, lowercase)
    """
    if not name or not name.strip():
        return ""
    # NFD decompose and strip combining characters (diacritics)
    normalized = unicodedata.normalize('NFD', name)
    normalized = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
    # Lowercase and handle special Slovenian characters that NFD may not fully strip
    normalized = normalized.lower()
    normalized = normalized.replace('đ', 'd').replace('ð', 'd')
    # Keep only letters and spaces
    normalized = re.sub(r'[^a-z\s]', '', normalized)
    # Sort words alphabetically for order-insensitive matching
    words = sorted(normalized.split())
    return ' '.join(words)


def _detect_by_headers(ws):
    """Detect column mapping by header names (first row).

    Returns dict with keys: rfid, person, article, article_num, size, customer, employment
    Each value is a column number (1-based) or None.
    """
    max_col = min(ws.max_column or 1, 43)
    headers = {}
    for col in range(1, max_col + 1):
        h = ws.cell(row=1, column=col).value
        if h:
            headers[col] = str(h).strip().lower()

    if not headers:
        return None

    detected = {'rfid': None, 'person': None, 'article': None, 'article_num': None,
                'size': None, 'customer': None, 'employment': None}

    # Header keyword mappings (order matters - first match wins)
    header_map = {
        'rfid': ['rfid', 'rfid code', 'rfid koda', 'id code', 'primary id', 'tag', 'chip'],
        'person': ['wearer name', 'wearer', 'person', 'oseba', 'uporabnik', 'ime', 'nosilec'],
        'article_num': ['art.nr', 'art. nr', 'art nr', 'sifra', 'koda artikla', 'product code', 'model', 'art'],
        'article': ['article', 'artikel', 'product name', 'product', 'opis modela', 'opis', 'description', 'garment'],
        'size': ['size', 'vel', 'velikost'],
        'customer': ['customer name', 'customer number', 'customer', 'stranka', 'kupec', 'dostavno', 'delivery customer'],
        'employment': ['location', 'lokacija', 'employment', 'department', 'oddelek', 'scan location'],
    }

    used_cols = set()
    for field, keywords in header_map.items():
        for col, header_text in headers.items():
            if col in used_cols:
                continue
            for kw in keywords:
                if kw == header_text or kw in header_text:
                    detected[field] = col
                    used_cols.add(col)
                    break
            if detected[field] is not None:
                break

    # Only return if we found at least RFID
    found_count = sum(1 for v in detected.values() if v is not None)
    if found_count >= 1 and detected['rfid'] is not None:
        logger.info("Header-based detection: %s (found %d fields)", detected, found_count)
        return detected

    return None


def _auto_detect_columns(ws, max_scan=10):
    """Auto-detect column mapping by scanning data patterns.

    Returns dict with keys: rfid, person, article, article_num, size, customer, employment
    Each value is a column number (1-based) or None.
    """
    # Try header-based detection first (more reliable)
    header_result = _detect_by_headers(ws)
    if header_result:
        return header_result

    max_row = min(ws.max_row, 1 + max_scan)
    max_col = min(ws.max_column or 1, 43)

    # Collect sample values per column
    col_samples = {}
    for col in range(1, max_col + 1):
        samples = []
        for row in range(2, max_row + 1):
            v = ws.cell(row=row, column=col).value
            if v is not None:
                samples.append(str(v).strip())
        col_samples[col] = samples

    # Also check header row for hints
    headers = {}
    for col in range(1, max_col + 1):
        h = ws.cell(row=1, column=col).value
        if h:
            headers[col] = str(h).strip().lower()

    detected = {'rfid': None, 'person': None, 'article': None, 'article_num': None,
                'size': None, 'customer': None, 'employment': None}

    # 1. Detect RFID column: hex strings 16+ chars
    for col, samples in col_samples.items():
        if not samples:
            continue
        rfid_matches = sum(1 for s in samples if _RFID_PATTERN.match(s))
        if rfid_matches >= len(samples) * 0.7 and len(samples) >= 2:
            detected['rfid'] = col
            break

    # 2. Detect size column: XS/S/M/L/XL or 2-3 digit numbers
    for col, samples in col_samples.items():
        if col == detected['rfid']:
            continue
        if not samples:
            continue
        size_matches = sum(1 for s in samples if _SIZE_PATTERN.match(s))
        if size_matches >= len(samples) * 0.6:
            detected['size'] = col
            break

    # 3. Detect article_num: short alphanumeric codes like 1L7323, 8502
    for col, samples in col_samples.items():
        if col in (detected['rfid'], detected['size']):
            continue
        if not samples:
            continue
        art_matches = sum(1 for s in samples if _ARTCODE_PATTERN.match(s))
        if art_matches >= len(samples) * 0.5:
            detected['article_num'] = col
            break

    # 4. Detect person: text with spaces (names), not numbers, near the beginning
    for col, samples in col_samples.items():
        if col in (detected['rfid'], detected['size'], detected['article_num']):
            continue
        if not samples:
            continue
        name_matches = sum(1 for s in samples if ' ' in s and len(s) >= 5 and any(c.isalpha() for c in s) and not _RFID_PATTERN.match(s))
        if name_matches >= len(samples) * 0.7:
            detected['person'] = col
            break

    # 5. Detect article description: longer text with spaces, after person column
    for col, samples in col_samples.items():
        if col in (detected['rfid'], detected['size'], detected['article_num'], detected['person']):
            continue
        if not samples:
            continue
        desc_matches = sum(1 for s in samples if len(s) >= 8 and any(c.isalpha() for c in s))
        if desc_matches >= len(samples) * 0.6:
            detected['article'] = col
            break

    # 6. Customer: first numeric-looking column (customer IDs)
    for col, samples in col_samples.items():
        if col in (detected['rfid'], detected['size'], detected['article_num'], detected['person'], detected['article']):
            continue
        if not samples:
            continue
        num_matches = sum(1 for s in samples if s.isdigit() and len(s) >= 3)
        if num_matches >= len(samples) * 0.7:
            detected['customer'] = col
            break

    # 7. Employment/location: remaining text column with company/location names
    for col, samples in col_samples.items():
        if col in tuple(v for v in detected.values() if v):
            continue
        if not samples:
            continue
        loc_matches = sum(1 for s in samples if len(s) >= 5 and any(c.isalpha() for c in s) and '_' in s or len(s) > 10)
        if loc_matches >= len(samples) * 0.4:
            detected['employment'] = col
            break

    # Header-based fallback for any undetected columns
    header_hints = {
        'rfid': ['rfid', 'tag', 'chip', 'koda', 'serijska'],
        'person': ['person', 'oseba', 'name', 'ime', 'wearer', 'nosilec'],
        'article': ['article', 'artikel', 'opis', 'description', 'garment'],
        'article_num': ['art', 'sifra', 'code', 'koda artikla', 'product'],
        'size': ['size', 'vel', 'velikost'],
        'customer': ['customer', 'stranka', 'kupec', 'client'],
        'employment': ['location', 'lokacija', 'employment', 'department', 'oddelek'],
    }
    for field, hints in header_hints.items():
        if detected[field] is None:
            for col, header in headers.items():
                if any(h in header for h in hints):
                    detected[field] = col
                    break

    logger.info("Auto-detected columns: %s", detected)
    return detected


def _detect_duplicate_persons(person_names):
    """Detect potentially duplicate person names using normalized comparison.

    Returns list of warning strings for similar but not identical names.
    """
    warnings = []
    # Group by normalized name
    norm_groups = {}
    for name in person_names:
        if not name:
            continue
        norm = normalize_person_name(name)
        if not norm:
            continue
        if norm not in norm_groups:
            norm_groups[norm] = set()
        norm_groups[norm].add(name)

    # Report groups with multiple different original names
    for norm, originals in norm_groups.items():
        if len(originals) > 1:
            names_list = ', '.join(sorted(originals))
            warnings.append(f"Mozni duplikati: {names_list}")

    return warnings[:10]  # Limit to 10 warnings


def parse_upload(file_path: Path, filename: str, mode: str = "replace") -> dict:
    """Parse Excel and load garments from ALL sheets.

    mode='replace': Delete all existing garments and load fresh (default).
    mode='append': Add new garments without deleting existing ones. Skips duplicates by RFID.

    Returns dict with count, skipped, source filename info.
    """
    wb = openpyxl.load_workbook(file_path)

    # Find sheets that have RFID data (auto-detect columns per sheet)
    sheets_to_process = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        if ws.max_row is None or ws.max_row < 2:
            logger.info("Skipping sheet '%s': no data rows", sheet_name)
            continue
        col_map = _auto_detect_columns(ws)
        if col_map['rfid'] is not None:
            sheets_to_process.append((sheet_name, ws, col_map))
            logger.info("Sheet '%s': detected RFID col=%s", sheet_name, col_map['rfid'])
        else:
            logger.info("Skipping sheet '%s': no RFID column detected", sheet_name)

    if not sheets_to_process:
        wb.close()
        raise ValueError("RFID stolpec ni bil zaznan v nobeni strani Excel datoteke. Preverite da Excel vsebuje stolpec s hex RFID kodami (npr. 301588F8...).")

    # Collect all person names across all sheets for duplicate detection
    all_persons = set()
    for sheet_name, ws, col_map in sheets_to_process:
        person_col = col_map['person']
        if person_col:
            for row_num in range(2, ws.max_row + 1):
                p = ws.cell(row=row_num, column=person_col).value
                if p:
                    all_persons.add(str(p).strip())

    duplicate_warnings = _detect_duplicate_persons(all_persons)

    # Atomic transaction
    from app.database import connection_pool
    from psycopg2.extras import RealDictCursor
    conn = connection_pool.getconn()
    try:
        conn.autocommit = False
        cur = conn.cursor(cursor_factory=RealDictCursor)

        # Get existing RFID codes if appending
        existing_rfids = set()
        scan_states = {}
        if mode == "append":
            cur.execute("SELECT UPPER(rfid_code) as rc FROM rfid_scanner.garments WHERE rfid_code IS NOT NULL")
            existing_rfids = {r["rc"] for r in cur.fetchall()}
        else:
            # Save scan states before deleting (to restore after import)
            cur.execute("""SELECT UPPER(rfid_code) as rfid, status, scanned_at, ocr_rfid
                           FROM rfid_scanner.garments
                           WHERE status IN ('scanned', 'unknown') AND rfid_code IS NOT NULL""")
            for r in cur.fetchall():
                scan_states[r["rfid"]] = (r["status"], r["scanned_at"], r["ocr_rfid"])
            logger.info("Replace mode: preserved %d scan states before delete", len(scan_states))
            # Detach scan_log FK references before deleting garments
            cur.execute("""UPDATE rfid_scanner.scan_log SET matched_garment_id = NULL
                           WHERE matched_garment_id IN (
                               SELECT id FROM rfid_scanner.garments WHERE status != 'manual'
                           )""")
            # Preserve manual entries (hand-added by users via "Dodaj RFID")
            cur.execute("DELETE FROM rfid_scanner.garments WHERE status != 'manual'")

        count = 0
        skipped = 0
        restored = 0
        sheets_processed = []
        for sheet_name, ws, col_map in sheets_to_process:
            rfid_col = col_map['rfid']
            person_col = col_map['person']
            article_col = col_map['article']
            artnum_col = col_map['article_num']
            size_col = col_map['size']
            customer_col = col_map['customer']
            employment_col = col_map['employment']

            logger.info("Processing sheet '%s' (mode=%s): rfid=%s person=%s article=%s artnum=%s size=%s customer=%s employment=%s",
                        sheet_name, mode, rfid_col, person_col, article_col, artnum_col, size_col, customer_col, employment_col)

            sheet_count = 0
            for row_num in range(2, ws.max_row + 1):
                rfid_code = ws.cell(row=row_num, column=rfid_col).value
                if not rfid_code or not str(rfid_code).strip():
                    continue
                rfid_code = str(rfid_code).strip()

                # Skip duplicates (across sheets and in append mode)
                if rfid_code.upper() in existing_rfids:
                    skipped += 1
                    continue

                person = str(ws.cell(row=row_num, column=person_col).value or "").strip() if person_col else ""
                article = str(ws.cell(row=row_num, column=article_col).value or "").strip() if article_col else ""
                article_num = str(ws.cell(row=row_num, column=artnum_col).value or "").strip() if artnum_col else ""
                size = str(ws.cell(row=row_num, column=size_col).value or "").strip() if size_col else ""
                customer = str(ws.cell(row=row_num, column=customer_col).value or "").strip() if customer_col else ""
                employment = str(ws.cell(row=row_num, column=employment_col).value or "").strip() if employment_col else ""

                person_norm = normalize_person_name(person) if person else ""

                raw = {}
                for col in range(1, min(ws.max_column + 1, 43)):
                    v = ws.cell(row=row_num, column=col).value
                    if v is not None:
                        raw[str(col)] = str(v)
                raw["_source_file"] = filename
                raw["_source_sheet"] = sheet_name

                cur.execute(
                    """INSERT INTO rfid_scanner.garments
                       (excel_row, rfid_code, person, person_normalized, article, article_num, size, customer, employment, status, raw_data)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'unscanned', %s)""",
                    (row_num, rfid_code, person, person_norm, article, article_num, size, customer, employment, json.dumps(raw)),
                )
                existing_rfids.add(rfid_code.upper())
                count += 1
                sheet_count += 1

            sheets_processed.append(f"{sheet_name} ({sheet_count})")
            logger.info("Sheet '%s': imported %d garments", sheet_name, sheet_count)

        # Restore scan states for replace mode
        if mode == "replace" and scan_states:
            for rfid, (status, scanned_at, ocr_rfid) in scan_states.items():
                cur.execute(
                    """UPDATE rfid_scanner.garments
                       SET status = %s, scanned_at = %s, ocr_rfid = %s
                       WHERE UPPER(rfid_code) = %s AND status = 'unscanned'""",
                    (status, scanned_at, ocr_rfid, rfid),
                )
                restored += cur.rowcount
            logger.info("Replace mode: restored %d/%d scan states", restored, len(scan_states))
            # Re-link scan_log entries to new garment IDs by RFID code
            cur.execute("""UPDATE rfid_scanner.scan_log sl
                           SET matched_garment_id = g.id
                           FROM rfid_scanner.garments g
                           WHERE sl.matched_garment_id IS NULL
                             AND UPPER(sl.rfid_code) = UPPER(g.rfid_code)""")
            relinked = cur.rowcount
            logger.info("Replace mode: re-linked %d scan_log entries", relinked)

        cur.execute(
            "INSERT INTO rfid_scanner.uploads (filename, total_rows) VALUES (%s, %s)",
            (filename, count),
        )
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.autocommit = True
        connection_pool.putconn(conn)
    wb.close()
    logger.info("Excel uploaded (%s): %s new rows, %s skipped from %s (%d sheets)", mode, count, skipped, filename, len(sheets_processed))
    result = {"count": count, "skipped": skipped, "mode": mode, "filename": filename,
              "sheets_processed": sheets_processed,
              "scans_restored": restored}
    if duplicate_warnings:
        result["warnings"] = duplicate_warnings
    return result


def _analyze_rfid_match(db_rfid, ocr_rfid):
    """Analyze RFID match and return (status, detail)."""
    if not ocr_rfid:
        return "", ""
    db = db_rfid.upper()
    ocr = ocr_rfid.upper()
    if db == ocr:
        return "100%", "Popolno ujemanje"

    # Check suffix (last 6 chars) match
    suffix_match = 0
    for i in range(1, min(len(db), len(ocr)) + 1):
        if db[-i] == ocr[-i]:
            suffix_match = i
        else:
            break

    # Check if difference is only in zero count (middle section)
    db_no_zeros = db.replace("0", "")
    ocr_no_zeros = ocr.replace("0", "")
    only_zeros_differ = db_no_zeros == ocr_no_zeros

    # Count actual character differences
    diff_count = 0
    for i in range(min(len(db), len(ocr))):
        if db[i] != ocr[i]:
            diff_count += 1
    diff_count += abs(len(db) - len(ocr))

    if only_zeros_differ:
        return "OK", f"Samo nicle ({diff_count} znakov, zadnjih {suffix_match} OK)"
    elif suffix_match >= 6:
        return "OK", f"Zadnjih {suffix_match} znakov OK, {diff_count} razlik"
    elif suffix_match >= 3:
        return "PREVERI", f"Zadnjih {suffix_match} OK, {diff_count} razlik"
    else:
        return "NAPAKA?", f"Zadnjih {suffix_match} OK, {diff_count} razlik - mozna napacna potrditev"


def _build_export_workbook(rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Garments"

    for col, header in enumerate(EXPORT_HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal='center')
        cell.border = BORDER

    for row_num, r in enumerate(rows, 2):
        db_rfid = r["rfid_code"] or ""
        ocr_rfid = r.get("ocr_rfid") or ""
        if r["status"] == "manual":
            match_status = "Rocno"
            analysis = "Rocno vneseno (brez skeniranja)"
        elif r["status"] != "scanned" or not ocr_rfid:
            match_status = ""
            analysis = ""
        else:
            match_status, analysis = _analyze_rfid_match(db_rfid, ocr_rfid)

        # When last 6 chars match (unique identifier), use DB RFID as
        # authoritative value - no mismatch, clean green row
        display_ocr = ocr_rfid
        if match_status == "OK" and ocr_rfid and db_rfid:
            suffix_match = 0
            for i in range(1, min(len(db_rfid), len(ocr_rfid)) + 1):
                if db_rfid.upper()[-i] == ocr_rfid.upper()[-i]:
                    suffix_match = i
                else:
                    break
            if suffix_match >= 6:
                display_ocr = db_rfid
                match_status = "100%"
                analysis = "Ujemanje po zadnjih 6 znakih (unikatne)"

        vals = [
            r["id"], db_rfid, display_ocr, match_status, analysis,
            r["person"], r["article"], r["article_num"], r["size"],
            r["customer"], r["status"], str(r["scanned_at"] or ""),
        ]
        fill = None
        if r["status"] == "scanned":
            fill = GREEN_FILL
        elif r["status"] == "unknown":
            fill = RED_FILL
        elif r["status"] == "manual":
            fill = BLUE_FILL

        for col, value in enumerate(vals, 1):
            cell = ws.cell(row=row_num, column=col, value=value)
            cell.border = BORDER
            if fill:
                cell.fill = fill

        if match_status == "NAPAKA?":
            for mc in [2, 3, 4, 5]:
                ws.cell(row=row_num, column=mc).fill = RED_FILL
        elif match_status == "PREVERI":
            for mc in [2, 3, 4, 5]:
                ws.cell(row=row_num, column=mc).fill = ORANGE_FILL

    for i, w in enumerate(EXPORT_WIDTHS, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = 'A2'

    # Add legend sheet
    legend = wb.create_sheet("Legenda")
    legend_title_font = Font(bold=True, size=14)
    legend_label_font = Font(bold=True, size=11)
    legend.column_dimensions['A'].width = 4
    legend.column_dimensions['B'].width = 30
    legend.column_dimensions['C'].width = 50

    legend.cell(row=1, column=2, value="Legenda barv").font = legend_title_font

    legend_items = [
        (GREEN_FILL, "Zelena", "Skenirano - RFID koda potrjena s skenerjem"),
        (BLUE_FILL, "Modra", "Rocno dodano - RFID koda vnesena rocno (brez skeniranja)"),
        (RED_FILL, "Rdeca", "Neznano / Napaka - neprepoznana RFID koda ali napaka pri ujemanju"),
        (ORANGE_FILL, "Oranzna", "Preveri - delno ujemanje RFID kode, potrebna preveritev"),
        (None, "Bela (brez barve)", "Neskenirano - caka na skeniranje"),
    ]

    for i, (fill, label, desc) in enumerate(legend_items, 3):
        color_cell = legend.cell(row=i, column=1, value="")
        if fill:
            color_cell.fill = fill
        color_cell.border = BORDER
        legend.cell(row=i, column=2, value=label).font = legend_label_font
        legend.cell(row=i, column=3, value=desc)

    return wb


def generate_export(prefix: str = "export") -> Path:
    rows = db_query("""SELECT * FROM rfid_scanner.garments
                       ORDER BY
                         CASE status WHEN 'manual' THEN 1 WHEN 'unknown' THEN 2 ELSE 0 END,
                         COALESCE(excel_row, 999999),
                         id""")
    if not rows:
        return None
    wb = _build_export_workbook(rows)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    path = DATA_DIR / f"{prefix}_{ts}.xlsx"
    wb.save(path)
    return path
