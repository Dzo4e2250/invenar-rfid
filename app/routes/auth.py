import logging
import time
from collections import OrderedDict

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import IS_PRODUCTION
from app.database import (
    get_session_user, create_session, delete_session,
    db_query, db_execute,
)
from app.frontend import login_page_html
from app.models import LoginRequest

logger = logging.getLogger(__name__)

router = APIRouter()

# ============================================================
# SESSION CACHE - avoids DB query on every request (LRU, max 200)
# ============================================================
_SESSION_CACHE_MAX = 200
_session_cache = OrderedDict()  # {token: (user_data, expiry_timestamp)}
SESSION_CACHE_TTL = 10  # seconds (short TTL to minimize post-logout window)


def get_cached_session(token):
    """Check cache first, then DB."""
    if not token:
        return None
    now = time.time()
    if token in _session_cache:
        user_data, expiry = _session_cache[token]
        if now < expiry:
            _session_cache.move_to_end(token)
            return user_data
        else:
            del _session_cache[token]
    # Cache miss - query DB
    user = get_session_user(token)
    if user:
        _session_cache[token] = (user, now + SESSION_CACHE_TTL)
        if len(_session_cache) > _SESSION_CACHE_MAX:
            _session_cache.popitem(last=False)
    return user


def invalidate_session_cache(token):
    """Call on logout."""
    _session_cache.pop(token, None)


# ============================================================
# RATE LIMITING - DB-backed brute-force protection for login
# ============================================================
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW = 300  # 5 minutes


def check_rate_limit(ip: str) -> bool:
    """Returns True if rate limited. Uses PostgreSQL for cross-worker consistency."""
    try:
        rows = db_query(
            """SELECT COUNT(*) as cnt FROM rfid_scanner.login_attempts
               WHERE ip_address = %s AND attempted_at > NOW() - INTERVAL '5 minutes'""",
            (ip,)
        )
        return rows[0]["cnt"] >= MAX_LOGIN_ATTEMPTS if rows else False
    except Exception:
        return False


def record_login_attempt(ip: str):
    try:
        db_execute(
            "INSERT INTO rfid_scanner.login_attempts (ip_address) VALUES (%s)",
            (ip,)
        )
        # Cleanup old attempts (older than 1 hour)
        db_execute(
            "DELETE FROM rfid_scanner.login_attempts WHERE attempted_at < NOW() - INTERVAL '1 hour'"
        )
    except Exception as e:
        logger.warning("Failed to record login attempt: %s", e)


class AuthMiddleware(BaseHTTPMiddleware):
    PUBLIC_PATHS = {'/login', '/health', '/favicon.ico', '/manifest.json', '/sw.js', '/icon-192.png'}
    PUBLIC_PREFIXES = ('/static/',)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.PUBLIC_PATHS or request.url.path.startswith(self.PUBLIC_PREFIXES):
            return await call_next(request)
        if request.method == 'OPTIONS':
            return await call_next(request)
        token = request.cookies.get('session_token')
        user = get_cached_session(token)
        if not user:
            ct = request.headers.get('content-type', '')
            accept = request.headers.get('accept', '')
            if 'json' in ct or 'json' in accept:
                return JSONResponse(status_code=401, content={"error": "Prijava je potrebna"})
            return RedirectResponse('/login')
        request.state.user = user
        return await call_next(request)


@router.get("/login", response_class=HTMLResponse)
async def login_page():
    return login_page_html()


@router.post("/login")
async def login_api(data: LoginRequest, request: Request):
    # Rate limiting
    client_ip = request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    if check_rate_limit(client_ip):
        return JSONResponse(
            {"success": False, "error": "Prevec poskusov. Pocakajte 5 minut."},
            status_code=429,
        )

    email = data.email.strip().lower()
    password = data.password
    if not email or not password:
        return JSONResponse({"success": False, "error": "Vnesi e-posto in geslo"})
    try:
        from app.database import db_query, verify_password, upgrade_password_hash
        rows = db_query(
            "SELECT id, email, password_hash FROM rfid_scanner.app_users WHERE LOWER(email) = %s",
            (email,),
        )
        if not rows or not verify_password(password, rows[0]["password_hash"]):
            record_login_attempt(client_ip)
            logger.warning("Failed login attempt for %s from %s", email, client_ip)
            return JSONResponse({"success": False, "error": "Napacna e-posta ali geslo"})

        user_row = rows[0]
        # Upgrade legacy PBKDF2 hash to bcrypt on successful login
        if not user_row["password_hash"].startswith('$2b$'):
            try:
                upgrade_password_hash(user_row["id"], password)
                logger.info("Upgraded password hash for user %s", email)
            except Exception as e:
                logger.warning("Password hash upgrade failed: %s", e)

        token = create_session(user_row["id"], user_row["email"])
        response = JSONResponse({"success": True})
        response.set_cookie(
            "session_token", token, httponly=True, samesite="lax",
            max_age=86400 * 7, secure=IS_PRODUCTION,
        )
        logger.info("User logged in: %s", email)
        return response
    except Exception as e:
        logger.exception("Login error")
        return JSONResponse({"success": False, "error": "Napaka pri prijavi. Poskusite ponovno."})


@router.post("/logout")
async def logout(request: Request):
    token = request.cookies.get("session_token")
    invalidate_session_cache(token)
    delete_session(token)
    response = RedirectResponse("/login")
    response.delete_cookie("session_token")
    return response
