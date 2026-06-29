"""
Login module for X Crawler.
Handles manual login process and session management.
"""

import asyncio
from typing import Optional
from playwright.async_api import Page
from app.logger import get_logger
from app.config import X_LOGIN_URL, PAGE_LOAD_TIMEOUT

logger = get_logger(__name__)


class LoginManager:
    """
    Manages the login process for X (Twitter).
    
    Supports manual login with browser UI and session persistence.
    """
    
    def __init__(self, page: Page):
        """
        Initialize the login manager.
        
        Args:
            page: Playwright page object
        """
        self.page = page
        self.timeout = PAGE_LOAD_TIMEOUT
    
    async def perform_manual_login(self) -> bool:
        """
        Guide user through manual login process.
        
        Opens the login page and waits for user to complete login manually.
        Saves session cookies after successful login.
        
        Returns:
            True if login successful, False otherwise
        """
        try:
            logger.info("Starting manual login process...")
            logger.info("Please log in to your X account in the browser window.")
            logger.info("After successful login, the session will be saved automatically.")
            
            # Navigate to login page
            await self.page.goto(X_LOGIN_URL, wait_until="networkidle", timeout=self.timeout)
            await asyncio.sleep(2)
            
            # Wait for user to complete login
            # We'll poll periodically to check if login succeeded
            max_wait_time = 300  # 5 minutes max
            check_interval = 5  # Check every 5 seconds
            elapsed = 0
            
            print("\n" + "="*60)
            print("LOGIN REQUIRED")
            print("="*60)
            print("A browser window has opened. Please:")
            print("1. Enter your username/email and click 'Next'")
            print("2. Enter your password and click 'Log in'")
            print("3. Complete any verification steps if prompted")
            print("4. Wait for the home timeline to load")
            print("="*60)
            print(f"Waiting for login... (timeout: {max_wait_time}s)")
            print("-"*60)
            
            while elapsed < max_wait_time:
                await asyncio.sleep(check_interval)
                elapsed += check_interval
                
                # Check if we're logged in by looking at URL and elements
                current_url = self.page.url
                
                # If we're on home or have compose button, likely logged in
                if "/home" in current_url or current_url == "https://x.com/":
                    # Verify by checking for compose tweet button
                    try:
                        compose_button = await self.page.query_selector(
                            "[data-testid='SideNav_NewTweet']"
                        )
                        if compose_button:
                            logger.info("Login detected! Home timeline loaded.")
                            break
                    except Exception:
                        pass
                
                # Print progress
                if elapsed % 30 == 0:
                    print(f"Still waiting for login... ({elapsed}s elapsed)")
            
            if elapsed >= max_wait_time:
                logger.warning("Login timeout reached. Login may not have completed.")
                return False
            
            # Small delay to ensure page is fully loaded
            await asyncio.sleep(3)
            
            # Save cookies/session
            from app.browser import BrowserManager
            # We need to access the context from page
            context = self.page.context
            if context:
                cookies = await context.cookies()
                from pathlib import Path
                from app.config import COOKIES_FILE
                import json
                
                cookies_path = Path(COOKIES_FILE)
                cookies_path.parent.mkdir(parents=True, exist_ok=True)
                
                with open(cookies_path, 'w') as f:
                    json.dump(cookies, f, indent=2)
                
                logger.info(f"Saved {len(cookies)} cookies to {cookies_path}")
            
            logger.info("Manual login completed successfully!")
            print("\n✓ Login successful! Session saved.")
            print("-"*60)
            
            return True
            
        except Exception as e:
            logger.error(f"Manual login failed: {e}")
            print(f"\n✗ Login failed: {e}")
            return False
    
    async def check_if_login_needed(self) -> bool:
        """
        Check if login is required (i.e., not already logged in).
        
        Returns:
            True if login is needed, False if already logged in
        """
        try:
            await self.page.goto("https://x.com/home", wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)
            
            current_url = self.page.url
            
            # Check if redirected to login
            if "/login" in current_url or "/i/flow/login" in current_url:
                return True
            
            # Check for compose button (only visible when logged in)
            compose_button = await self.page.query_selector("[data-testid='SideNav_NewTweet']")
            if compose_button:
                return False
            
            # Check for profile switcher
            profile_menu = await self.page.query_selector("[data-testid='SideNav_AccountSwitcher_Button']")
            if profile_menu:
                return False
            
            # Default to needing login if unsure
            return True
            
        except Exception as e:
            logger.debug(f"Login check error: {e}")
            return True
    
    async def logout(self) -> bool:
        """
        Log out from X account.
        
        Returns:
            True if logout successful, False otherwise
        """
        try:
            # Clear cookies
            context = self.page.context
            if context:
                await context.clear_cookies()
                logger.info("Cookies cleared (logged out)")
            
            # Delete cookie file
            from pathlib import Path
            from app.config import COOKIES_FILE
            
            cookies_path = Path(COOKIES_FILE)
            if cookies_path.exists():
                cookies_path.unlink()
                logger.info("Cookie file deleted")
            
            return True
            
        except Exception as e:
            logger.error(f"Logout failed: {e}")
            return False
