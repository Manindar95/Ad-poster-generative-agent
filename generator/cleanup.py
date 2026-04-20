"""
Auto-cleanup: delete generated poster PNGs older than MAX_AGE_MINUTES.
Called at the start of every generate_poster() call so the output/ folder
never accumulates stale files.
"""
import time
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "output"
MAX_AGE_SECONDS = 60 * 30  # 30 minutes


def cleanup_output() -> int:
    """Delete output/*.png files older than MAX_AGE_SECONDS. Returns count deleted."""
    deleted = 0
    now = time.time()
    for f in OUTPUT_DIR.glob("*.png"):
        if f.name == ".gitkeep":
            continue
        if now - f.stat().st_mtime > MAX_AGE_SECONDS:
            try:
                f.unlink()
                deleted += 1
            except OSError:
                pass
    return deleted
