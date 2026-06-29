"""
Logging module for X Crawler.
Configures Loguru for structured logging.
"""

import sys
from loguru import logger
from app.config import LOG_FILE, LOG_LEVEL, LOG_ROTATION, LOG_RETENTION


def setup_logger() -> None:
    """
    Configure the application logger with console and file handlers.
    
    The logger outputs to both console (stdout) and a rotating file.
    """
    # Remove default handler
    logger.remove()
    
    # Add console handler with color
    logger.add(
        sys.stdout,
        level=LOG_LEVEL,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
    )
    
    # Add file handler with rotation
    logger.add(
        LOG_FILE,
        level=LOG_LEVEL,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation=LOG_ROTATION,
        retention=LOG_RETENTION,
        compression="zip",
    )
    
    logger.info("Logger initialized successfully")


def get_logger(name: str = __name__):
    """
    Get a logger instance with the specified name.
    
    Args:
        name: The name of the logger (typically __name__)
        
    Returns:
        A configured logger instance
    """
    return logger.bind(name=name)
