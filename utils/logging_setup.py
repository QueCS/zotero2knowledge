import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from utils.config_loader import load_logging_config


def setup_logger():
    """
    Create a logger using config.toml.
    """
    config = load_logging_config()

    logger = logging.getLogger()
    log_level_str = config["log_level"]
    logger.setLevel(log_level_str)

    if log_level_str == "DEBUG":
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s %(module)s - %(funcName)s: %(message)s"
        )
    else:
        formatter = logging.Formatter("%(asctime)s %(levelname)s: %(message)s")

    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    log_file_path = os.path.join(log_dir, config["log_file"])

    if logger.handlers:
        logger.handlers.clear()

    file_handler = RotatingFileHandler(
        filename=log_file_path,
        maxBytes=config["max_log_size"],
        backupCount=config["backup_count"],
    )
    file_handler.setLevel(config["log_level"])
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    if config["enable_stdout"]:
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setLevel(config["log_level"])
        stdout_handler.setFormatter(formatter)
        logger.addHandler(stdout_handler)

    return logger
