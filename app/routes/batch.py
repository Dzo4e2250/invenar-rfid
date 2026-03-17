"""Batch scanning route: upload multiple images, OCR in background, auto-match."""

import asyncio
import json
import logging
import shutil
from pathlib import Path

from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from typing import List, Optional

from app.database import db_query, db_execute, get_connection
from app.models import BatchConfirmRequest
from app.events import emit_event
from app.services.matching import rfid_match, confirm_garment
from app.services.ocr import detect_blur, auto_sharpen, ai_vision_ocr_async
from app.services.excel_service import normalize_person_name

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/batch", tags=["batch"])

BATCH_DIR = Path("/app/data/batch")
BATCH_DIR.mkdir(parents=True, exist_ok=True)

MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB


def _validate_image_magic(data: bytes) -> bool:
    """Validate image file by magic bytes."""
    if data[:3] == b'\xff\xd8\xff':
        return True  # JPEG
    if data[:4] == b'\x89PNG':
        return True  # PNG
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return True  # WebP
    return False


@router.post("/upload")
async def batch_upload(
    request: Request,
    files: List[UploadFile] = File(...),
    batch_id: Optional[int] = Form(None),
    model: str = Form("gpt-4o"),
    total_expected: int = Form(0),
):
    """Upload a chunk of images (max ~3 per request). Creates batch job on first call."""
    user_id = None
    if hasattr(request.state, 'user'):
        user_id = request.state.user.get("user_id")

    # Create or get batch job
    if batch_id is None:
        row = db_execute(
            """INSERT INTO rfid_scanner.batch_jobs (user_id, model, total_images, status)
               VALUES (%s, %s, %s, 'uploading') RETURNING id""",
            (user_id, model, total_expected),
        )
        batch_id = row["id"]
    else:
        # Verify batch exists and belongs to user
        job = db_query("SELECT id, status FROM rfid_scanner.batch_jobs WHERE id = %s", (batch_id,))
        if not job:
            raise HTTPException(404, "Batch job not found")
        if job[0]["status"] not in ("uploading",):
            raise HTTPException(400, "Batch job is already processing")

    # Create batch directory
    batch_dir = BATCH_DIR / str(batch_id)
    batch_dir.mkdir(parents=True, exist_ok=True)

    uploaded = 0
    for f in files:
        contents = await f.read()
        if len(contents) > MAX_IMAGE_SIZE:
            continue
        if not _validate_image_magic(contents):
            continue

        # Save image
        filename = f.filename or f"image_{uploaded}.jpg"
        # Sanitize filename
        safe_name = "".join(c for c in filename if c.isalnum() or c in "._- ").strip()
        if not safe_name:
            safe_name = f"image_{uploaded}.jpg"
        img_path = batch_dir / safe_name
        # Avoid overwriting
        counter = 1
        while img_path.exists():
            stem = img_path.stem
            img_path = batch_dir / f"{stem}_{counter}{img_path.suffix}"
            counter += 1

        img_path.write_bytes(contents)

        # Insert batch item
        db_execute(
            """INSERT INTO rfid_scanner.batch_items (batch_id, filename, image_path, status)
               VALUES (%s, %s, %s, 'pending')""",
            (batch_id, safe_name, str(img_path)),
        )
        uploaded += 1

    # Count total uploaded so far
    count_row = db_query(
        "SELECT COUNT(*) as c FROM rfid_scanner.batch_items WHERE batch_id = %s",
        (batch_id,),
    )
    total_so_far = count_row[0]["c"] if count_row else 0

    # Update total_images to actual count
    db_execute(
        "UPDATE rfid_scanner.batch_jobs SET total_images = %s WHERE id = %s",
        (max(total_expected, total_so_far), batch_id),
    )

    # If all images uploaded, start processing
    if total_expected > 0 and total_so_far >= total_expected:
        db_execute(
            "UPDATE rfid_scanner.batch_jobs SET status = 'processing', total_images = %s WHERE id = %s",
            (total_so_far, batch_id),
        )
        user_email = ""
        if hasattr(request.state, 'user'):
            user_email = request.state.user.get("email", "")
        asyncio.create_task(_process_batch(batch_id, model, user_id, user_email))

    return {"batch_id": batch_id, "uploaded": uploaded, "total_so_far": total_so_far}


@router.post("/start")
async def batch_start(request: Request, batch_id: int = Form(...), model: str = Form("gpt-4o")):
    """Manually start batch processing (alternative to auto-start on last chunk)."""
    user_id = None
    user_email = ""
    if hasattr(request.state, 'user'):
        user_id = request.state.user.get("user_id")
        user_email = request.state.user.get("email", "")

    job = db_query("SELECT id, status, total_images FROM rfid_scanner.batch_jobs WHERE id = %s", (batch_id,))
    if not job:
        raise HTTPException(404, "Batch job not found")
    if job[0]["status"] != "uploading":
        raise HTTPException(400, "Batch job already started")

    count_row = db_query("SELECT COUNT(*) as c FROM rfid_scanner.batch_items WHERE batch_id = %s", (batch_id,))
    total = count_row[0]["c"] if count_row else 0
    if total == 0:
        raise HTTPException(400, "No images uploaded")

    db_execute(
        "UPDATE rfid_scanner.batch_jobs SET status = 'processing', total_images = %s WHERE id = %s",
        (total, batch_id),
    )
    asyncio.create_task(_process_batch(batch_id, model, user_id, user_email))
    return {"batch_id": batch_id, "status": "processing", "total": total}


async def _process_batch(batch_id: int, model: str, user_id: int = None, user_email: str = ""):
    """Background task: OCR + match each image in the batch."""
    sem = asyncio.Semaphore(2)  # max 2 concurrent OCR calls
    try:
        items = db_query(
            "SELECT id, filename, image_path FROM rfid_scanner.batch_items WHERE batch_id = %s AND status = 'pending' ORDER BY id",
            (batch_id,),
        )
        if not items:
            db_execute("UPDATE rfid_scanner.batch_jobs SET status = 'completed', completed_at = NOW() WHERE id = %s", (batch_id,))
            return

        async def process_item(item):
            async with sem:
                await _process_single_item(batch_id, item, model, user_id, user_email)

        tasks = [asyncio.create_task(process_item(item)) for item in items]
        await asyncio.gather(*tasks, return_exceptions=True)

        # Final stats
        stats = db_query(
            """SELECT
                 COUNT(*) FILTER (WHERE status = 'completed') as done,
                 COUNT(*) FILTER (WHERE match_confidence = 'auto_confirmed') as confirmed,
                 COUNT(*) FILTER (WHERE match_confidence = 'review_needed') as review,
                 COUNT(*) FILTER (WHERE match_confidence = 'no_match') as no_match,
                 COUNT(*) FILTER (WHERE match_confidence = 'added_to_person') as added_person,
                 COUNT(*) FILTER (WHERE match_confidence = 'added_unknown') as added_unknown,
                 COUNT(*) FILTER (WHERE status = 'error') as errors
               FROM rfid_scanner.batch_items WHERE batch_id = %s""",
            (batch_id,),
        )
        s = stats[0] if stats else {}

        db_execute(
            """UPDATE rfid_scanner.batch_jobs
               SET status = 'completed', completed_at = NOW(),
                   processed = %s, confirmed = %s, review_needed = %s, errors = %s
               WHERE id = %s""",
            (s.get("done", 0), s.get("confirmed", 0), s.get("review", 0), s.get("errors", 0), batch_id),
        )

        emit_event("batch_complete", {
            "batch_id": batch_id,
            "confirmed": s.get("confirmed", 0),
            "review_needed": s.get("review", 0),
            "added_person": s.get("added_person", 0),
            "added_unknown": s.get("added_unknown", 0),
            "errors": s.get("errors", 0),
        }, user_email)

    except Exception:
        logger.exception("Batch processing failed for batch_id=%s", batch_id)
        db_execute("UPDATE rfid_scanner.batch_jobs SET status = 'failed' WHERE id = %s", (batch_id,))
    finally:
        # Cleanup images
        batch_dir = BATCH_DIR / str(batch_id)
        if batch_dir.exists():
            shutil.rmtree(batch_dir, ignore_errors=True)


async def _process_single_item(batch_id: int, item: dict, model: str, user_id: int = None, user_email: str = ""):
    """Process a single batch item: OCR → match → auto-confirm or flag for review."""
    item_id = item["id"]
    try:
        db_execute(
            "UPDATE rfid_scanner.batch_items SET status = 'processing' WHERE id = %s",
            (item_id,),
        )

        # Read image
        img_path = Path(item["image_path"])
        if not img_path.exists():
            _update_item_error(item_id, batch_id, "Slika ne obstaja")
            return

        contents = img_path.read_bytes()

        # Blur detection
        blur_score, is_ok, needs_sharpen = detect_blur(contents)
        if not is_ok:
            _update_item_error(item_id, batch_id, f"Preveč zamegljena (blur={blur_score:.0f})")
            return

        if needs_sharpen:
            contents = auto_sharpen(contents)

        # OCR
        vision_result = await ai_vision_ocr_async(contents, model=model)
        if not vision_result:
            _update_item_error(item_id, batch_id, "OCR ni vrnil rezultata")
            return

        extracted = vision_result["extracted"]
        confidence = vision_result["confidence"]
        method = vision_result["method"]

        rfid = extracted.get("serijska_rfid") or ""
        sifra = extracted.get("sifra_artikla") or ""
        koda = extracted.get("koda_artikla") or ""
        velikost = extracted.get("velikost") or ""
        rfid_suffix = extracted.get("rfid_zadnjih6") or ""
        person_name = extracted.get("stranka_lokacija") or ""

        # Try matching
        match_result = rfid_match(
            rfid=rfid, sifra=sifra, koda=koda,
            velikost=velikost, rfid_suffix=rfid_suffix,
        )

        matches = match_result.get("matches", [])
        no_excel = match_result.get("no_excel", False)
        matched_garment_id = None
        match_confidence = "no_match"

        if matches:
            best = matches[0]
            matched_garment_id = best["id"]

            if best.get("is_scanned"):
                match_confidence = "already_scanned"
            elif best.get("auto_confirmable"):
                # Auto-confirm
                result = confirm_garment(
                    garment_id=best["id"],
                    ocr_rfid=rfid or None,
                    user_id=user_id,
                    emit=True,
                    user_email=user_email,
                )
                if result.get("success"):
                    match_confidence = "auto_confirmed"
                    person_name = person_name or result.get("db_person", "")
                elif result.get("already_scanned"):
                    match_confidence = "already_scanned"
                else:
                    match_confidence = "review_needed"
            else:
                match_confidence = "review_needed"

            # Use person from DB match if we don't have one from OCR
            if not person_name:
                person_name = best.get("person") or ""
        else:
            # No RFID/sifra match found
            if person_name and not no_excel:
                # Person name found by OCR — try to add as manual garment under this person
                person_norm = normalize_person_name(person_name)
                # Find existing person in DB (case-insensitive)
                person_rows = db_query(
                    """SELECT DISTINCT person FROM rfid_scanner.garments
                       WHERE person_normalized = %s AND person IS NOT NULL
                       LIMIT 1""",
                    (person_norm,),
                )
                if person_rows:
                    # Person exists — add garment as 'manual' under their name (orange)
                    db_person = person_rows[0]["person"]
                    from psycopg2.extras import RealDictCursor
                    with get_connection(autocommit=False) as conn:
                        with conn.cursor(cursor_factory=RealDictCursor) as cur:
                            cur.execute(
                                """INSERT INTO rfid_scanner.garments
                                   (rfid_code, ocr_rfid, article_num, article, size, person, person_normalized, status, scanned_at)
                                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'manual', NOW()) RETURNING id""",
                                (rfid or None, rfid or None,
                                 sifra or None, koda or None,
                                 velikost or None, db_person, person_norm),
                            )
                            new_row = cur.fetchone()
                            matched_garment_id = new_row["id"] if new_row else None
                            if matched_garment_id:
                                cur.execute(
                                    "INSERT INTO rfid_scanner.scan_log (matched_garment_id, rfid_code, action, user_id) VALUES (%s, %s, 'batch_added_manual', %s)",
                                    (matched_garment_id, rfid or None, user_id),
                                )
                    match_confidence = "added_to_person"
                    person_name = db_person
                    logger.info("BATCH: Added manual garment to person '%s' (item=%s)", db_person, item_id)
                else:
                    # Person NOT found in DB — add as unknown (red)
                    from psycopg2.extras import RealDictCursor
                    with get_connection(autocommit=False) as conn:
                        with conn.cursor(cursor_factory=RealDictCursor) as cur:
                            cur.execute(
                                """INSERT INTO rfid_scanner.garments
                                   (rfid_code, ocr_rfid, article_num, article, size, person, person_normalized, status, scanned_at)
                                   VALUES (%s, %s, %s, %s, %s, %s, %s, 'unknown', NOW()) RETURNING id""",
                                (rfid or None, rfid or None,
                                 sifra or None, koda or None,
                                 velikost or None, person_name, person_norm),
                            )
                            new_row = cur.fetchone()
                            matched_garment_id = new_row["id"] if new_row else None
                            if matched_garment_id:
                                cur.execute(
                                    "INSERT INTO rfid_scanner.scan_log (matched_garment_id, rfid_code, action, user_id) VALUES (%s, %s, 'batch_added_unknown', %s)",
                                    (matched_garment_id, rfid or None, user_id),
                                )
                    match_confidence = "added_unknown"
                    logger.info("BATCH: Added unknown garment (person='%s' not in DB, item=%s)", person_name, item_id)
            elif not no_excel:
                # No person name and no RFID match — add as unknown without person (red)
                from psycopg2.extras import RealDictCursor
                with get_connection(autocommit=False) as conn:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        cur.execute(
                            """INSERT INTO rfid_scanner.garments
                               (rfid_code, ocr_rfid, article_num, article, size, status, scanned_at)
                               VALUES (%s, %s, %s, %s, %s, 'unknown', NOW()) RETURNING id""",
                            (rfid or None, rfid or None,
                             sifra or None, koda or None,
                             velikost or None),
                        )
                        new_row = cur.fetchone()
                        matched_garment_id = new_row["id"] if new_row else None
                        if matched_garment_id:
                            cur.execute(
                                "INSERT INTO rfid_scanner.scan_log (matched_garment_id, rfid_code, action, user_id) VALUES (%s, %s, 'batch_added_unknown', %s)",
                                (matched_garment_id, rfid or None, user_id),
                            )
                match_confidence = "added_unknown"
                logger.info("BATCH: Added unknown garment (no person, no match, item=%s)", item_id)

        # Update batch item
        db_execute(
            """UPDATE rfid_scanner.batch_items
               SET status = 'completed', ocr_result = %s, ocr_confidence = %s,
                   ocr_method = %s, matched_garment_id = %s, match_confidence = %s,
                   person_name = %s, processed_at = NOW()
               WHERE id = %s""",
            (json.dumps(extracted, ensure_ascii=False), confidence, method,
             matched_garment_id, match_confidence, person_name or None, item_id),
        )

        # Update progress counter
        db_execute(
            "UPDATE rfid_scanner.batch_jobs SET processed = processed + 1 WHERE id = %s",
            (batch_id,),
        )

        # SSE progress event
        emit_event("batch_progress", {
            "batch_id": batch_id,
            "item_id": item_id,
            "filename": item.get("filename", ""),
            "match_confidence": match_confidence,
            "person_name": person_name or "",
            "garment_id": matched_garment_id,
        }, "")

    except Exception as e:
        logger.exception("Batch item %s failed", item_id)
        _update_item_error(item_id, batch_id, str(e)[:200])


def _update_item_error(item_id: int, batch_id: int, error_msg: str):
    """Mark a batch item as error."""
    db_execute(
        "UPDATE rfid_scanner.batch_items SET status = 'error', error_message = %s, processed_at = NOW() WHERE id = %s",
        (error_msg, item_id),
    )
    db_execute(
        "UPDATE rfid_scanner.batch_jobs SET processed = processed + 1, errors = errors + 1 WHERE id = %s",
        (batch_id,),
    )
    emit_event("batch_progress", {
        "batch_id": batch_id,
        "item_id": item_id,
        "match_confidence": "error",
        "error": error_msg,
    }, "")


@router.get("/{batch_id}/status")
async def batch_status(batch_id: int):
    """Get batch job status with progress."""
    job = db_query(
        "SELECT * FROM rfid_scanner.batch_jobs WHERE id = %s", (batch_id,)
    )
    if not job:
        raise HTTPException(404, "Batch job not found")
    j = job[0]
    return {
        "batch_id": j["id"],
        "status": j["status"],
        "total_images": j["total_images"],
        "processed": j["processed"],
        "confirmed": j["confirmed"],
        "review_needed": j["review_needed"],
        "errors": j["errors"],
        "model": j["model"],
        "created_at": str(j["created_at"]),
        "completed_at": str(j["completed_at"]) if j["completed_at"] else None,
    }


@router.get("/{batch_id}/results")
async def batch_results(batch_id: int):
    """Get batch results grouped by person."""
    job = db_query("SELECT * FROM rfid_scanner.batch_jobs WHERE id = %s", (batch_id,))
    if not job:
        raise HTTPException(404, "Batch job not found")
    j = job[0]

    items = db_query(
        """SELECT bi.*, g.rfid_code as g_rfid, g.person as g_person,
                  g.article as g_article, g.article_num as g_article_num,
                  g.size as g_size, g.status as g_status
           FROM rfid_scanner.batch_items bi
           LEFT JOIN rfid_scanner.garments g ON bi.matched_garment_id = g.id
           WHERE bi.batch_id = %s
           ORDER BY bi.id""",
        (batch_id,),
    )

    # Group by person
    by_person = {}
    no_person = []
    for item in (items or []):
        person = item.get("person_name") or item.get("g_person") or ""
        entry = {
            "item_id": item["id"],
            "filename": item["filename"],
            "status": item["status"],
            "match_confidence": item["match_confidence"],
            "ocr_confidence": item["ocr_confidence"],
            "error_message": item["error_message"],
            "garment_id": item["matched_garment_id"],
            "garment_rfid": item.get("g_rfid") or "",
            "garment_article": item.get("g_article") or "",
            "garment_article_num": item.get("g_article_num") or "",
            "garment_size": item.get("g_size") or "",
            "garment_status": item.get("g_status") or "",
            "person": person,
        }
        if person:
            by_person.setdefault(person, []).append(entry)
        else:
            no_person.append(entry)

    return {
        "job": {
            "batch_id": j["id"],
            "status": j["status"],
            "total_images": j["total_images"],
            "processed": j["processed"],
            "confirmed": j["confirmed"],
            "review_needed": j["review_needed"],
            "errors": j["errors"],
        },
        "by_person": by_person,
        "no_person": no_person,
    }


@router.post("/confirm-item")
async def batch_confirm_item(data: BatchConfirmRequest, request: Request = None):
    """Manually confirm or reject a batch item that needs review."""
    item = db_query(
        "SELECT * FROM rfid_scanner.batch_items WHERE id = %s", (data.item_id,)
    )
    if not item:
        raise HTTPException(404, "Batch item not found")

    user_id = None
    user_email = ""
    if request and hasattr(request.state, 'user'):
        user_id = request.state.user.get("user_id")
        user_email = request.state.user.get("email", "")

    if data.action == "confirm":
        garment_id = data.garment_id or item[0].get("matched_garment_id")
        if not garment_id:
            return {"success": False, "error": "Ni izbranega artikla za potrditev"}

        ocr_rfid = None
        if item[0].get("ocr_result"):
            ocr_data = item[0]["ocr_result"] if isinstance(item[0]["ocr_result"], dict) else json.loads(item[0]["ocr_result"])
            ocr_rfid = ocr_data.get("serijska_rfid")

        result = confirm_garment(
            garment_id=garment_id,
            ocr_rfid=ocr_rfid,
            user_id=user_id,
            user_email=user_email,
        )

        if result.get("success"):
            db_execute(
                "UPDATE rfid_scanner.batch_items SET match_confidence = 'manually_confirmed', matched_garment_id = %s WHERE id = %s",
                (garment_id, data.item_id),
            )
        return result

    elif data.action == "reject":
        db_execute(
            "UPDATE rfid_scanner.batch_items SET match_confidence = 'rejected' WHERE id = %s",
            (data.item_id,),
        )
        return {"success": True, "action": "rejected"}

    return {"success": False, "error": "Neznana akcija"}
