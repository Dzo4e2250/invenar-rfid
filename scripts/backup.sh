#!/bin/bash
# RFID Scanner - Daily Backup
# Runs via cron daily at 3:00 AM
# Cron: 0 3 * * * /opt/rfid-scanner/scripts/backup.sh

APP_DIR="/opt/rfid-scanner"
BACKUP_DIR="${APP_DIR}/backups"
DB_CONTAINER="supabase-db"
DB_NAME="postgres"
DB_USER="postgres"
SCHEMA="rfid_scanner"
RETENTION_DAYS=30
TIMESTAMP=$(date '+%Y%m%d_%H%M')
LOG="/var/log/rfid-backup.log"

log_msg() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') [$1] $2" >> "$LOG"
}

# Create backup directory
mkdir -p "$BACKUP_DIR"

# 1. Database backup - rfid_scanner schema only
DUMP_FILE="${BACKUP_DIR}/rfid_scanner_${TIMESTAMP}.sql.gz"
if docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" -n "$SCHEMA" --no-owner --no-privileges 2>/dev/null | gzip > "$DUMP_FILE"; then
    DUMP_SIZE=$(stat -c%s "$DUMP_FILE" 2>/dev/null || stat -f%z "$DUMP_FILE" 2>/dev/null || echo 0)
    if [ "$DUMP_SIZE" -gt 100 ]; then
        log_msg "OK" "DB backup created: ${DUMP_FILE} (${DUMP_SIZE} bytes)"
    else
        rm -f "$DUMP_FILE"
        log_msg "ERROR" "DB backup empty or failed"
    fi
else
    rm -f "$DUMP_FILE"
    log_msg "ERROR" "pg_dump failed"
fi

# 2. Backup .env file
ENV_FILE="${APP_DIR}/.env"
if [ -f "$ENV_FILE" ]; then
    cp "$ENV_FILE" "${BACKUP_DIR}/env_${TIMESTAMP}.bak"
    log_msg "OK" ".env backed up"
fi

# 3. Clean old backups (30 days retention)
DELETED=$(find "$BACKUP_DIR" -type f -mtime +${RETENTION_DAYS} -delete -print | wc -l)
if [ "$DELETED" -gt 0 ]; then
    log_msg "OK" "Cleaned ${DELETED} old backup files"
fi

# 4. Report backup directory size
TOTAL_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1)
log_msg "INFO" "Backup dir total: ${TOTAL_SIZE}"

# Rotate log if > 2MB
LOG_SIZE=$(stat -c%s "$LOG" 2>/dev/null || stat -f%z "$LOG" 2>/dev/null || echo 0)
if [ "$LOG_SIZE" -gt 2097152 ]; then
    mv "$LOG" "${LOG}.old"
    log_msg "INFO" "Log rotated"
fi
