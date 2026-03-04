from utils import setup_logger
import sqlite3
import os
import time
from datetime import datetime

logger = setup_logger()


def get_collections(
    db_path: str, file_extension: str, max_retries: int = 6, retry_delay: int = 5
) -> list[dict[str, int]]:
    """
    Retrieve Zotero collection names and IDs containing at least one file of the specified extension.
    If a collection has parents, the returned name will include all parent names as "Collection (Parent)".

    Args:
        db_path (str): Path to the SQLite database file.
        file_extension (str): File extension to search for (e.g., "pdf", "docx").
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        list[dict{str, int}]: A list of dictionaries, each containing "name" and "id" keys.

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
            WITH RECURSIVE collection_hierarchy AS (
                SELECT
                    c.collectionID,
                    c.collectionName,
                    c.parentCollectionID,
                    CASE
                        WHEN c.parentCollectionID IS NOT NULL THEN c.collectionName || ' (' || p.collectionName || ')'
                        ELSE c.collectionName
                    END AS fullName
                FROM
                    collections c
                JOIN
                    collectionItems ci ON c.collectionID = ci.collectionID
                JOIN
                    items i ON ci.itemID = i.itemID
                JOIN
                    itemAttachments ia ON ia.parentItemID = i.itemID
                LEFT JOIN
                    collections p ON c.parentCollectionID = p.collectionID
                WHERE
                    ia.contentType LIKE '%{file_extension}%' OR ia.path LIKE '%.{file_extension}'

                UNION ALL
                SELECT
                    c.collectionID,
                    c.collectionName,
                    c.parentCollectionID,
                    CASE
                        WHEN c.parentCollectionID IS NOT NULL THEN c.collectionName || ' (' || p.collectionName || ')'
                        ELSE c.collectionName
                    END AS fullName
                FROM
                    collections c
                JOIN
                    collection_hierarchy ch ON c.parentCollectionID = ch.collectionID
                JOIN
                    collections p ON c.parentCollectionID = p.collectionID
            )
            SELECT DISTINCT fullName, collectionID
            FROM collection_hierarchy;
            """

            cursor.execute(query)
            results = cursor.fetchall()

            if not results:
                logger.info(f"No collection found containing .{file_extension} files")
                return []

            else:
                collection_dicts = [{"name": row[0], "id": row[1]} for row in results]
                logger.info(
                    "Collections containing at least one .%s file: %s",
                    file_extension,
                    collection_dicts,
                )
                return collection_dicts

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


def get_files_by_collection_name(
    db_path: str,
    collection_name: str,
    file_extension: str = None,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> list[dict]:
    """
    Retrieve files from a specific Zotero collection, optionally filtered by file extension.

    Args:
        db_path (str): Path to the Zotero SQLite database file.
        collection_name (str): Name of the Zotero collection.
        file_extension (str, optional): Specific file extension to search for (e.g., "pdf", "docx").
        max_retries (int, optional): Maximum number of retry attempts in case of failure. Defaults to 6.
        retry_delay (int, optional): Delay in seconds between retry attempts. Defaults to 5.

    Returns:
        list[dict]: A list of file dictionaries with collection_name, file_id, file_name, file_path, and file_hash.

    Raises:
        SystemExit: If the database file does not exist or all retry attempts fail.
    """
    if not os.path.exists(db_path):
        logger.critical(f"No database file at specified path: {db_path}")
        raise SystemExit(1)

    zotero_storage_dir = os.path.join(os.path.dirname(db_path), "storage")

    for attempt in range(max_retries):
        connector = None
        try:
            connector = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = connector.cursor()

            if file_extension:
                query = """
                SELECT
                    ia.itemID,
                    ia.path,
                    ia.parentItemID
                FROM
                    collections c
                JOIN
                    collectionItems ci ON c.collectionID = ci.collectionID
                JOIN
                    items i ON ci.itemID = i.itemID
                JOIN
                    itemAttachments ia ON ia.parentItemID = i.itemID
                WHERE
                    c.collectionName = ?
                    AND (ia.contentType LIKE ? OR ia.path LIKE ?)
                    AND ia.path IS NOT NULL
                """
                params = (collection_name, f"%{file_extension}%", f"%.{file_extension}")
            else:
                query = """
                SELECT
                    i.itemID,
                    ia.path,
                    i.key
                FROM
                    collections c
                JOIN
                    collectionItems ci ON c.collectionID = ci.collectionID
                JOIN
                    items i ON ci.itemID = i.itemID
                JOIN
                    itemAttachments ia ON ia.parentItemID = i.itemID
                WHERE
                    c.collectionName = ?
                    AND ia.path IS NOT NULL
                """
                params = (collection_name,)

            cursor.execute(query, params)
            rows = cursor.fetchall()

            files = []
            for row in rows:
                cursor.execute("SELECT key FROM items WHERE itemID = ?", (row[0],))
                storage_hash = cursor.fetchone()

                cursor.execute(
                    "SELECT dateAdded FROM items WHERE itemID = ?", (row[0],)
                )
                file_datetime = cursor.fetchone()[0]
                file_timestamp = int(
                    datetime.strptime(file_datetime, "%Y-%m-%d %H:%M:%S").timestamp()
                )

                files.append(
                    {
                        "collection_name": collection_name,
                        "file_id": row[0],
                        "file_name": os.path.basename(row[1]).replace("storage:", ""),
                        "file_path": os.path.abspath(
                            os.path.join(
                                zotero_storage_dir,
                                storage_hash[0],
                                row[1].replace("storage:", ""),
                            )
                        ),
                        "file_timestamp": file_timestamp,
                    }
                )

            sorted_files = sorted(
                files, key=lambda x: x["file_timestamp"], reverse=True
            )

            logger.info(
                f"Files (.{file_extension}) in collection '{collection_name}': {len(sorted_files)} found"
            )
            logger.debug(
                f"Files (.{file_extension}) in collection '{collection_name}': {sorted_files}"
            )
            return sorted_files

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
                raise SystemExit(1)

        finally:
            if connector is not None:
                connector.close()


def get_files_by_collection_id(
    db_path: str,
    collection_id: int,
    file_extension: str = None,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> list[dict]:
    """
    Retrieve files from a specific Zotero collection by collection ID, optionally filtered by file extension.

    Args:
        db_path (str): Path to the Zotero SQLite database file.
        collection_id (int): ID of the Zotero collection.
        file_extension (str, optional): Specific file extension to search for (e.g., "pdf", "docx").
        max_retries (int, optional): Maximum number of retry attempts in case of failure. Defaults to 6.
        retry_delay (int, optional): Delay in seconds between retry attempts. Defaults to 5.

    Returns:
        list[dict]: A list of file dictionaries with collection_id, file_id, file_name, file_path, and file_timestamp.

    Raises:
        SystemExit: If the database file does not exist or all retry attempts fail.
    """
    if not os.path.exists(db_path):
        logger.critical(f"No database file at specified path: {db_path}")
        raise SystemExit(1)

    zotero_storage_dir = os.path.join(os.path.dirname(db_path), "storage")

    for attempt in range(max_retries):
        connector = None
        try:
            connector = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = connector.cursor()

            if file_extension:
                query = """
                SELECT
                    ia.itemID,
                    ia.path,
                    ia.parentItemID
                FROM
                    collections c
                JOIN
                    collectionItems ci ON c.collectionID = ci.collectionID
                JOIN
                    items i ON ci.itemID = i.itemID
                JOIN
                    itemAttachments ia ON ia.parentItemID = i.itemID
                WHERE
                    c.collectionID = ?
                    AND (ia.contentType LIKE ? OR ia.path LIKE ?)
                    AND ia.path IS NOT NULL
                """
                params = (collection_id, f"%{file_extension}%", f"%.{file_extension}")
            else:
                query = """
                SELECT
                    i.itemID,
                    ia.path,
                    i.key
                FROM
                    collections c
                JOIN
                    collectionItems ci ON c.collectionID = ci.collectionID
                JOIN
                    items i ON ci.itemID = i.itemID
                JOIN
                    itemAttachments ia ON ia.parentItemID = i.itemID
                WHERE
                    c.collectionID = ?
                    AND ia.path IS NOT NULL
                """
                params = (collection_id,)

            cursor.execute(query, params)
            rows = cursor.fetchall()

            files = []
            for row in rows:
                cursor.execute("SELECT key FROM items WHERE itemID = ?", (row[0],))
                storage_hash = cursor.fetchone()

                cursor.execute(
                    "SELECT dateAdded FROM items WHERE itemID = ?", (row[0],)
                )
                file_datetime = cursor.fetchone()[0]
                file_timestamp = int(
                    datetime.strptime(file_datetime, "%Y-%m-%d %H:%M:%S").timestamp()
                )

                files.append(
                    {
                        "collection_id": collection_id,
                        "file_id": row[0],
                        "file_name": os.path.basename(row[1]).replace("storage:", ""),
                        "file_path": os.path.abspath(
                            os.path.join(
                                zotero_storage_dir,
                                storage_hash[0],
                                row[1].replace("storage:", ""),
                            )
                        ),
                        "file_timestamp": file_timestamp,
                    }
                )

            sorted_files = sorted(
                files, key=lambda x: x["file_timestamp"], reverse=True
            )

            logger.info(
                f"Files (.{file_extension}) in collection ID '{collection_id}': {len(sorted_files)} found"
            )
            logger.debug(
                f"Files (.{file_extension}) in collection ID '{collection_id}': {sorted_files}"
            )
            return sorted_files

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
                raise SystemExit(1)

        finally:
            if connector is not None:
                connector.close()
