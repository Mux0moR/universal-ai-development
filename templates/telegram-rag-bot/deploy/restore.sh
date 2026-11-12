#!/usr/bin/env bash
# ==============================================================================
# Disaster Recovery / Restore Script for Smart Bot
# Restores SQLite DBs, Vector Cache and Knowledge Base from Backup Archive
# ==============================================================================

set -euo pipefail

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <path_to_backup_archive.tar.gz>" >&2
    exit 1
fi

ARCHIVE_PATH="$1"
APP_DIR="${APP_DIR:-/opt/smart_bot}"
DEPLOY_UID=1000

if [ ! -f "${ARCHIVE_PATH}" ]; then
    echo "[-] Error: Archive file not found: ${ARCHIVE_PATH}" >&2
    exit 1
fi

echo "================================================================="
echo "▶ Starting Smart Bot Disaster Recovery Restoration"
echo "  Archive: ${ARCHIVE_PATH}"
echo "================================================================="

# 1. Verify SHA256 if available
if [ -f "${ARCHIVE_PATH}.sha256" ]; then
    echo "  • Verifying archive SHA256 checksum..."
    (cd "$(dirname "${ARCHIVE_PATH}")" && sha256sum -c "$(basename "${ARCHIVE_PATH}.sha256")")
    echo "[+] Checksum verified."
fi

# 2. Extract to temporary directory
TMP_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

echo "  • Extracting archive contents..."
tar -xzf "${ARCHIVE_PATH}" -C "${TMP_DIR}"

if [ ! -d "${TMP_DIR}/smart_bot_data" ]; then
    echo "[-] Error: Invalid backup archive structure (missing smart_bot_data)" >&2
    exit 1
fi

# 3. Stop running container services gracefully
echo "  • Stopping running services..."
if [ -f "${APP_DIR}/docker-compose.yml" ]; then
    docker compose -f "${APP_DIR}/docker-compose.yml" stop || true
fi

# 4. Restore files
echo "  • Restoring storage and docs..."
mkdir -p "${APP_DIR}/storage" "${APP_DIR}/docs"
cp -rp "${TMP_DIR}/smart_bot_data/storage/." "${APP_DIR}/storage/"
cp -rp "${TMP_DIR}/smart_bot_data/docs/." "${APP_DIR}/docs/"

# 5. Fix permissions for unprivileged container user (UID 1000)
chown -R "${DEPLOY_UID}:${DEPLOY_UID}" "${APP_DIR}/storage" "${APP_DIR}/docs"

# 6. Restart container services
echo "  • Restarting container services..."
if [ -f "${APP_DIR}/docker-compose.yml" ]; then
    docker compose -f "${APP_DIR}/docker-compose.yml" up -d
fi

echo "================================================================="
echo "[✓] Restoration completed successfully!"
echo "    Services restored from: ${ARCHIVE_PATH}"
echo "================================================================="
