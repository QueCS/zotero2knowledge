from utils import setup_logger
import sqlite3
import os
import time

logger = setup_logger()


def get_collections(
    db_path: str, file_extension: str, max_retries: int = 6, retry_delay: int = 5
) -> list[str]:
    """
    Retrieve Zotero collection names containing at least one file of the specified extension.

    Args:
        db_path (str): Path to the SQLite database file.
        file_extension (str): File extension to search for (e.g., "pdf", "docx").
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        list[str]: A list of found collection names.

    Raises:
        SystemExit: If the database file does not exist, or if all retry attempts fail due to a database error or unexpected exception.
    """
    if not os.path.exists(db_path):
        logger.critical(f"No database file at specified path: {db_path}")
        exit(1)

    for attempt in range(max_retries):
        connector = None
        try:
            connector = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = connector.cursor()

            query = f"""
            SELECT DISTINCT c.collectionName
            FROM collections c
            JOIN collectionItems ci ON c.collectionID = ci.collectionID
            JOIN items i ON ci.itemID = i.itemID
            JOIN itemAttachments ia ON ia.parentItemID = i.itemID
            WHERE ia.contentType LIKE '%{file_extension}%' OR ia.path LIKE '%.{file_extension}'
            """

            cursor.execute(query)
            results = cursor.fetchall()

            if not results:
                logger.info(f"No collection found containing .{file_extension} files")
                return []

            else:
                collection_names = [row[0] for row in results]
                logger.debug(
                    "Collections containing at least one .%s file: %s",
                    file_extension,
                    ", ".join(collection_names),
                )
                return collection_names

        except sqlite3.Error as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to access the database (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to access the database (attempt {attempt + 1}/{max_retries}): {e}"
                )
                exit(1)

        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to access the database (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to access the database (attempt {attempt + 1}/{max_retries}): {e}"
                )
                exit(1)

        finally:
            if connector is not None:
                connector.close()
