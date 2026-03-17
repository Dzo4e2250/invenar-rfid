import hashlib
import logging
import secrets
from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from app.config import DATABASE_URL, PASSWORD_SALT

try:
    import bcrypt
    HAS_BCRYPT = True
except ImportError:
    HAS_BCRYPT = False

logger = logging.getLogger(__name__)

# ============================================================
# DATABASE - Connection Pool
# ============================================================

connection_pool = None


def init_pool():
    global connection_pool
    connection_pool = ThreadedConnectionPool(2, 8, DATABASE_URL)
    logger.info("Connection pool initialized (min=2, max=8 per worker)")


def close_pool():
    global connection_pool
    if connection_pool:
        connection_pool.closeall()


def get_db():
    conn = connection_pool.getconn()
    conn.autocommit = True
    return conn


def release_db(conn):
    if conn and connection_pool:
        connection_pool.putconn(conn)


@contextmanager
def get_connection(autocommit=True):
    """Context manager for database connections with automatic commit/rollback."""
    conn = connection_pool.getconn()
    try:
        conn.autocommit = autocommit
        yield conn
        if not autocommit:
            conn.commit()
    except Exception:
        if not autocommit:
            conn.rollback()
        raise
    finally:
        conn.autocommit = True
        connection_pool.putconn(conn)


def db_query(sql, params=None, fetch=True):
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            if fetch:
                return cur.fetchall()
            return None
    finally:
        release_db(conn)


def db_execute(sql, params=None):
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            try:
                return cur.fetchone()
            except psycopg2.ProgrammingError:
                return None
    finally:
        release_db(conn)


def db_transaction(operations):
    conn = connection_pool.getconn()
    try:
        conn.autocommit = False
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            results = []
            for sql, params in operations:
                cur.execute(sql, params)
                try:
                    results.append(cur.fetchone())
                except psycopg2.ProgrammingError:
                    results.append(None)
        conn.commit()
        return results
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.autocommit = True
        connection_pool.putconn(conn)


# ============================================================
# AUTH HELPERS
# ============================================================

def hash_password(password: str) -> str:
    """Hash password with bcrypt (per-user random salt) or fallback to PBKDF2."""
    if HAS_BCRYPT:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    return hashlib.pbkdf2_hmac('sha256', password.encode(), PASSWORD_SALT.encode(), 100000).hex()


def verify_password(password: str, hashed: str) -> bool:
    """Verify password - supports both bcrypt and legacy PBKDF2."""
    if hashed.startswith('$2b$') or hashed.startswith('$2a$'):
        return bcrypt.checkpw(password.encode(), hashed.encode())
    # Legacy PBKDF2 hash
    legacy_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), PASSWORD_SALT.encode(), 100000).hex()
    return legacy_hash == hashed


def upgrade_password_hash(user_id: int, password: str):
    """Upgrade legacy PBKDF2 hash to bcrypt on successful login."""
    if not HAS_BCRYPT:
        return
    new_hash = hash_password(password)
    db_execute(
        "UPDATE rfid_scanner.app_users SET password_hash = %s WHERE id = %s",
        (new_hash, user_id)
    )


def get_session_user(token):
    if not token:
        return None
    rows = db_query(
        """SELECT s.user_id, s.email, COALESCE(u.role, 'user') as role
           FROM rfid_scanner.sessions s
           LEFT JOIN rfid_scanner.app_users u ON s.user_id = u.id
           WHERE s.token = %s AND s.expires_at > NOW()""",
        (token,)
    )
    if rows:
        return {"user_id": rows[0]["user_id"], "email": rows[0]["email"], "role": rows[0]["role"]}
    return None


def create_session(user_id, email):
    token = secrets.token_hex(32)
    db_execute(
        "INSERT INTO rfid_scanner.sessions (token, user_id, email) VALUES (%s, %s, %s)",
        (token, user_id, email)
    )
    return token


def delete_session(token):
    if token:
        db_execute("DELETE FROM rfid_scanner.sessions WHERE token = %s", (token,))


def cleanup_expired_sessions():
    try:
        db_execute("DELETE FROM rfid_scanner.sessions WHERE expires_at < NOW()")
    except Exception:
        pass


# ============================================================
# SCHEMA INIT - Creates ALL tables if missing
# ============================================================

def init_schema():
    conn = get_db()
    try:
        cur = conn.cursor()

        cur.execute("CREATE SCHEMA IF NOT EXISTS rfid_scanner")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.app_users (
                id SERIAL PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER REFERENCES rfid_scanner.app_users(id),
                email TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                expires_at TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days'
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.garments (
                id SERIAL PRIMARY KEY,
                excel_row INTEGER,
                rfid_code TEXT,
                ocr_rfid TEXT,
                person TEXT,
                article TEXT,
                article_num TEXT,
                size TEXT,
                customer TEXT,
                employment TEXT,
                status TEXT DEFAULT 'unscanned',
                scanned_at TIMESTAMPTZ,
                raw_data JSONB,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.scan_log (
                id SERIAL PRIMARY KEY,
                matched_garment_id INTEGER REFERENCES rfid_scanner.garments(id) ON DELETE SET NULL,
                rfid_code TEXT,
                action TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.uploads (
                id SERIAL PRIMARY KEY,
                filename TEXT,
                total_rows INTEGER,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        # Add role column to app_users (migration for RBAC)
        cur.execute("""
            DO $$ BEGIN
                ALTER TABLE rfid_scanner.app_users ADD COLUMN IF NOT EXISTS role TEXT DEFAULT 'user';
            EXCEPTION WHEN duplicate_column THEN NULL;
            END $$
        """)
        # Set admin role for george.ristov and jerneja.jelenc
        cur.execute("""
            UPDATE rfid_scanner.app_users SET role = 'admin'
            WHERE LOWER(email) IN ('george.ristov@lindstromgroup.com', 'jerneja.jelenc@lindstromgroup.com')
              AND (role IS NULL OR role != 'admin')
        """)

        # Add ocr_rfid column if missing (migration for existing DBs)
        cur.execute("""
            DO $$ BEGIN
                ALTER TABLE rfid_scanner.garments ADD COLUMN IF NOT EXISTS ocr_rfid TEXT;
            EXCEPTION WHEN duplicate_column THEN NULL;
            END $$
        """)

        # Add user_id column to scan_log if missing (migration)
        cur.execute("""
            DO $$ BEGIN
                ALTER TABLE rfid_scanner.scan_log ADD COLUMN user_id INTEGER;
            EXCEPTION WHEN duplicate_column THEN NULL;
            END $$
        """)

        # Add status CHECK constraint (with 'manual' for person-centric workflow)
        cur.execute("""
            DO $$ BEGIN
                ALTER TABLE rfid_scanner.garments DROP CONSTRAINT IF EXISTS chk_garments_status;
                ALTER TABLE rfid_scanner.garments ADD CONSTRAINT chk_garments_status
                    CHECK (status IN ('unscanned', 'scanned', 'unknown', 'manual'));
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$
        """)

        # Add person_normalized column for diacritics-insensitive search
        cur.execute("""
            DO $$ BEGIN
                ALTER TABLE rfid_scanner.garments ADD COLUMN IF NOT EXISTS person_normalized TEXT;
            EXCEPTION WHEN duplicate_column THEN NULL;
            END $$
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_person_norm ON rfid_scanner.garments (person_normalized)")

        # Backfill person_normalized for existing records (imported before v8.0.0)
        cur.execute("""
            UPDATE rfid_scanner.garments
            SET person_normalized = LOWER(
                TRANSLATE(person,
                    'ČčŠšŽžĐđÁáÉéÍíÓóÚúÀàÈèÌìÒòÙùÄäËëÏïÖöÜü',
                    'CcSsZzDdAaEeIiOoUuAaEeIiOoUuAaEeIiOoUu'))
            WHERE person IS NOT NULL AND person_normalized IS NULL
        """)

        # Indexes for performance
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_rfid ON rfid_scanner.garments (rfid_code)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_status ON rfid_scanner.garments (status)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_article_num ON rfid_scanner.garments (article_num)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_scan_log_created ON rfid_scanner.scan_log (created_at DESC)")
        # Functional indexes for search queries that use UPPER() / REGEXP_REPLACE()
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_rfid_upper ON rfid_scanner.garments (UPPER(rfid_code))")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_artnum_norm ON rfid_scanner.garments (UPPER(REGEXP_REPLACE(article_num, '[\\s\\-]', '', 'g')))")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rfid_scanner.login_attempts (
                id SERIAL PRIMARY KEY,
                ip_address TEXT NOT NULL,
                attempted_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        cur.execute("CREATE INDEX IF NOT EXISTS idx_login_attempts_ip_time ON rfid_scanner.login_attempts (ip_address, attempted_at DESC)")

        # Composite indexes for common query patterns
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_status_scanned ON rfid_scanner.garments (status, scanned_at DESC) WHERE status = 'scanned'")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_garments_status_unknown ON rfid_scanner.garments (status) WHERE status = 'unknown'")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_scanlog_garment ON rfid_scanner.scan_log (matched_garment_id)")

        # Batch scanning tables (wrapped in DO $$ for multi-worker safety)
        cur.execute("""
            DO $$ BEGIN
                CREATE TABLE IF NOT EXISTS rfid_scanner.batch_jobs (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES rfid_scanner.app_users(id),
                    status TEXT DEFAULT 'uploading',
                    total_images INTEGER DEFAULT 0,
                    processed INTEGER DEFAULT 0,
                    confirmed INTEGER DEFAULT 0,
                    review_needed INTEGER DEFAULT 0,
                    errors INTEGER DEFAULT 0,
                    model TEXT DEFAULT 'gpt-4o',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    completed_at TIMESTAMPTZ
                );
            EXCEPTION WHEN duplicate_table THEN NULL;
                      WHEN unique_violation THEN NULL;
            END $$
        """)

        cur.execute("""
            DO $$ BEGIN
                CREATE TABLE IF NOT EXISTS rfid_scanner.batch_items (
                    id SERIAL PRIMARY KEY,
                    batch_id INTEGER REFERENCES rfid_scanner.batch_jobs(id) ON DELETE CASCADE,
                    filename TEXT,
                    image_path TEXT,
                    status TEXT DEFAULT 'pending',
                    ocr_result JSONB,
                    ocr_confidence INTEGER,
                    ocr_method TEXT,
                    matched_garment_id INTEGER,
                    match_confidence TEXT,
                    person_name TEXT,
                    error_message TEXT,
                    processed_at TIMESTAMPTZ
                );
            EXCEPTION WHEN duplicate_table THEN NULL;
                      WHEN unique_violation THEN NULL;
            END $$
        """)

        cur.execute("CREATE INDEX IF NOT EXISTS idx_batch_items_batch ON rfid_scanner.batch_items(batch_id)")

        conn.commit()
        cur.close()
    finally:
        release_db(conn)


# ============================================================
# ASYNC DB WRAPPERS (run_in_executor for non-blocking routes)
# ============================================================

async def async_db_query(sql, params=None, fetch=True):
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, db_query, sql, params, fetch)


async def async_db_execute(sql, params=None):
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, db_execute, sql, params)


def init_default_user():
    """Create default users from environment variables (DEFAULT_USER_EMAIL, DEFAULT_USER_EMAIL_2, ...)."""
    import os
    i = 1
    while True:
        suffix = "" if i == 1 else f"_{i}"
        email = os.environ.get(f"DEFAULT_USER_EMAIL{suffix}", "")
        password = os.environ.get(f"DEFAULT_USER_PASSWORD{suffix}", "")
        if not email or not password:
            break
        try:
            rows = db_query("SELECT id FROM rfid_scanner.app_users WHERE email = %s", (email,))
            if not rows:
                db_execute(
                    "INSERT INTO rfid_scanner.app_users (email, password_hash) VALUES (%s, %s)",
                    (email, hash_password(password))
                )
                print(f"Default user created: {email}")
        except Exception as e:
            print(f"Default user init warning: {e}")
        i += 1
