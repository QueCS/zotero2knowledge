import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from utils import setup_logger

logger = setup_logger()
