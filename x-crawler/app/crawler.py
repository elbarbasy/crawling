"""
Crawler module for X Crawler.
Main crawling logic with scrolling and data extraction.
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from urllib.parse import quote_plus
from playwright.async_api import Page
from app.logger import get_logger
from app.config import (
    X_SEARCH_URL, 
    SCROLL_DELAY, 
    MAX_SCROLLS,
    MAX_TWEETS_PER_QUERY,
    TAKE_SCREENSHOT_ON_ERROR,
)
from app.parser import TweetParser
from app.database import Database

logger = get_logger(__name__)


class Crawler:
    """
    Main crawler class for extracting tweets from X (Twitter).
    
    Handles search navigation, auto-scrolling, and tweet extraction.
    """
    
    def __init__(self, page: Page, database: Database):
        """
        Initialize the crawler.
        
        Args:
            page: Playwright page object
            database: Database instance for storing tweets
        """
        self.page = page
        self.database = database
        self.parser = TweetParser()
        self.is_running = False
    
    async def crawl_query(
        self, 
        query: str, 
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        max_tweets: int = None
    ) -> int:
        """
        Crawl tweets for a specific query.
        
        Args:
            query: Search query string
            date_from: Start date in YYYY-MM-DD format
            date_to: End date in YYYY-MM-DD format
            max_tweets: Maximum tweets to collect (default from config)
            
        Returns:
            Number of new tweets collected
        """
        if not max_tweets:
            max_tweets = MAX_TWEETS_PER_QUERY
        
        # Build the full search query
        search_query = self._build_search_query(query, date_from, date_to)
        encoded_query = quote_plus(search_query)
        
        # Construct search URL with 'latest' filter
        url = f"{X_SEARCH_URL}?q={encoded_query}&src=typed_query&f=live"
        
        logger.info(f"Crawling query: {query}")
        logger.debug(f"Search URL: {url}")
        
        try:
            # Navigate to search results
            await self.page.goto(url, wait_until="networkidle", timeout=60000)
            await asyncio.sleep(3)  # Wait for initial load
            
            # Check for login requirement
            if await self._check_login_required():
                logger.error("Login required. Please log in first.")
                return 0
            
            # Collect tweets with scrolling
            all_tweets: List[Dict[str, Any]] = []
            scroll_count = 0
            previous_tweet_count = 0
            
            self.is_running = True
            
            while self.is_running and scroll_count < MAX_SCROLLS:
                # Parse current visible tweets
                tweets = await self.parser.parse_tweets(self.page, query)
                
                # Filter out already seen tweets in this session
                new_tweets = [t for t in tweets if t["tweet_id"] not in [x["tweet_id"] for x in all_tweets]]
                all_tweets.extend(new_tweets)
                
                logger.debug(f"Scroll {scroll_count + 1}: Found {len(tweets)} tweets, {len(new_tweets)} new")
                
                # Check if we have enough tweets
                if len(all_tweets) >= max_tweets:
                    logger.info(f"Reached target of {max_tweets} tweets")
                    break
                
                # Check if we've stopped getting new content
                current_total = len(await self.page.query_selector_all("article[data-testid='tweet']"))
                if current_total <= previous_tweet_count and scroll_count > 5:
                    logger.info("No more new tweets available")
                    break
                
                previous_tweet_count = current_total
                
                # Scroll down
                await self._scroll_page()
                await asyncio.sleep(SCROLL_DELAY)
                
                scroll_count += 1
            
            self.is_running = False
            
            # Save tweets to database
            if all_tweets:
                saved_count = await self.database.insert_tweets_batch(all_tweets)
                logger.info(f"Saved {saved_count}/{len(all_tweets)} tweets to database")
                return saved_count
            else:
                logger.warning("No tweets found for this query")
                return 0
                
        except Exception as e:
            logger.error(f"Error crawling query '{query}': {e}")
            if TAKE_SCREENSHOT_ON_ERROR:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                await self.page.screenshot(path=f"screenshots/error_{timestamp}.png")
                logger.info(f"Screenshot saved for error debugging")
            return 0
    
    async def crawl_multiple_queries(
        self, 
        queries: List[str],
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        delay_between_queries: float = 2.0
    ) -> Dict[str, int]:
        """
        Crawl multiple queries sequentially.
        
        Args:
            queries: List of search queries
            date_from: Start date in YYYY-MM-DD format
            date_to: End date in YYYY-MM-DD format
            delay_between_queries: Delay between queries in seconds
            
        Returns:
            Dictionary mapping queries to tweet counts
        """
        results = {}
        
        for i, query in enumerate(queries):
            logger.info(f"Processing query {i+1}/{len(queries)}: {query}")
            
            count = await self.crawl_query(query, date_from, date_to)
            results[query] = count
            
            # Delay between queries to avoid rate limiting
            if i < len(queries) - 1:
                logger.debug(f"Waiting {delay_between_queries}s before next query...")
                await asyncio.sleep(delay_between_queries)
        
        total = sum(results.values())
        logger.info(f"Crawling complete. Total tweets collected: {total}")
        
        return results
    
    def _build_search_query(
        self, 
        base_query: str, 
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> str:
        """
        Build the complete search query with date filters.
        
        Args:
            base_query: Base search query
            date_from: Start date in YYYY-MM-DD format
            date_to: End date in YYYY-MM-DD format
            
        Returns:
            Complete search query string
        """
        parts = [base_query]
        
        # Add language filter for Indonesian
        parts.append("lang:id")
        
        # Add date filters if provided
        if date_from:
            parts.append(f"since:{date_from}")
        
        if date_to:
            parts.append(f"until:{date_to}")
        
        return " ".join(parts)
    
    async def _scroll_page(self) -> None:
        """
        Scroll the page down to load more tweets.
        
        Uses different strategies for better coverage.
        """
        try:
            # Strategy 1: Scroll to bottom
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(0.5)
            
            # Strategy 2: Try pressing Page Down key
            await self.page.keyboard.press("PageDown")
            await asyncio.sleep(0.5)
            
            # Strategy 3: Small scroll increments
            for _ in range(3):
                await self.page.evaluate("window.scrollBy(0, 500)")
                await asyncio.sleep(0.3)
                
        except Exception as e:
            logger.debug(f"Scroll error: {e}")
    
    async def _check_login_required(self) -> bool:
        """
        Check if the page requires login.
        
        Returns:
            True if login is required, False otherwise
        """
        try:
            # Check for login dialog or redirect
            current_url = self.page.url
            
            if "/login" in current_url or "/i/flow/login" in current_url:
                return True
            
            # Check for login modal
            login_modal = await self.page.query_selector('[data-testid="sheet-dialog"]')
            if login_modal:
                return True
            
            # Check for "Sign up" prompts that block content
            signup_prompt = await self.page.query_selector('text="Sign up"')
            if signup_prompt:
                # Check if it's blocking the content
                tweets = await self.page.query_selector_all("article[data-testid='tweet']")
                if len(tweets) == 0:
                    return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Login check error: {e}")
            return False
    
    async def get_current_tweet_count(self) -> int:
        """
        Get the number of tweets currently visible on the page.
        
        Returns:
            Number of tweet articles
        """
        try:
            tweets = await self.page.query_selector_all("article[data-testid='tweet']")
            return len(tweets)
        except Exception as e:
            logger.debug(f"Error counting tweets: {e}")
            return 0
    
    def stop(self) -> None:
        """Stop the crawling process."""
        logger.info("Stopping crawler...")
        self.is_running = False
