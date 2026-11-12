#!/usr/bin/env bash
# ==============================================================================
# VPS Hardening & Initialization Script for Smart Bot
# Target OS: Ubuntu 22.04 LTS / 24.04 LTS, Debian 12
# Standards: Zero-Trust, CIS Benchmark Alignment, Least Privilege
# ==============================================================================

set -euo pipefail

echo "================================================================="
echo "  Smart Bot - Automated Production VPS Hardening & Setup         "
echo "================================================================="

if [ "$(id -u)" -ne 0 ]; then
    echo "[-] Error: This script must be executed as root (or with sudo)." >&2
    exit 1
fi

APP_DIR="/opt/smart_bot"
DEPLOY_USER="deploy"
DEPLOY_UID=1000

echo "▶ Step 1: Updating system packages..."
apt-get update -q
DEBIAN_FRONTEND=noninteractive apt-get upgrade -y -q

echo "▶ Step 2: Installing core dependencies & security utilities..."
DEBIAN_FRONTEND=noninteractive apt-get install -y -q \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    ufw \
    fail2ban \
    unattended-upgrades \
    sqlite3 \
    tar \
    gzip \
    git \
    logrotate

echo "▶ Step 3: Installing official Docker Engine & Docker Compose..."
if ! command -v docker &> /dev/null; then
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc || \
        curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
    chmod a+r /etc/apt/keyrings/docker.asc

    UBUNTU_CODENAME="$(. /etc/os-release && echo "$VERSION_CODENAME")"
    OS_ID="$(. /etc/os-release && echo "$ID")"

    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/${OS_ID} ${UBUNTU_CODENAME} stable" | \
        tee /etc/apt/sources.list.d/docker.list > /dev/null

    apt-get update -q
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q \
        docker-ce \
        docker-ce-cli \
        containerd.io \
        docker-buildx-plugin \
        docker-compose-plugin

    systemctl enable docker
    systemctl start docker
    echo "[+] Docker Engine installed successfully."
else
    echo "[+] Docker Engine already installed."
fi

echo "▶ Step 4: Ensuring deploy user (${DEPLOY_USER}, UID ${DEPLOY_UID})..."
if ! id "${DEPLOY_USER}" &>/dev/null; then
    useradd -u "${DEPLOY_UID}" -m -s /bin/bash "${DEPLOY_USER}"
    usermod -aG docker "${DEPLOY_USER}"
    echo "[+] Created user '${DEPLOY_USER}' with UID ${DEPLOY_UID} and added to 'docker' group."
else
    usermod -aG docker "${DEPLOY_USER}"
    echo "[+] User '${DEPLOY_USER}' exists; ensured membership in 'docker' group."
fi

echo "▶ Step 5: Preparing application directory ${APP_DIR}..."
mkdir -p "${APP_DIR}/docs" "${APP_DIR}/storage" "${APP_DIR}/backups" "${APP_DIR}/deploy"
chown -R "${DEPLOY_UID}:${DEPLOY_UID}" "${APP_DIR}"
chmod 750 "${APP_DIR}"

echo "▶ Step 6: Configuring Zero-Trust UFW Firewall..."
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH comment 'Allow SSH Management'
# Notice: No incoming HTTP/HTTPS ports needed!
# Outbound polling connects to Telegram directly.
# Cloudflare Tunnel connects to Cloudflare Edge via outbound HTTPS.
ufw --force enable
echo "[+] UFW Firewall enabled with Default-Deny-Incoming policy."

echo "▶ Step 7: Configuring Fail2ban SSH jail..."
systemctl enable fail2ban
systemctl start fail2ban
echo "[+] Fail2ban enabled for SSH protection."

echo "▶ Step 8: Configuring unattended security upgrades..."
dpkg-reconfigure -f noninteractive -p low unattended-upgrades || true

echo "================================================================="
echo "[✓] VPS Hardening complete!"
echo "    App Directory: ${APP_DIR}"
echo "    Deploy User:   ${DEPLOY_USER} (UID ${DEPLOY_UID})"
echo "    Firewall:      Default Deny Incoming (SSH allowed only)"
echo "================================================================="
