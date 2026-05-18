<p align="center">
  <img src="assets/brand/logo-lockup.png" alt="Prism" width="320">
</p>

<p align="center">
  <b>Your AI-powered intelligence sentinel.</b><br>
  <i>Prism splits the information ocean into multi-dimensional insights — semantic matching, quality scoring, and daily digests, all self-hosted.</i>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="License: Apache-2.0"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white" alt="Python 3.12"></a>
  <a href="Dockerfile"><img src="https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker"></a>
</p>

<p align="center">
  <a href="README.zh-CN.md">中文</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#vps-deployment">VPS Deployment</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="https://github.com/geegl/Prism/discussions">Discussions</a>
</p>

---

**Prism** is a **self-hosted AI intelligence sentinel** built on Reverse RAG. Define what you care about once — _"monitor Fed policy impact on emerging-market currencies"_ — and Prism continuously scans RSS feeds, curated AI news sources, and social streams, matches articles by meaning (not keywords), scores them on 5 quality dimensions, and delivers analyst-shaped daily digests on your terms.

## Why Prism

- **Semantic, not keyword.** Your intent is an embedding, not an `OR`-list. *"EM currency contagion"* matches *"Turkish lira plunges as Fed eyes another hike"* with zero shared words.
- **Multi-dimensional quality scoring.** Every matched article is rated on novelty, impact, practicality, credibility, and timeliness — low-quality noise gets filtered automatically before it reaches your digest.
- **AIHOT curated sources.** 168 pre-curated AI information sources with tiered classification (T1 primary → T1.5 social → T2 aggregators), integrated as a premium feed. Plus 53 built-in sources across RSS / NewsAPI / Twitter.
- **Daily report dashboard.** A unified daily view across all your intents — see everything that matched today in one page, grouped by topic.
- **Bilingual out of the box.** BGE-M3 embeddings handle Chinese + English mixed content natively. Bloomberg, Reuters, 财联社, 华尔街见闻, 36氪 — all match against your intents.
- **Per-intent analyst lens.** Each intent binds its own system + instruction prompt template. The same article under *"macro asset allocator"* outputs cross-asset signals; under *"short-term commodity desk"* outputs supply-demand pivots.
- **Free embeddings, pennies per digest.** Default embedder (BGE-M3 on SiliconFlow) is free. Default LLM (DeepSeek-V4-Flash) costs ~$0.01 per digest. Swap to OpenAI / Ollama / mlx-lm any time.
- **Data sovereignty.** Your intents and match history live in local Qdrant. No third party sees them.
- **Agent-friendly.** REST API, Agent Skills bundle, and a synchronous fire endpoint for orchestrators.

## How "Reverse RAG" works

Classic RAG: user types a query → app retrieves matching documents → LLM answers.

**Reverse RAG (Prism):** user defines an intent → Prism embeds it once → every new article runs against every standing intent vector → matches get scored, summarized, and pushed.

The flip is small but its implications are big. Queries become first-class entities you can name, edit, schedule, and version. Retrieval becomes a long-running job, not a request-response round-trip.

## What's in the box

| Component | Description |
| --- | --- |
| **Semantic Matcher** | BGE-M3 vector search via Qdrant with int8 quantization |
| **Quality Scorer** | 5-dimension LLM scoring (novelty / impact / practicality / credibility / timeliness) with configurable weights |
| **AIHOT Integration** | 168 curated AI sources via RSS, with tiered classification |
| **Daily Report** | Dashboard tab showing all today's matches grouped by intent |
| **Summary Pipeline** | Jinja2 prompt templates + LLM summarization with water-fill budget |
| **Email Delivery** | SMTP multipart/related with per-intent timezone and score badges |
| **Monitoring Dashboard** | Feed health, embedder stats, container metrics, article browser, live logs |
| **Runtime Settings** | Edit `.env` from the browser, affected containers restart in place |

**53 pre-loaded sources** across RSS / NewsAPI / Twitter (EN + CN), plus **3 AIHOT feeds** (curated, full-stream, daily digest).

## Quickstart

Requires Docker + Docker Compose.

```bash
git clone https://github.com/geegl/Prism.git
cd Prism
cp .env.example .env
# Edit .env: set EMBEDDER_API_KEY (free key at https://siliconflow.cn)
docker compose up --build

# In another shell, 1-2 minutes later:
curl -i http://localhost:8000/health         # 200 once embedder probe completes
open http://localhost:8000/dashboard          # web UI
```

Create your first intent:

```bash
curl -X POST http://localhost:8000/intents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "fed-emerging-markets",
    "text": "Fed policy impact on emerging-market currencies and capital flows",
    "timezone": "America/New_York",
    "schedule": {"mode": "cron", "preset": "daily", "hour": 8, "minute": 0},
    "channels": [{"type": "email", "to": ["you@example.com"]}]
  }'
```

## VPS Deployment

Deploy Prism to any Linux VPS in minutes.

### Prerequisites

- A Linux VPS (Ubuntu 22.04+ recommended) with **4 GB RAM** minimum
- A domain name (optional but recommended)
- Docker + Docker Compose installed

### 1. Install Docker (if not already installed)

```bash
# Ubuntu / Debian
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Log out and back in for group change to take effect
```

### 2. Clone and configure

```bash
git clone https://github.com/geegl/Prism.git ~/Prism
cd ~/Prism
cp .env.example .env

# Set your SiliconFlow API key (free at https://siliconflow.cn)
sed -i 's|^EMBEDDER_API_KEY=.*|EMBEDDER_API_KEY=sk-your-key-here|' .env
sed -i 's|^LLM_API_KEY=.*|LLM_API_KEY=sk-your-key-here|' .env

# Set your timezone
sed -i 's|^DISPLAY_TIMEZONE=.*|DISPLAY_TIMEZONE=Asia/Shanghai|' .env
```

### 3. Security hardening

For public-facing deployments, **always** set a dashboard token and bind to localhost:

```bash
# Generate a random token
TOKEN=$(openssl rand -hex 16)
echo "Your dashboard token: $TOKEN"
sed -i "s|^DASHBOARD_TOKEN=.*|DASHBOARD_TOKEN=$TOKEN|" .env

# Bind to localhost only (reverse proxy will handle external access)
echo 'SEMBR_BIND_ADDR=127.0.0.1' >> .env
```

### 4. Start the stack

```bash
docker compose up -d
# Wait ~60 seconds for the embedder probe to complete
curl -s http://localhost:8000/health
```

### 5. Set up reverse proxy (recommended)

**Option A: Nginx + Let's Encrypt**

```bash
sudo apt install -y nginx certbot python3-certbot-nginx

# Create nginx config
cat > /etc/nginx/sites-available/prism << 'EOF'
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # SSE support for live logs
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 86400s;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/prism /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# Get TLS certificate
sudo certbot --nginx -d your-domain.com
```

**Option B: Caddy (simpler)**

```bash
# Install Caddy
sudo apt install -y caddy

# Caddyfile
cat > /etc/caddy/Caddyfile << 'EOF'
your-domain.com {
    reverse_proxy localhost:8000
}
EOF

sudo systemctl restart caddy
# TLS is automatic with Caddy
```

**Option C: Cloudflare Tunnel (free, no domain needed)**

```bash
# Install cloudflared
curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg | sudo tee /usr/share/keyrings/cloudflare-main.gpg
echo 'deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main' | sudo tee /etc/apt/sources.list.d/cloudflared.list
sudo apt update && sudo apt install cloudflared

# Quick tunnel (temporary URL)
cloudflared tunnel --url http://127.0.0.1:8000

# Or create a named tunnel for persistence
cloudflared tunnel login
cloudflared tunnel create prism
cloudflared tunnel route dns prism your-domain.com
```

### 6. Auto-start on boot

```bash
# Create a systemd service
cat > /etc/systemd/system/prism.service << 'EOF'
[Unit]
Description=Prism Intelligence Sentinel
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/root/Prism
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable prism
sudo systemctl start prism
```

### 7. Verify

```bash
# Health check
curl -s https://your-domain.com/health

# Create an intent via API
curl -X POST https://your-domain.com/intents \
  -H "Content-Type: application/json" \
  -H "X-Dashboard-Token: your-token" \
  -d '{"name":"test","text":"AI industry news","timezone":"Asia/Shanghai","schedule":{"mode":"cron","preset":"daily","hour":9,"minute":0}}'
```

## Configuration

`pydantic-settings` with a four-level precedence chain (highest wins):

1. Shell env vars
2. `.env` file (project root)
3. `sembr.yaml` (project root)
4. Built-in defaults

| Variable | Required | Default | Notes |
| --- | --- | --- | --- |
| `EMBEDDER_API_KEY` | **yes** | — | SiliconFlow (free) or any OpenAI-compatible endpoint |
| `LLM_API_KEY` | **yes** | — | Usually same as EMBEDDER_API_KEY |
| `DISPLAY_TIMEZONE` | no | `Asia/Shanghai` | IANA timezone for digest rendering |
| `DASHBOARD_TOKEN` | **if public** | empty | Must set when exposing beyond localhost |
| `SEMBR_BIND_ADDR` | no | `0.0.0.0` | Set `127.0.0.1` for reverse-proxy setups |
| `SEMBR_HOST_PORT` | no | `8000` | Override if port 8000 is in use |
| `SCORER_ENABLED` | no | `true` | Enable/disable quality scoring |
| `SCORER_MIN_SCORE` | no | `3.5` | Minimum quality score threshold (1-10) |

## Tech Stack

Python 3.12 · FastAPI 0.115 · Pydantic v2 · APScheduler 3.11 · aiosqlite (WAL) · Qdrant 1.17 · httpx · BGE-M3 · DeepSeek-V4-Flash · Apache-2.0

Runs comfortably on **4 GB RAM** — measured baseline is ~1.5 GB across the three containers at the default 56-source workload.

## License

Apache-2.0. Built on [sembr](https://github.com/Peakstone-Labs/sembr) by Peakstone Labs, with AIHOT integration, quality scoring, and daily reports.
