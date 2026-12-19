"""Knowledge base JSON file loader."""

import json
from pathlib import Path
from typing import Any


def load_knowledge_base(kb_path: str) -> dict[str, Any]:
    """Load all knowledge base JSON files from the given directory."""
    kb = {}
    path = Path(kb_path)

    if not path.exists():
        return kb

    for file in path.rglob("*.json"):
        try:
            with open(file, "r", encoding="utf-8") as f:
                kb[file.stem] = json.load(f)
        except Exception:
            # Skip malformed JSON files
            continue

    return kb