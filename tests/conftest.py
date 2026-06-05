from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SERVICE_PATHS = [
    ROOT / "services" / "apex-api",
    ROOT / "services" / "scenario-engine",
    ROOT / "services" / "graph-engine",
    ROOT / "services" / "loghub",
    ROOT / "services" / "scoreboard",
    ROOT / "services" / "report-engine",
]

for path in reversed(SERVICE_PATHS):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)

scripts_path = str(ROOT / "scripts")
if scripts_path not in sys.path:
    sys.path.append(scripts_path)
