"""
Category lookup for normalized section headings.
"""

import json
from pathlib import Path


def load_category_mapping(mapping_path: Path | None = None) -> dict[str, str]:
    """Load category mapping from JSON. Returns dict of normalized_line -> category."""
    if mapping_path is None:
        # Default: project root / config / category_mapping.json
        root = Path(__file__).resolve().parent.parent.parent
        mapping_path = root / "config" / "category_mapping.json"
    if not mapping_path.exists():
        return {}
    try:
        data = json.loads(mapping_path.read_text(encoding="utf-8"))
        return {k: v for k, v in data.items() if not k.startswith("_")}
    except Exception:
        return {}


def get_category(normalized_line: str, mapping: dict[str, str] | None = None) -> str:
    """Look up category for normalized line. Try exact match, then without trailing punctuation."""
    if mapping is None:
        mapping = load_category_mapping()
    if not mapping:
        return ""
    cat = mapping.get(normalized_line)
    if cat:
        return cat
    stripped = normalized_line.rstrip(".:;,' -!")
    return mapping.get(stripped, "")
