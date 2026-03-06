from utils.config_loader import load_logging_config
import logging
from logging.handlers import RotatingFileHandler


def setup_logger():
    """
    Create a logger using config.toml.

    Raises:
        Exception: If loading the config fails.
    """
    try:
        config = load_logging_config()
    except Exception as e:
        raise Exception(f"Failed to load config: {e}")

    logger = logging.getLogger()
    logger.setLevel(config["log_level"])

    if logger.handlers:
        logger.handlers.clear()

    file_handler = RotatingFileHandler(
        filename=f"logs/{config['log_file']}",
        maxBytes=config["max_log_size"],
        backupCount=config["backup_count"],
    )

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(module)s - %(funcName)s(): %(message)s"
    )

    file_handler.setLevel(config["log_level"])
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger
