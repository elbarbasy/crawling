"""
Parser module for X Crawler.
Extracts tweet data from HTML elements.
"""

import re
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from playwright.async_api import Page, ElementHandle
from app.logger import get_logger

logger = get_logger(__name__)


class TweetParser:
    """
    Parser for extracting tweet information from X (Twitter) page elements.
    
    Handles extraction of all required tweet fields and normalizes data formats.
    """
    
    def __init__(self):
        self.base_url = "https://x.com"
    
    async def parse_tweets(self, page: Page, query_used: str = "") -> List[Dict[str, Any]]:
        """
        Parse all visible tweets on the page.
        
        Args:
            page: Playwright page object
            query_used: The search query used for this crawl
            
        Returns:
            List of parsed tweet dictionaries
        """
        tweets = []
        
        try:
            # Find all tweet articles
            tweet_articles = await page.query_selector_all("article[data-testid='tweet']")
            
            logger.debug(f"Found {len(tweet_articles)} tweet articles to parse")
            
            for article in tweet_articles:
                try:
                    tweet_data = await self._parse_single_tweet(article, page, query_used)
                    if tweet_data and tweet_data.get("tweet_id"):
                        tweets.append(tweet_data)
                except Exception as e:
                    logger.warning(f"Failed to parse individual tweet: {e}")
                    continue
            
            logger.info(f"Successfully parsed {len(tweets)} tweets")
            return tweets
            
        except Exception as e:
            logger.error(f"Error parsing tweets: {e}")
            return tweets
    
    async def _parse_single_tweet(
        self, 
        article: ElementHandle, 
        page: Page,
        query_used: str = ""
    ) -> Optional[Dict[str, Any]]:
        """
        Parse a single tweet article element.
        
        Args:
            article: The tweet article element
            page: Playwright page object
            query_used: The search query used
            
        Returns:
            Dictionary containing tweet data or None if parsing fails
        """
        try:
            tweet_data: Dict[str, Any] = {}
            
            # Extract tweet ID from URL or data attribute
            tweet_data["tweet_id"] = await self._extract_tweet_id(article, page)
            if not tweet_data["tweet_id"]:
                return None
            
            # Extract user information
            user_info = await self._extract_user_info(article, page)
            tweet_data.update(user_info)
            
            # Extract tweet text
            tweet_data["full_text"] = await self._extract_tweet_text(article)
            
            # Extract hashtags and mentions from text
            tweet_data["hashtags"] = json.dumps(self._extract_hashtags(tweet_data["full_text"]))
            tweet_data["mentions"] = json.dumps(self._extract_mentions(tweet_data["full_text"]))
            
            # Extract timestamp
            tweet_data["created_at"] = await self._extract_timestamp(article, page)
            
            # Extract engagement metrics
            stats = await self._extract_stats(article, page)
            tweet_data.update(stats)
            
            # Set language (default to Indonesian for our use case)
            tweet_data["language"] = "id"
            
            # Add query used
            tweet_data["query_used"] = query_used
            
            # Construct tweet URL
            tweet_data["tweet_url"] = f"{self.base_url}/{tweet_data['username']}/status/{tweet_data['tweet_id']}"
            
            return tweet_data
            
        except Exception as e:
            logger.warning(f"Error parsing single tweet: {e}")
            return None
    
    async def _extract_tweet_id(
        self, 
        article: ElementHandle, 
        page: Page
    ) -> Optional[str]:
        """Extract the tweet ID from the article element."""
        try:
            # Try to find the tweet link with status
            link = await article.query_selector("a[href*='/status/']")
            if link:
                href = await link.get_attribute("href")
                if href:
                    # Extract tweet ID from URL
                    match = re.search(r'/status/(\d+)', href)
                    if match:
                        return match.group(1)
            
            # Alternative: try data-tweet-id attribute if available
            tweet_id = await article.get_attribute("data-tweet-id")
            if tweet_id:
                return tweet_id
                
        except Exception as e:
            logger.debug(f"Could not extract tweet ID: {e}")
        
        return None
    
    async def _extract_user_info(
        self, 
        article: ElementHandle, 
        page: Page
    ) -> Dict[str, Any]:
        """Extract username, display name, profile URL, and verified status."""
        user_info = {
            "username": "",
            "display_name": "",
            "profile_url": "",
            "verified": False
        }
        
        try:
            # Find the user name container
            user_name_elem = await article.query_selector("[data-testid='User-Name']")
            if user_name_elem:
                # Get display name (first span typically)
                spans = await user_name_elem.query_selector_all("span")
                if len(spans) >= 2:
                    # First span is usually display name
                    display_name = await spans[0].inner_text()
                    user_info["display_name"] = display_name.strip()
                
                # Get username from href
                link = await user_name_elem.query_selector("a")
                if link:
                    href = await link.get_attribute("href")
                    if href:
                        # Extract username from URL
                        username_match = re.match(r'/([^/]+)', href)
                        if username_match:
                            user_info["username"] = username_match.group(1)
                            user_info["profile_url"] = f"{self.base_url}{href}"
                
                # Check for verified badge
                verified_badge = await user_name_elem.query_selector("[data-testid='icon-verified']")
                user_info["verified"] = verified_badge is not None
                
        except Exception as e:
            logger.debug(f"Could not extract user info: {e}")
        
        return user_info
    
    async def _extract_tweet_text(self, article: ElementHandle) -> str:
        """Extract the full tweet text."""
        try:
            text_elem = await article.query_selector("[data-testid='tweetText']")
            if text_elem:
                text = await text_elem.inner_text()
                return text.strip()
        except Exception as e:
            logger.debug(f"Could not extract tweet text: {e}")
        
        return ""
    
    async def _extract_timestamp(
        self, 
        article: ElementHandle, 
        page: Page
    ) -> str:
        """Extract and normalize the tweet timestamp."""
        try:
            time_elem = await article.query_selector("time")
            if time_elem:
                datetime_attr = await time_elem.get_attribute("datetime")
                if datetime_attr:
                    # Parse ISO format datetime
                    dt = datetime.fromisoformat(datetime_attr.replace('Z', '+00:00'))
                    return dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception as e:
            logger.debug(f"Could not extract timestamp: {e}")
        
        # Fallback to current time
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    async def _extract_stats(
        self, 
        article: ElementHandle, 
        page: Page
    ) -> Dict[str, int]:
        """Extract engagement statistics (replies, reposts, likes, views)."""
        stats = {
            "reply_count": 0,
            "repost_count": 0,
            "like_count": 0,
            "view_count": 0
        }
        
        try:
            # Find all stat elements
            stat_groups = await article.query_selector_all("[role='group']")
            
            for group in stat_groups:
                text_content = await group.inner_text()
                
                # Reply count
                if "Reply" in text_content or "Balas" in text_content:
                    count = await self._extract_number_from_stat(group)
                    stats["reply_count"] = count
                
                # Repost count
                elif "Repost" in text_content or "Reposts" in text_content:
                    count = await self._extract_number_from_stat(group)
                    stats["repost_count"] = count
                
                # Like count
                elif "Like" in text_content or "Likes" in text_content or "Sukai" in text_content:
                    count = await self._extract_number_from_stat(group)
                    stats["like_count"] = count
                
                # View count
                elif "View" in text_content or "Views" in text_content or "Kali dilihat" in text_content:
                    count = await self._extract_number_from_stat(group)
                    stats["view_count"] = count
                    
        except Exception as e:
            logger.debug(f"Could not extract stats: {e}")
        
        return stats
    
    async def _extract_number_from_stat(self, element: ElementHandle) -> int:
        """Extract numeric value from a stat element."""
        try:
            spans = await element.query_selector_all("span")
            for span in spans:
                text = await span.inner_text()
                # Remove commas and extract number
                text = text.replace(",", "").strip()
                
                # Handle abbreviated numbers (K, M, B)
                if "K" in text.upper():
                    num = float(text.replace("K", "").replace("k", "")) * 1000
                elif "M" in text.upper():
                    num = float(text.replace("M", "").replace("m", "")) * 1000000
                elif "B" in text.upper():
                    num = float(text.replace("B", "").replace("b", "")) * 1000000000
                else:
                    try:
                        num = float(text)
                    except ValueError:
                        continue
                
                return int(num)
        except Exception as e:
            logger.debug(f"Could not extract number: {e}")
        
        return 0
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from tweet text."""
        if not text:
            return []
        
        pattern = r'#\w+'
        hashtags = re.findall(pattern, text, re.UNICODE)
        return list(set(hashtags))  # Remove duplicates
    
    def _extract_mentions(self, text: str) -> List[str]:
        """Extract @mentions from tweet text."""
        if not text:
            return []
        
        pattern = r'@\w+'
        mentions = re.findall(pattern, text, re.UNICODE)
        return list(set(mentions))  # Remove duplicates
