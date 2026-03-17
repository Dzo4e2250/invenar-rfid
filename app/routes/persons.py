import logging

from fastapi import APIRouter, Request, HTTPException, Query

from app.database import db_query, db_transaction, get_connection
from app.models import AddRfidToPersonRequest, EditGarmentRequest
from app.events import emit_event
from app.services.excel_service import normalize_person_name

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/persons")
async def list_persons(q: str = Query("", max_length=100)):
    """List all persons with garment counts. Supports diacritics-insensitive search."""
    q_norm = normalize_person_name(q) if q.strip() else ""

    if q_norm:
        rows = db_query("""
            SELECT person,
                   COUNT(*) as total,
                   COUNT(*) FILTER (WHERE status = 'scanned') as scanned,
                   COUNT(*) FILTER (WHERE status = 'manual') as manual,
                   COUNT(*) FILTER (WHERE status = 'unscanned') as remaining
            FROM rfid_scanner.garments
            WHERE person IS NOT NULL AND person != ''
              AND (person_normalized LIKE %s OR UPPER(person) LIKE UPPER(%s))
            GROUP BY person
            ORDER BY person
        """, ('%' + q_norm + '%', '%' + q_norm + '%'))
    else:
        rows = db_query("""
            SELECT person,
                   COUNT(*) as total,
                   COUNT(*) FILTER (WHERE status = 'scanned') as scanned,
                   COUNT(*) FILTER (WHERE status = 'manual') as manual,
                   COUNT(*) FILTER (WHERE status = 'unscanned') as remaining
            FROM rfid_scanner.garments
            WHERE person IS NOT NULL AND person != ''
            GROUP BY person
            ORDER BY person
        """)

    persons = []
    for r in (rows or []):
        total = r["total"]
        scanned = r["scanned"]
        manual = r["manual"]
        remaining = r["remaining"]
        done = scanned + manual
        persons.append({
            "name": r["person"],
            "total": total,
            "scanned": scanned,
            "manual": manual,
            "remaining": remaining,
            "done": done,
            "pct": round(done / total * 100) if total > 0 else 0,
        })
    return {"persons": persons}


@router.get("/persons/{name}/garments")
async def person_garments(name: str):
    """Get all garments for a specific person."""
    rows = db_query(
        """SELECT id, rfid_code, ocr_rfid, article, article_num, size, status, scanned_at
           FROM rfid_scanner.garments
           WHERE person = %s
           ORDER BY
             CASE status
               WHEN 'unscanned' THEN 0
               WHEN 'manual' THEN 1
               WHEN 'scanned' THEN 2
               WHEN 'unknown' THEN 3
             END,
             article_num, id""",
        (name,),
    )
    garments = []
    for r in (rows or []):
        rfid = r["rfid_code"] or ""
        ocr = r["ocr_rfid"] or ""
        mismatch = (r["status"] == "scanned" and ocr != "" and rfid.upper() != ocr.upper())
        garments.append({
            "id": r["id"],
            "rfid_code": rfid,
            "rfid_last6": rfid[-6:] if len(rfid) >= 6 else rfid,
            "article": r["article"] or "",
            "article_num": r["article_num"] or "",
            "size": r["size"] or "",
            "status": r["status"],
            "mismatch": mismatch,
            "scanned_at": str(r["scanned_at"] or ""),
        })

    # Count summaries
    total = len(garments)
    scanned = sum(1 for g in garments if g["status"] == "scanned")
    manual = sum(1 for g in garments if g["status"] == "manual")
    unscanned = sum(1 for g in garments if g["status"] == "unscanned")
    done = scanned + manual

    return {
        "person": name,
        "garments": garments,
        "total": total,
        "scanned": scanned,
        "manual": manual,
        "unscanned": unscanned,
        "done": done,
        "pct": round(done / total * 100) if total > 0 else 0,
    }


@router.post("/persons/{name}/add-rfid")
async def add_rfid_to_person(name: str, data: AddRfidToPersonRequest, request: Request = None):
    """Add a new RFID garment to a person with status='manual' (blue)."""
    try:
        user_id = None
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")

        person_norm = normalize_person_name(name)

        results = db_transaction([
            (
                """INSERT INTO rfid_scanner.garments
                   (rfid_code, ocr_rfid, article_num, article, size, person, person_normalized, status, scanned_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'manual', NOW()) RETURNING id""",
                (data.rfid_code.strip(), data.rfid_code.strip(),
                 data.article_num.strip() or None, data.article.strip() or None,
                 data.size.strip() or None, name, person_norm),
            ),
            (
                "INSERT INTO rfid_scanner.scan_log (rfid_code, action, user_id) VALUES (%s, 'added_manual', %s)",
                (data.rfid_code.strip(), user_id),
            ),
        ])
        new_id = results[0]["id"] if results and results[0] else 0

        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_email = request.state.user.get("email", "")
        emit_event("manual_added", {"garment_id": new_id, "person": name, "rfid_code": data.rfid_code.strip()}, user_email)

        return {"success": True, "id": new_id, "status": "manual"}
    except Exception as e:
        logger.exception("Add RFID to person error")
        return {"success": False, "error": "Napaka pri dodajanju. Poskusite ponovno."}


@router.delete("/persons/garment/{garment_id}")
async def delete_person_garment(garment_id: int, request: Request = None):
    """Delete or revert a garment.

    - scanned → revert to 'unscanned' (undo scan, garment stays in DB)
    - manual/unknown → fully delete from DB
    """
    try:
        user_id = None
        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")
            user_email = request.state.user.get("email", "")

        rows = db_query(
            "SELECT rfid_code, person, status FROM rfid_scanner.garments WHERE id = %s",
            (garment_id,),
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Artikel ne obstaja")
        rfid_code = rows[0]["rfid_code"] or ""
        person = rows[0]["person"] or ""
        status = rows[0]["status"]

        if status == "scanned":
            # Revert to unscanned (like undo) — garment stays in DB
            db_transaction([
                (
                    "UPDATE rfid_scanner.garments SET status = 'unscanned', scanned_at = NULL, ocr_rfid = NULL WHERE id = %s",
                    (garment_id,),
                ),
                (
                    "INSERT INTO rfid_scanner.scan_log (matched_garment_id, rfid_code, action, user_id) VALUES (%s, %s, 'undo', %s)",
                    (garment_id, rfid_code, user_id),
                ),
            ])
            emit_event("scan_undone", {"garment_id": garment_id, "person": person}, user_email)
            return {"success": True, "action": "reverted"}
        else:
            # manual/unknown → fully delete
            db_transaction([
                (
                    "UPDATE rfid_scanner.scan_log SET matched_garment_id = NULL WHERE matched_garment_id = %s",
                    (garment_id,),
                ),
                (
                    "DELETE FROM rfid_scanner.garments WHERE id = %s",
                    (garment_id,),
                ),
                (
                    "INSERT INTO rfid_scanner.scan_log (rfid_code, action, user_id) VALUES (%s, 'deleted', %s)",
                    (rfid_code, user_id),
                ),
            ])
            emit_event("garment_deleted", {"garment_id": garment_id, "person": person}, user_email)
            return {"success": True, "action": "deleted"}
    except HTTPException:
        raise
    except Exception:
        logger.exception("Delete garment error")
        return {"success": False, "error": "Napaka pri brisanju."}


@router.put("/persons/garment/{garment_id}")
async def edit_person_garment(garment_id: int, data: EditGarmentRequest, request: Request = None):
    """Edit a garment's RFID, article number, and size."""
    try:
        user_id = None
        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")
            user_email = request.state.user.get("email", "")

        # Check garment exists
        rows = db_query(
            "SELECT id, person FROM rfid_scanner.garments WHERE id = %s",
            (garment_id,),
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Artikel ne obstaja")
        person = rows[0]["person"] or ""

        rfid = data.rfid_code.strip()
        article_num = data.article_num.strip() or None
        size = data.size.strip() or None

        db_transaction([
            (
                """UPDATE rfid_scanner.garments
                   SET rfid_code = %s, ocr_rfid = %s, article_num = %s, size = %s
                   WHERE id = %s""",
                (rfid, rfid, article_num, size, garment_id),
            ),
            (
                "INSERT INTO rfid_scanner.scan_log (rfid_code, action, user_id) VALUES (%s, 'edited', %s)",
                (rfid, user_id),
            ),
        ])

        emit_event("garment_edited", {"garment_id": garment_id, "person": person}, user_email)
        return {"success": True}
    except HTTPException:
        raise
    except Exception:
        logger.exception("Edit garment error")
        return {"success": False, "error": "Napaka pri urejanju."}
