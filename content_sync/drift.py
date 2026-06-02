"""Drift detection: only run a sync when the source content actually changed.

Stores the last-seen source content hash. If unchanged, the orchestrator exits
early so the schedule never opens an empty PR.
"""
from __future__ import annotations

import json
import os


def load_last_hash(state_path: str) -> str | None:
    if not os.path.isfile(state_path):
        return None
    try:
        with open(state_path, "r", encoding="utf-8") as f:
            return json.load(f).get("content_hash")
    except (json.JSONDecodeError, OSError):
        return None


def save_hash(state_path: str, content_hash: str, url: str) -> None:
    os.makedirs(os.path.dirname(state_path), exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump({"content_hash": content_hash, "source_url": url}, f, indent=2)
        f.write("\n")
