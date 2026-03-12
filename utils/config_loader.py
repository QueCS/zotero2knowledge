import tomli
import logging
import os
from urllib.parse import urlparse


def load_logging_config(config_path: str = "config.toml") -> dict:
    """
    Load and parse config from TOML file.

    Args:
        config_path: Path to TOML file (default: "config.toml").

    Returns:
        dict: A dictionary containing the following keys:
            - log_level (int): The logging level as an integer.
            - log_file (str): Path to the log file.
            - max_log_size (int): Maximum log file size in bytes.
            - backup_count (int): Number of backup log files to keep.
            - enable_stdout (bool): Whether to enable stdout logging.

    Raises:
        FileNotFoundError: If config file doesn’t exist.
        ValueError: If max_log_size or backup_count are not integers.
        TypeError: If enable_stdout is not a boolean.
        Exception: If any other error occurs.
    """
    try:
        with open(config_path, "rb") as f:
            config = tomli.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found at {config_path}")
    except Exception as e:
        raise Exception(f"Failed to parse {config_path}: {e}")

    try:
        log_level = config.get("LOGGING", {}).get("level", "INFO").upper()
        if log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError(
                f"Invalid log_level: {log_level}. Must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL"
            )
        log_level_int = getattr(logging, log_level, logging.INFO)
    except Exception as e:
        raise Exception(f"Failed to parse log_level {e}")

    try:
        log_file = config.get("LOGGING", {}).get("log_file", "zotero2knowledge.log")
    except Exception as e:
        raise Exception(f"Failed to parse log_file {e}")

    try:
        max_log_size = config.get("LOGGING", {}).get("max_log_size", 5) * 1024 * 1024
        max_log_size_int = int(max_log_size)
    except ValueError:
        raise ValueError(f"Invalid max_log_size: {max_log_size}. Must be an integer")
    except Exception as e:
        raise Exception(f"Failed to parse max_log_size {e}")

    try:
        backup_count = config.get("LOGGING", {}).get("backup_count", 4)
        backup_count_int = int(backup_count)
    except ValueError:
        raise ValueError(f"Invalid backup_count: {backup_count}. Must be an integer")
    except Exception as e:
        raise Exception(f"Failed to parse backup_count {e}")

    try:
        enable_stdout = config.get("LOGGING", {}).get("enable_stdout")
        if not isinstance(enable_stdout, bool):
            raise TypeError(
                f"Config enable_stdout must be a bool, got {type(enable_stdout).__name__} instead"
            )
    except Exception as e:
        raise Exception(f"Failed to parse user_name {e}")

    return {
        "log_level": log_level_int,
        "log_file": log_file,
        "max_log_size": max_log_size_int,
        "backup_count": backup_count_int,
        "enable_stdout": enable_stdout,
    }


def load_openwebui_config(config_path: str = "config.toml") -> dict:
    """
    Load and parse config from TOML file.

    Args:
        config_path: Path to TOML file (default: "config.toml").

    Returns:
        dict: A dictionary containing the following keys:
            - url (str): The Open WebUI base URL.
            - user_name (str): The Open WebUI username.
            - user_api_key (str): The Open WebUI API key, which must start with "sk-".

    Raises:
        FileNotFoundError: If config file doesn’t exist.
        ValueError: If the URL is invalid or the API key does not start with "sk-".
        TypeError: If user_name or user_api_key are not strings.
        Exception: If any other error occurs.
    """
    try:
        with open(config_path, "rb") as f:
            config = tomli.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found at {config_path}")
    except Exception as e:
        raise Exception(f"Failed to parse {config_path}: {e}")

    try:
        url = config.get("OPENWEBUI", {}).get("url")
        parsed_url = urlparse(url)
        if not all([parsed_url.scheme, parsed_url.netloc]):
            raise ValueError(f"Invalid URL: {url}")
    except ValueError as ve:
        raise ValueError(f"URL validation failed: {ve}")
    except Exception as e:
        raise Exception(f"Failed to parse url {e}")

    try:
        user_name = config.get("OPENWEBUI", {}).get("user_name")
        if not isinstance(user_name, str):
            raise TypeError(
                f"Config user_name must be a string, got {type(user_name).__name__} instead"
            )
    except Exception as e:
        raise Exception(f"Failed to parse user_name {e}")

    try:
        user_api_key = config.get("OPENWEBUI", {}).get("user_api_key")
        if not isinstance(user_api_key, str):
            raise TypeError(
                f"Config user_api_key must be a string starting with 'sk-', got {type(user_api_key).__name__} instead"
            )
        if not user_api_key.startswith("sk-"):
            raise ValueError("OpenWebUI API key must start with 'sk-'")
    except Exception as e:
        raise Exception(f"Failed to parse user_api_key {e}")

    return {
        "url": url,
        "user_name": user_name,
        "user_api_key": user_api_key,
    }


def load_main_config(config_path: str = "config.toml") -> dict:
    """
    Load and parse config from TOML file.

    Args:
        config_path: Path to TOML file (default: "config.toml").

    Returns:
        dict: A dictionary containing the following keys:
            - update_delay (int): Delay between updates.
            - allowed_types (list): List of allowed file types.

    Raises:
        FileNotFoundError: If config file doesn’t exist.
        TypeError: If update_delay is not an integer or allowed_types is not a list.
        Exception: If any other error occurs.
    """
    try:
        with open(config_path, "rb") as f:
            config = tomli.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found at {config_path}")
    except Exception as e:
        raise Exception(f"Failed to parse {config_path}: {e}")

    try:
        update_delay = config.get("MAIN", {}).get("update_delay")
        if not isinstance(update_delay, int):
            raise TypeError(
                f"Config update_delay must be a string, got {type(update_delay).__name__} instead"
            )
    except Exception as e:
        raise Exception(f"Failed to parse update_delay {e}")

    try:
        allowed_types = config.get("MAIN", {}).get("allowed_types")
        if not isinstance(allowed_types, list):
            raise TypeError(
                f"Config update_delay must be a list, got {type(update_delay).__name__} instead"
            )
    except Exception as e:
        raise Exception(f"Failed to parse update_delay {e}")

    return {
        "update_delay": update_delay,
        "allowed_types": allowed_types,
    }


def load_zotero_config(config_path: str = "config.toml") -> dict:
    """
    Load and parse config from TOML file.

    Args:
        config_path: Path to TOML file (default: "config.toml").

    Returns:
        str: The validated path to the Zotero SQLite database.

    Raises:
        FileNotFoundError: If config file or database file doesn’t exist.
        TypeError: If db_path is not a string.
        ValueError: If database file path is invalid.
        Exception: If any other error occurs.
    """
    try:
        with open(config_path, "rb") as f:
            config = tomli.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found at {config_path}")
    except Exception as e:
        raise Exception(f"Failed to parse {config_path}: {e}")

    try:
        db_path = config.get("ZOTERO", {}).get("db_path")
        if not isinstance(db_path, str):
            raise TypeError(
                f"Config db_path must be a string, got {type(db_path).__name__} instead"
            )
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"Path '{db_path}' does not exist")
    except Exception as e:
        raise Exception(f"Failed to parse db_path {e}")

    try:
        storage_directory = config.get("ZOTERO", {}).get("storage_directory")
        if not isinstance(storage_directory, str):
            raise TypeError(
                f"Config storage_directory must be a string, got {type(storage_directory).__name__} instead"
            )
        if not os.path.exists(storage_directory):
            raise FileNotFoundError(f"Path '{storage_directory}' does not exist")
    except Exception as e:
        raise Exception(f"Failed to parse storage_directory {e}")

    return {"db_path": db_path, "storage_directory": storage_directory}
