import io
import json
import logging
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Request, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from PIL import Image

from app.config import IS_PRODUCTION
from app.database import db_query, db_transaction, get_connection
from app.models import SearchRequest, ConfirmRequest, AddUnknownRequest, UndoRequest
from app.events import emit_event
from app.services import ocr as ocr_module
from app.services.ocr import (
    detect_blur, auto_sharpen, multi_pass_ocr, ai_vision_ocr, ai_vision_ocr_async,
    get_known_rfids, levenshtein, normalize_sifra,
)
from app.services.matching import rfid_match, confirm_garment as do_confirm_garment

MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB

# Magic bytes for image validation
IMAGE_MAGIC = {
    b'\xff\xd8\xff': 'image/jpeg',
    b'\x89PNG': 'image/png',
}


def _validate_image_magic(data: bytes) -> bool:
    """Validate image file by magic bytes instead of trusting Content-Type."""
    if data[:3] == b'\xff\xd8\xff':
        return True  # JPEG
    if data[:4] == b'\x89PNG':
        return True  # PNG
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return True  # WebP
    return False

logger = logging.getLogger(__name__)

router = APIRouter()

SCAN_DEBUG_DIR = Path("/app/data/scans")
SCAN_DEBUG_DIR.mkdir(parents=True, exist_ok=True)


def _save_debug(contents, result, method):
    """Save scan image + OCR result for debugging."""
    try:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        rfid = (result.get("serijska_rfid") or "none")[-12:]
        img_path = SCAN_DEBUG_DIR / f"{ts}_{rfid}.jpg"
        json_path = SCAN_DEBUG_DIR / f"{ts}_{rfid}.json"
        img_path.write_bytes(contents)
        json_path.write_text(json.dumps({"method": method, "extracted": result}, ensure_ascii=False, indent=2))
        logger.info("DEBUG saved: %s (rfid=...%s, method=%s)", img_path.name, rfid, method)
    except Exception as e:
        logger.warning("Failed to save debug: %s", e)


ALLOWED_MODELS = {
    "gpt-4o", "gpt-4o-mini", "gpt-4.1-mini", "gpt-4.1",
    "qwen/qwen3-vl-8b-instruct", "qwen/qwen2.5-vl-72b-instruct",
    "google/gemini-3.1-pro-preview", "google/gemini-3-pro-preview",
    "anthropic/claude-sonnet-4.6",
}


@router.post("/scan")
async def scan_label(file: UploadFile = File(...), model: str = "gpt-4o", verify_model: str = "off"):
    try:
        if model not in ALLOWED_MODELS:
            model = "gpt-4o"
        if verify_model not in ("off", "auto") and verify_model not in ALLOWED_MODELS:
            verify_model = "off"
        contents = await file.read()
        if len(contents) > MAX_IMAGE_SIZE:
            return {"success": False, "error": "Slika je prevelika (max 10MB).", "extracted": None, "confidence": 0, "method": "rejected"}
        if not _validate_image_magic(contents):
            return {"success": False, "error": "Nepodprt format slike. Uporabite JPEG, PNG ali WebP.", "extracted": None, "confidence": 0, "method": "rejected"}

        blur_score, is_ok, needs_sharpen = detect_blur(contents)
        if not is_ok:
            return {
                "success": False, "blurry": True, "blur_score": blur_score,
                "error": "Slika je prevec zamegljena. Poskusi ponovno.",
                "extracted": None, "confidence": 0, "method": "blur_rejected",
            }

        if needs_sharpen:
            contents = auto_sharpen(contents)
            logger.info("Auto-sharpened image (blur_score=%s)", blur_score)

        if ocr_module.openai_client:
            try:
                vision_result = await ai_vision_ocr_async(contents, model=model, verify_model=verify_model)
                if vision_result:
                    _save_debug(contents, vision_result['extracted'], vision_result['method'])
                    return {
                        "success": True,
                        "extracted": vision_result['extracted'],
                        "confidence": vision_result['confidence'],
                        "method": vision_result['method'],
                        "verified": vision_result.get('verified', False),
                        "verify_method": vision_result.get('verify_method', ''),
                        "pass1_suffix": vision_result.get('pass1_suffix', ''),
                        "pass2_suffix": vision_result.get('pass2_suffix', ''),
                        "pass1_model": vision_result.get('pass1_model', ''),
                        "pass2_model": vision_result.get('pass2_model', ''),
                    }
            except Exception as e:
                logger.warning("GPT-4o Vision failed, falling back to Tesseract: %s", e)

        image = Image.open(io.BytesIO(contents))
        result = multi_pass_ocr(image)
        _save_debug(contents, result['extracted'], f"tesseract_{result['method']}")
        return {
            "success": True,
            "extracted": result['extracted'],
            "confidence": result['confidence'],
            "method": f"tesseract_fallback_{result['method']}",
        }
    except Exception as e:
        logger.exception("Scan error")
        return {"success": False, "error": "Napaka pri skeniranju. Poskusite ponovno.", "extracted": None, "confidence": 0, "method": "error"}


@router.get("/debug-scans")
async def list_debug_scans():
    """List saved debug scan images and OCR results. Disabled in production."""
    if IS_PRODUCTION:
        raise HTTPException(status_code=404, detail="Not found")
    files = sorted(SCAN_DEBUG_DIR.glob("*.json"), reverse=True)[:20]
    results = []
    for f in files:
        data = json.loads(f.read_text())
        img_name = f.stem + ".jpg"
        results.append({"name": f.stem, "image": f"/debug-scan-img/{img_name}", **data})
    return {"scans": results}


@router.get("/debug-scan-img/{filename}")
async def get_debug_image(filename: str):
    """Serve a debug scan image. Disabled in production."""
    if IS_PRODUCTION:
        raise HTTPException(status_code=404, detail="Not found")
    path = (SCAN_DEBUG_DIR / filename).resolve()
    # Path traversal protection
    if not str(path).startswith(str(SCAN_DEBUG_DIR.resolve())):
        raise HTTPException(status_code=403, detail="Access denied")
    if not path.exists() or path.suffix != ".jpg":
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg")


@router.post("/search")
async def search_rfid(data: SearchRequest):
    query = data.query.strip().upper()
    sifra_query = data.sifra_artikla.strip()
    koda_query = data.koda_artikla.strip().upper()

    logger.info("SEARCH: rfid=%s suffix=%s sifra=%s koda=%s vel=%s",
                query[-12:] if query else "-", data.rfid_suffix.strip() or "-",
                sifra_query or "-", koda_query or "-", data.velikost.strip() or "-")

    if not query and not sifra_query and not koda_query:
        raise HTTPException(status_code=400, detail="Vsaj en iskalni kriterij je potreben")

    result = rfid_match(
        rfid=data.query, sifra=data.sifra_artikla,
        koda=data.koda_artikla, velikost=data.velikost,
        rfid_suffix=data.rfid_suffix,
    )

    if result.get("no_excel"):
        return {"matches": [], "no_excel": True, "message": "Ni nalozenih podatkov. Skenirani artikli bodo dodani kot novi vnosi."}

    matches = result["matches"]
    if matches:
        best = matches[0]
        logger.info("SEARCH RESULT: %d matches, best=G#%s %s (method=%s, score=%s, auto=%s)",
                     len(matches), best["id"], best.get("person", ""),
                     best.get("match_method", "-"), best.get("rfid_score", "-"),
                     best.get("auto_confirmable"))
    else:
        logger.info("SEARCH RESULT: 0 matches")

    return {"matches": matches}


@router.post("/confirm")
async def confirm_garment_endpoint(data: ConfirmRequest, request: Request = None):
    try:
        user_id = None
        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")
            user_email = request.state.user.get("email", "")

        result = do_confirm_garment(
            garment_id=data.garment_id,
            ocr_rfid=data.ocr_rfid,
            user_id=user_id,
            user_email=user_email,
        )
        return result
    except Exception as e:
        logger.exception("Confirm error")
        return {"success": False, "error": "Napaka pri potrjevanju. Poskusite ponovno."}


@router.post("/add-unknown")
async def add_unknown(data: AddUnknownRequest, request: Request = None):
    try:
        user_id = None
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")
        results = db_transaction([
            (
                """INSERT INTO rfid_scanner.garments
                   (rfid_code, ocr_rfid, article_num, article, size, person, status, scanned_at)
                   VALUES (%s, %s, %s, %s, %s, %s, 'unknown', NOW()) RETURNING id""",
                (data.rfid_code.strip(), data.rfid_code.strip(),
                 data.article_num.strip() or None, data.article.strip() or None,
                 data.size.strip() or None, data.person.strip() or None),
            ),
            (
                "INSERT INTO rfid_scanner.scan_log (rfid_code, action, user_id) VALUES (%s, 'added_unknown', %s)",
                (data.rfid_code.strip(), user_id),
            ),
        ])
        new_id = results[0]["id"] if results and results[0] else 0
        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_email = request.state.user.get("email", "")
        emit_event("unknown_added", {"garment_id": new_id, "rfid_code": data.rfid_code.strip()}, user_email)
        return {"success": True, "id": new_id}
    except Exception as e:
        logger.exception("Add unknown error")
        return {"success": False, "error": "Napaka pri dodajanju. Poskusite ponovno."}


@router.post("/undo")
async def undo_scan(data: UndoRequest, request: Request = None):
    try:
        user_id = None
        if request and hasattr(request.state, 'user'):
            user_id = request.state.user.get("user_id")
        db_transaction([
            ("UPDATE rfid_scanner.garments SET status = 'unscanned', scanned_at = NULL WHERE id = %s", (data.garment_id,)),
            ("INSERT INTO rfid_scanner.scan_log (matched_garment_id, action, user_id) VALUES (%s, 'undo', %s)", (data.garment_id, user_id)),
        ])
        user_email = ""
        if request and hasattr(request.state, 'user'):
            user_email = request.state.user.get("email", "")
        emit_event("scan_undone", {"garment_id": data.garment_id}, user_email)
        return {"success": True, "id": data.garment_id}
    except Exception as e:
        logger.exception("Undo error")
        return {"success": False, "error": "Napaka pri razveljavitvi. Poskusite ponovno."}


@router.get("/scan-history")
async def scan_history():
    try:
        rows = db_query("""
            SELECT sl.id, sl.action, sl.rfid_code as log_rfid, sl.created_at,
                   g.rfid_code, g.person, g.article
            FROM rfid_scanner.scan_log sl
            LEFT JOIN rfid_scanner.garments g ON sl.matched_garment_id = g.id
            ORDER BY sl.created_at DESC LIMIT 15
        """)
        history = []
        for r in (rows or []):
            created = r.get("created_at")
            time_ago = ""
            if created:
                try:
                    now = datetime.now(created.tzinfo) if created.tzinfo else datetime.now()
                    delta = now - created
                    secs = int(delta.total_seconds())
                    if secs < 60: time_ago = f"{secs}s"
                    elif secs < 3600: time_ago = f"{secs // 60}m"
                    elif secs < 86400: time_ago = f"{secs // 3600}h"
                    else: time_ago = f"{secs // 86400}d"
                except Exception:
                    pass
            history.append({
                "action": r["action"],
                "rfid_code": r["rfid_code"] or r["log_rfid"] or "-",
                "person": r["person"] or "",
                "time_ago": time_ago,
            })
        return {"history": history}
    except Exception as e:
        logger.error("scan_history error: %s", e)
        return {"history": []}


@router.get("/unscanned-garments")
async def unscanned_garments():
    """Return all unscanned garments for the manual dropdown selector."""
    try:
        rows = db_query(
            """SELECT id, rfid_code, person, article, article_num, size
               FROM rfid_scanner.garments
               WHERE status = 'unscanned'
               ORDER BY person, article_num, id
               LIMIT 2000"""
        )
        garments = []
        for r in (rows or []):
            rfid = r["rfid_code"] or ""
            last6 = rfid[-6:] if len(rfid) >= 6 else rfid
            garments.append({
                "id": r["id"],
                "rfid_last6": last6,
                "person": r["person"] or "",
                "article_num": r["article_num"] or "",
                "article": r["article"] or "",
                "size": r["size"] or "",
            })
        return {"garments": garments}
    except Exception as e:
        logger.error("unscanned_garments error: %s", e)
        return {"garments": []}


