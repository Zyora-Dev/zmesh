#!/bin/bash
# ZMESH Connector - Linux Launcher
# Make executable: chmod +x "Start ZMESH Connector.sh"
# Then run: ./Start\ ZMESH\ Connector.sh

cd "$(dirname "$0")"

echo "╔═══════════════════════════════════════════╗"
echo "║         ZMESH Connector Agent             ║"
echo "╚═══════════════════════════════════════════╝"
echo ""

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.10 or later."
    echo "   Ubuntu/Debian: sudo apt install python3 python3-venv python3-pip"
    echo "   Fedora: sudo dnf install python3"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "✓ Found Python $PYTHON_VERSION"

# Check/create virtual environment
if [ ! -d ".venv" ]; then
    echo "→ Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate venv
source .venv/bin/activate

# Install dependencies
if [ ! -f ".venv/.installed" ]; then
    echo "→ Installing dependencies..."
    pip install -q httpx pystray pillow
    touch .venv/.installed
fi

echo "✓ Dependencies installed"
echo ""

# Check for API key
if [ -z "$ZMESH_API_KEY" ] && [ ! -f "config.json" ]; then
    echo "⚠️  No API key found!"
    echo ""
    echo "Please enter your API key from the ZMESH dashboard:"
    read -p "> " API_KEY
    
    if [ ! -z "$API_KEY" ]; then
        export ZMESH_API_KEY="$API_KEY"
        echo "export ZMESH_API_KEY=\"$API_KEY\"" > .env
        echo "✓ API key saved"
    fi
fi

# Load saved env if exists
[ -f ".env" ] && source .env

echo ""
echo "Starting ZMESH Connector..."
echo "─────────────────────────────────────────────"
echo ""

# Run the agent
python3 main.py
