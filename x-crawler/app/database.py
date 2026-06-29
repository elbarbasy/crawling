"""
Database module for X Crawler.
Handles SQLite database operations using aiosqlite.
"""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import aiosqlite
from app.config import DATABASE_PATH
from app.logger import get_logger

logger = get_logger(__name__)


class Database:
    """
    Async SQLite database manager for storing crawled tweets.
    
    Implements singleton pattern to ensure single connection pool.
    """
    
    _instance: Optional["Database"] = None
    _lock: asyncio.Lock = asyncio.Lock()
    
    def __new__(cls) -> "Database":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self) -> None:
        self.db_path: Path = DATABASE_PATH
        self.connection: Optional[aiosqlite.Connection] = None
        self._initialized: bool = False
    
    async def initialize(self) -> None:
        """Initialize the database connection and create tables."""
        async with self._lock:
            if self._initialized:
                return
            
            try:
                self.connection = await aiosqlite.connect(self.db_path)
                await self._create_tables()
                self._initialized = True
                logger.info(f"Database initialized at {self.db_path}")
            except Exception as e:
                logger.error(f"Failed to initialize database: {e}")
                raise
    
    async def _create_tables(self) -> None:
        """Create the tweets table if it doesn't exist."""
        create_table_query = """
        CREATE TABLE IF NOT EXISTS tweets (
            tweet_id TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            display_name TEXT,
            created_at TEXT,
            full_text TEXT,
            hashtags TEXT,
            mentions TEXT,
            reply_count INTEGER DEFAULT 0,
            repost_count INTEGER DEFAULT 0,
            like_count INTEGER DEFAULT 0,
            view_count INTEGER DEFAULT 0,
            verified INTEGER DEFAULT 0,
            language TEXT DEFAULT 'id',
            profile_url TEXT,
            tweet_url TEXT,
            query_used TEXT,
            crawled_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        create_index_1 = "CREATE INDEX IF NOT EXISTS idx_created_at ON tweets(created_at);"
        create_index_2 = "CREATE INDEX IF NOT EXISTS idx_username ON tweets(username);"
        create_index_3 = "CREATE INDEX IF NOT EXISTS idx_crawled_at ON tweets(crawled_at);"
        
        async with self.connection.cursor() as cursor:
            await cursor.execute(create_table_query)
            await cursor.execute(create_index_1)
            await cursor.execute(create_index_2)
            await cursor.execute(create_index_3)
            await self.connection.commit()
        
        logger.debug("Database tables created successfully")
    
    async def insert_tweet(self, tweet_data: Dict[str, Any]) -> bool:
        """
        Insert a single tweet into the database.
        
        Args:
            tweet_data: Dictionary containing tweet information
            
        Returns:
            True if inserted successfully, False if duplicate
        """
        if not self.connection:
            logger.error("Database not initialized")
            return False
        
        try:
            insert_query = """
            INSERT OR IGNORE INTO tweets (
                tweet_id, username, display_name, created_at, full_text,
                hashtags, mentions, reply_count, repost_count, like_count,
                view_count, verified, language, profile_url, tweet_url,
                query_used
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            values = (
                tweet_data.get("tweet_id"),
                tweet_data.get("username"),
                tweet_data.get("display_name"),
                tweet_data.get("created_at"),
                tweet_data.get("full_text"),
                tweet_data.get("hashtags", "[]"),
                tweet_data.get("mentions", "[]"),
                tweet_data.get("reply_count", 0),
                tweet_data.get("repost_count", 0),
                tweet_data.get("like_count", 0),
                tweet_data.get("view_count", 0),
                1 if tweet_data.get("verified", False) else 0,
                tweet_data.get("language", "id"),
                tweet_data.get("profile_url"),
                tweet_data.get("tweet_url"),
                tweet_data.get("query_used", ""),
            )
            
            async with self.connection.cursor() as cursor:
                await cursor.execute(insert_query, values)
                await self.connection.commit()
                
                if cursor.rowcount > 0:
                    logger.debug(f"Inserted tweet {tweet_data.get('tweet_id')}")
                    return True
                else:
                    logger.debug(f"Duplicate tweet skipped: {tweet_data.get('tweet_id')}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error inserting tweet: {e}")
            return False
    
    async def insert_tweets_batch(self, tweets: List[Dict[str, Any]]) -> int:
        """
        Insert multiple tweets in a batch.
        
        Args:
            tweets: List of tweet dictionaries
            
        Returns:
            Number of tweets successfully inserted
        """
        if not self.connection:
            logger.error("Database not initialized")
            return 0
        
        count = 0
        for tweet in tweets:
            if await self.insert_tweet(tweet):
                count += 1
        
        return count
    
    async def tweet_exists(self, tweet_id: str) -> bool:
        """
        Check if a tweet already exists in the database.
        
        Args:
            tweet_id: The tweet ID to check
            
        Returns:
            True if exists, False otherwise
        """
        if not self.connection:
            return False
        
        try:
            query = "SELECT 1 FROM tweets WHERE tweet_id = ? LIMIT 1"
            async with self.connection.cursor() as cursor:
                await cursor.execute(query, (tweet_id,))
                result = await cursor.fetchone()
                return result is not None
        except Exception as e:
            logger.error(f"Error checking tweet existence: {e}")
            return False
    
    async def get_statistics(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary containing various statistics
        """
        if not self.connection:
            return {}
        
        try:
            stats = {}
            
            # Total tweets
            async with self.connection.cursor() as cursor:
                await cursor.execute("SELECT COUNT(*) FROM tweets")
                result = await cursor.fetchone()
                stats["total_tweets"] = result[0] if result else 0
                
                # Tweets per query
                await cursor.execute("""
                    SELECT query_used, COUNT(*) as count 
                    FROM tweets 
                    WHERE query_used != '' 
                    GROUP BY query_used
                """)
                results = await cursor.fetchall()
                stats["tweets_per_query"] = {row[0]: row[1] for row in results}
                
                # Database size
                await cursor.execute("PRAGMA page_count")
                page_count = await cursor.fetchone()
                await cursor.execute("PRAGMA page_size")
                page_size = await cursor.fetchone()
                if page_count and page_size:
                    stats["database_size_bytes"] = page_count[0] * page_size[0]
                    stats["database_size_mb"] = round(stats["database_size_bytes"] / (1024 * 1024), 2)
                
                # Recent tweets (last hour)
                await cursor.execute("""
                    SELECT COUNT(*) FROM tweets 
                    WHERE crawled_at >= datetime('now', '-1 hour')
                """)
                result = await cursor.fetchone()
                stats["tweets_last_hour"] = result[0] if result else 0
                
                # Unique users
                await cursor.execute("SELECT COUNT(DISTINCT username) FROM tweets")
                result = await cursor.fetchone()
                stats["unique_users"] = result[0] if result else 0
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}
    
    async def get_all_tweets(self) -> List[Dict[str, Any]]:
        """
        Retrieve all tweets from the database.
        
        Returns:
            List of tweet dictionaries
        """
        if not self.connection:
            return []
        
        try:
            query = "SELECT * FROM tweets ORDER BY created_at DESC"
            async with self.connection.cursor() as cursor:
                cursor.row_factory = aiosqlite.Row
                await cursor.execute(query)
                rows = await cursor.fetchall()
                
                tweets = []
                for row in rows:
                    tweet_dict = dict(row)
                    # Convert verified back to boolean
                    tweet_dict["verified"] = bool(tweet_dict.get("verified", 0))
                    tweets.append(tweet_dict)
                
                return tweets
        except Exception as e:
            logger.error(f"Error retrieving tweets: {e}")
            return []
    
    async def backup_database(self, backup_path: Path) -> bool:
        """
        Create a backup of the database.
        
        Args:
            backup_path: Path where backup should be saved
            
        Returns:
            True if successful, False otherwise
        """
        if not self.connection:
            return False
        
        try:
            # Ensure parent directory exists
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Use SQLite backup API
            async with aiosqlite.connect(backup_path) as backup_conn:
                await self.connection.backup(backup_conn)
            
            logger.info(f"Database backed up to {backup_path}")
            return True
        except Exception as e:
            logger.error(f"Error backing up database: {e}")
            return False
    
    async def close(self) -> None:
        """Close the database connection."""
        if self.connection:
            await self.connection.close()
            logger.info("Database connection closed")
        self._initialized = False
