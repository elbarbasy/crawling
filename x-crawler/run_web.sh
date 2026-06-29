#!/bin/bash
# Script untuk menjalankan Web UI X Crawler

cd "$(dirname "$0")"

echo "==================================="
echo "X Crawler - Web UI Starter"
echo "==================================="
echo ""

# Cek virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies jika belum
echo "Checking dependencies..."
pip install -q -r requirements.txt

# Install playwright browser jika belum
echo "Checking Playwright browser..."
playwright install chromium 2>/dev/null || true

echo ""
echo "==================================="
echo "Starting Web UI Server..."
echo "==================================="
echo ""
echo "Dashboard URL: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run FastAPI server
python -m uvicorn app.web_api:app --host 0.0.0.0 --port 8000 --reload
