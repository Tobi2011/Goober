#!/bin/bash
# scripts/healthcheck.sh
# Live health check for all goober-platform services
# Usage: bash scripts/healthcheck.sh

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

check() {
    local name=$1
    local url=$2
    local response
    response=$(curl -s -o /dev/null -w "%{http_code}" --max-time 3 "$url" 2>/dev/null)
    if [ "$response" = "200" ]; then
        echo -e "  ${GREEN}✓${NC} $name"
    else
        echo -e "  ${RED}✗${NC} $name — HTTP $response ($url)"
    fi
}

check_port() {
    local name=$1
    local port=$2
    if ss -tlnp 2>/dev/null | grep -q ":$port "; then
        echo -e "  ${GREEN}✓${NC} $name — port $port open"
    else
        echo -e "  ${RED}✗${NC} $name — port $port not listening"
    fi
}

check_service() {
    local name=$1
    local service=$2
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} $name (systemd)"
    elif systemctl --user is-active --quiet "$service" 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} $name (systemd user)"
    else
        echo -e "  ${YELLOW}?${NC} $name — not found or stopped"
    fi
}

check_process() {
    local name=$1
    local pattern=$2
    if pgrep -f "$pattern" > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓${NC} $name — running"
    else
        echo -e "  ${RED}✗${NC} $name — not running"
    fi
}

echo ""
echo -e "${BLUE}=== Goober Platform Health Check ===${NC}"
echo -e "$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

echo -e "${BLUE}--- Infrastructure ---${NC}"
check_service "Ollama" "ollama"
check "Ollama API" "http://localhost:11434/api/tags"
check_service "Docker" "docker"
check "SearXNG" "http://localhost:8888/"
check_service "fail2ban" "fail2ban"

echo ""
echo -e "${BLUE}--- Apps ---${NC}"
check_port "Sysadmin Dashboard" "8000"
check "Sysadmin Health" "http://localhost:8000/health"
check_port "Kitchen App" "8001"
check "Kitchen Health" "http://localhost:8001/health"

echo ""
echo -e "${BLUE}--- System ---${NC}"
# Disk usage
DISK=$(df -h / | awk 'NR==2 {print $3" used of "$2" ("$5" full)"}')
DISK_PCT=$(df / | awk 'NR==2 {print $5}' | tr -d '%')
if [ "$DISK_PCT" -gt 85 ]; then
    echo -e "  ${RED}!${NC} Disk: $DISK"
elif [ "$DISK_PCT" -gt 70 ]; then
    echo -e "  ${YELLOW}!${NC} Disk: $DISK"
else
    echo -e "  ${GREEN}✓${NC} Disk: $DISK"
fi

# RAM usage
RAM=$(free -h | awk 'NR==2 {print $3" used of "$2}')
echo -e "  ${GREEN}✓${NC} RAM: $RAM"

# GPU if nvidia-smi available
if command -v nvidia-smi &> /dev/null; then
    GPU=$(nvidia-smi --query-gpu=memory.used,memory.total,temperature.gpu \
        --format=csv,noheader,nounits 2>/dev/null | \
        awk -F',' '{printf "%.1fGB / %.1fGB VRAM, %s°C", $1/1024, $2/1024, $3}')
    echo -e "  ${GREEN}✓${NC} GPU: $GPU"
fi

# Uptime
echo -e "  ${GREEN}✓${NC} Uptime:$(uptime -p)"

echo ""
echo -e "${BLUE}--- Ollama Models ---${NC}"
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    MODELS=$(curl -s http://localhost:11434/api/tags | \
        python3 -c "import sys,json; \
        models=json.load(sys.stdin).get('models',[]); \
        [print(f\"  - {m['name']} ({m['size']//1024//1024//1024}GB)\") \
        for m in models]" 2>/dev/null)
    echo "$MODELS"
else
    echo -e "  ${RED}✗${NC} Cannot reach Ollama"
fi

echo ""
