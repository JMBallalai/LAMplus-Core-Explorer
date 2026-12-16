import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "tests" / "data"

import os
os.environ.setdefault("LAMPLUS_CE_NO_GUIDE", "1")
