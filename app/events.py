"""Real-time event bus using PostgreSQL LISTEN/NOTIFY.

Each Uvicorn worker runs a dedicated LISTEN connection in a background thread.
When any worker emits an event via pg_notify(), all workers receive it and push
it to their connected SSE clients.
"""

import asyncio
import json
import logging
import select
import threading
import time

import psycopg2

from app.config import DATABASE_URL

logger = logging.getLogger(__name__)

CHANNEL = "scan_events"

# Connected SSE client queues (per worker process)
_client_queues: set[asyncio.Queue] = set()
_client_lock = threading.Lock()

# Background listener
_listener_thread: threading.Thread | None = None
_listener_conn = None
_listener_running = False
_event_loop = None


def _listen_loop():
    """Background thread: LISTEN on PG channel, dispatch to client queues."""
    global _listener_conn, _listener_running
    while _listener_running:
        try:
            if _listener_conn is None or _listener_conn.closed:
                _listener_conn = psycopg2.connect(DATABASE_URL)
                _listener_conn.autocommit = True
                with _listener_conn.cursor() as cur:
                    cur.execute(f"LISTEN {CHANNEL}")
                logger.info("PG LISTEN connected on channel '%s'", CHANNEL)

            # Wait for notification with 5s timeout (allows clean shutdown)
            if select.select([_listener_conn], [], [], 5.0) != ([], [], []):
                _listener_conn.poll()
                while _listener_conn.notifies:
                    notify = _listener_conn.notifies.pop(0)
                    try:
                        payload = json.loads(notify.payload)
                    except (json.JSONDecodeError, TypeError):
                        continue
                    _dispatch_event(payload)

        except psycopg2.OperationalError as e:
            logger.warning("PG LISTEN connection lost: %s, reconnecting in 3s...", e)
            _listener_conn = None
            time.sleep(3)
        except Exception:
            logger.exception("Error in LISTEN loop")
            time.sleep(1)


def _dispatch_event(payload: dict):
    """Push event to all connected SSE client queues (thread-safe)."""
    with _client_lock:
        dead_queues = []
        for q in _client_queues:
            try:
                if _event_loop and not _event_loop.is_closed():
                    _event_loop.call_soon_threadsafe(q.put_nowait, payload)
            except Exception:
                dead_queues.append(q)
        for q in dead_queues:
            _client_queues.discard(q)


def start_listener(loop: asyncio.AbstractEventLoop):
    """Start the PG LISTEN background thread. Call from app startup."""
    global _listener_thread, _listener_running, _event_loop
    _event_loop = loop
    _listener_running = True
    _listener_thread = threading.Thread(target=_listen_loop, daemon=True, name="pg-listener")
    _listener_thread.start()
    logger.info("Event bus started (PG LISTEN thread)")


def stop_listener():
    """Stop the PG LISTEN background thread. Call from app shutdown."""
    global _listener_running, _listener_conn
    _listener_running = False
    if _listener_thread:
        _listener_thread.join(timeout=5)
    if _listener_conn and not _listener_conn.closed:
        try:
            _listener_conn.close()
        except Exception:
            pass
    logger.info("Event bus stopped")


def register_client() -> asyncio.Queue:
    """Register a new SSE client. Returns an asyncio.Queue to read events from."""
    q = asyncio.Queue(maxsize=50)
    with _client_lock:
        _client_queues.add(q)
    logger.debug("SSE client registered (total: %d)", len(_client_queues))
    return q


def unregister_client(q: asyncio.Queue):
    """Unregister an SSE client."""
    with _client_lock:
        _client_queues.discard(q)
    logger.debug("SSE client unregistered (total: %d)", len(_client_queues))


def emit_event(event_type: str, data: dict = None, user_email: str = None):
    """Emit an event via PG NOTIFY. All workers will receive it."""
    from app.database import db_execute
    payload = {"type": event_type, "ts": time.time()}
    if data:
        payload.update(data)
    if user_email:
        payload["by"] = user_email
    try:
        db_execute("SELECT pg_notify(%s, %s)", (CHANNEL, json.dumps(payload)))
    except Exception:
        logger.warning("Failed to emit event %s", event_type, exc_info=True)


def client_count() -> int:
    """Return number of connected SSE clients."""
    return len(_client_queues)
