"""Content-only guardrails.

This is the safety core of the engine. The blueprint's original guard was
inverted — `if not file.endswith(('.js','.ts')): skip` actually *only* edits
code and ignores content, the exact opposite of "content only, never touch
code." Here the rule is explicit and fail-closed:

  1. A target path must match an allowed `editable_globs` pattern, AND
  2. must NOT match any `deny_globs` pattern, AND
  3. the `old` string must occur EXACTLY `required_old_occurrences` times in the
     file (default 1) — so we never apply an ambiguous or hallucinated match.

Anything that fails any check is skipped and reported, never force-applied.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache


@lru_cache(maxsize=256)
def _glob_to_regex(pattern: str) -> re.Pattern:
    """Translate a path glob to a regex, with `**` matching across `/`.

    `**/` -> zero or more path segments, `**` -> anything, `*` -> within a
    segment, `?` -> one non-slash char. Portable across Python 3.12/3.13
    (unlike PurePath.full_match, which is 3.13-only).
    """
    out: list[str] = []
    i, n = 0, len(pattern)
    while i < n:
        c = pattern[i]
        if c == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                if i + 2 < n and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                    continue
                out.append(".*")
                i += 2
                continue
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(c))
        i += 1
    return re.compile("^" + "".join(out) + "$")


def _matches_any(rel_path: str, patterns: list[str]) -> bool:
    return any(_glob_to_regex(pat).match(rel_path) for pat in patterns)


def is_editable(rel_path: str, editable_globs: list[str], deny_globs: list[str]) -> tuple[bool, str]:
    """Return (allowed, reason)."""
    if _matches_any(rel_path, deny_globs):
        return False, "matches deny_globs (code/config/protected path)"
    if not _matches_any(rel_path, editable_globs):
        return False, "not in editable_globs (content-only allowlist)"
    return True, "ok"


@dataclass
class ChangeDecision:
    file: str
    old: str
    new: str
    reason: str
    allowed: bool
    note: str


def vet_change(
    rel_path: str,
    old: str,
    new: str,
    reason: str,
    file_text: str | None,
    editable_globs: list[str],
    deny_globs: list[str],
    required_old_occurrences: int = 1,
) -> ChangeDecision:
    allowed, why = is_editable(rel_path, editable_globs, deny_globs)
    if not allowed:
        return ChangeDecision(rel_path, old, new, reason, False, why)
    if file_text is None:
        return ChangeDecision(rel_path, old, new, reason, False, "target file does not exist")
    if not old:
        return ChangeDecision(rel_path, old, new, reason, False, "empty `old` (refusing to insert blindly)")
    if old == new:
        return ChangeDecision(rel_path, old, new, reason, False, "no-op (old == new)")
    count = file_text.count(old)
    if count != required_old_occurrences:
        return ChangeDecision(
            rel_path, old, new, reason, False,
            f"`old` occurs {count}x, need exactly {required_old_occurrences} for a safe replace",
        )
    return ChangeDecision(rel_path, old, new, reason, True, "ok")
