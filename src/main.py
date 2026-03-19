import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from utils import (
    setup_logger,
    load_main_config,
    load_openwebui_config,
    load_zotero_config,
    monitor_db,
)

from zotero_handler import get_zotero_data

from openwebui_handler import (
    get_user_knowledge,
    create_knowledge,
    delete_knowledge,
    get_knowledge_files,
    add_file_to_knowledge,
    delete_file,
)


def main():
    startup = True
    while True:
        # Parse config
        logger = setup_logger()
        main_config = load_main_config("config.toml")
        update_delay = main_config["update_delay"]
        allowed_types = main_config["allowed_types"]
        openwebui_config = load_openwebui_config("config.toml")
        openwebui_url = openwebui_config["url"]
        openwebui_user_name = openwebui_config["user_name"]
        openwebui_user_api_key = openwebui_config["user_api_key"]
        zotero_config = load_zotero_config("config.toml")
        db_path = zotero_config["db_path"]

        # Monitor Zotero's storage directory (skipped if the script just launched)
        if not startup:
            if not monitor_db(db_path, update_delay):
                continue
        else:
            logger.info("Zotero2Knowledge initialized")
            startup = False

        # Check current Zotero database state
        zotero_items = get_zotero_data(db_path=db_path, allowed_types=allowed_types)
        zotero_items_count = len(zotero_items)

        # Delete Open WebUI knowledge if corresponding Zotero collection doesn't existe anymore
        knowledge_list = get_user_knowledge(
            openwebui_url=openwebui_url,
            api_key=openwebui_user_api_key,
            user_name=openwebui_user_name,
        )
        for knowledge in knowledge_list:
            if knowledge["name"] not in (
                item["collection_knowledge_name"] for item in zotero_items
            ):
                delete_knowledge(
                    openwebui_url=openwebui_url,
                    api_key=openwebui_user_api_key,
                    knowledge_id=knowledge["id"],
                    knowledge_name=knowledge["name"],
                )

        # Delete Open WebUI knowledge-attached file if corresponding Zotero-attached file doesn't existe anymore
        knowledge_list = get_user_knowledge(
            openwebui_url=openwebui_url,
            api_key=openwebui_user_api_key,
            user_name=openwebui_user_name,
        )
        for knowledge in knowledge_list:
            filtered_zotero_items = [
                item
                for item in zotero_items
                if item.get("collection_knowledge_name") == knowledge["name"]
            ]
            files = get_knowledge_files(
                openwebui_url=openwebui_url,
                api_key=openwebui_user_api_key,
                knowledge_id=knowledge["id"],
            )
            for file in files:
                if file["file_name"] not in (
                    item["item_name"] for item in filtered_zotero_items
                ):
                    delete_file(
                        openwebui_url=openwebui_url,
                        api_key=openwebui_user_api_key,
                        file_id=file["file_id"],
                        file_name=file["file_name"],
                        knowledge_id=knowledge["id"],
                        knowledge_name=knowledge["name"],
                    )

        # Add Zotero items if absent in knowledge base
        iterations = 0
        for item in zotero_items:
            # Refresh Open WebUI knowledge list
            knowledge_list = get_user_knowledge(
                openwebui_url=openwebui_url,
                api_key=openwebui_user_api_key,
                user_name=openwebui_user_name,
            )
            iterations += 1
            logger.debug(f"({iterations}/{zotero_items_count}) Working on {item}")

            # Create the corresponding knowledge if it doesn't exist
            knowledge_name = item["collection_knowledge_name"]
            for knowledge in knowledge_list:
                if knowledge["name"] == knowledge_name:
                    knowledge_id = knowledge["id"]
                    logger.debug(f"Knowledge {knowledge_name} already exists")
                    break
            else:
                knowledge_id = create_knowledge(
                    openwebui_url=openwebui_url,
                    api_key=openwebui_user_api_key,
                    knowledge_name=knowledge_name,
                )

            # List files in this knowledge
            knowledge_files = get_knowledge_files(
                openwebui_url=openwebui_url,
                api_key=openwebui_user_api_key,
                knowledge_id=knowledge_id,
            )

            # Add the zotero item to knowledge if not already present
            if not any(item["item_name"] in f["file_name"] for f in knowledge_files):
                add_file_to_knowledge(
                    file_path=item["item_path"],
                    knowledge_id=knowledge_id,
                    knowledge_name=knowledge_name,
                    openwebui_url=openwebui_url,
                    api_key=openwebui_user_api_key,
                )


if __name__ == "__main__":
    main()
