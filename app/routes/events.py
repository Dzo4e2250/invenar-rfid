"""Server-Sent Events endpoint for real-time updates."""

import asyncio
import json
import logging

from fastapi import APIRouter, Request
from starlette.responses import StreamingResponse

from app.events import register_client, unregister_client, client_count

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/events/stream")
async def event_stream(request: Request):
    """SSE endpoint. Streams real-time scan events to connected clients."""
    queue = register_client()

    async def generate():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=25.0)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    # Send keepalive comment to prevent proxy timeout
                    yield ": keepalive\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            unregister_client(queue)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@router.get("/events/status")
async def event_status():
    """Return number of connected SSE clients."""
    return {"clients": client_count()}
