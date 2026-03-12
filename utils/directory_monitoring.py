import time
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler
from utils.logging_setup import setup_logger

logger = setup_logger()


class ChangeHandler(FileSystemEventHandler):
    def __init__(self):
        self.change_detected = False

    def on_any_event(self, event):
        self.change_detected = True


def monitor_directory(path: str, update_delay: int = 60) -> bool:
    event_handler = ChangeHandler()
    observer = PollingObserver()
    observer.schedule(event_handler, path, recursive=True)
    observer.start()

    logger.info(f"Monitoring '{path}'...")
    try:
        while True:
            time.sleep(update_delay)
            if event_handler.change_detected:
                observer.stop()
                observer.join()
                logger.info("Detected some changes")
                return True
            else:
                logger.debug("No change detected")
            continue
    finally:
        observer.stop()
        observer.join()
