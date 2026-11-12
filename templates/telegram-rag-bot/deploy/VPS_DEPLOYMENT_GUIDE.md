# Production VPS Deployment Guide: Smart Bot
## Zero-Trust Architecture with Docker Compose & Cloudflare Tunnel

This guide provides end-to-end operational instructions for deploying and running **Smart Bot** on an unmanaged Linux VPS (Ubuntu 22.04/24.04 LTS or Debian 12) under enterprise Zero-Trust and DevSecOps standards.

---

## 1. Architectural Overview & Deployment Topologies

Smart Bot supports two production deployment topologies:

```
[ TOPOLOGY A: Zero-Ingress Polling (Recommended Default) ]
┌────────────────────────────────────────────────────────┐
│ VPS (Ubuntu / Debian)                                  │
│  - UFW Firewall: Inbound Denied (All closed except SSH)│
│  - Docker Container: smart_bot_service (UID 1000)      │
│     ├── Egress HTTPS (Outbound) ────────► api.telegram.org
│     └── Egress HTTPS (Outbound) ────────► generativelanguage.googleapis.com
└────────────────────────────────────────────────────────┘

[ TOPOLOGY B: Webhook via Cloudflare Zero-Trust Tunnel ]
┌────────────────────────────────────────────────────────┐
│ VPS (Ubuntu / Debian)                                  │
│  - UFW Firewall: 0 Open Web Ports (Port 80/443 closed!) │
│  - Cloudflare Tunnel (cloudflared):                    │
│     └── Outbound Encrypted Tunnel ──────► Cloudflare Edge (WAF & DDoS)
│                                                ▲
│                                                │ Telegram Webhook POST
│                                                │ https://bot.domain.com/webhook
│                                                ▼
│  - Docker Internal Bridge Network:                     │
│     cloudflared ─── HTTP:8080 ────────► smart_bot_service
└────────────────────────────────────────────────────────┘
```

---

## 2. Server Sizing & Prerequisites

| Requirement | Minimum | Recommended | Notes |
|---|---|---|---|
| **CPU** | 1 vCPU | 2 vCPU | Any modern x86_64 or ARM64 architecture |
| **RAM** | 1 GB | 2 GB - 4 GB | Memory footprint under load is ~180MB RAM |
| **Disk** | 10 GB SSD | 25 GB NVMe | SQLite + vector cache + 14-day rolling backups |
| **OS** | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS | Debian 12 also fully supported |
| **Firewall** | Strict Zero-Trust | Strict Zero-Trust | Default Deny Incoming; OpenSSH key-only |

---

## 3. Step-by-Step Server Provisioning

### Step 3.1: Connect to Clean VPS
```bash
ssh root@<YOUR_VPS_IP>
```

### Step 3.2: Execute Hardening Script
Download or copy [`deploy/setup-vps.sh`](file:///home/ingvar/Antigravity/smart_bot/deploy/setup-vps.sh) to the server and run:

```bash
chmod +x setup-vps.sh
./setup-vps.sh
```

**What this executes automatically:**
- System updates and unattended security upgrades.
- Installs Docker Engine, Docker Compose, fail2ban, and UFW.
- Creates non-privileged service user `deploy` (UID 1000) with Docker privileges.
- Prepares `/opt/smart_bot` application folder with appropriate permissions.
- Enables UFW with **Default Deny Incoming** (only SSH permitted).

---

## 4. Code & Configuration Deployment

### Step 4.1: Transfer Application Code
Switch to user `deploy` and navigate to `/opt/smart_bot`:

```bash
su - deploy
cd /opt/smart_bot
```

Clone the repository or rsync your production files:
```bash
# Option A: Git Clone
git clone https://github.com/<your-org>/smart_bot.git /opt/smart_bot

# Option B: Rsync from local workstation
# rsync -avz --exclude '.git' --exclude 'storage' ./ smart_bot_vps:/opt/smart_bot/
```

### Step 4.2: Configure Production Environment (`.env`)
Create and edit `/opt/smart_bot/.env`:

```bash
cp .env.example .env
nano .env
```

Set the production variables:
```ini
# ==============================================================================
# Smart Bot Production Configuration
# ==============================================================================
BOT_TOKEN=8642020181:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
BOT_MODE=polling

# Knowledge & Multimodal AI
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001

# Administration HQ Group & Master Admins
ADMIN_CHAT_ID=-1004392400504
ADMIN_USER_IDS=1522730105

# Rate Limiting & Storage
RATE_LIMIT_DELAY=1.0
DEBOUNCE_DELAY=1.5
MAX_HISTORY_TURNS=10
DOCS_DIR=docs
STORAGE_DIR=storage
```

---

## 5. Running the Bot: Topology A (Zero-Ingress Polling)

This is the recommended default. It requires zero open firewall ports and is immune to external port scans.

### Start the Service
```bash
cd /opt/smart_bot
docker compose up -d --build
```

### Verify Status and Health
```bash
# Check container status (must show "(healthy)")
docker compose ps

# View live streaming logs
docker compose logs -f smart_bot

# Test startup notification in your Telegram Admin HQ Group!
```

---

## 6. Running the Bot: Topology B (Webhook + Cloudflare Tunnel)

Use this topology if you handle thousands of simultaneous active users or require webhook push delivery.

### Step 6.1: Create Cloudflare Tunnel
1. Log in to **Cloudflare Zero Trust Dashboard** (`dash.teams.cloudflare.com`).
2. Navigate to **Networks** -> **Tunnels** -> **Create a Tunnel**.
3. Choose **Cloudflared**, name it (e.g. `smart-bot-production`), and copy the **Tunnel Token**.
4. In Public Hostnames tab, configure:
   - **Subdomain / Domain**: `bot.yourcompany.com`
   - **Path**: `/webhook`
   - **Service**: `HTTP` -> `smart_bot_service:8080` (or `smart_bot:8080` on Docker network)

### Step 6.2: Update `.env` for Webhook Mode
```ini
BOT_MODE=webhook
WEBHOOK_URL=https://bot.yourcompany.com/webhook
WEBHOOK_PATH=/webhook
WEBHOOK_SECRET=your_32_char_cryptographic_secret_here
WEBAPP_HOST=0.0.0.0
WEBAPP_PORT=8080

# Cloudflare Tunnel Token
CLOUDFLARE_TUNNEL_TOKEN=eyJhIjoi...your_token...
```

### Step 6.3: Launch with Cloudflare Tunnel Profile
```bash
docker compose --profile tunnel up -d --build
```

`cloudflared` starts in a dedicated container, connects to Cloudflare Edge, and securely forwards incoming updates to `smart_bot:8080` without opening any public port on the VPS host.

---

## 7. Systemd Service Integration (Auto-Recovery on Reboot)

To ensure automatic startup on system reboot and crash supervision:

```bash
# As root:
cp /opt/smart_bot/deploy/smart_bot.service /etc/systemd/system/smart_bot.service
systemctl daemon-reload
systemctl enable smart_bot.service
systemctl start smart_bot.service
```

Verify service status:
```bash
systemctl status smart_bot.service
```

---

## 8. Automated Daily Backups & Disaster Recovery

### Step 8.1: Setup Scheduled Backup Cron
Add the backup job to `deploy` user's crontab:

```bash
crontab -e
```

Add the following line (runs daily at 03:00 AM UTC):
```cron
0 3 * * * /opt/smart_bot/deploy/backup.sh >> /opt/smart_bot/backups/backup.log 2>&1
```

### Step 8.2: Disaster Recovery Verification Drill
To test restoration from a backup archive:

```bash
# List available backups
ls -lh /opt/smart_bot/backups/

# Run Disaster Recovery restore
/opt/smart_bot/deploy/restore.sh /opt/smart_bot/backups/smart_bot_backup_YYYYMMDD_HHMMSS.tar.gz
```

---

## 9. Security & Maintenance Checklist

- [x] **Zero Inbound Ports**: Only SSH is open on UFW; Webhook traffic routes via Cloudflare Tunnel.
- [x] **Unprivileged Runtime**: Container runs as non-root `appuser` (UID 1000).
- [x] **Log Rotation**: Docker JSON log driver restricted to max 10MB x 5 files (prevents disk exhaustion).
- [x] **Resource Caps**: CPU capped at 1.0 core, RAM capped at 512MB.
- [x] **Path Traversal Protection**: All `/admin` document uploads sanitized with strict regex.
- [x] **Encrypted Secrets**: Tokens masked in logs and loaded securely from environment variables.
