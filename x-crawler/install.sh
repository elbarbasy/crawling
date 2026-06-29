#!/bin/bash
# X Crawler Installation Script for Ubuntu 22.04

set -e

echo "=========================================="
echo "X (Twitter) Real-Time Crawler Installer"
echo "=========================================="
echo ""

# Check Python version
echo "[1/6] Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.11"

if [[ $(echo "$PYTHON_VERSION $REQUIRED_VERSION" | tr ' ' '\n' | sort -V | head -n1) != "$REQUIRED_VERSION" ]]; then
    echo "Error: Python 3.11+ required. Found: $PYTHON_VERSION"
    exit 1
fi
echo "✓ Python $PYTHON_VERSION detected"

# Create virtual environment
echo ""
echo "[2/6] Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate
echo "✓ Virtual environment created"

# Install Python dependencies
echo ""
echo "[3/6] Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Install Playwright browsers
echo ""
echo "[4/6] Installing Playwright Chromium browser..."
playwright install chromium
echo "✓ Chromium browser installed"

# Install system dependencies for Playwright
echo ""
echo "[5/6] Installing Playwright system dependencies..."
playwright install-deps chromium
echo "✓ System dependencies installed"

# Create directories
echo ""
echo "[6/6] Creating required directories..."
mkdir -p data session logs screenshots data/exports
touch logs/crawler.log
echo "✓ Directories created"

# Copy .env example
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✓ Created .env file from template"
fi

echo ""
echo "=========================================="
echo "Installation Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Run the crawler: python main.py"
echo "3. Select option 1 to login to X"
echo "4. After login, select option 4 to start crawling"
echo ""
echo "For systemd service installation, run:"
echo "  sudo ./install-service.sh"
echo ""
