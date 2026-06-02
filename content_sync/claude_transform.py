"""Claude Opus 4.8 content transformer.

Given (1) the live website's text and (2) a snapshot of the repo's editable
content files, Claude proposes minimal, content-only `old -> new` edits so the
repo copy matches the website. It is told — and structurally constrained — to
only touch human-readable copy and to quote `old` verbatim from the snapshot.

Uses the official Anthropic SDK (not raw HTTP), adaptive thinking, structured
outputs (so the result is schema-valid JSON), and prompt caching on the large,
stable prefix (rules + repo snapshot) to cut cost on repeated runs.
"""
from __future__ import annotations

import json
from typing import List

import anthropic
from pydantic import BaseModel, Field

SYSTEM_RULES = """\
You are a strict, conservative CONTENT migration agent for a website's source repo.

Your only job: propose edits so the repository's human-readable copy matches the
SOURCE WEBSITE content provided by the user. You are NOT a designer or engineer.

HARD RULES — follow exactly:
1. CONTENT ONLY. Never change code, markup structure, attributes, IDs, classes,
   URLs, frontmatter keys, config, or formatting syntax. Only the visible text.
2. Every `old` string MUST be copied VERBATIM (byte-for-byte) from the provided
   repo snapshot for that file. If you cannot quote it exactly, do not propose it.
3. Make the SMALLEST possible edits. Prefer many tiny, surgical replacements over
   large block rewrites. Do not reflow or restructure documents.
4. Do not invent facts. Only use text present in the SOURCE WEBSITE content.
5. If the repo copy already matches the website, return an empty change list.
6. Never propose a change whose `old` is empty or equals `new`.

Return your answer ONLY through the provided structured schema."""


class Change(BaseModel):
    file: str = Field(description="Repo-relative path of the content file to edit")
    old: str = Field(description="Exact text to replace, quoted verbatim from the file")
    new: str = Field(description="Replacement text (content only)")
    reason: str = Field(description="One short sentence: why this matches the website")


class ContentDiff(BaseModel):
    changes: List[Change] = Field(default_factory=list)


def _render_repo_snapshot(repo_units: list[dict]) -> str:
    parts = []
    for u in repo_units:
        parts.append(f"### FILE: {u['file']}\n<<<FILE_CONTENT\n{u['text']}\nFILE_CONTENT")
    return "\n\n".join(parts)


def propose_changes(
    source_content: dict,
    repo_units: list[dict],
    model: str = "claude-opus-4-8",
    effort: str = "high",
    max_tokens: int = 16000,
    client: anthropic.Anthropic | None = None,
) -> ContentDiff:
    client = client or anthropic.Anthropic()

    # Stable, cacheable prefix: rules + the repo snapshot. Volatile source
    # content goes last so cache hits accrue across runs where the repo is
    # unchanged but the website moved.
    stable_prefix = (
        SYSTEM_RULES
        + "\n\nREPO CONTENT SNAPSHOT (quote `old` verbatim from these files):\n\n"
        + _render_repo_snapshot(repo_units)
    )

    source_blob = json.dumps(
        {k: source_content[k] for k in ("url", "title", "h1", "headings", "paragraphs")},
        ensure_ascii=False,
        indent=2,
    )

    system = [
        {"type": "text", "text": stable_prefix, "cache_control": {"type": "ephemeral"}}
    ]
    messages = [
        {
            "role": "user",
            "content": (
                "SOURCE WEBSITE content (the source of truth):\n\n"
                + source_blob
                + "\n\nPropose content-only edits so the repo copy matches this "
                "website. Quote every `old` verbatim from the snapshot."
            ),
        }
    ]

    kwargs = dict(
        model=model,
        max_tokens=max_tokens,
        thinking={"type": "adaptive"},
        system=system,
        messages=messages,
        output_format=ContentDiff,
    )

    # `effort` lives in output_config; messages.parse injects `format` there too.
    # Most SDK versions merge cleanly, but fall back without effort (default is
    # "high" anyway) if a version rejects the combination — so a run never dies
    # on a parameter-plumbing mismatch.
    try:
        response = client.messages.parse(output_config={"effort": effort}, **kwargs)
    except TypeError:
        response = client.messages.parse(**kwargs)

    return response.parsed_output or ContentDiff(changes=[])
