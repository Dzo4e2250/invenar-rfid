"""Reusable RFID matching and garment confirmation logic.

Extracted from scanner.py so both live scan and batch processing
can share the same matching pipeline.
"""

import logging

from app.database import db_query, get_connection
from app.events import emit_event
from app.services.ocr import normalize_sifra

logger = logging.getLogger(__name__)


def _rfid_match_score(ocr_rfid, db_rfid):
    """Score RFID match. Suffix (end) weighted 3x higher than prefix (start).

    GPT-4o-mini always reads the end of the RFID correctly but miscounts
    zeros in the middle. So suffix matching is far more reliable for
    distinguishing garments that share the same RFID prefix.
    """
    if not ocr_rfid or not db_rfid:
        return 0, 0, 0
    max_check = min(len(ocr_rfid), len(db_rfid))
    # Suffix match (unique identifier - most reliable)
    suffix_len = 0
    for i in range(1, max_check + 1):
        if ocr_rfid[-i] == db_rfid[-i]:
            suffix_len = i
        else:
            break
    # Prefix match (shared across many garments - less reliable)
    prefix_len = 0
    for i in range(max_check):
        if ocr_rfid[i] == db_rfid[i]:
            prefix_len = i + 1
        else:
            break
    total = suffix_len * 3 + prefix_len
    return total, suffix_len, prefix_len


def _cross_verify(garment, sifra_query, koda_query, vel_query):
    """Check how many secondary fields match between OCR and DB garment."""
    verified = []
    art_num = garment["article_num"] or ""
    db_size = (garment["size"] or "").strip().upper()

    if sifra_query and normalize_sifra(art_num) == normalize_sifra(sifra_query):
        verified.append("sifra")
    if koda_query and art_num.strip().upper() == koda_query:
        verified.append("koda")
    if vel_query and db_size and vel_query == db_size:
        verified.append("velikost")
    return verified


def rfid_match(rfid="", sifra="", koda="", velikost="", rfid_suffix=""):
    """Find matching garments using 3-step matching logic.

    Returns: {"matches": [...], "no_excel": bool}
    Each match has: id, rfid_code, person, article, article_num, size,
                    match_rfid, is_scanned, auto_confirmable, match_method
    """
    query = rfid.strip().upper()
    sifra_query = sifra.strip()
    koda_query = koda.strip().upper()
    vel_query = velikost.strip().upper()
    suffix_query = rfid_suffix.strip().upper()

    total = db_query("SELECT COUNT(*) as c FROM rfid_scanner.garments")
    if not total or total[0]["c"] == 0:
        return {"matches": [], "no_excel": True}

    matches = []

    # STEP 1: Exact RFID match
    if query and len(query) >= 8:
        exact_rows = db_query(
            "SELECT * FROM rfid_scanner.garments WHERE UPPER(rfid_code) = %s LIMIT 5",
            (query,),
        )
        for r in (exact_rows or []):
            matches.append({
                "id": r["id"], "rfid_code": r["rfid_code"], "person": r["person"],
                "article": r["article"], "article_num": r["article_num"], "size": r["size"],
                "match_rfid": True, "is_scanned": r["status"] == "scanned",
                "auto_confirmable": True, "match_method": "exact_rfid",
            })

    # STEP 2: SIFRA-FIRST + RFID suffix disambiguation
    if not matches and sifra_query:
        norm_sifra = normalize_sifra(sifra_query)
        art_rows = db_query(
            "SELECT * FROM rfid_scanner.garments WHERE UPPER(REGEXP_REPLACE(article_num, '[\\s\\-]', '', 'g')) = %s ORDER BY id",
            (norm_sifra,),
        )
        if art_rows:
            for r in art_rows:
                rfid_val = (r["rfid_code"] or "").upper()
                score, suffix_len, prefix_len = _rfid_match_score(query, rfid_val) if query and rfid_val else (0, 0, 0)
                sfx_bonus = 0
                if suffix_query and rfid_val and rfid_val.endswith(suffix_query):
                    sfx_bonus = len(suffix_query) * 5
                matches.append({
                    "id": r["id"], "rfid_code": r["rfid_code"], "person": r["person"],
                    "article": r["article"], "article_num": r["article_num"], "size": r["size"],
                    "match_rfid": suffix_len >= 2 or sfx_bonus > 0,
                    "is_scanned": r["status"] == "scanned",
                    "auto_confirmable": False,
                    "match_method": "sifra_first",
                    "suffix_len": suffix_len, "sfx_bonus": sfx_bonus,
                    "rfid_score": score + sfx_bonus,
                })

            matches.sort(key=lambda x: (-x["rfid_score"], x["id"]))
            matches = matches[:10]

            if matches:
                best = matches[0]
                best_score = best["rfid_score"]
                second_score = matches[1]["rfid_score"] if len(matches) > 1 else 0

                suffix_exact = best.get("sfx_bonus", 0) > 0 or best.get("suffix_len", 0) >= 6

                if suffix_exact:
                    best["auto_confirmable"] = True
                elif not query and not suffix_query:
                    best["auto_confirmable"] = True
                else:
                    best["auto_confirmable"] = False
                    best["rfid_mismatch"] = True
                    db_suffix = (best.get("rfid_code") or "")[-6:].upper()
                    ocr_suffix = query[-6:].upper() if query and len(query) >= 6 else (suffix_query or "")
                    best["ocr_suffix"] = ocr_suffix
                    best["db_suffix"] = db_suffix
                    logger.warning("RFID SUFFIX MISMATCH: OCR=...%s vs DB=...%s (garment #%s)",
                                   ocr_suffix, db_suffix, best["id"])

                logger.info("SIFRA-FIRST: sifra=%s -> %d candidates, best=G#%s (score=%s, margin=%s, auto=%s, suffix_exact=%s)",
                            norm_sifra, len(art_rows), best["id"], best_score, best_score - second_score, best["auto_confirmable"], suffix_exact)

    # STEP 3: Fallback - SQL-level suffix matching only
    if not matches and query and len(query) >= 6:
        suffix_pattern = "%" + query[-6:]
        fallback_rows = db_query(
            """SELECT id, rfid_code, person, article, article_num, size, status
               FROM rfid_scanner.garments
               WHERE UPPER(rfid_code) LIKE %s
               ORDER BY id LIMIT 50""",
            (suffix_pattern,),
        )
        for r in (fallback_rows or []):
            rfid_val = (r["rfid_code"] or "").upper()
            if not rfid_val:
                continue
            score, suffix_len, prefix_len = _rfid_match_score(query, rfid_val)
            if suffix_len < 3:
                continue
            is_exact_suffix = suffix_len >= 6
            matches.append({
                "id": r["id"], "rfid_code": r["rfid_code"], "person": r["person"],
                "article": r["article"], "article_num": r["article_num"], "size": r["size"],
                "match_rfid": True, "is_scanned": r["status"] == "scanned",
                "auto_confirmable": is_exact_suffix,
                "rfid_mismatch": not is_exact_suffix,
                "ocr_suffix": query[-6:].upper() if len(query) >= 6 else query.upper(),
                "db_suffix": rfid_val[-6:].upper() if len(rfid_val) >= 6 else rfid_val.upper(),
                "match_method": "rfid_suffix",
                "suffix_len": suffix_len, "rfid_score": score,
            })
        matches.sort(key=lambda x: (-x.get("rfid_score", 0), x["id"]))
        matches = matches[:10]

    if matches:
        best = matches[0]
        logger.info("MATCH RESULT: %d matches, best=G#%s %s (method=%s, score=%s, auto=%s)",
                     len(matches), best["id"], best.get("person", ""),
                     best.get("match_method", "-"), best.get("rfid_score", "-"),
                     best.get("auto_confirmable"))

    return {"matches": matches, "no_excel": False}


def confirm_garment(garment_id, ocr_rfid=None, user_id=None, emit=True, user_email=""):
    """Confirm a garment as scanned.

    Returns: {"success": bool, "already_scanned": bool, ...}
    """
    garment = db_query(
        "SELECT rfid_code, person, article, article_num, size, status FROM rfid_scanner.garments WHERE id = %s",
        (garment_id,),
    )
    if not garment:
        return {"success": False, "error": "Artikel ne obstaja"}
    db_rfid = garment[0]["rfid_code"] or ""

    if garment[0]["status"] == "scanned":
        return {"success": False, "already_scanned": True, "error": "Artikel je ze skeniran"}

    from psycopg2.extras import RealDictCursor
    with get_connection(autocommit=False) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "UPDATE rfid_scanner.garments SET status = 'scanned', scanned_at = NOW(), ocr_rfid = %s WHERE id = %s AND status != 'scanned'",
                (ocr_rfid or None, garment_id),
            )
            if cur.rowcount == 0:
                conn.rollback()
                return {"success": False, "already_scanned": True, "error": "Artikel je ze skeniran"}
            cur.execute(
                "INSERT INTO rfid_scanner.scan_log (matched_garment_id, rfid_code, action, user_id) VALUES (%s, %s, 'confirmed', %s)",
                (garment_id, ocr_rfid or db_rfid, user_id),
            )

    if ocr_rfid and db_rfid and ocr_rfid.upper() != db_rfid.upper():
        logger.warning("OCR/DB mismatch: OCR='%s' DB='%s' garment_id=%s", ocr_rfid, db_rfid, garment_id)

    if emit:
        emit_event("scan_confirmed", {"garment_id": garment_id, "person": garment[0]["person"] or ""}, user_email)

    return {
        "success": True, "id": garment_id,
        "db_rfid": db_rfid,
        "db_person": garment[0]["person"] or "",
        "db_article": garment[0]["article"] or "",
        "db_article_num": garment[0]["article_num"] or "",
        "db_size": garment[0]["size"] or "",
    }
