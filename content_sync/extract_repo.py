"""Build a snapshot of the repo's editable content files.

Only files matching `editable_globs` (and not `deny_globs`) are read. Each
becomes a unit the model can propose verbatim `old -> new` edits against.
"""
from __future__ import annotations

import glob
import os

from guards import is_editable


def collect(repo_root: str, editable_globs: list[str], deny_globs: list[str]) -> list[dict]:
    units: list[dict] = []
    seen: set[str] = set()
    for pattern in editable_globs:
        for abs_path in glob.glob(os.path.join(repo_root, pattern), recursive=True):
            if not os.path.isfile(abs_path):
                continue
            rel = os.path.relpath(abs_path, repo_root).replace(os.sep, "/")
            if rel in seen:
                continue
            allowed, _ = is_editable(rel, editable_globs, deny_globs)
            if not allowed:
                continue
            seen.add(rel)
            with open(abs_path, "r", encoding="utf-8") as f:
                units.append({"file": rel, "text": f.read()})
    units.sort(key=lambda u: u["file"])  # deterministic order -> stable cache prefix
    return units


def read_file(repo_root: str, rel_path: str) -> str | None:
    abs_path = os.path.join(repo_root, rel_path)
    if not os.path.isfile(abs_path):
        return None
    with open(abs_path, "r", encoding="utf-8") as f:
        return f.read()
