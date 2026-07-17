import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from openwebui_handler import (
    add_file_to_knowledge_directory,
    create_knowledge,
    delete_file,
    get_knowledge_files,
    get_user_knowledge,
)
from utils import (
    load_main_config,
    load_openwebui_config,
    load_zotero_config,
    monitor_db,
    setup_logger,
)
from zotero_handler import get_zotero_data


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
        main_knowledge_name = openwebui_config["main_knowledge_name"]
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
        zotero_items = get_zotero_data(
            db_path=db_path,
            allowed_types=allowed_types,
            collection_knowledge_name=main_knowledge_name,
        )

        # Get or create the main knowledge base for all Zotero collections
        knowledge_list = get_user_knowledge(
            openwebui_url=openwebui_url,
            api_key=openwebui_user_api_key,
            user_name=openwebui_user_name,
        )
        knowledge_id = None
        for knowledge in knowledge_list:
            if knowledge["name"] == main_knowledge_name:
                knowledge_id = knowledge["id"]
                logger.debug(f"Using existing knowledge '{main_knowledge_name}'")
                break
        if knowledge_id is None:
            knowledge_id = create_knowledge(
                openwebui_url=openwebui_url,
                api_key=openwebui_user_api_key,
                knowledge_name=main_knowledge_name,
            )

        # Get all files currently in teh main knowledge
        existing_files = get_knowledge_files(
            openwebui_url=openwebui_url,
            api_key=openwebui_user_api_key,
            knowledge_id=knowledge_id,
        )

        # Delete files that don't exist in Zotero anymore
        expected_filenames = {item["item_name"] for item in zotero_items}
        for file in existing_files:
            file_filename = file["file_name"].split("/")[-1]
            if file_filename not in expected_filenames:
                delete_file(
                    openwebui_url=openwebui_url,
                    api_key=openwebui_user_api_key,
                    file_id=file["file_id"],
                    file_name=file["file_name"],
                    knowledge_id=knowledge_id,
                    knowledge_name=main_knowledge_name,
                )

        # Add Zotero items if absent in knowledge base
        for item in zotero_items:
            file_exists = any(
                f["file_name"].split("/")[-1] == item["item_name"]
                for f in existing_files
            )
            if not file_exists:
                logger.info(f"Adding {item['item_name']} to {item['collection_path']}")
                add_file_to_knowledge_directory(
                    file_path=item["item_path"],
                    knowledge_id=knowledge_id,
                    knowledge_name=main_knowledge_name,
                    directory_path=item["collection_path"],
                    openwebui_url=openwebui_url,
                    api_key=openwebui_user_api_key,
                )


if __name__ == "__main__":
    main()
