import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("VIDEO_SKILL_DATA_DIR") or "data").resolve()
