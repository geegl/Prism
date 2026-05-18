<p align="center">
  <img src="assets/brand/logo-lockup.png" alt="Prism" width="320">
</p>

<p align="center">
  <b>你的 AI 信息哨兵。</b><br>
  <i>Prism 将信息海洋分解为多维洞察 — 语义匹配、质量评分、每日摘要，全部自托管。</i>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="License: Apache-2.0"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white" alt="Python 3.12"></a>
  <a href="Dockerfile"><img src="https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#vps-部署">VPS 部署</a> ·
  <a href="#架构">架构</a>
</p>

---

**Prism** 是一个**自托管的 AI 信息哨兵**，基于 Reverse RAG 构建。定义你关心的内容 — _"监控美联储政策对新兴市场货币的影响"_ — Prism 持续扫描 RSS、精选 AI 信源和社交媒体，按语义（而非关键词）匹配文章，进行五维质量评分，并按你的分析视角推送每日摘要。

## 为什么选择 Prism

- **语义匹配，不是关键词。** 你的意图是一个向量，不是 `OR` 列表。*"EM 蔓延"* 能匹配到 *"土耳其里拉暴跌，美联储再加息"*，零共同词汇。
- **多维质量评分。** 每篇匹配文章按新颖度、影响力、实用性、可信度、时效性打分，低质量噪声自动过滤。
- **AIHOT 精选信源。** 168 个经过精选的 AI 信息源（T1 一手信源 → T1.5 社交 → T2 聚合），加上 53 个内置信源。
- **每日报告仪表盘。** 所有 intent 的今日匹配汇总在一个页面，按主题分组展示。
- **原生双语支持。** BGE-M3 embedding 原生处理中英混合内容。Bloomberg、Reuters、财联社、华尔街见闻、36氪 — 全部直接匹配。
- **每个 intent 独立分析师视角。** 同一篇文章在 *"宏观资产配置"* 下输出跨资产轮动信号，在*"短期大宗商品"* 下输出供需拐点分析。
- **免费 embedding，每份摘要不到一毛钱。** 默认 embedder（SiliconFlow BGE-M3）免费。默认 LLM（DeepSeek-V4-Flash）每份摘要约 ¥0.07。
- **数据主权归你。** 意图和匹配历史存在本地 Qdrant，第三方看不到。
- **Agent 友好。** REST API + Agent Skills + 同步 fire 端点，可接入任何编排器。

## Reverse RAG 原理

经典 RAG：用户输入查询 → 应用检索匹配文档 → LLM 回答。

**Reverse RAG（Prism）：** 用户定义意图 → Prism 嵌入一次 → 每篇新文章与所有意图向量匹配 → 匹配项被评分、总结、推送。

查询变成了一等公民：可以命名、编辑、调度、版本化。检索变成了长运行任务，而不是请求-响应循环。

## 功能一览

| 组件 | 说明 |
| --- | --- |
| **语义匹配器** | BGE-M3 向量搜索 + Qdrant int8 量化 |
| **质量评分器** | 五维 LLM 评分（新颖度/影响力/实用性/可信度/时效性），权重可配置 |
| **AIHOT 集成** | 168 个精选 AI 信源，三级分类 |
| **每日报告** | Dashboard 日报 tab，按 intent 分组展示今日匹配 |
| **摘要管道** | Jinja2 模板 + LLM 总结 + 水位填充 |
| **邮件推送** | SMTP 多部分邮件，支持时区和评分徽章 |
| **监控仪表盘** | 信源健康、Embedder 统计、容器指标、文章浏览、实时日志 |
| **运行时设置** | 在浏览器中编辑 `.env`，自动重启受影响容器 |

**53 个预置信源**（RSS / NewsAPI / Twitter，中英双语）+ **3 个 AIHOT 源**（精选、全量、日报）。

## 快速开始

需要 Docker + Docker Compose。

```bash
git clone https://github.com/geegl/Prism.git
cd Prism
cp .env.example .env
# 编辑 .env：设置 EMBEDDER_API_KEY（免费 key：https://siliconflow.cn）
docker compose up --build

# 1-2 分钟后在另一个 shell：
curl -i http://localhost:8000/health         # embedder 探针完成后返回 200
open http://localhost:8000/dashboard          # 打开 Web UI
```

创建第一个 intent：

```bash
curl -X POST http://localhost:8000/intents \
  -H "Content-Type: application/json" \
  -d '{
    "name": "ai-industry",
    "text": "AI 产业动态、大模型发布、融资新闻",
    "timezone": "Asia/Shanghai",
    "schedule": {"mode": "cron", "preset": "daily", "hour": 9, "minute": 0},
    "channels": [{"type": "email", "to": ["you@example.com"]}]
  }'
```

## VPS 部署

将 Prism 部署到任何 Linux VPS，几分钟搞定。

### 前置条件

- Linux VPS（推荐 Ubuntu 22.04+），**最低 4 GB 内存**
- 域名（可选但推荐）
- Docker + Docker Compose

### 1. 安装 Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# 退出重新登录使用户组生效
```

### 2. 克隆并配置

```bash
git clone https://github.com/geegl/Prism.git ~/Prism
cd ~/Prism
cp .env.example .env

# 设置 SiliconFlow API key（免费注册：https://siliconflow.cn）
sed -i 's|^EMBEDDER_API_KEY=.*|EMBEDDER_API_KEY=sk-你的key|' .env
sed -i 's|^LLM_API_KEY=.*|LLM_API_KEY=sk-你的key|' .env

# 设置时区
sed -i 's|^DISPLAY_TIMEZONE=.*|DISPLAY_TIMEZONE=Asia/Shanghai|' .env
```

### 3. 安全加固

公网部署**必须**设置 dashboard token 并绑定 localhost：

```bash
TOKEN=$(openssl rand -hex 16)
echo "你的 Dashboard Token: $TOKEN"
sed -i "s|^DASHBOARD_TOKEN=.*|DASHBOARD_TOKEN=$TOKEN|" .env
echo 'SEMBR_BIND_ADDR=127.0.0.1' >> .env
```

### 4. 启动

```bash
docker compose up -d
# 等待约 60 秒
curl -s http://localhost:8000/health
```

### 5. 配置反向代理

**方案 A：Nginx + Let's Encrypt**

```bash
sudo apt install -y nginx certbot python3-certbot-nginx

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
        proxy_buffering off;
        proxy_read_timeout 86400s;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/prism /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d your-domain.com
```

**方案 B：Caddy（更简单，自动 HTTPS）**

```bash
sudo apt install -y caddy
cat > /etc/caddy/Caddyfile << 'EOF'
your-domain.com {
    reverse_proxy localhost:8000
}
EOF
sudo systemctl restart caddy
```

**方案 C：Cloudflare Tunnel（免费，无需域名）**

```bash
cloudflared tunnel --url http://127.0.0.1:8000
```

### 6. 开机自启

```bash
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
```

## 技术栈

Python 3.12 · FastAPI 0.115 · Pydantic v2 · APScheduler 3.11 · aiosqlite (WAL) · Qdrant 1.17 · BGE-M3 · DeepSeek-V4-Flash · Apache-2.0

**4 GB 内存**即可流畅运行 — 实测三个容器空闲时约占 1.5 GB。

## 开源协议

Apache-2.0。基于 [sembr](https://github.com/Peakstone-Labs/sembr)（Peakstone Labs）构建，集成了 AIHOT 信源、质量评分和每日报告功能。
