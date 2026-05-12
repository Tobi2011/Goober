# Architecture — Goober Platform

## Philosophy
Privacy-first, fully local. No cloud APIs for inference or search.
All AI runs through Ollama. All search through SearXNG. Data stays on Goober.

## Hardware
| Component | Spec |
|-----------|------|
| Machine | Goober (hostname: goober, user: gooby) |
| GPU | RTX 5060 Ti 16GB VRAM |
| CPU | Ryzen 5 (6 cores) |
| RAM | 32GB DDR4 |
| Storage | 1TB HDD |
| OS | Ubuntu 26.04 LTS |

## Services Map
| Service | Host | Purpose |
|---------|------|---------|
| Ollama | localhost:11434 | Local LLM inference |
| SearXNG | localhost:8888 | Private web search (Docker) |
| Sysadmin | 192.168.x.x:8000 | Server monitoring dashboard |
| Kitchen | 192.168.x.x:8001 | Kitchen assistant app |

## Platform Structure

```
goober-platform/          # Single repo, two isolated apps
├── core/                 # Shared library (installed as local package)
│   ├── config.py         # Typed settings loaded from .env
│   ├── database.py       # Async SQLite via aiosqlite
│   ├── message_bus.py    # Asyncio pub/sub event bus
│   ├── ollama_client.py  # Async Ollama HTTP client
│   └── auth.py           # bcrypt + JWT shared utilities
├── sysadmin/             # Standalone FastAPI app — port 8000
├── kitchen/              # Standalone FastAPI app — port 8001
├── data/                 # SQLite database lives here
├── scripts/              # Healthchecks, setup, backup
└── systemd/              # Service files for both apps
```

## Apps
| App | Port | Auth | Access | Agent Model |
|-----|------|------|--------|-------------|
| sysadmin | 8000 | JWT httpOnly cookie | LAN only | qwen2.5:14b-instruct-q4_K_M |
| kitchen | 8001 | PIN + API key | LAN + optional external | qwen2.5:14b-instruct-q4_K_M |

## Data Flow

```
User Request
     │
     ▼
FastAPI (uvicorn)
     │
     ▼
Middleware Stack
  1. TrustedHostMiddleware  — LAN only enforcement
  2. RateLimitMiddleware    — 100 req/min, 5/min on login
  3. SecurityHeadersMiddleware
  4. AuthMiddleware         — JWT or PIN verification
     │
     ▼
Route Handler
     │
     ▼
Agent (LangGraph loop)
     │
  ┌──┴──┐
  ▼     ▼
Ollama  Tools
(local) (file/system/network)
     │
     ▼
Response
```

## Sysadmin App Internal Structure

```
Monitoring Loops (always running)
  system.py    — CPU, RAM, disk every 30s
  gpu.py       — VRAM, temp, power every 15s
  services.py  — service health every 60s
  network.py   — devices, connections every 60s
  security.py  — CVEs, file integrity every 6h
        │
        ▼
   Message Bus (asyncio pub/sub)
        │
   ┌────┴────┐
   ▼         ▼
SQLite    Sysadmin Agent
(store)   (reacts to events)
        │
        ▼
   Dashboard WebSocket
   (live updates)
```

## Trust Tier System (Sysadmin Agent)
| Tier | Behavior | Examples |
|------|----------|---------|
| 1 | Always auto-execute | Read metrics, read logs |
| 2 | Auto-execute + log | Restart approved services, block IP |
| 3 | Propose, wait for approval | Install packages, modify configs |
| 4 | Hard block always | Delete files, modify SSH config |

## Database
Single SQLite file at data/goober.db shared by both apps.
Key table groups:
- agent_* — action logs, message history, trust ledger, approval queue
- system_* — metrics snapshots, service status, alerts
- network_* — devices, connections, traffic summaries
- security_* — CVE findings, security events, file integrity
- recipe/pantry/shopping/meal — kitchen domain tables

See scripts/init_db.py for full schema.

## Adding a New App
See CONTRIBUTING.md for the full schema and checklist.
New apps get the next available port starting at 8002.
