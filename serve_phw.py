#!/usr/bin/env python3
"""Local server for the mirrored planhappywealth.com site (in ./phw-site).

Mirrors the approach of serve.py: redirects `/` to the home page, fixes MIME
types, and falls back on a file's hash/basename if a query-stringed asset
variant isn't found on disk.

Usage:  python3 serve_phw.py [port]      (default 8000)
Open:   http://localhost:<port>/
"""
import glob
import os
import posixpath
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "phw-site")
HOME = "/planhappywealth.com/index.html"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".mjs": "application/javascript",
        ".js": "application/javascript",
        ".svg": "image/svg+xml",
    }

    def translate_path(self, path):
        path = path.split("?", 1)[0].split("#", 1)[0]
        full = super().translate_path(path)
        if os.path.exists(full):
            return full
        # Fallback: match by basename prefix before any query/variant marker.
        decoded = unquote(path)
        name = posixpath.basename(decoded)
        base = name.split("@", 1)[0]
        if base and "/" in decoded:
            d = os.path.dirname(super().translate_path(decoded.split("@", 1)[0]))
            cands = glob.glob(os.path.join(d, glob.escape(base) + "*"))
            if cands:
                cands.sort(key=lambda p: os.path.getsize(p), reverse=True)
                return cands[0]
        return full

    def guess_type(self, path):
        # The mirrored AJAX fragments (/Home/Getmenu, etc.) have no extension;
        # serve them as HTML so the page's JS injects them correctly.
        norm = path.replace(os.sep, "/")
        if "/Home/" in norm and os.path.splitext(norm)[1] == "":
            return "text/html"
        return super().guess_type(path)

    def do_GET(self):
        if self.path in ("/", "/index.html", ""):
            self.send_response(302)
            self.send_header("Location", HOME)
            self.end_headers()
            return
        return super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Plan Happy Wealth local mirror serving on  http://localhost:{port}/")
    print(f"  home  http://localhost:{port}{HOME}")
    print("Ctrl+C to stop.")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
