import os
import shutil
import sqlite3
import tempfile
import time
from datetime import datetime

from utils import setup_logger

logger = setup_logger()


def get_zotero_data(
    db_path: str,
    allowed_types: list[str] = ["pdf"],
    max_retries: int = 6,
    retry_delay: int = 5,
    collection_knowledge_name: str = "Zotero2Knowledge",
) -> list[dict]:
    """
    Retrieve data from a Zotero SQLite database.
    Output is filtered by file extension.

    Args:
        db_path (str): Path to the Zotero SQLite database.
        allowed_types (list[str], optional): List of file extensions to be included in output.
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
    list[dict]: A list of dictionaries, each containing:
        - item_id (str): The ID of the Zotero item.
        - item_name (str): The name of the item.
        - item_type (str): The file extension of the item.
        - item_path (str): The full path to the item.
        - last_modified (int): When the item was last modified as a Unix timestamp.
        - collection_id (int): The ID of the collection.
        - collection_name (str): The name of the collection.
        - collection_parent (str|None): The name of the parent collection, if any.
        - collection_path (str): The full path of the collection (e.g., "Parent/Child").
        - collection_knowledge_name (str): The name of the main knowledge (Defaults to 'Zotero2Knowledge').

    Raises:
        SystemExit: If the database file does not exist, or if all retry attempts fail.
    """
    logger.info("Reading zotero database...")
    if not os.path.exists(db_path):
        logger.critical(f"No database file at specified path: {db_path}")
        exit(1)

    storage_dir = os.path.join(os.path.dirname(db_path), "storage/")

    for attempt in range(max_retries):
        connector = None
        try:
            temp_db_path = tempfile.mktemp(suffix=".sqlite")
            shutil.copy2(db_path, temp_db_path)
            connector = sqlite3.connect(f"file:{temp_db_path}?mode=ro", uri=True)
            cursor = connector.cursor()

            query = """
            SELECT
                ia.itemID AS item_id,
                REPLACE(ia.path, 'storage:', '') AS item_name,
                SUBSTR(ia.contentType, INSTR(ia.contentType, '/') + 1) AS item_type,
                REPLACE(ia.path, 'storage:', ? || i.key || '/') AS item_path,
                i.dateModified AS last_modified,
                ci.collectionID AS collection_id,
                c.collectionName AS collection_name,
                p.collectionName AS collection_parent_name,
                p2.collectionName AS collection_grandparent_name
            FROM
                itemAttachments ia
            JOIN
                items i ON ia.itemID = i.itemID
            LEFT JOIN
                collectionItems ci ON ia.parentItemID = ci.itemID
            LEFT JOIN
                collections c ON ci.collectionID = c.collectionID
            LEFT JOIN
                collections p ON c.parentCollectionID = p.collectionID
            LEFT JOIN
                collections p2 ON p.parentCollectionID = p2.collectionID
            WHERE
                c.collectionName IS NOT NULL AND ia.path IS NOT NULL AND ia.path != ''
            """

            cursor.execute(query, (storage_dir,))
            rows = cursor.fetchall()

            if not rows:
                return []

            result = []
            for row in rows:
                item_id = row[0]
                item_name = row[1]
                item_type = row[2]
                item_path = row[3]
                last_modified = int(
                    datetime.strptime(row[4], "%Y-%m-%d %H:%M:%S").timestamp()
                )
                collection_id = row[5]
                collection_name = row[6]
                collection_parent_name = row[7]
                collection_grandparent_name = row[8]

                path_parts = []
                if collection_grandparent_name:
                    path_parts.append(collection_grandparent_name)
                if collection_parent_name:
                    path_parts.append(collection_parent_name)
                path_parts.append(collection_name)

                collection_path = "/".join(path_parts)

                result.append(
                    {
                        "item_id": item_id,
                        "item_name": item_name,
                        "item_type": item_type,
                        "item_path": item_path,
                        "last_modified": last_modified,
                        "collection_id": collection_id,
                        "collection_name": collection_name,
                        "collection_parent": collection_parent_name,
                        "collection_path": collection_path,
                        "collection_knowledge_name": collection_knowledge_name,
                    }
                )

            logger.info(f"Successfully loaded {len(result)} items from the database")
            return [entry for entry in result if entry["item_type"] in allowed_types]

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
            if temp_db_path and os.path.exists(temp_db_path):
                os.remove(temp_db_path)
