"""
Browser module for X Crawler.
Handles Playwright browser initialization and management.
"""

import asyncio
from pathlib import Path
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from app.config import (
    SESSION_DIR, 
    COOKIES_FILE, 
    BROWSER_HEADLESS, 
    BROWSER_TIMEOUT,
    SCREENSHOTS_DIR
)
from app.logger import get_logger

logger = get_logger(__name__)


class BrowserManager:
    """
    Manages Playwright browser lifecycle and context.
    
    Handles browser initialization, cookie persistence, and cleanup.
    """
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._lock = asyncio.Lock()
    
    async def initialize(self, headless: bool = None) -> None:
        """
        Initialize Playwright and launch the browser.
        
        Args:
            headless: Whether to run browser in headless mode.
                     Defaults to config value if not specified.
        """
        async with self._lock:
            if self.browser:
                logger.debug("Browser already initialized")
                return
            
            try:
                self.playwright = await async_playwright().start()
                
                # Use Chromium browser
                self.browser = await self.playwright.chromium.launch(
                    headless=headless if headless is not None else BROWSER_HEADLESS,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox",
                        "--disable-dev-shm-usage",
                    ]
                )
                
                # Create context with user agent to avoid detection
                self.context = await self.browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    locale="id-ID",
                    timezone_id="Asia/Jakarta",
                )
                
                # Load cookies if they exist
                await self._load_cookies()
                
                # Create page
                self.page = await self.context.new_page()
                
                # Set default timeout
                self.page.set_default_timeout(BROWSER_TIMEOUT)
                
                logger.info("Browser initialized successfully")
                
            except Exception as e:
                logger.error(f"Failed to initialize browser: {e}")
                await self.close()
                raise
    
    async def _load_cookies(self) -> None:
        """Load saved cookies from session file."""
        if not self.context:
            return
        
        cookies_path = Path(COOKIES_FILE)
        if cookies_path.exists():
            try:
                import json
                with open(cookies_path, 'r') as f:
                    cookies = json.load(f)
                
                await self.context.add_cookies(cookies)
                logger.info(f"Loaded {len(cookies)} cookies from session")
            except Exception as e:
                logger.warning(f"Failed to load cookies: {e}")
    
    async def save_cookies(self) -> None:
        """Save current cookies to session file."""
        if not self.context:
            return
        
        try:
            cookies = await self.context.cookies()
            cookies_path = Path(COOKIES_FILE)
            cookies_path.parent.mkdir(parents=True, exist_ok=True)
            
            import json
            with open(cookies_path, 'w') as f:
                json.dump(cookies, f, indent=2)
            
            logger.info(f"Saved {len(cookies)} cookies to session")
        except Exception as e:
            logger.error(f"Failed to save cookies: {e}")
    
    async def navigate(self, url: str) -> bool:
        """
        Navigate to a URL.
        
        Args:
            url: The URL to navigate to
            
        Returns:
            True if navigation successful, False otherwise
        """
        if not self.page:
            logger.error("Browser page not initialized")
            return False
        
        try:
            await self.page.goto(url, wait_until="networkidle")
            logger.debug(f"Navigated to {url}")
            return True
        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            return False
    
    async def take_screenshot(self, filename: str) -> Optional[Path]:
        """
        Take a screenshot of the current page.
        
        Args:
            filename: Name for the screenshot file
            
        Returns:
            Path to the screenshot file or None if failed
        """
        if not self.page:
            return None
        
        try:
            screenshot_path = SCREENSHOTS_DIR / filename
            screenshot_path.parent.mkdir(parents=True, exist_ok=True)
            
            await self.page.screenshot(path=str(screenshot_path), full_page=True)
            logger.info(f"Screenshot saved to {screenshot_path}")
            return screenshot_path
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return None
    
    async def check_login_status(self) -> bool:
        """
        Check if the user is logged in to X.
        
        Returns:
            True if logged in, False otherwise
        """
        if not self.page:
            return False
        
        try:
            # Check for login-specific elements
            # Look for profile icon or compose tweet button which indicate logged-in state
            await self.page.goto("https://x.com/home", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)  # Wait for page to stabilize
            
            # Check if we're on home page (logged in) vs login page
            current_url = self.page.url
            if "/login" in current_url or "/i/flow/login" in current_url:
                return False
            
            # Try to find compose tweet button (only visible when logged in)
            compose_button = await self.page.query_selector("[data-testid='SideNav_NewTweet']")
            if compose_button:
                return True
            
            # Alternative: check for profile menu
            profile_menu = await self.page.query_selector("[data-testid='SideNav_AccountSwitcher_Button']")
            if profile_menu:
                return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Login status check error: {e}")
            return False
    
    async def close(self) -> None:
        """Close browser and cleanup resources."""
        try:
            if self.page:
                await self.page.close()
                self.page = None
            
            if self.context:
                await self.context.close()
                self.context = None
            
            if self.browser:
                await self.browser.close()
                self.browser = None
            
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
            
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
    
    async def __aenter__(self) -> "BrowserManager":
        """Async context manager entry."""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()
