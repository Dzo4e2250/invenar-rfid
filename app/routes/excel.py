import logging
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Request
from fastapi.responses import FileResponse

from app.config import DATA_DIR
from app.database import db_query
from app.events import emit_event
from app.services.excel_service import parse_upload, generate_export

ARCHIVE_DIR = DATA_DIR / "archives"
ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_EXCEL_SIZE = 50 * 1024 * 1024  # 50MB


@router.post("/upload-excel")
async def upload_excel(request: Request, file: UploadFile = File(...), mode: str = Query("replace", regex="^(replace|append)$")):
    # Only admin can replace all data
    if mode == "replace":
        if not hasattr(request.state, 'user') or request.state.user.get("role") != "admin":
            return {"success": False, "error": "Samo admin lahko zamenja vse podatke. Uporabi 'Dodaj k obstojecim'."}
    # Validate file extension
    filename = file.filename or ""
    if not filename.lower().endswith(('.xlsx', '.xls')):
        return {"success": False, "error": "Nepodprt format. Uporabite .xlsx datoteko."}
    tmp_path = DATA_DIR / f"upload_{uuid.uuid4().hex}.xlsx"
    try:
        contents = await file.read()
        if len(contents) > MAX_EXCEL_SIZE:
            return {"success": False, "error": "Datoteka je prevelika (max 50MB)."}
        with open(tmp_path, 'wb') as f:
            f.write(contents)
        result = parse_upload(tmp_path, file.filename, mode=mode)
        emit_event("excel_uploaded", {"rows": result["count"], "mode": result["mode"], "filename": file.filename or ""})
        return {
            "success": True,
            "total_rows": result["count"],
            "skipped": result.get("skipped", 0),
            "scans_restored": result.get("scans_restored", 0),
            "mode": result["mode"],
            "sheets_processed": result.get("sheets_processed", []),
            "warnings": result.get("warnings", []),
        }
    except ValueError as e:
        # ValueError from parse_upload contains user-facing column detection messages
        logger.warning("Excel upload validation: %s", e)
        return {"success": False, "error": str(e)}
    except Exception as e:
        logger.exception("Excel upload error")
        return {"success": False, "error": "Napaka pri nalaganju Excel datoteke. Preverite format."}
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass


@router.get("/download-excel")
async def download_excel_file():
    path = generate_export("export")
    if not path:
        raise HTTPException(status_code=404, detail="Ni podatkov za izvoz")
    return FileResponse(
        path=path,
        filename=f"RFID_Scanner_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/archive-session")
async def archive_session():
    path = generate_export("archive")
    if not path:
        raise HTTPException(status_code=404, detail="Ni podatkov za arhiviranje")
    # Save a copy to the archives directory
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    archive_name = f"RFID_Arhiv_{ts}.xlsx"
    archive_path = ARCHIVE_DIR / archive_name
    shutil.copy2(path, archive_path)
    logger.info("Archive saved: %s", archive_path)
    return FileResponse(
        path=path,
        filename=archive_name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/archives")
async def list_archives():
    """List all saved archives."""
    archives = []
    for f in sorted(ARCHIVE_DIR.glob("*.xlsx"), reverse=True):
        stat = f.stat()
        archives.append({
            "filename": f.name,
            "size": stat.st_size,
            "created": datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M'),
        })
    return {"archives": archives}


@router.get("/archives/{filename}")
async def download_archive(filename: str):
    """Download a specific archive."""
    # Path traversal protection
    safe_name = Path(filename).name
    path = (ARCHIVE_DIR / safe_name).resolve()
    if not str(path).startswith(str(ARCHIVE_DIR.resolve())):
        raise HTTPException(status_code=403, detail="Access denied")
    if not path.exists() or path.suffix != ".xlsx":
        raise HTTPException(status_code=404, detail="Arhiv ne obstaja")
    return FileResponse(
        path=path,
        filename=safe_name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@router.get("/stats")
async def stats():
    rows = db_query("""
        SELECT
            COUNT(*) as total,
            COUNT(*) FILTER (WHERE status = 'scanned') as green,
            COUNT(*) FILTER (WHERE status = 'unknown') as red,
            COUNT(*) FILTER (WHERE status = 'manual') as blue,
            COUNT(*) FILTER (WHERE status = 'unscanned') as remaining,
            COUNT(*) FILTER (WHERE status = 'scanned' AND ocr_rfid IS NOT NULL AND UPPER(ocr_rfid) != UPPER(rfid_code)) as mismatches
        FROM rfid_scanner.garments
    """)
    if not rows or rows[0]["total"] == 0:
        return {"total": 0, "green": 0, "red": 0, "blue": 0, "remaining": 0, "mismatches": 0, "loaded": False}
    r = rows[0]
    return {"total": r["total"], "green": r["green"], "red": r["red"], "blue": r["blue"], "remaining": r["remaining"], "mismatches": r["mismatches"], "loaded": True}


@router.get("/review")
async def review(page: int = Query(1, ge=1), per_page: int = Query(50, ge=10, le=200)):
    counts = db_query("""
        SELECT COUNT(*) FILTER (WHERE status = 'scanned') as gc,
               COUNT(*) FILTER (WHERE status = 'unknown') as rc,
               COUNT(*) FILTER (WHERE status = 'manual') as bc,
               COUNT(*) FILTER (WHERE status = 'scanned' AND ocr_rfid IS NOT NULL AND UPPER(ocr_rfid) != UPPER(rfid_code)) as mismatches
        FROM rfid_scanner.garments
    """)
    if not counts or (counts[0]["gc"] == 0 and counts[0]["rc"] == 0 and counts[0]["bc"] == 0):
        total = db_query("SELECT COUNT(*) as c FROM rfid_scanner.garments")
        if not total or total[0]["c"] == 0:
            return {"loaded": False, "green": [], "red": [], "blue": [], "green_total": 0, "red_total": 0, "blue_total": 0, "page": 1, "per_page": per_page}

    green_total = counts[0]["gc"] if counts else 0
    red_total = counts[0]["rc"] if counts else 0
    blue_total = counts[0]["bc"] if counts else 0
    mismatches = counts[0]["mismatches"] if counts else 0
    offset = (page - 1) * per_page

    green_rows = db_query(
        "SELECT id, rfid_code, ocr_rfid, person, article_num FROM rfid_scanner.garments WHERE status = 'scanned' ORDER BY scanned_at DESC LIMIT %s OFFSET %s",
        (per_page, offset),
    )
    green = []
    for g in (green_rows or []):
        ocr = g.get("ocr_rfid") or ""
        db_code = g.get("rfid_code") or ""
        mismatch = bool(ocr and db_code and ocr.upper() != db_code.upper())
        green.append({
            "id": g["id"], "rfid_code": db_code, "ocr_rfid": ocr,
            "person": g["person"], "article_num": g.get("article_num", ""),
            "mismatch": mismatch,
        })
    red = db_query(
        "SELECT id, rfid_code, person FROM rfid_scanner.garments WHERE status = 'unknown' ORDER BY scanned_at DESC LIMIT %s OFFSET %s",
        (per_page, offset),
    )
    blue = db_query(
        "SELECT id, rfid_code, person, article_num FROM rfid_scanner.garments WHERE status = 'manual' ORDER BY scanned_at DESC LIMIT %s OFFSET %s",
        (per_page, offset),
    )
    return {
        "loaded": True, "green": green, "red": red or [], "blue": blue or [], "mismatches": mismatches,
        "green_total": green_total, "red_total": red_total, "blue_total": blue_total,
        "page": page, "per_page": per_page,
    }
