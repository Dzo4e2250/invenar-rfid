import asyncio
import logging
import shutil
import sys
import time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import IS_PRODUCTION, ALLOWED_ORIGINS
from app.errors import AppError
from app.database import init_pool, close_pool, init_schema, init_default_user, cleanup_expired_sessions
from app.services.ocr import init_openai
from app.routes.auth import AuthMiddleware, router as auth_router
from app.routes.scanner import router as scanner_router
from app.routes.excel import router as excel_router
from app.routes.persons import router as persons_router
from app.routes.data_mgmt import router as data_mgmt_router
from app.routes.admin import router as admin_router
from app.routes.pwa import router as pwa_router
from app.routes.events import router as events_router
from app.routes.batch import router as batch_router
from app.events import start_listener, stop_listener

# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# ============================================================
# APP
# ============================================================

app = FastAPI(
    title="RFID Scanner",
    version="8.0.0",
    description="Lindstrom RFID Label Scanner API",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)


# ============================================================
# SECURITY HEADERS MIDDLEWARE
# ============================================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        # Prevent Cloudflare/CDN from caching dynamic HTML and API responses
        ct = response.headers.get("content-type", "")
        if "text/html" in ct or "application/json" in ct:
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        if IS_PRODUCTION:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; "
                "connect-src 'self'; "
                "media-src 'self' blob:; "
                "frame-ancestors 'none'"
            )
        return response


app.add_middleware(SecurityHeadersMiddleware)

# CORS - restrict to known origins in production
_cors_origins = ALLOWED_ORIGINS if ALLOWED_ORIGINS else (["*"] if not IS_PRODUCTION else [])
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)

app.add_middleware(AuthMiddleware)


# ============================================================
# GLOBAL EXCEPTION HANDLERS
# ============================================================

@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    if exc.log_detail:
        logger.warning("AppError [%s]: %s | detail: %s", exc.code, exc.message, exc.log_detail)
    else:
        logger.warning("AppError [%s]: %s", exc.code, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.message, "code": exc.code},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    message = "Napaka streznika. Poskusite ponovno." if IS_PRODUCTION else str(exc)
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": message, "code": "INTERNAL"},
    )


# ============================================================
# ROUTERS
# ============================================================

# Mount static files (CSS, JS for future external use)
try:
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
except Exception:
    pass  # Static dir may not exist in all environments

app.include_router(auth_router)
app.include_router(scanner_router)
app.include_router(excel_router)
app.include_router(persons_router)
app.include_router(data_mgmt_router)
app.include_router(admin_router)
app.include_router(pwa_router)
app.include_router(events_router)
app.include_router(batch_router)

# ============================================================
# LIFECYCLE
# ============================================================


def cleanup_old_files():
    """Remove debug scans older than 60 days and export files older than 1 day."""
    scan_dir = Path("/app/data/scans")
    data_dir = Path("/app/data")
    now = time.time()
    cleaned = 0
    if scan_dir.exists():
        for f in scan_dir.iterdir():
            try:
                if f.is_file() and (now - f.stat().st_mtime) > 60 * 86400:
                    f.unlink(missing_ok=True)
                    cleaned += 1
            except (FileNotFoundError, OSError):
                continue
    if data_dir.exists():
        for f in data_dir.iterdir():
            try:
                if f.is_file() and f.suffix == '.xlsx' and f.name.startswith(('RFID_', 'export_', 'upload_', 'archive_')):
                    if (now - f.stat().st_mtime) > 86400:
                        f.unlink(missing_ok=True)
                        cleaned += 1
            except (FileNotFoundError, OSError):
                continue
    # Cleanup old batch directories (older than 1 day)
    batch_dir = Path("/app/data/batch")
    if batch_dir.exists():
        for d in batch_dir.iterdir():
            try:
                if d.is_dir() and (now - d.stat().st_mtime) > 86400:
                    shutil.rmtree(d, ignore_errors=True)
                    cleaned += 1
            except (FileNotFoundError, OSError):
                continue
    if cleaned:
        logger.info("Cleaned up %d old files", cleaned)


async def periodic_session_cleanup():
    """Clean expired sessions every hour."""
    while True:
        await asyncio.sleep(3600)
        try:
            cleanup_expired_sessions()
            logger.info("Periodic session cleanup completed")
        except Exception as e:
            logger.error("Session cleanup failed: %s", e)


@app.on_event("startup")
async def startup():
    logger.info("Starting RFID Scanner v8.0.0 (env=%s)", "production" if IS_PRODUCTION else "development")
    init_pool()
    init_openai()
    init_schema()
    init_default_user()
    cleanup_expired_sessions()
    cleanup_old_files()
    asyncio.create_task(periodic_session_cleanup())
    start_listener(asyncio.get_event_loop())
    logger.info("Startup complete")


@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down")
    stop_listener()
    close_pool()
