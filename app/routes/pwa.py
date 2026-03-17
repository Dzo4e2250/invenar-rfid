import numpy as np
import cv2
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse

from app.database import db_query
from app.frontend import main_app_html

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    user = getattr(request.state, 'user', {})
    return main_app_html(
        user_email=user.get("email", ""),
        user_role=user.get("role", "user")
    )


@router.get("/manifest.json")
async def pwa_manifest():
    return JSONResponse({
        "name": "RFID Scanner",
        "short_name": "Scanner",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0d1117",
        "theme_color": "#0d1117",
        "orientation": "portrait",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}
        ],
        "shortcuts": [
            {"name": "Skener", "url": "/?tab=scanner", "icons": []},
            {"name": "Excel", "url": "/?tab=excel", "icons": []}
        ],
    })


SW_CODE = """
var CACHE_NAME = 'rfid-scanner-v19';
var urlsToCache = ['/', '/login', '/manifest.json', '/icon-192.png'];

self.addEventListener('install', function(event) {
    event.waitUntil(caches.open(CACHE_NAME).then(function(cache) { return cache.addAll(urlsToCache); }));
});

self.addEventListener('fetch', function(event) {
    if (event.request.method !== 'GET') return;
    if (event.request.url.includes('/events/stream')) return;
    event.respondWith(fetch(event.request).catch(function() { return caches.match(event.request); }));
});

self.addEventListener('activate', function(event) {
    event.waitUntil(caches.keys().then(function(names) {
        return Promise.all(names.filter(function(n) { return n !== CACHE_NAME; }).map(function(n) { return caches.delete(n); }));
    }));
});
"""


@router.get("/sw.js")
async def service_worker():
    return HTMLResponse(
        content=SW_CODE,
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


@router.get("/icon-192.png")
async def pwa_icon():
    img = np.zeros((192, 192, 4), dtype=np.uint8)
    cv2.circle(img, (96, 96), 90, (78, 212, 0, 255), -1)
    cv2.rectangle(img, (55, 50), (137, 142), (30, 30, 26, 255), 3)
    cv2.rectangle(img, (70, 65), (122, 127), (30, 30, 26, 255), 2)
    cv2.ellipse(img, (96, 96), (60, 60), 0, -60, 60, (255, 255, 255, 255), 3)
    cv2.ellipse(img, (96, 96), (75, 75), 0, -50, 50, (255, 255, 255, 200), 2)
    cv2.circle(img, (96, 96), 8, (255, 255, 255, 255), -1)
    success, buffer = cv2.imencode('.png', img)
    if success:
        return HTMLResponse(content=bytes(buffer), media_type="image/png")
    return HTMLResponse(
        content=b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n\xb4\x00\x00\x00\x00IEND\xaeB`\x82',
        media_type="image/png",
    )


@router.get("/health")
async def health_check():
    import time
    health_data = {"status": "healthy", "version": "7.4.0", "timestamp": time.time()}
    try:
        db_query("SELECT 1")
        health_data["database"] = "connected"
    except Exception:
        health_data["status"] = "degraded"
        health_data["database"] = "error"
        return JSONResponse(content=health_data, status_code=503)
    return health_data
