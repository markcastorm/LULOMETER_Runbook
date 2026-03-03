"""
LULOMETER Pipeline - Logger Setup
Centralized logging configuration for the pipeline.
"""

import logging
import os
from pathlib import Path

import config


def setup_logger():
    """
    Initialize and configure the logger for the pipeline.

    Creates:
        - Console handler (INFO level)
        - File handler (DEBUG level) in timestamped logs folder

    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logs directory with timestamp
    log_dir = Path(config.LOGS_DIR) / config.RUN_TIMESTAMP
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / f"lulometer_{config.RUN_TIMESTAMP}.log"

    # Create logger
    logger = logging.getLogger("LULOMETER")
    logger.setLevel(logging.DEBUG)

    # Clear existing handlers (prevents duplicate logs on re-import)
    logger.handlers.clear()

    # Create formatters
    console_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S"
    )
    file_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console handler - INFO level
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)

    # File handler - DEBUG level
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)

    # Silence noisy third-party libraries
    logging.getLogger("selenium").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("undetected_chromedriver").setLevel(logging.WARNING)

    # Log initialization info
    logger.info("=" * 60)
    logger.info("LULOMETER PIPELINE - Logger Initialized")
    logger.info("=" * 60)
    logger.info(f"Run timestamp: {config.RUN_TIMESTAMP}")
    logger.info(f"Log file: {log_file}")
    logger.debug(f"Debug mode: {config.DEBUG_MODE}")

    return logger


# Initialize logger on module import
logger = setup_logger()
