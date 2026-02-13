from utils import setup_logger
import requests
import time

logger = setup_logger()


def get_user_knowledge(
    openwebui_url: str,
    api_key: str,
    user_name: str = None,
    max_retries: int = 6,
    retry_delay: int = 5,
) -> list[dict]:
    """
    Retrieve Open WebUI knowledge list, optionally filtered by user name.

    Args:
        openwebui_url (str): Open WebUI base URL.
        api_key (str): Open WebUI API key.
        user_name (str, optional): If provided, only return knowledges owned by this user.
        max_retries (int, optional): Maximum number of retry attempts in case of failure.
        retry_delay (int, optional): Delay in seconds between retry attempts.

    Returns:
        list[dict]: A list of dictionaries, each containing id, name, and write_access.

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

            if user_name:
                knowledge = [
                    k for k in knowledge if k.get("user", {}).get("name") == user_name
                ]

            return [
                {"id": k["id"], "name": k["name"], "write_access": k["write_access"]}
                for k in knowledge
            ]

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
