#!/usr/bin/env python3
"""Local server for the mirrored Scrollix site.

Serves the wget mirror in ./site and transparently fixes two mirror artifacts:
  1. Framer responsive-image srcset URLs got mangled by wget's link conversion,
     so requested variant filenames don't exist. We fall back to any file that
     shares the same image hash (the base of "<hash>.<ext>@<variant>").
  2. Ensures correct MIME types for ES modules (.mjs) so animations hydrate.

Usage:  python3 serve.py [port]      (default 8000)
Open:   http://localhost:<port>/      -> redirects to the home page
"""
import os, sys, glob, posixpath
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
HOME = "/scrollix.framer.website/index.html"
IMG_DIR = os.path.join(ROOT, "framerusercontent.com", "images")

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
        # Strip query string, decode, then resolve against ROOT.
        path = path.split("?", 1)[0].split("#", 1)[0]
        full = super().translate_path(path)
        if os.path.exists(full):
            return full
        # Image fallback: match by hash prefix (the part before "@").
        decoded = unquote(path)
        if "/framerusercontent.com/images/" in decoded:
            name = posixpath.basename(decoded)
            base = name.split("@", 1)[0]  # "<hash>.<ext>"
            if base:
                cands = glob.glob(os.path.join(IMG_DIR, glob.escape(base) + "*"))
                if cands:
                    # prefer an exact-ish variant, else the largest available
                    cands.sort(key=lambda p: os.path.getsize(p), reverse=True)
                    return cands[0]
        return full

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
        pass  # quiet

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Scrollix local mirror serving on  http://localhost:{port}/")
    print(f"  home         http://localhost:{port}/scrollix.framer.website/index.html")
    print(f"  contact      http://localhost:{port}/scrollix.framer.website/contact.html")
    print(f"  case studies http://localhost:{port}/scrollix.framer.website/case-studies.html")
    print("Ctrl+C to stop.")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
