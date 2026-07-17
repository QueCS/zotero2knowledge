import json
import time

import requests

from utils import setup_logger

logger = setup_logger()


def get_user_knowledge(
    openwebui_url: str,
    api_key: str,
    user_name: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> list[dict]:
    """
    Retrieve Open WebUI knowledge list, filtered by user name.

    Args:
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        user_name (str): If provided, only return knowledges owned by this user.
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        list[dict]: A list of dictionaries each containing:
            - id (str): The knowledge ID.
            - name (str): The knowledge name.
            - write_access (bool): If the current user can write to this knowledge.

    Raises:
        SystemExit: If repeated errors occur.
    """
    url = f"{openwebui_url}/api/v1/knowledge/"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            knowledge = data.get("items", [])
            knowledge = [
                k for k in knowledge if k.get("user", {}).get("name") == user_name
            ]
            knowledge_list = [
                {"id": k["id"], "name": k["name"], "write_access": k["write_access"]}
                for k in knowledge
            ]
            logger.debug(
                f"Found {len(knowledge_list)} knowledge entries for user '{user_name}': {knowledge_list}"
            )
            return knowledge_list

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to fetch knowledge (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to fetch knowledge (attempt {attempt + 1}/{max_retries}): {e}"
                )
                raise SystemExit(1)


def create_knowledge(
    openwebui_url: str,
    api_key: str,
    knowledge_name: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> str:
    """
    Create a new Open WebUI knowledge with standardized description.

    Args:
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        knowledge_name (str): Name for the knowledge base.
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        str: The created knowledge ID.

    Raises:
        SystemExit: If all retry attempts fail due to a request error.
    """
    url = f"{openwebui_url}/api/v1/knowledge/create"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "name": knowledge_name,
        "description": "Created by zotero2knowledge, do not manually edit !",
    }

    for attempt in range(max_retries):
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            response_data = response.json()
            knowledge_id = response_data["id"]
            logger.info(f"Created new knowledge '{knowledge_name}'")
            logger.debug(f"ID: '{knowledge_id}'")
            return knowledge_id

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to create knowledge (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to create knowledge (attempt {attempt + 1}/{max_retries}): {e}"
                )
                raise SystemExit(1)


def get_knowledge_files(
    openwebui_url: str,
    api_key: str,
    knowledge_id: str,
    file_extension: str = None,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> list[dict]:
    """
    Retrieve files from a specific Open WebUI knowledge base.
    The file_name field contains the full path including directories.
    """
    url = f"{openwebui_url}/api/v1/knowledge/{knowledge_id}/files"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()

            files = data.get("items", [])
            result = []
            for f in files:
                result.append(
                    {
                        "user_id": f.get("user_id"),
                        "knowledge_id": knowledge_id,
                        "file_id": f.get("id"),
                        "file_name": f.get("filename"),
                        "file_hash": f.get("hash"),
                    }
                )

            if file_extension:
                result = [
                    f
                    for f in result
                    if f["file_name"]
                    and f["file_name"].lower().endswith(f".{file_extension.lower()}")
                ]

            return result

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to fetch files from knowledge '{knowledge_id}' (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to fetch files from knowledge '{knowledge_id}' (attempt {attempt + 1}/{max_retries}): {e}"
                )
                raise SystemExit(1)


def upload_file(
    file_path: str,
    openwebui_url: str,
    api_key: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> str:
    """
    Upload a file to Open WebUI.

    Args:
        file_path (str): Path of the file to upload.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay between retries (in seconds).

    Returns:
        str: The ID of the uploaded file.

    Raises:
        SystemExit: If all retry attempts fail.
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    for attempt in range(max_retries):
        try:
            with open(file_path, "rb") as f:
                response = requests.post(
                    f"{openwebui_url}/api/v1/files/", headers=headers, files={"file": f}
                )
                response.raise_for_status()
                file_data = response.json()
                file_id = file_data["id"]
                logger.info(f"Uploaded '{file_path}'")
                logger.debug(f"ID: '{file_id}")
                return file_id

        except requests.exceptions.HTTPError as e:
            error_data = e.response.json()
            error_detail = error_data.get("detail")
            status_code = e.response.status_code
            if attempt < max_retries - 1:
                logger.warning(
                    f"Upload attempt {attempt + 1}/{max_retries} failed with status {status_code}: {error_detail}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Upload failed after {max_retries} attempts with status {status_code}: {error_detail}"
                )
                raise SystemExit(1)

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Upload attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(f"Upload failed after {max_retries} attempts: {e}")
                raise SystemExit(1)


def wait_for_processing(
    file_id: str,
    openwebui_url: str,
    api_key: str,
    polling_delay: int = 10,
    processing_timeout: int = 300,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> None:
    """
    Wait for file processing to complete.

    Args:
        file_id (str): ID of the uploaded file.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        polling_delay (int, optional): Polling delay (in seconds).
        processing_timeout (int, optional): Timeout for file processing (in seconds).
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay between retries (in seconds).

    Raises:
        RuntimeError: If the file processing fails.
        TimeoutError: If the file processing times out.
        SystemExit: If all retry attempts fail.
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    logger.info("Waiting for processing...")
    for attempt in range(max_retries):
        try:
            start_time = time.time()
            while time.time() - start_time < processing_timeout:
                status_response = requests.get(
                    f"{openwebui_url}/api/v1/files/{file_id}/process/status",
                    headers=headers,
                )
                status_response.raise_for_status()
                status_data = status_response.json()
                status = status_data.get("status")
                if status == "completed":
                    logger.info("Done")
                    return
                elif status == "failed":
                    raise RuntimeError(
                        f"Processing failed: {status_data.get('details')}"
                    )
                else:
                    time.sleep(polling_delay)
            else:
                raise TimeoutError("Processing timed out")

        except requests.exceptions.HTTPError as e:
            error_data = e.response.json()
            error_detail = error_data.get("detail")
            status_code = e.response.status_code
            if attempt < max_retries - 1:
                logger.warning(
                    f"Processing attempt {attempt + 1}/{max_retries} failed with status {status_code}: {error_detail}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Processing failed after {max_retries} attempts with status {status_code}: {error_detail}"
                )
                raise SystemExit(1)

        except (requests.exceptions.RequestException, RuntimeError, TimeoutError) as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Processing attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(f"Processing failed after {max_retries} attempts: {e}")
                raise SystemExit(1)


def attach_to_knowledge(
    file_id: str,
    knowledge_id: str,
    knowledge_name: str,
    openwebui_url: str,
    api_key: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> None:
    """
    Attach processed file to a knowledge base.

    Args:
        file_id (str): ID of the processed file.
        knowledge_id (str): ID of the knowledge base.
        knowledge_name (str): Name of the knowledge base.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay between retries (in seconds).

    Raises:
        SystemExit: If all retry attempts fail.
    """
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    for attempt in range(max_retries):
        try:
            attach_response = requests.post(
                f"{openwebui_url}/api/v1/knowledge/{knowledge_id}/file/add",
                headers=headers,
                json={"file_id": file_id},
            )
            attach_response.raise_for_status()
            logger.info(f"File attached to knowledge '{knowledge_name}'")
            logger.debug(f"File ID: '{file_id}'")
            logger.debug(f"Knowledge ID: '{knowledge_id}'")
            return

        except requests.exceptions.HTTPError as e:
            error_data = e.response.json()
            error_detail = error_data.get("detail")
            status_code = e.response.status_code
            if "duplicate" in error_detail.lower():
                logger.info(
                    f"File skipped as it is a duplicate in knowledge '{knowledge_name}'"
                )
                logger.debug(f"File ID: '{file_id}'")
                logger.debug(f"Knowledge ID: '{knowledge_id}'")
                return
            else:
                if attempt < max_retries - 1:
                    logger.warning(
                        f"Attaching file to '{knowledge_name}' (attempt {attempt + 1}/{max_retries}) failed with status {status_code}: {error_detail}"
                    )
                    time.sleep(retry_delay)
                else:
                    logger.critical(
                        f"Attaching file to '{knowledge_name}' failed after {max_retries} attempts with status {status_code}: {error_detail}"
                    )
                    raise SystemExit(1)

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Attaching file to '{knowledge_name}' (attempt {attempt + 1}/{max_retries}) failed: {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Attaching file to '{knowledge_name}' failed after {max_retries} attempts: {e}"
                )
                raise SystemExit(1)


def add_file_to_knowledge(
    file_path: str,
    knowledge_id: str,
    knowledge_name: str,
    openwebui_url: str,
    api_key: str,
    polling_delay: int = 10,
    processing_timeout: int = 300,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> None:
    """
    Upload a file to Open WebUI, wait for processing, and attach it to a knowledge base.

    Args:
        file_path (str): Path of the file to add.
        knowledge_id (str): ID of the knowledge base.
        knowledge_name (str): Name of the knowledge base.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        polling_delay (int, optional): Polling delay (in seconds).
        processing_timeout (int, optional): Timeout for file processing (in seconds).
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay between retries (in seconds).
    """
    file_id = upload_file(file_path, openwebui_url, api_key, max_retries, retry_delay)
    wait_for_processing(
        file_id,
        openwebui_url,
        api_key,
        polling_delay,
        processing_timeout,
        max_retries,
        retry_delay,
    )
    attach_to_knowledge(
        file_id,
        knowledge_id,
        knowledge_name,
        openwebui_url,
        api_key,
        max_retries,
        retry_delay,
    )


def delete_file(
    openwebui_url: str,
    api_key: str,
    file_id: str,
    file_name: str = "Unknown",
    knowledge_id: str = "Unknown",
    knowledge_name: str = "Unknown",
    max_retries: int = 6,
    retry_delay: int = 5,
) -> str:
    """
    Delete any given file uploaded to Open WebUI.

    Args:
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        file_id (str): ID of the file to delete.
        file_name (str, optional): Name of the file to delete.
        knowledge_id (str, optional): ID of the knowledge the file to delete is attached to (for logging).
        knowledge_name (str, optional): Name of the knowledge the file to delete is attached to (for logging).
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        file_id (str): ID of the deleted file.

    Raises:
        SystemExit: If all retry attempts fail due to a request error.
    """
    url = f"{openwebui_url}/api/v1/files/{file_id}"
    headers = {"Authorization": f"Bearer {api_key}"}

    for attempt in range(max_retries):
        try:
            response = requests.delete(url, headers=headers)
            response.raise_for_status()
            logger.info(
                f"Deleted '{file_name}' from knowledge '{knowledge_name}' since removed from matching zotero collection"
            )
            logger.debug(f"File ID: '{file_id}'")
            logger.debug(f"Knowledge ID: '{knowledge_id}'")
            return file_id

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to delete file (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to delete file (attempt {attempt + 1}/{max_retries}): {e}"
                )
                raise SystemExit(1)


def get_knowledge_directory_map(
    knowledge_id: str,
    openwebui_url: str,
    api_key: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> dict:
    """
    Get a mapping of directory names to IDs using the sync/diff endpoint.

    Args:
        knowledge_id (str): ID of the knowledge base.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        dict: A dictionary mapping directory names to their IDs.
    """
    url = f"{openwebui_url}/api/v1/knowledge/{knowledge_id}/sync/diff"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {"manifest": []}

    for attempt in range(max_retries):
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            directory_map = data.get("directory_map", {})
            logger.debug(f"Retrieved directory map: {directory_map}")
            return directory_map

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Failed to get directory map (attempt {attempt + 1}/{max_retries}): {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Failed to get directory map (attempt {attempt + 1}/{max_retries}): {e}"
                )
                raise SystemExit(1)


def get_directory_id_by_path(
    knowledge_id: str,
    directory_path: str,
    openwebui_url: str,
    api_key: str,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> str:
    """
    Get the directory ID for a given path in a knowledge base.
    Creates directories as needed to match the path.

    Args:
        knowledge_id (str): ID of the knowledge base.
        directory_path (str): The full directory path (e.g., "Parent/Child/Subchild").
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        str: The directory ID for the last directory in the path.
    """
    if not directory_path:
        return None

    path_parts = directory_path.split("/")
    current_parent_id = None

    for part in path_parts:
        if not part:
            continue

        directory_map = get_knowledge_directory_map(
            knowledge_id, openwebui_url, api_key, max_retries, retry_delay
        )

        if part in directory_map:
            current_parent_id = directory_map[part]
            logger.debug(
                f"Found existing directory '{part}' with ID '{current_parent_id}'"
            )
            continue
        else:
            url = f"{openwebui_url}/api/v1/knowledge/{knowledge_id}/dirs/create"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            payload = {"name": part}
            if current_parent_id:
                payload["parent_id"] = current_parent_id

            for attempt in range(max_retries):
                try:
                    response = requests.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    response_data = response.json()
                    current_parent_id = response_data["id"]
                    logger.info(
                        f"Created directory '{part}' with ID '{current_parent_id}'"
                    )
                    break

                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 409:
                        directory_map = get_knowledge_directory_map(
                            knowledge_id,
                            openwebui_url,
                            api_key,
                            max_retries,
                            retry_delay,
                        )
                        if part in directory_map:
                            current_parent_id = directory_map[part]
                            logger.debug(
                                f"Directory '{part}' already exists, ID: '{current_parent_id}'"
                            )
                            break
                        else:
                            logger.warning(
                                f"Directory '{part}' exists but not in map, retrying..."
                            )
                            time.sleep(retry_delay)
                    elif attempt < max_retries - 1:
                        logger.warning(
                            f"Failed to create directory '{part}' (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                        time.sleep(retry_delay)
                    else:
                        logger.critical(
                            f"Failed to create directory '{part}' (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                        raise SystemExit(1)

                except requests.exceptions.RequestException as e:
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"Failed to create directory '{part}' (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                        time.sleep(retry_delay)
                    else:
                        logger.critical(
                            f"Failed to create directory '{part}' (attempt {attempt + 1}/{max_retries}): {e}"
                        )
                        raise SystemExit(1)

    return current_parent_id


def add_file_to_knowledge_directory(
    file_path: str,
    knowledge_id: str,
    knowledge_name: str,
    directory_path: str,
    openwebui_url: str,
    api_key: str,
    polling_delay: int = 10,
    processing_timeout: int = 300,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> None:
    """
    Upload a file to Open WebUI into a specific directory within a knowledge base,
    wait for processing, and attach it.

    Args:
        file_path (str): Path of the file to add.
        knowledge_id (str): ID of the knowledge base.
        knowledge_name (str): Name of the knowledge base.
        directory_path (str): The directory path within the knowledge base.
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        polling_delay (int, optional): Polling delay (in seconds).
        processing_timeout (int, optional): Timeout for file processing (in seconds).
        max_retries (int, optional): Maximum number of retry attempts.
        retry_delay (int, optional): Delay between retries (in seconds).
    """
    directory_id = get_directory_id_by_path(
        knowledge_id, directory_path, openwebui_url, api_key, max_retries, retry_delay
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }

    metadata = {"knowledge_id": knowledge_id}
    if directory_id:
        metadata["directory_id"] = directory_id

    for attempt in range(max_retries):
        try:
            with open(file_path, "rb") as f:
                files = {"file": f}
                data = {"metadata": json.dumps(metadata)}

                response = requests.post(
                    f"{openwebui_url}/api/v1/files/",
                    headers=headers,
                    files=files,
                    data=data,
                )
                response.raise_for_status()
                file_data = response.json()
                file_id = file_data["id"]
                logger.info(
                    f"Uploaded '{file_path.split('/')[-1]}' to '{knowledge_name}/{directory_path}'"
                )
                logger.debug(f"File ID: '{file_id}', Directory ID: '{directory_id}'")

                wait_for_processing(
                    file_id,
                    openwebui_url,
                    api_key,
                    polling_delay,
                    processing_timeout,
                    max_retries,
                    retry_delay,
                )
                return

        except requests.exceptions.HTTPError as e:
            error_data = e.response.json()
            error_detail = error_data.get("detail")
            status_code = e.response.status_code
            if attempt < max_retries - 1:
                logger.warning(
                    f"Upload attempt {attempt + 1}/{max_retries} failed with status {status_code}: {error_detail}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(
                    f"Upload failed after {max_retries} attempts with status {status_code}: {error_detail}"
                )
                raise SystemExit(1)

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"Upload attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                time.sleep(retry_delay)
            else:
                logger.critical(f"Upload failed after {max_retries} attempts: {e}")
                raise SystemExit(1)
