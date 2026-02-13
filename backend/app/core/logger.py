"""Logger configuration"""
import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logger(name: str = "iknow_backend") -> logging.Logger:
    """Setup application logger with console and file output"""

    # Log format
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # Get or create logger
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    # Clear existing handlers
    logger.handlers.clear()

    # Create logs directory
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    logs_dir = os.path.join(project_root, "logs")
    os.makedirs(logs_dir, exist_ok=True)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler with rotation (10MB max, keep 5 backup files)
    log_file = os.path.join(logs_dir, "iknow_backend.log")
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)  # File gets all DEBUG level logs
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Separate error log file
    error_log_file = os.path.join(logs_dir, "iknow_backend_error.log")
    error_handler = RotatingFileHandler(
        error_log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)

    logger.info(f"📁 Logging initialized. Logs directory: {logs_dir}")

    return logger


# Get default logger
logger = setup_logger()
