#!/bin/bash
# RFID Scanner - Deploy Script with Rollback
# Usage: ./scripts/deploy.sh

set -e

APP_DIR="/opt/rfid-scanner"
CONTAINER="lindstrom-label-scanner"
HEALTH_URL="http://localhost:6232/health"
TIMEOUT=60

cd "$APP_DIR"

echo "=== RFID Scanner Deploy ==="
echo "$(date '+%Y-%m-%d %H:%M:%S') Starting deploy..."

# 1. Tag current image for rollback
OLD_TAG="lindstrom-scanner:rollback-$(date +%Y%m%d%H%M%S)"
if docker image inspect lindstrom-label-scanner:latest >/dev/null 2>&1; then
    docker tag lindstrom-label-scanner:latest "$OLD_TAG" 2>/dev/null || true
    echo "Saved rollback image: $OLD_TAG"
else
    OLD_TAG=""
    echo "No existing image to save for rollback"
fi

# 2. Build new image
echo "Building new image..."
if ! docker compose build; then
    echo "ERROR: Build failed. No changes made."
    exit 1
fi

# 3. Stop old container and start new one
echo "Restarting container..."
docker compose up -d --timeout 30

# 4. Wait for health check
echo "Waiting for health check..."
ELAPSED=0
STATUS="000"
while [ $ELAPSED -lt $TIMEOUT ]; do
    sleep 2
    ELAPSED=$((ELAPSED + 2))
    STATUS=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "$HEALTH_URL" 2>/dev/null || echo "000")
    if [ "$STATUS" = "200" ]; then
        echo "Health check passed after ${ELAPSED}s"
        break
    fi
    echo "  Waiting... (${ELAPSED}s, HTTP ${STATUS})"
done

if [ "$STATUS" != "200" ]; then
    echo "ERROR: Health check failed after ${TIMEOUT}s!"
    echo "Rolling back..."
    if [ -n "$OLD_TAG" ]; then
        docker compose down
        docker tag "$OLD_TAG" lindstrom-label-scanner:latest
        docker compose up -d
        echo "Rollback complete. Waiting for old version health check..."
        sleep 10
        ROLLBACK_STATUS=$(curl -s -o /dev/null -w "%{http_code}" --max-time 5 "$HEALTH_URL" 2>/dev/null || echo "000")
        if [ "$ROLLBACK_STATUS" = "200" ]; then
            echo "Rollback successful. Old version is healthy."
        else
            echo "WARNING: Rollback version also failing. Check container logs: docker logs $CONTAINER"
        fi
    else
        echo "No rollback image available. Check container logs: docker logs $CONTAINER"
    fi
    exit 1
fi

# 5. Clean up old rollback images (keep last 3)
echo "Cleaning up old images..."
docker images --format "{{.Repository}}:{{.Tag}}" | grep "lindstrom-scanner:rollback-" | sort -r | tail -n +4 | xargs -r docker rmi 2>/dev/null || true
docker image prune -f --filter "dangling=true" 2>/dev/null

echo "=== Deploy successful! ==="
echo "$(date '+%Y-%m-%d %H:%M:%S') Done."
docker ps --filter "name=$CONTAINER" --format "{{.Status}}"
