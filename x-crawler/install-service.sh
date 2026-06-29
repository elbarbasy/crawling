#!/bin/bash
# Systemd Service Installation Script for X Crawler

set -e

echo "=========================================="
echo "X Crawler Systemd Service Installer"
echo "=========================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (use sudo)"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="/opt/x-crawler"

echo "Installing to: $INSTALL_DIR"
echo ""

# Create xcrawler user
echo "[1/7] Creating xcrawler user..."
if ! id "xcrawler" &>/dev/null; then
    useradd -r -s /bin/false xcrawler
    echo "✓ User created"
else
    echo "✓ User already exists"
fi

# Create installation directory
echo ""
echo "[2/7] Creating installation directory..."
mkdir -p "$INSTALL_DIR"
echo "✓ Directory created"

# Copy files
echo ""
echo "[3/7] Copying application files..."
cp -r "$SCRIPT_DIR"/* "$INSTALL_DIR/"
# Don't copy venv or large directories
rm -rf "$INSTALL_DIR/venv" 2>/dev/null || true
echo "✓ Files copied"

# Set ownership
echo ""
echo "[4/7] Setting permissions..."
chown -R xcrawler:xcrawler "$INSTALL_DIR"
chmod +x "$INSTALL_DIR/main.py"
echo "✓ Permissions set"

# Create virtual environment as xcrawler user
echo ""
echo "[5/7] Creating virtual environment..."
su -s /bin/bash xcrawler -c "cd $INSTALL_DIR && python3 -m venv venv"
echo "✓ Virtual environment created"

# Install dependencies as xcrawler user
echo ""
echo "[6/7] Installing Python dependencies..."
su -s /bin/bash xcrawler -c "cd $INSTALL_DIR && $INSTALL_DIR/venv/bin/pip install --upgrade pip"
su -s /bin/bash xcrawler -c "cd $INSTALL_DIR && $INSTALL_DIR/venv/bin/pip install -r requirements.txt"
echo "✓ Dependencies installed"

# Install Playwright browsers
echo ""
echo "[7/7] Installing Playwright browsers..."
su -s /bin/bash xcrawler -c "$INSTALL_DIR/venv/bin/playwright install chromium"
su -s /bin/bash xcrawler -c "$INSTALL_DIR/venv/bin/playwright install-deps chromium"
echo "✓ Playwright installed"

# Install systemd service
echo ""
echo "Installing systemd service..."
cp "$SCRIPT_DIR/xcrawler.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable xcrawler

echo ""
echo "=========================================="
echo "Service Installation Complete!"
echo "=========================================="
echo ""
echo "Manage the service with:"
echo "  sudo systemctl start xcrawler    # Start service"
echo "  sudo systemctl stop xcrawler     # Stop service"
echo "  sudo systemctl restart xcrawler  # Restart service"
echo "  sudo systemctl status xcrawler   # Check status"
echo ""
echo "View logs with:"
echo "  sudo journalctl -u xcrawler -f"
echo ""
echo "Service will auto-start on boot."
echo ""
