#!/usr/bin/env python3
"""Build a GitHub Pages deployment of the planhappywealth.com mirror.

Source: ./phw-site  (what serve_phw.py serves)
Output: ./pages-build  (publish this to a gh-pages branch / Pages source)

planhappywealth.com hardcodes absolute root paths (e.g. `.load("/Home/Getmenu")`,
images under `/Content/...`). GitHub *project* pages serve under a subpath
(`/<repo>/`), so those absolute paths must be prefixed with the base path or they
resolve to the user-site root and 404.

We only prefix asset/AJAX roots that the page actually loads. We deliberately do
NOT prefix `/Logo/` — that token is concatenated onto an already-prefixed
`/Content/...` base in JS, so prefixing it would double-prefix.

Usage:  python3 build_pages.py [BASE]      (BASE defaults to "/PHW")
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "phw-site")
OUT = os.path.join(ROOT, "pages-build")
BASE = (sys.argv[1] if len(sys.argv) > 1 else "/PHW").rstrip("/")

# Absolute roots the home page loads. NOT /Logo/ (see module docstring).
PREFIXES = ["/Home/", "/Content/", "/Theme/", "/_images/", "/_content-images/"]

REDIRECT = (
    '<!doctype html><html><head><meta charset="utf-8">\n'
    "<title>Plan Happy Wealth</title>\n"
    '<meta http-equiv="refresh" content="0; url=planhappywealth.com/index.html">\n'
    '<link rel="canonical" href="planhappywealth.com/index.html"></head>\n'
    '<body><a href="planhappywealth.com/index.html">Plan Happy Wealth</a></body></html>\n'
)


def is_target(path: str) -> bool:
    norm = path.replace(os.sep, "/")
    return path.endswith((".html", ".css")) or "/Home/" in norm


def main() -> int:
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT)

    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(REDIRECT)
    open(os.path.join(OUT, ".nojekyll"), "w").close()

    pats = [re.compile(r'(["\'(=]|&quot;)' + re.escape(p)) for p in PREFIXES]
    rewritten = 0
    for root, _, files in os.walk(OUT):
        for fn in files:
            path = os.path.join(root, fn)
            if not is_target(path):
                continue
            try:
                txt = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            new = txt
            for p, rx in zip(PREFIXES, pats):
                new = rx.sub(lambda m, p=p: m.group(1) + BASE + p, new)
            if new != txt:
                open(path, "w", encoding="utf-8").write(new)
                rewritten += 1

    print(f"BASE={BASE}  files rewritten={rewritten}  output={OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
