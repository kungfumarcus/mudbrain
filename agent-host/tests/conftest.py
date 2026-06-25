import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ.setdefault("DATABASE_URL", "postgresql://mudbrain:mudbrain@localhost/mudbrain")
os.environ.setdefault("MANAGER_URL", "http://localhost:8000")
