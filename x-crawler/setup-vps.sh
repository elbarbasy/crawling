#!/bin/bash
#===============================================================================
# X Crawler - Automated Installation Script for Ubuntu 22.04 VPS
# Script ini akan menginstal semua dependencies dan setup X Crawler
#===============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="${HOME}/x-crawler"
VENV_DIR="${INSTALL_DIR}/venv"
USER_NAME="xcrawler"

echo -e "${BLUE}"
echo "=============================================="
echo "   X Crawler - Automated Installation"
echo "   Ubuntu 22.04 VPS Setup"
echo "=============================================="
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo -e "${YELLOW}Warning: Running as root. Consider creating a dedicated user.${NC}"
fi

#-------------------------------------------------------------------------------
# Step 1: System Update
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[1/8] Updating system packages...${NC}"
sudo apt update -qq
sudo apt upgrade -y -qq
echo -e "${GREEN}✓ System updated${NC}"

#-------------------------------------------------------------------------------
# Step 2: Install System Dependencies
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[2/8] Installing system dependencies...${NC}"
sudo apt install -y -qq \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    git \
    curl \
    wget \
    unzip \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2 \
    screen

echo -e "${GREEN}✓ System dependencies installed${NC}"

#-------------------------------------------------------------------------------
# Step 3: Create Directory Structure
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[3/8] Creating directory structure...${NC}"
mkdir -p "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR"/{data,session,logs,screenshots,data/exports,backups}
echo -e "${GREEN}✓ Directories created${NC}"

#-------------------------------------------------------------------------------
# Step 4: Create Virtual Environment
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[4/8] Setting up Python virtual environment...${NC}"
cd "$INSTALL_DIR"
python3 -m venv venv
source "$VENV_DIR/bin/activate"
pip install --upgrade pip -q
echo -e "${GREEN}✓ Virtual environment created${NC}"

#-------------------------------------------------------------------------------
# Step 5: Install Python Dependencies
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[5/8] Installing Python dependencies...${NC}"
if [ -f "$INSTALL_DIR/requirements.txt" ]; then
    pip install -r requirements.txt -q
    echo -e "${GREEN}✓ Python dependencies installed${NC}"
else
    echo -e "${YELLOW}⚠ requirements.txt not found. Please add it manually.${NC}"
fi

#-------------------------------------------------------------------------------
# Step 6: Install Playwright Browser
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[6/8] Installing Playwright Chromium browser...${NC}"
playwright install chromium
playwright install-deps chromium
echo -e "${GREEN}✓ Playwright browser installed${NC}"

#-------------------------------------------------------------------------------
# Step 7: Create .env File
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[7/8] Creating .env configuration file...${NC}"
cat > "$INSTALL_DIR/.env" << EOF
# X Crawler Configuration
# Generated automatically

# Browser Configuration
BROWSER_HEADLESS=true
BROWSER_TIMEOUT=60000

# Crawler Configuration
CRAWLER_INTERVAL=15
MAX_TWEETS_PER_QUERY=1000
SCROLL_DELAY=1.0
MAX_SCROLLS=50

# Database Configuration
DATABASE_PATH=data/tweets.db

# Logging Configuration
LOG_LEVEL=INFO
LOG_RETENTION_DAYS=7

# Session Configuration
SESSION_DIR=session

# Web UI Configuration
WEB_HOST=0.0.0.0
WEB_PORT=8000
EOF
echo -e "${GREEN}✓ .env file created${NC}"

#-------------------------------------------------------------------------------
# Step 8: Set Permissions
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}[8/8] Setting permissions...${NC}"
chmod +x "$INSTALL_DIR/run_web.sh" 2>/dev/null || true
chmod 755 "$INSTALL_DIR"/{data,session,logs,screenshots}
echo -e "${GREEN}✓ Permissions set${NC}"

#-------------------------------------------------------------------------------
# Create Backup Script
#-------------------------------------------------------------------------------
echo -e "\n${GREEN}Creating backup script...${NC}"
cat > "$INSTALL_DIR/backup.sh" << 'BACKUP_SCRIPT'
#!/bin/bash
BACKUP_DIR="/home/xcrawler/x-crawler/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR
cp /home/xcrawler/x-crawler/data/tweets.db $BACKUP_DIR/tweets_$DATE.db 2>/dev/null || true

# Delete backups older than 7 days
find $BACKUP_DIR -name "tweets_*.db" -mtime +7 -delete 2>/dev/null || true

echo "Backup completed: $DATE"
BACKUP_SCRIPT

chmod +x "$INSTALL_DIR/backup.sh"
echo -e "${GREEN}✓ Backup script created${NC}"

#-------------------------------------------------------------------------------
# Summary
#-------------------------------------------------------------------------------
echo -e "\n${BLUE}"
echo "=============================================="
echo "   Installation Complete! ✅"
echo "=============================================="
echo -e "${NC}"

echo -e "\n${GREEN}Next Steps:${NC}"
echo ""
echo "1. ${YELLOW}Upload Session Cookies:${NC}"
echo "   - Login di komputer lokal: python main.py"
echo "   - Upload session/cookies.json ke VPS"
echo "   - Atau upload via Web UI dashboard"
echo ""
echo "2. ${YELLOW}Start Web UI:${NC}"
echo "   cd $INSTALL_DIR"
echo "   source venv/bin/activate"
echo "   ./run_web.sh"
echo ""
echo "3. ${YELLOW}Access Dashboard:${NC}"
echo "   http://YOUR_VPS_IP:8000"
echo ""
echo "4. ${YELLOW}Setup Systemd Service (Optional):${NC}"
echo "   See TUTORIAL_VPS.md for instructions"
echo ""
echo "5. ${YELLOW}Schedule Backups:${NC}"
echo "   crontab -e"
echo "   Add: 0 2 * * * $INSTALL_DIR/backup.sh"
echo ""

echo -e "${BLUE}=============================================="
echo -e "   Documentation: ${NC}TUTORIAL_VPS.md${BLUE}"
echo -e "   API Docs: ${NC}http://YOUR_VPS_IP:8000/docs${BLUE}"
echo -e "==============================================${NC}"
echo ""

echo -e "${GREEN}Happy Crawling! 🚀${NC}"
