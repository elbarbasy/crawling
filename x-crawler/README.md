# X (Twitter) Real-Time Crawler

Production-ready crawler for collecting tweets from X (Twitter) **without using the official API**.

Designed for sentiment analysis research on WFH (Work From Home) policies for ASN (Aparatur Sipil Negara) in Indonesia.

## 📋 Features

- **No Official API Required**: Uses Playwright for browser automation
- **Real-Time Crawling**: Continuous data collection with configurable intervals
- **Session Persistence**: Login once, reuse session automatically
- **Anti-Duplication**: Primary key constraint on tweet_id
- **Multiple Export Formats**: CSV, Excel (XLSX), JSON
- **Scheduled Crawling**: APScheduler for periodic data collection
- **Error Handling**: Automatic retry, screenshots on errors
- **Rich CLI Dashboard**: Interactive menu with statistics
- **Docker Support**: Containerized deployment
- **Systemd Service**: Linux service integration

## 🏗️ Project Structure

```
x-crawler/
├── app/
│   ├── browser.py      # Browser management (Playwright)
│   ├── login.py        # Login handling
│   ├── crawler.py      # Main crawling logic
│   ├── parser.py       # Tweet data extraction
│   ├── database.py     # SQLite operations
│   ├── exporter.py     # Data export (CSV/Excel/JSON)
│   ├── scheduler.py    # Scheduled crawling
│   ├── logger.py       # Logging configuration
│   ├── config.py       # Configuration settings
│   ├── utils.py        # Utility functions
│   ├── web_api.py      # FastAPI Web UI backend
│   └── templates/      # HTML templates for Web UI
├── data/               # Database and exports
├── session/            # Session cookies
├── logs/               # Log files
├── screenshots/        # Error screenshots
├── main.py             # Entry point
├── run_web.sh          # Web UI starter script
├── requirements.txt    # Python dependencies
├── Dockerfile          # Docker configuration
├── docker-compose.yml  # Docker Compose
└── xcrawler.service    # Systemd service file
```

## 🔧 Installation

### Prerequisites

- Python 3.11+
- Ubuntu 22.04 (recommended)
- 2GB+ RAM
- Display server (X11) for non-headless mode

### Step 1: Clone Repository

```bash
cd /workspace
git clone <repository-url> x-crawler
cd x-crawler
```

### Step 2: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Install Playwright Browsers

```bash
playwright install chromium
playwright install-deps chromium
```

## 🚀 Usage

### First Run - Login

1. Start the application:
```bash
python main.py
```

2. Select option `1` to login:
```
[1] Login to X
```

3. A browser window will open. Log in to your X account manually.

4. After successful login, session cookies are saved automatically to `session/cookies.json`.

### Web UI Dashboard (Recommended)

For a modern web-based interface with real-time monitoring:

1. Start the web server:
```bash
./run_web.sh
```

Or manually:
```bash
source venv/bin/activate
python -m uvicorn app.web_api:app --host 0.0.0.0 --port 8000
```

2. Open your browser and visit:
- **Dashboard**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

3. Features available in Web UI:
   - 📊 Real-time statistics dashboard
   - ▶️ Start/Stop crawler with one click
   - 📤 Upload session cookies via browser
   - ➕ Add/remove search queries
   - 📥 Export data (CSV, Excel, JSON)
   - 📋 View recent tweets live
   - 🔄 Auto-refresh every 10 seconds

### Start Crawling (CLI)

1. Select option `4` to start the crawler:
```
[4] Start Real-Time Crawler
```

2. Enter crawl interval (default: 15 seconds).

3. The crawler will:
   - Search for each configured query
   - Scroll through results
   - Parse and save tweets
   - Repeat at specified interval

### Stop Crawling

Select option `5` or press `Ctrl+C` in the terminal.

### Export Data

Select option `6` to export collected tweets:
- CSV format
- Excel (XLSX) format
- JSON format
- All formats

### View Statistics

Select option `7` to see:
- Total tweets collected
- Unique users
- Tweets per hour
- Database size
- Runtime statistics

## 📊 Search Queries

Default queries for WFH ASN analysis:

```python
BASE_QUERIES = [
    '"WFH ASN"',
    '"ASN WFH"',
    '"WFH Jumat"',
    # ... more queries in config.py
]
```

Add custom queries via menu option `2`.

## 🗄️ Database

SQLite database stored at `data/tweets.db`.

### Schema

| Field | Type | Description |
|-------|------|-------------|
| tweet_id | TEXT | Primary Key |
| username | TEXT | Twitter username |
| display_name | TEXT | Display name |
| created_at | TEXT | Tweet timestamp |
| full_text | TEXT | Tweet content |
| hashtags | TEXT | JSON array |
| mentions | TEXT | JSON array |
| reply_count | INTEGER | Reply count |
| repost_count | INTEGER | Retweet count |
| like_count | INTEGER | Like count |
| view_count | INTEGER | View count |
| verified | INTEGER | Verified status |
| language | TEXT | Language code |
| profile_url | TEXT | Profile URL |
| tweet_url | TEXT | Tweet URL |
| query_used | TEXT | Search query |
| crawled_at | TEXT | Crawl timestamp |

## 🐳 Docker Deployment

### Build Image

```bash
docker build -t x-crawler .
```

### Run with Docker Compose

```bash
# With display (for login)
docker-compose up xcrawler

# Headless mode
docker-compose --profile headless up xcrawler-headless
```

### Volumes

Data is persisted in:
- `./data` - Database and exports
- `./session` - Session cookies
- `./logs` - Log files
- `./screenshots` - Error screenshots

## 🔧 Systemd Service

### Installation

1. Copy service file:
```bash
sudo cp xcrawler.service /etc/systemd/system/
```

2. Create crawler user:
```bash
sudo useradd -r -s /bin/false xcrawler
```

3. Set up application directory:
```bash
sudo mkdir -p /opt/x-crawler
sudo cp -r * /opt/x-crawler/
sudo chown -R xcrawler:xcrawler /opt/x-crawler
```

4. Create virtual environment:
```bash
cd /opt/x-crawler
sudo -u xcrawler python3 -m venv venv
sudo -u xcrawler /opt/x-crawler/venv/bin/pip install -r requirements.txt
sudo /opt/x-crawler/venv/bin/playwright install chromium
sudo /opt/x-crawler/venv/bin/playwright install-deps chromium
```

5. Enable and start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable xcrawler
sudo systemctl start xcrawler
```

### Management Commands

```bash
# Check status
sudo systemctl status xcrawler

# View logs
sudo journalctl -u xcrawler -f

# Restart service
sudo systemctl restart xcrawler

# Stop service
sudo systemctl stop xcrawler
```

## ⚙️ Configuration

Environment variables (set in `.env` or directly):

| Variable | Default | Description |
|----------|---------|-------------|
| BROWSER_HEADLESS | false | Run browser without UI |
| CRAWLER_INTERVAL | 15 | Seconds between crawls |
| MAX_TWEETS_PER_QUERY | 1000 | Max tweets per query |
| LOG_LEVEL | INFO | Logging level |
| SCROLL_DELAY | 1.0 | Delay between scrolls |
| MAX_SCROLLS | 50 | Maximum scroll attempts |

## 📝 Logging

Logs stored in `logs/crawler.log` with rotation:
- Max size: 10 MB
- Retention: 7 days
- Compression: ZIP

View logs:
```bash
tail -f logs/crawler.log
```

## 🛠️ Troubleshooting

### Login Issues

**Problem**: Login fails or session expires quickly

**Solution**:
1. Clear session: `rm session/cookies.json`
2. Re-login via menu option 1
3. Ensure account is in good standing

### No Tweets Found

**Problem**: Crawler finds no tweets

**Solution**:
1. Verify login status
2. Check if queries are too specific
3. Increase scroll delay in config
4. Check network connectivity

### Browser Crashes

**Problem**: Chromium crashes during crawling

**Solution**:
1. Increase shared memory: `--shm-size=2gb`
2. Reduce MAX_SCROLLS value
3. Increase SCROLL_DELAY
4. Check system RAM availability

### Rate Limiting

**Problem**: X blocks requests

**Solution**:
1. Increase CRAWLER_INTERVAL
2. Reduce number of queries
3. Use residential proxy
4. Implement rotating accounts

### Display Issues (Docker)

**Problem**: "Cannot open display" error

**Solution**:
```bash
# Allow X11 forwarding
xhost +local:docker

# Pass DISPLAY variable
docker run -e DISPLAY=$DISPLAY ...
```

Or use headless mode:
```bash
BROWSER_HEADLESS=true python main.py
```

## 📈 Performance Tips

1. **Use SSD**: Faster database operations
2. **Increase RAM**: 2GB minimum recommended
3. **Limit Queries**: Fewer queries = faster cycles
4. **Adjust Interval**: Balance freshness vs. resource usage
5. **Regular Backups**: Use option 8 for database backups

## 🔒 Security Notes

- Store credentials securely
- Don't commit session files to Git
- Use dedicated research account
- Respect X's Terms of Service
- Implement rate limiting

## 📄 License

This project is for educational and research purposes only.

## ⚠️ Disclaimer

This tool is designed for academic research. Users are responsible for:
- Compliance with X's Terms of Service
- Appropriate data handling
- Privacy regulations compliance
- Ethical use of collected data

## 🤝 Support

For issues related to:
- Installation: Check prerequisites section
- Login: Clear session and re-authenticate
- Crawling: Review troubleshooting guide
- Export: Verify write permissions

## 📚 Research Context

This crawler supports sentiment analysis research on:
- WFH (Work From Home) policies
- ASN (Aparatur Sipil Negara) regulations
- Public opinion on flexible work arrangements
- Indonesian government policy feedback

---

**Built with**: Python 3.11, Playwright, SQLite, Pandas, APScheduler, Rich
