"""Open the Torso Decompositions app:  python app.py   (or double-click Torso.bat on Windows)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from gui.app import main  # noqa: E402  (after the path setup above)

if __name__ == "__main__":
    main()
