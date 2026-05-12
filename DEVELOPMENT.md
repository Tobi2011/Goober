# Development — Goober Platform

## Prerequisites
- Ubuntu 26.04 LTS
- Python 3.12+
- Ollama running at http://localhost:11434
- SearXNG running at http://localhost:8888
- Git configured with SSH key for GitHub

## First Time Setup

```bash
# Clone the repo
git clone git@github.com:yourusername/goober-platform.git
cd goober-platform

# Run setup script
bash scripts/setup.sh
```

The setup script handles:
1. Creating Python venv
2. Installing core as editable package
3. Installing app dependencies
4. Creating data/ directory
5. Initializing SQLite database
6. Generating .env with secure secrets
7. Installing systemd service files

## Manual Setup (if setup.sh fails)

```bash
# Create venv with Python 3.12
python3.12 -m venv venv
source venv/bin/activate

# Install core as editable package
pip install -e .

# Install app dependencies
pip install -r sysadmin/requirements.txt
pip install -r kitchen/requirements.txt

# Create data directory
mkdir -p data

# Initialize database
python scripts/init_db.py

# Generate secrets
python scripts/generate_secrets.py
```

## Running Apps

```bash
# Sysadmin dashboard
cd sysadmin
python main.py

# Kitchen app (separate terminal)
cd kitchen
python main.py
```

## Checking Everything Works

```bash
bash scripts/healthcheck.sh
```

## Service Management

```bash
# Start services
sudo systemctl start goober-sysadmin
sudo systemctl start goober-kitchen

# Stop services
sudo systemctl stop goober-sysadmin
sudo systemctl stop goober-kitchen

# View logs
journalctl -u goober-sysadmin -f
journalctl -u goober-kitchen -f

# Enable on boot
sudo systemctl enable goober-sysadmin
sudo systemctl enable goober-kitchen
```

## Environment Variables
Copy .env.example to .env and fill in values:

```bash
cp .env.example .env
python scripts/generate_secrets.py  # auto-fills secrets
```

Never commit .env — it's in .gitignore.

## Database

```bash
# View database
sqlite3 data/goober.db

# List tables
.tables

# Backup manually
sqlite3 data/goober.db ".backup data/goober-backup.db"
```

## Common Issues

**Ollama not connecting**
```bash
curl http://localhost:11434/api/tags
sudo systemctl status ollama
```

**Port already in use**
```bash
ss -tlnp | grep 8000
kill -9 $(lsof -t -i:8000)
```

**Database locked**
```bash
# Enable WAL mode
sqlite3 data/goober.db "PRAGMA journal_mode=WAL;"
```

**Permission denied on workspace files**
```bash
chmod 644 kitchen/workspace/*.md
```
