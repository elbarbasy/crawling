# 📚 Tutorial Lengkap: Instalasi X Crawler di VPS Ubuntu 22.04

Panduan langkah demi langkah untuk menginstal dan menjalankan X Crawler di VPS dari awal.

---

## 🎯 Prerequisites

- VPS dengan Ubuntu 22.04 (minimal 2GB RAM, 2 CPU cores)
- Akses root atau sudo user
- Koneksi internet stabil
- Akun X (Twitter) aktif

---

## 📋 Daftar Isi

1. [Persiapan Sistem](#1-persiapan-sistem)
2. [Instalasi Dependencies](#2-instalasi-dependencies)
3. [Setup Project](#3-setup-project)
4. [Instalasi Playwright](#4-instalasi-playwright)
5. [Konfigurasi Environment](#5-konfigurasi-environment)
6. [Login dan Session](#6-login-dan-session)
7. [Menjalankan Web UI](#7-menjalankan-web-ui)
8. [Setup Systemd Service](#8-setup-systemd-service)
9. [Monitoring dan Maintenance](#9-monitoring-dan-maintenance)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Persiapan Sistem

### 1.1 Update Sistem

```bash
sudo apt update && sudo apt upgrade -y
```

### 1.2 Install Paket Dasar

```bash
sudo apt install -y \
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
    libcairo2
```

### 1.3 Buat User Khusus (Opsional tapi Direkomendasikan)

```bash
sudo useradd -m -s /bin/bash xcrawler
sudo passwd xcrawler
```

---

## 2. Instalasi Dependencies

### 2.1 Login sebagai User xcrawler

```bash
su - xcrawler
```

### 2.2 Clone atau Upload Project

Jika menggunakan Git:
```bash
cd ~
git clone <repository-url> x-crawler
cd x-crawler
```

Atau upload manual via SCP/SFTP:
```bash
# Dari komputer lokal
scp -r x-crawler/ xcrawler@YOUR_VPS_IP:~/
```

### 2.3 Buat Virtual Environment

```bash
cd ~/x-crawler
python3 -m venv venv
```

### 2.4 Activate Virtual Environment

```bash
source venv/bin/activate
```

### 2.5 Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Setup Project

### 3.1 Buat Struktur Folder

```bash
mkdir -p data session logs screenshots data/exports
```

### 3.2 Set Permission

```bash
chmod +x run_web.sh
chmod 755 data session logs screenshots
```

---

## 4. Instalasi Playwright

### 4.1 Install Browser Chromium

```bash
# Pastikan virtual environment aktif
source venv/bin/activate

# Install browser Playwright
playwright install chromium

# Install system dependencies untuk Chromium
playwright install-deps chromium
```

### 4.2 Verifikasi Instalasi

```bash
python -c "from playwright.sync_api import sync_playwright; print('Playwright OK')"
```

---

## 5. Konfigurasi Environment

### 5.1 Buat File .env

```bash
nano .env
```

Isi dengan konfigurasi berikut:

```env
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
```

### 5.2 Simpan dan Keluar

Tekan `Ctrl+X`, lalu `Y`, lalu `Enter`.

---

## 6. Login dan Session

Ada dua cara untuk setup session:

### Opsi A: Login via Desktop (Recommended)

1. **Login di Komputer Lokal**
   ```bash
   # Di komputer lokal Anda
   python main.py
   # Pilih menu 1 untuk login
   ```

2. **Download File Cookies**
   ```bash
   # File akan ada di: session/cookies.json
   ```

3. **Upload ke VPS**
   ```bash
   # Dari komputer lokal
   scp session/cookies.json xcrawler@YOUR_VPS_IP:~/x-crawler/session/
   ```

### Opsi B: Login via VPS dengan X11 Forwarding

1. **Enable X11 Forwarding di SSH**
   ```bash
   # Dari komputer lokal, connect dengan X11
   ssh -X xcrawler@YOUR_VPS_IP
   ```

2. **Install X Server di Lokal** (jika belum)
   - Windows: Install Xming atau VcXsrv
   - Mac: Install XQuartz
   - Linux: Sudah tersedia

3. **Jalankan Login di VPS**
   ```bash
   cd ~/x-crawler
   source venv/bin/activate
   export BROWSER_HEADLESS=false
   python main.py
   # Pilih menu 1 untuk login
   ```

4. **Browser akan terbuka di desktop Anda**
   - Login ke akun X
   - Setelah berhasil, session otomatis tersimpan

### Verifikasi Session

```bash
ls -lh session/cookies.json
```

File harus ada dan ukurannya > 1KB.

---

## 7. Menjalankan Web UI

### 7.1 Start Web Server

```bash
cd ~/x-crawler
source venv/bin/activate
./run_web.sh
```

### 7.2 Akses Dashboard

Buka browser dan akses:
```
http://YOUR_VPS_IP:8000
```

### 7.3 Fitur Web UI

- **Dashboard**: Lihat statistik real-time
- **Start/Stop**: Kontrol crawler
- **Upload Session**: Upload cookies.json via browser
- **Query Management**: Tambah/hapus query
- **Export Data**: Download CSV/Excel/JSON
- **Recent Tweets**: Lihat tweet terbaru

### 7.4 Jalankan di Background (Screen/Tmux)

Gunakan `screen` agar tetap berjalan setelah logout:

```bash
# Install screen jika belum
sudo apt install -y screen

# Buat session baru
screen -S xcrawler-web

# Jalankan web server
cd ~/x-crawler
source venv/bin/activate
./run_web.sh

# Detach dari screen
# Tekan Ctrl+A, lalu D
```

Untuk kembali ke screen:
```bash
screen -r xcrawler-web
```

---

## 8. Setup Systemd Service

### 8.1 Buat Service File

```bash
sudo nano /etc/systemd/system/xcrawler.service
```

Isi dengan:

```ini
[Unit]
Description=X Crawler Web UI Service
After=network.target

[Service]
Type=simple
User=xcrawler
Group=xcrawler
WorkingDirectory=/home/xcrawler/x-crawler
Environment="PATH=/home/xcrawler/x-crawler/venv/bin"
ExecStart=/home/xcrawler/x-crawler/venv/bin/python -m uvicorn app.web_api:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=xcrawler

# Security
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

### 8.2 Enable dan Start Service

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable service (auto-start on boot)
sudo systemctl enable xcrawler

# Start service
sudo systemctl start xcrawler

# Check status
sudo systemctl status xcrawler
```

### 8.3 Manajemen Service

```bash
# Stop service
sudo systemctl stop xcrawler

# Restart service
sudo systemctl restart xcrawler

# View logs
sudo journalctl -u xcrawler -f

# View last 100 lines
sudo journalctl -u xcrawler -n 100
```

### 8.4 Setup Firewall (UFW)

```bash
# Allow port 8000
sudo ufw allow 8000/tcp

# Enable firewall jika belum
sudo ufw enable

# Check status
sudo ufw status
```

---

## 9. Monitoring dan Maintenance

### 9.1 Monitor Resource Usage

```bash
# Check RAM dan CPU
htop

# Check disk usage
df -h

# Check process
ps aux | grep xcrawler
```

### 9.2 Monitor Logs

```bash
# Application logs
tail -f ~/x-crawler/logs/crawler.log

# Systemd logs
sudo journalctl -u xcrawler -f
```

### 9.3 Backup Database

```bash
# Manual backup
cp ~/x-crawler/data/tweets.db ~/x-crawler/data/tweets.db.backup.$(date +%Y%m%d)

# Restore dari backup
cp ~/x-crawler/data/tweets.db.backup.20240101 ~/x-crawler/data/tweets.db
```

### 9.4 Auto Backup Script

Buat script backup otomatis:

```bash
nano ~/x-crawler/backup.sh
```

Isi dengan:

```bash
#!/bin/bash
BACKUP_DIR="/home/xcrawler/x-crawler/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR
cp /home/xcrawler/x-crawler/data/tweets.db $BACKUP_DIR/tweets_$DATE.db

# Hapus backup lebih dari 7 hari
find $BACKUP_DIR -name "tweets_*.db" -mtime +7 -delete

echo "Backup completed: $DATE"
```

Jalankan dengan cron:

```bash
crontab -e
```

Tambahkan:

```cron
# Backup database setiap hari jam 2 pagi
0 2 * * * /home/xcrawler/x-crawler/backup.sh
```

### 9.5 Update Project

```bash
cd ~/x-crawler
source venv/bin/activate

# Pull update dari git (jika menggunakan git)
git pull origin main

# Install dependencies baru
pip install -r requirements.txt --upgrade

# Restart service
sudo systemctl restart xcrawler
```

---

## 10. Troubleshooting

### Problem: Session Expired

**Solusi:**
```bash
# Hapus session lama
rm ~/x-crawler/session/cookies.json

# Upload session baru atau login ulang
```

### Problem: Crawler Tidak Mendapat Tweet

**Solusi:**
1. Cek status login:
   ```bash
   ls -lh ~/x-crawler/session/cookies.json
   ```

2. Test manual:
   ```bash
   python main.py
   # Pilih menu untuk test crawling
   ```

3. Periksa query - mungkin terlalu spesifik

### Problem: Memory Leak / High RAM Usage

**Solusi:**
1. Kurangi MAX_SCROLLS di .env
2. Tingkatkan CRAWLER_INTERVAL
3. Restart service secara berkala:
   ```bash
   sudo systemctl restart xcrawler
   ```

### Problem: Port 8000 Sudah Digunakan

**Solusi:**
```bash
# Cari proses yang menggunakan port 8000
sudo lsof -i :8000

# Kill proses
sudo kill -9 <PID>

# Atau ganti port di .env
WEB_PORT=8080
```

### Problem: Permission Denied

**Solusi:**
```bash
# Fix permissions
sudo chown -R xcrawler:xcrawler /home/xcrawler/x-crawler
chmod -R 755 /home/xcrawler/x-crawler/data
chmod -R 755 /home/xcrawler/x-crawler/session
chmod -R 755 /home/xcrawler/x-crawler/logs
```

### Problem: Playwright Error

**Solusi:**
```bash
# Reinstall Playwright browsers
source venv/bin/activate
playwright uninstall chromium
playwright install chromium
playwright install-deps chromium
```

### Problem: Database Corrupt

**Solusi:**
```bash
# Backup dulu
cp ~/x-crawler/data/tweets.db ~/x-crawler/data/tweets.db.corrupt

# Hapus dan buat baru
rm ~/x-crawler/data/tweets.db

# Restart crawler - database akan dibuat otomatis
sudo systemctl restart xcrawler
```

---

## 📞 Support & Resources

- **API Documentation**: http://YOUR_VPS_IP:8000/docs
- **Logs**: `~/x-crawler/logs/crawler.log`
- **Database**: `~/x-crawler/data/tweets.db`
- **Session**: `~/x-crawler/session/cookies.json`

---

## ✅ Checklist Instalasi

- [ ] Ubuntu 22.04 updated
- [ ] Python 3.11+ installed
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] Playwright Chromium installed
- [ ] .env configured
- [ ] Session cookies uploaded
- [ ] Web UI accessible
- [ ] Systemd service running
- [ ] Firewall configured
- [ ] Backup script scheduled

---

**Selamat! X Crawler Anda siap digunakan!** 🎉

Untuk memulai crawling, buka dashboard web dan klik "Start Crawler".
