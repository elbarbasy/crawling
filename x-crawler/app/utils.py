"""
Utility functions for X Crawler.
Common helper functions used across the application.
"""

import asyncio
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from app.logger import get_logger

logger = get_logger(__name__)


def validate_date(date_string: str) -> bool:
    """
    Validate date string format (YYYY-MM-DD).
    
    Args:
        date_string: Date string to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        datetime.strptime(date_string, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a string for use as a filename.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    return filename[:200]


def format_number(num: int) -> str:
    """
    Format large numbers with K/M/B suffixes.
    
    Args:
        num: Number to format
        
    Returns:
        Formatted string
    """
    if num >= 1_000_000_000:
        return f"{num / 1_000_000_000:.1f}B"
    elif num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.1f}K"
    else:
        return str(num)


def extract_tweet_id_from_url(url: str) -> Optional[str]:
    """
    Extract tweet ID from a Twitter/X URL.
    
    Args:
        url: Tweet URL
        
    Returns:
        Tweet ID or None if not found
    """
    match = re.search(r'/status/(\d+)', url)
    if match:
        return match.group(1)
    return None


def parse_query_date_range(days_back: int = 7) -> tuple:
    """
    Parse query date range based on days back.
    
    Args:
        days_back: Number of days to go back from today
        
    Returns:
        Tuple of (date_from, date_to) in YYYY-MM-DD format
    """
    date_to = datetime.now()
    date_from = date_to - timedelta(days=days_back)
    
    return (
        date_from.strftime("%Y-%m-%d"),
        date_to.strftime("%Y-%m-%d")
    )


async def retry_async(func, max_retries: int = 3, delay: float = 1.0):
    """
    Retry an async function on failure.
    
    Args:
        func: Async function to retry
        max_retries: Maximum number of retries
        delay: Delay between retries in seconds
        
    Returns:
        Result of the function or raises last exception
    """
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            last_exception = e
            logger.warning(f"Attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(delay * (attempt + 1))  # Exponential backoff
    
    raise last_exception


def calculate_tweets_per_minute(total_tweets: int, runtime_seconds: int) -> float:
    """
    Calculate tweets collected per minute.
    
    Args:
        total_tweets: Total number of tweets collected
        runtime_seconds: Runtime in seconds
        
    Returns:
        Tweets per minute rate
    """
    if runtime_seconds <= 0:
        return 0.0
    
    minutes = runtime_seconds / 60.0
    return round(total_tweets / minutes, 2)


def get_file_size_mb(filepath: Path) -> float:
    """
    Get file size in megabytes.
    
    Args:
        filepath: Path to the file
        
    Returns:
        File size in MB
    """
    if filepath.exists():
        return round(filepath.stat().st_size / (1024 * 1024), 2)
    return 0.0


def truncate_text(text: str, max_length: int = 100) -> str:
    """
    Truncate text to specified length with ellipsis.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def clean_tweet_text(text: str) -> str:
    """
    Clean tweet text by removing extra whitespace and special characters.
    
    Args:
        text: Raw tweet text
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def is_valid_tweet(tweet_data: dict) -> bool:
    """
    Validate that a tweet dictionary has all required fields.
    
    Args:
        tweet_data: Tweet dictionary
        
    Returns:
        True if valid, False otherwise
    """
    required_fields = [
        "tweet_id",
        "username",
        "full_text",
    ]
    
    for field in required_fields:
        if not tweet_data.get(field):
            return False
    
    return True


async def wait_for_element(page, selector: str, timeout: int = 5000) -> bool:
    """
    Wait for an element to appear on the page.
    
    Args:
        page: Playwright page object
        selector: CSS selector to wait for
        timeout: Timeout in milliseconds
        
    Returns:
        True if element found, False otherwise
    """
    try:
        await page.wait_for_selector(selector, timeout=timeout)
        return True
    except Exception:
        return False


def format_bytes(size_bytes: int) -> str:
    """
    Format bytes into human-readable size.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"
