"""Scrape human-readable content from the source website.

Text only — no markup, no styling, no scripts. planhappywealth.com is
server-rendered, so a plain HTTP fetch + HTML parse is sufficient and far
lighter than a headless browser in CI. If a future source needs JS rendering,
swap `fetch_html` for a Playwright-based fetch; the rest is unchanged.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys

import requests
from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124 Safari/537.36"
)
_WS = re.compile(r"\s+")


def _clean(text: str) -> str:
    return _WS.sub(" ", text or "").strip()


def fetch_html(url: str, timeout: int = 30) -> str:
    resp = requests.get(url, headers={"User-Agent": UA}, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def scrape(url: str) -> dict:
    """Return a normalized, order-preserving snapshot of the page's text."""
    soup = BeautifulSoup(fetch_html(url), "lxml")

    # Drop non-content nodes so we never sync scripts/styles into the repo.
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()

    title = _clean(soup.title.get_text()) if soup.title else ""
    h1 = _clean(soup.find("h1").get_text()) if soup.find("h1") else ""

    headings = [
        _clean(h.get_text())
        for h in soup.find_all(["h1", "h2", "h3"])
        if _clean(h.get_text())
    ]

    paragraphs = [
        _clean(p.get_text())
        for p in soup.find_all(["p", "li"])
        if len(_clean(p.get_text())) >= 25  # skip nav/cruft fragments
    ]
    # De-dupe while preserving order.
    seen: set[str] = set()
    paragraphs = [p for p in paragraphs if not (p in seen or seen.add(p))]

    content = {
        "url": url,
        "title": title,
        "h1": h1,
        "headings": headings,
        "paragraphs": paragraphs,
    }
    content["content_hash"] = hashlib.sha256(
        json.dumps(
            {k: content[k] for k in ("title", "h1", "headings", "paragraphs")},
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()
    return content


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "https://planhappywealth.com/"
    data = scrape(target)
    print(json.dumps(data, indent=2, ensure_ascii=False))
