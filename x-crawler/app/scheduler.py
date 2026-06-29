"""
Scheduler module for X Crawler.
Handles scheduled/periodic crawling using APScheduler.
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Callable
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.logger import get_logger
from app.config import CRAWLER_INTERVAL, BASE_QUERIES
from app.database import Database
from app.browser import BrowserManager
from app.crawler import Crawler
from app.login import LoginManager

logger = get_logger(__name__)


class CrawlerScheduler:
    """
    Manages scheduled crawling jobs.
    
    Uses APScheduler to run periodic crawls with configurable intervals.
    """
    
    def __init__(self):
        """Initialize the scheduler."""
        self.scheduler = AsyncIOScheduler()
        self.database = Database()
        self.browser_manager: Optional[BrowserManager] = None
        self.crawler: Optional[Crawler] = None
        self.is_running = False
        self.queries_to_crawl: List[str] = BASE_QUERIES.copy()
        self.error_count = 0
        self.start_time: Optional[datetime] = None
        self.tweets_collected = 0
    
    async def initialize(self) -> None:
        """Initialize database and browser components."""
        await self.database.initialize()
        logger.info("Scheduler initialized")
    
    def add_query(self, query: str) -> bool:
        """
        Add a new query to the crawl list.
        
        Args:
            query: Search query to add
            
        Returns:
            True if added successfully, False if duplicate
        """
        if query not in self.queries_to_crawl:
            self.queries_to_crawl.append(query)
            logger.info(f"Added query: {query}")
            return True
        logger.debug(f"Query already exists: {query}")
        return False
    
    def remove_query(self, query: str) -> bool:
        """
        Remove a query from the crawl list.
        
        Args:
            query: Search query to remove
            
        Returns:
            True if removed, False if not found
        """
        if query in self.queries_to_crawl:
            self.queries_to_crawl.remove(query)
            logger.info(f"Removed query: {query}")
            return True
        return False
    
    def list_queries(self) -> List[str]:
        """Get list of all configured queries."""
        return self.queries_to_crawl.copy()
    
    async def start(
        self, 
        interval_seconds: int = None,
        queries: List[str] = None
    ) -> bool:
        """
        Start the scheduled crawler.
        
        Args:
            interval_seconds: Interval between crawls in seconds
            queries: Optional custom query list
            
        Returns:
            True if started successfully
        """
        if self.is_running:
            logger.warning("Scheduler is already running")
            return False
        
        try:
            # Initialize components
            await self.initialize()
            
            # Set up browser
            self.browser_manager = BrowserManager()
            await self.browser_manager.initialize(headless=False)  # Show browser for debugging
            
            # Check login status
            login_manager = LoginManager(self.browser_manager.page)
            if await login_manager.check_if_login_needed():
                logger.error("Login required. Please use option 1 to login first.")
                await self.browser_manager.close()
                return False
            
            # Set up crawler
            self.crawler = Crawler(self.browser_manager.page, self.database)
            
            # Use provided queries or default
            if queries:
                self.queries_to_crawl = queries
            
            # Set interval
            interval = interval_seconds or CRAWLER_INTERVAL
            
            # Schedule the crawl job
            self.scheduler.add_job(
                self._run_crawl_cycle,
                trigger=IntervalTrigger(seconds=interval),
                id='crawl_cycle',
                name='Tweet Crawl Cycle',
                replace_existing=True
            )
            
            # Start scheduler
            self.scheduler.start()
            self.is_running = True
            self.start_time = datetime.now()
            self.error_count = 0
            self.tweets_collected = 0
            
            logger.info(f"Scheduled crawler started with {interval}s interval")
            logger.info(f"Crawling {len(self.queries_to_crawl)} queries")
            
            # Keep the scheduler running
            while self.is_running:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Failed to start scheduler: {e}")
            await self.stop()
            return False
    
    async def _run_crawl_cycle(self) -> None:
        """Execute one complete crawl cycle through all queries."""
        try:
            if not self.crawler or not self.browser_manager:
                logger.error("Crawler not initialized")
                return
            
            logger.info("Starting crawl cycle...")
            
            # Calculate date range (today only for real-time)
            today = datetime.now().strftime("%Y-%m-%d")
            
            # Crawl all queries
            results = await self.crawler.crawl_multiple_queries(
                queries=self.queries_to_crawl,
                date_from=today,
                date_to=today,
                delay_between_queries=2.0
            )
            
            # Update statistics
            cycle_total = sum(results.values())
            self.tweets_collected += cycle_total
            
            logger.info(f"Crawl cycle complete: {cycle_total} new tweets")
            
            # Save cookies after successful crawl
            await self.browser_manager.save_cookies()
            
        except Exception as e:
            logger.error(f"Crawl cycle failed: {e}")
            self.error_count += 1
            
            # Take screenshot on error
            if self.browser_manager and self.browser_manager.page:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                await self.browser_manager.take_screenshot(f"error_cycle_{timestamp}.png")
    
    async def stop(self) -> None:
        """Stop the scheduler and cleanup resources."""
        logger.info("Stopping scheduler...")
        
        self.is_running = False
        
        # Stop crawler if running
        if self.crawler:
            self.crawler.stop()
        
        # Shutdown scheduler
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
        
        # Close browser
        if self.browser_manager:
            await self.browser_manager.save_cookies()
            await self.browser_manager.close()
        
        # Close database
        await self.database.close()
        
        logger.info("Scheduler stopped")
    
    def get_statistics(self) -> dict:
        """
        Get current crawler statistics.
        
        Returns:
            Dictionary with statistics
        """
        runtime = None
        if self.start_time:
            runtime = str(datetime.now() - self.start_time).split('.')[0]
        
        return {
            "is_running": self.is_running,
            "start_time": self.start_time.strftime("%Y-%m-%d %H:%M:%S") if self.start_time else None,
            "runtime": runtime,
            "queries_count": len(self.queries_to_crawl),
            "tweets_collected": self.tweets_collected,
            "error_count": self.error_count,
            "interval_seconds": CRAWLER_INTERVAL,
        }
