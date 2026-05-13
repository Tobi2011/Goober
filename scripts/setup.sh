#!/bin/bash
# Goober Platform — First time setup
# Usage: bash scripts/setup.sh

set -e

BASE="/home/gooby/repos/goober-platform"
VENV="$BASE/venv"

echo "=== Goober Platform Setup ==="
echo ""

# Create venv with Python 3.12
echo "Creating Python virtual environment..."
python3.12 -m venv "$VENV" || python3 -m venv "$VENV"
source "$VENV/bin/activate"

# Upgrade pip
pip install --upgrade pip

# Install core as editable package
echo "Installing core library..."
pip install -e "$BASE"

# Install app dependencies
echo "Installing sysadmin dependencies..."
pip install -r "$BASE/sysadmin/requirements.txt"

echo "Installing kitchen dependencies..."
pip install -r "$BASE/kitchen/requirements.txt"

# Create data directory
mkdir -p "$BASE/data"

# Initialize database
echo "Initializing database..."
python "$BASE/scripts/init_db.py"

# Generate secrets
echo ""
echo "Generating secrets..."
python "$BASE/scripts/generate_secrets.py"

# Install systemd services
echo ""
echo "Installing systemd services..."
sudo cp "$BASE/systemd/goober-sysadmin.service" /etc/systemd/system/
sudo cp "$BASE/systemd/goober-kitchen.service" /etc/systemd/system/
sudo systemctl daemon-reload

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. sudo systemctl enable goober-sysadmin goober-kitchen"
echo "  2. sudo systemctl start goober-sysadmin goober-kitchen"
echo "  3. bash scripts/healthcheck.sh"
