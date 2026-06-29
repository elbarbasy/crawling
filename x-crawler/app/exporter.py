"""
Exporter module for X Crawler.
Handles data export to CSV, Excel, and JSON formats.
"""

import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import pandas as pd
from app.logger import get_logger
from app.database import Database
from app.config import DEFAULT_EXPORT_PATH

logger = get_logger(__name__)


class DataExporter:
    """
    Exports crawled tweet data to various formats.
    
    Supports CSV, Excel (XLSX), and JSON export formats.
    """
    
    def __init__(self, database: Database):
        """
        Initialize the exporter.
        
        Args:
            database: Database instance to fetch data from
        """
        self.database = database
        self.export_path = DEFAULT_EXPORT_PATH
    
    async def export_all(
        self, 
        format: str = "all",
        filename_prefix: Optional[str] = None
    ) -> Dict[str, Path]:
        """
        Export all tweets to specified format(s).
        
        Args:
            format: Export format ('csv', 'excel', 'json', or 'all')
            filename_prefix: Optional prefix for output filenames
            
        Returns:
            Dictionary mapping format to output file path
        """
        # Fetch all tweets from database
        tweets = await self.database.get_all_tweets()
        
        if not tweets:
            logger.warning("No tweets to export")
            return {}
        
        # Prepare data for export
        df = self._prepare_dataframe(tweets)
        
        # Generate filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prefix = filename_prefix or "tweets"
        
        results = {}
        
        if format in ["csv", "all"]:
            csv_path = await self._export_csv(df, f"{prefix}_{timestamp}.csv")
            if csv_path:
                results["csv"] = csv_path
        
        if format in ["excel", "all"]:
            excel_path = await self._export_excel(df, f"{prefix}_{timestamp}.xlsx")
            if excel_path:
                results["excel"] = excel_path
        
        if format in ["json", "all"]:
            json_path = await self._export_json(tweets, f"{prefix}_{timestamp}.json")
            if json_path:
                results["json"] = json_path
        
        if results:
            logger.info(f"Exported {len(tweets)} tweets to {len(results)} format(s)")
        
        return results
    
    def _prepare_dataframe(self, tweets: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        Convert tweet data to a pandas DataFrame.
        
        Args:
            tweets: List of tweet dictionaries
            
        Returns:
            Pandas DataFrame with tweet data
        """
        # Process tweets for better readability
        processed_tweets = []
        
        for tweet in tweets:
            processed = tweet.copy()
            
            # Parse JSON strings for hashtags and mentions
            try:
                import json as json_lib
                if isinstance(processed.get("hashtags"), str):
                    processed["hashtags"] = ", ".join(json_lib.loads(processed["hashtags"]))
                if isinstance(processed.get("mentions"), str):
                    processed["mentions"] = ", ".join(json_lib.loads(processed["mentions"]))
            except Exception:
                pass
            
            # Convert verified to Yes/No
            processed["verified"] = "Yes" if processed.get("verified") else "No"
            
            processed_tweets.append(processed)
        
        # Create DataFrame with column ordering
        columns = [
            "tweet_id",
            "username",
            "display_name",
            "created_at",
            "full_text",
            "hashtags",
            "mentions",
            "reply_count",
            "repost_count",
            "like_count",
            "view_count",
            "verified",
            "language",
            "profile_url",
            "tweet_url",
            "query_used",
            "crawled_at",
        ]
        
        df = pd.DataFrame(processed_tweets, columns=columns)
        
        return df
    
    async def _export_csv(self, df: pd.DataFrame, filename: str) -> Optional[Path]:
        """
        Export DataFrame to CSV.
        
        Args:
            df: DataFrame to export
            filename: Output filename
            
        Returns:
            Path to exported file or None if failed
        """
        try:
            filepath = self.export_path / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Use async file writing
            await asyncio.to_thread(
                df.to_csv, 
                filepath, 
                index=False, 
                encoding='utf-8-sig'  # UTF-8 with BOM for Excel compatibility
            )
            
            logger.info(f"Exported CSV to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return None
    
    async def _export_excel(self, df: pd.DataFrame, filename: str) -> Optional[Path]:
        """
        Export DataFrame to Excel.
        
        Args:
            df: DataFrame to export
            filename: Output filename
            
        Returns:
            Path to exported file or None if failed
        """
        try:
            filepath = self.export_path / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Use async file writing
            await asyncio.to_thread(
                df.to_excel,
                filepath,
                index=False,
                engine='openpyxl',
                sheet_name='Tweets'
            )
            
            logger.info(f"Exported Excel to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Excel export failed: {e}")
            return None
    
    async def _export_json(self, tweets: List[Dict[str, Any]], filename: str) -> Optional[Path]:
        """
        Export tweets to JSON.
        
        Args:
            tweets: List of tweet dictionaries
            filename: Output filename
            
        Returns:
            Path to exported file or None if failed
        """
        try:
            filepath = self.export_path / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # Use async file writing
            async def write_json():
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(tweets, f, indent=2, ensure_ascii=False)
            
            await asyncio.to_thread(write_json)
            
            logger.info(f"Exported JSON to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"JSON export failed: {e}")
            return None
    
    async def export_by_query(
        self, 
        query: str, 
        format: str = "csv"
    ) -> Optional[Path]:
        """
        Export tweets for a specific query.
        
        Args:
            query: The search query to filter by
            format: Export format ('csv', 'excel', or 'json')
            
        Returns:
            Path to exported file or None if failed
        """
        try:
            # Get all tweets
            tweets = await self.database.get_all_tweets()
            
            # Filter by query
            filtered_tweets = [t for t in tweets if t.get("query_used") == query]
            
            if not filtered_tweets:
                logger.warning(f"No tweets found for query: {query}")
                return None
            
            # Sanitize query for filename
            safe_query = query.replace('"', '').replace('#', 'hash_').replace(' ', '_')[:50]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"query_{safe_query}_{timestamp}"
            
            # Export based on format
            if format == "csv":
                df = self._prepare_dataframe(filtered_tweets)
                return await self._export_csv(df, f"{filename}.csv")
            elif format == "excel":
                df = self._prepare_dataframe(filtered_tweets)
                return await self._export_excel(df, f"{filename}.xlsx")
            elif format == "json":
                return await self._export_json(filtered_tweets, f"{filename}.json")
            else:
                logger.error(f"Unknown export format: {format}")
                return None
                
        except Exception as e:
            logger.error(f"Query export failed: {e}")
            return None
