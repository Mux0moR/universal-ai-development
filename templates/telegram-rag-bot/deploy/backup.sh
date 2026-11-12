#!/usr/bin/env bash
# ==============================================================================
# Production Backup Script for Smart Bot
# Creates point-in-time consistent backups of SQLite DBs, Vector Store & Docs
# Enforces rolling retention (default: 14 days) and SHA256 checksum integrity
# ==============================================================================

set -euo pipefail

APP_DIR="${APP_DIR:-/opt/smart_bot}"
BACKUP_DIR="${APP_DIR}/backups"
TIMESTAMP="$(date +'%Y%m%d_%H%M%S')"
ARCHIVE_NAME="smart_bot_backup_${TIMESTAMP}.tar.gz"
RETENTION_DAYS=14
TMP_DIR="$(mktemp -d)"

cleanup() {
    rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

mkdir -p "${BACKUP_DIR}"

echo "================================================================="
echo "▶ Starting Smart Bot Backup: ${TIMESTAMP}"
echo "================================================================="

# Create temporary staging directory
STAGING_DIR="${TMP_DIR}/smart_bot_data"
mkdir -p "${STAGING_DIR}/storage" "${STAGING_DIR}/docs"

# 1. Hot-backup SQLite databases using SQLite online backup API
for db in "${APP_DIR}/storage/"*.sqlite3; do
    if [ -f "${db}" ]; then
        db_base="$(basename "${db}")"
        echo "  • Backing up SQLite DB: ${db_base}..."
        sqlite3 "${db}" ".backup '${STAGING_DIR}/storage/${db_base}'"
    fi
done

# 2. Copy vector index and metadata if present
if [ -f "${APP_DIR}/storage/vector_index.json" ]; then
    echo "  • Copying vector index cache..."
    cp -p "${APP_DIR}/storage/vector_index.json" "${STAGING_DIR}/storage/"
fi

# 3. Copy markdown knowledge base
if [ -d "${APP_DIR}/docs" ]; then
    echo "  • Copying Markdown knowledge base articles..."
    cp -rp "${APP_DIR}/docs/." "${STAGING_DIR}/docs/"
fi

# 4. Save metadata manifest
cat <<EOF > "${STAGING_DIR}/backup_manifest.json"
{
  "timestamp": "${TIMESTAMP}",
  "hostname": "$(hostname)",
  "app_dir": "${APP_DIR}",
  "git_commit": "$(git -C "${APP_DIR}" rev-parse HEAD 2>/dev/null || echo 'unknown')"
}
EOF

# 5. Create compressed archive
echo "  • Compressing backup archive..."
tar -czf "${BACKUP_DIR}/${ARCHIVE_NAME}" -C "${TMP_DIR}" smart_bot_data

# 6. Generate SHA256 checksum
sha256sum "${BACKUP_DIR}/${ARCHIVE_NAME}" > "${BACKUP_DIR}/${ARCHIVE_NAME}.sha256"

# 7. Apply retention policy
echo "  • Enforcing ${RETENTION_DAYS}-day retention policy..."
find "${BACKUP_DIR}" -name "smart_bot_backup_*.tar.gz*" -mtime +"${RETENTION_DAYS}" -delete

BACKUP_SIZE="$(du -h "${BACKUP_DIR}/${ARCHIVE_NAME}" | cut -f1)"
echo "[✓] Backup created successfully: ${BACKUP_DIR}/${ARCHIVE_NAME} (${BACKUP_SIZE})"
echo "    Checksum: $(cat "${BACKUP_DIR}/${ARCHIVE_NAME}.sha256")"
echo "================================================================="
