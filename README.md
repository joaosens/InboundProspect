# Inbound Prospect Engine

Automated, code-driven social proof generation and publishing engine designed to convert operational SaaS metrics into marketing assets. The system queries live production databases via an SSH tunnel, synthesizes structured marketing copy using Google Gemini, renders deterministic visual assets through headless Chromium (Playwright) using HTML5/Tailwind CSS templates, and publishes directly to Instagram via the Meta Graph API.

## Overview

* **Problem Solved:** Bridges the gap between product performance and marketing without manual intervention or third-party graphic editing tools, establishing an automated inbound funnel powered by verified operational proof.
* **Design Principle (Gargalo Zero):** Offloads browser automation and image rendering workloads entirely to local client hardware, ensuring zero compute and memory degradation on production VPS nodes.
* **Fault Isolation:** Features deterministic local fallbacks across database extraction, copy generation, and browser rendering to maintain cron execution safety during upstream failures.

## Tech Stack

* **Runtime & Orchestration:** Python 3.10+, Playwright Headless Chromium, Pydantic V2 / Pydantic-Settings
* **Data Layer:** PostgreSQL (Read-Only via psycopg2 / SSH Local Tunneling)
* **Generative Layer:** Google Gemini API (Structured JSON extraction over HTTP/REST)
* **Asset Engine:** Jinja2 Template Compiler, Tailwind CSS (Design-as-Code), Playwright Viewport Capture
* **Publishing Client:** Meta Graph API v22.0 (Two-phase container creation and async publishing protocol)

## Architecture & Pipeline Flow

```
[PostgreSQL Replica] 
       │ (SSH Tunnel / Read-Only)
       ▼
[src/database.py]  ──────► ProductionMetric (Normalized DTO)
       │
       ▼
[src/copywriter.py] ────► Gemini REST API (Structured JSON Context)
       │
       ▼
[src/renderer.py]   ────► Jinja2 Template + Playwright Chromium Engine
       │                   ├─ Feed (1080x1080 PNG)
       │                   └─ Story (1080x1920 PNG)
       ▼
[src/instagram_client.py] ─► Meta Graph API (/media -> /media_publish)
```

### Core Modules

* `src/config.py`: Strict environment variable validation using Pydantic Settings and unified logging.
* `src/database.py`: Executes read-only queries against `inbound_daily_metrics` with deterministic fallback fixtures.
* `src/copywriter.py`: Formats prompts, enforces JSON output validation from the LLM, and produces unified captions, hashtags, and template contexts.
* `src/renderer.py`: Dynamically binds template parameters into Jinja2/Tailwind components and executes pixel-perfect PNG captures using Playwright headless instances.
* `src/instagram_client.py`: Implements Meta's two-step publishing cycle (`POST /media` container initiation followed by `POST /media_publish`).

## Setup & Local Execution

### 1. Prerequisites

* Python 3.10+
* Playwright system dependencies
* Active SSH Tunnel to production database (if querying live data):
  ```bash
  ssh -N -L 5432:localhost:5432 user@vps-host
  ```

### 2. Environment Configuration

Create a `.env` file based on the required schema:

```env
ENV=development
DEBUG=true

# Database Bridge
DB_HOST=127.0.0.1
DB_PORT=5432
DB_USER=postgres_readonly
DB_PASSWORD=your_secure_password
DB_NAME=saas_metrics

# AI Integration
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-1.5-flash

# Meta Graph API
IG_ACCOUNT_ID=your_instagram_business_account_id
FB_PAGE_ACCESS_TOKEN=your_long_lived_page_token
PUBLIC_IMAGE_BASE_URL=https://assets.yourdomain.com/social
```

### 3. Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 4. CLI Execution

Run in dry-run mode (generates assets without hitting the Meta Graph API endpoint):
```bash
python main.py --format both --dry-run
```

Run standard production pipeline:
```bash
python main.py --format feed --limit 1
```

### 5. Test Suite

Run automated unit and integration tests:
```bash
pytest tests/
```