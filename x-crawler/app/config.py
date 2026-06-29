"""
Configuration module for X Crawler.
Contains all configurable settings and constants.
"""

from pathlib import Path
from typing import List
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Directories
DATA_DIR = BASE_DIR / "data"
SESSION_DIR = BASE_DIR / "session"
LOGS_DIR = BASE_DIR / "logs"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

# Ensure directories exist
for directory in [DATA_DIR, SESSION_DIR, LOGS_DIR, SCREENSHOTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Database configuration
DATABASE_PATH = DATA_DIR / "tweets.db"

# Session configuration
SESSION_FILE = SESSION_DIR / "state.json"
COOKIES_FILE = SESSION_DIR / "cookies.json"

# Browser configuration
BROWSER_HEADLESS = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"
BROWSER_TIMEOUT = int(os.getenv("BROWSER_TIMEOUT", "60000"))
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "30000"))
SCROLL_DELAY = float(os.getenv("SCROLL_DELAY", "1.0"))
MAX_SCROLLS = int(os.getenv("MAX_SCROLLS", "50"))

# Crawler configuration
CRAWLER_INTERVAL = int(os.getenv("CRAWLER_INTERVAL", "15"))  # seconds between crawls
MAX_TWEETS_PER_QUERY = int(os.getenv("MAX_TWEETS_PER_QUERY", "1000"))

# Search queries for WFH ASN sentiment analysis
BASE_QUERIES: List[str] = [
    '"WFH ASN"',
    '"ASN WFH"',
    '"WFH Jumat"',
    '"WFH hari Jumat"',
    '"WFH setiap Jumat"',
    '"kerja dari rumah ASN"',
    '"ASN kerja dari rumah"',
    '"ASN work from home"',
    '"kebijakan WFH ASN"',
    '"aturan WFH ASN"',
    '"pelaksanaan WFH ASN"',
    '"WFH bagi ASN"',
    '"Flexible Working Arrangement ASN"',
    '"FWA ASN"',
    '"FWA hari Jumat"',
    '"kerja fleksibel ASN"',
    '"Surat Edaran MenPANRB"',
    '"Surat Edaran Nomor 3 Tahun 2026"',
    '"SE Nomor 3 Tahun 2026"',
    '"setuju WFH ASN"',
    '"tidak setuju WFH ASN"',
    '"pro kontra WFH ASN"',
    '"WFH ASN efektif"',
    '"WFH ASN tidak efektif"',
    '#WFHJUMAT',
    '#ASNJUMAT',
    '#ASNWFH',
]

# X (Twitter) URLs
X_BASE_URL = "https://x.com"
X_LOGIN_URL = "https://x.com/i/flow/login"
X_SEARCH_URL = "https://x.com/search"

# Selectors (may need updates as X changes their UI)
SELECTORS = {
    "login_input": 'input[autocomplete="username"]',
    "login_next_button": 'div[role="button"]:has-text("Next")',
    "password_input": 'input[name="password"]',
    "login_submit_button": 'div[role="button"]:has-text("Log in")',
    "tweet_article": "article[data-testid='tweet']",
    "tweet_text": "[data-testid='tweetText']",
    "tweet_timestamp": "time",
    "tweet_stats": "[data-testid='reply'] + span, [data-testid='retweet'] + span, [data-testid='like'] + span, [data-testid='viewCount'] + span",
    "verified_badge": "[data-testid='icon-verified']",
    "username_link": "[data-testid='User-Name'] a[href*='/']",
}

# Export formats
EXPORT_FORMATS = ["csv", "excel", "json"]

# Default export path
DEFAULT_EXPORT_PATH = DATA_DIR / "exports"
DEFAULT_EXPORT_PATH.mkdir(parents=True, exist_ok=True)

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "crawler.log"
LOG_ROTATION = "10 MB"
LOG_RETENTION = "7 days"

# Retry configuration
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY = float(os.getenv("RETRY_DELAY", "5.0"))

# Error handling
TAKE_SCREENSHOT_ON_ERROR = True
