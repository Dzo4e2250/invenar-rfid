#!/bin/bash
# RFID Scanner - Health Monitor
# Runs via cron every 5 minutes
# Cron: */5 * * * * /opt/rfid-scanner/scripts/monitor.sh

LOG="/var/log/rfid-monitor.log"
HEALTH_URL="http://localhost:6232/health"
CONTAINER="lindstrom-label-scanner"
DISK_THRESHOLD=85
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

log_msg() {
    echo "$TIMESTAMP [$1] $2" >> "$LOG"
}

ALERTS=""

# 1. Check container running
if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}$"; then
    ALERTS="${ALERTS}CRITICAL: Container ${CONTAINER} is not running!\n"
    log_msg "CRITICAL" "Container ${CONTAINER} is not running"
else
    # 2. Check health endpoint
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "$HEALTH_URL" 2>/dev/null)
    if [ "$HTTP_CODE" != "200" ]; then
        ALERTS="${ALERTS}WARNING: Health endpoint returned HTTP ${HTTP_CODE}\n"
        log_msg "WARNING" "Health endpoint returned HTTP ${HTTP_CODE}"
    else
        # Check DB status from health response
        HEALTH_BODY=$(curl -s --max-time 10 "$HEALTH_URL" 2>/dev/null)
        if echo "$HEALTH_BODY" | grep -q '"database":"error"'; then
            ALERTS="${ALERTS}CRITICAL: Database connection error!\n"
            log_msg "CRITICAL" "Database connection error"
        fi
    fi
fi

# 3. Check disk usage
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | tr -d '%')
if [ "$DISK_USAGE" -gt "$DISK_THRESHOLD" ]; then
    ALERTS="${ALERTS}WARNING: Disk usage at ${DISK_USAGE}% (threshold: ${DISK_THRESHOLD}%)\n"
    log_msg "WARNING" "Disk usage at ${DISK_USAGE}%"
fi

# 4. Check Docker disk usage
DOCKER_DISK=$(docker system df --format '{{.Size}}' 2>/dev/null | head -1)
if [ -n "$DOCKER_DISK" ]; then
    log_msg "INFO" "Docker disk: ${DOCKER_DISK}"
fi

# Log OK if no alerts
if [ -z "$ALERTS" ]; then
    log_msg "OK" "All checks passed (disk: ${DISK_USAGE}%)"
fi

# Rotate log if > 5MB
LOG_SIZE=$(stat -f%z "$LOG" 2>/dev/null || stat -c%s "$LOG" 2>/dev/null || echo 0)
if [ "$LOG_SIZE" -gt 5242880 ]; then
    mv "$LOG" "${LOG}.old"
    log_msg "INFO" "Log rotated"
fi
