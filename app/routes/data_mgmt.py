import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.database import get_connection
from app.events import emit_event

logger = logging.getLogger(__name__)

router = APIRouter()


def _require_admin(request: Request):
    """Return error response if user is not admin, else None."""
    if not hasattr(request.state, 'user') or request.state.user.get("role") != "admin":
        return JSONResponse(status_code=403, content={"success": False, "error": "Samo admin lahko izvede to operacijo"})
    return None


@router.post("/clear-unknowns")
async def clear_unknowns(request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM rfid_scanner.garments WHERE status = 'unknown'")
                count = cur.rowcount
        logger.info("Cleared %d unknown garments", count)
        emit_event("data_changed", {"action": "clear_unknowns", "count": count})
        return {"success": True, "deleted": count}
    except Exception:
        logger.exception("Clear unknowns error")
        return {"success": False, "error": "Napaka pri brisanju neznanih artiklov."}


@router.post("/clear-scan-log")
async def clear_scan_log(request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM rfid_scanner.scan_log")
                count = cur.rowcount
        logger.info("Cleared scan log: %d entries", count)
        emit_event("data_changed", {"action": "clear_scan_log", "count": count})
        return {"success": True, "deleted": count}
    except Exception:
        logger.exception("Clear scan log error")
        return {"success": False, "error": "Napaka pri brisanju dnevnika."}


@router.post("/reset-scans")
async def reset_scans(request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        with get_connection(autocommit=False) as conn:
            with conn.cursor() as cur:
                cur.execute("UPDATE rfid_scanner.garments SET status = 'unscanned', scanned_at = NULL WHERE status = 'scanned'")
                reset_count = cur.rowcount
                cur.execute("DELETE FROM rfid_scanner.scan_log WHERE action != 'added_manual'")
        logger.info("Reset %d scans", reset_count)
        emit_event("data_changed", {"action": "reset_scans", "count": reset_count})
        return {"success": True, "reset": reset_count}
    except Exception:
        logger.exception("Reset scans error")
        return {"success": False, "error": "Napaka pri ponastavitvi skeniranj."}


@router.post("/clear-all")
async def clear_all(request: Request):
    admin_err = _require_admin(request)
    if admin_err:
        return admin_err
    try:
        with get_connection(autocommit=False) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM rfid_scanner.scan_log")
                cur.execute("DELETE FROM rfid_scanner.garments")
                count = cur.rowcount
        logger.info("Cleared all data: %d garments", count)
        emit_event("data_changed", {"action": "clear_all", "count": count})
        return {"success": True, "deleted": count}
    except Exception:
        logger.exception("Clear all error")
        return {"success": False, "error": "Napaka pri brisanju vseh podatkov."}
