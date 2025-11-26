import os
import logging
from loguru import logger
from bot.config import settings
import sys
from typing import Any


class InterceptHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        # Get corresponding Loguru level if it exists
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message
        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def setup_logging():
    """Setup logging configuration"""
    # Remove default handlers
    logger.remove()

    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)

    # Add file handler with rotation
    logger.add(
        "logs/hh_bot.log",
        rotation="100 MB",
        retention="10 days",
        level=settings.log_level.upper(),
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {name}:{line} | {message}",
        backtrace=True,
        diagnose=True
    )

    # Add console handler
    logger.add(
        sys.stderr,
        level=settings.log_level.upper(),
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {name}:{line} | {message}",
        backtrace=True,
        diagnose=True
    )

    # Intercept standard logging
    logging.basicConfig(handlers=[InterceptHandler()], level=0)

    logger.info("Logging setup complete")


def get_logger(name: str):
    """Get a logger instance with the specified name"""
    return logger


# Convenience functions
def log_info(message: str, **kwargs: Any):
    logger.info(message, **kwargs)


def log_error(message: str, **kwargs: Any):
    logger.error(message, **kwargs)


def log_warning(message: str, **kwargs: Any):
    logger.warning(message, **kwargs)


def log_success(message: str, **kwargs: Any):
    logger.success(message, **kwargs)


def log_debug(message: str, **kwargs: Any):
    logger.debug(message, **kwargs)