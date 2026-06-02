# Scrollix — Running the Site Locally

A full offline mirror of https://scrollix.framer.website/ (all 9 pages + assets + JS
modules) lives in `./site`. A small server (`serve.py`) serves it and patches two
mirror artifacts so it renders pixel-identically with all animations.

## Run it

```bash
cd /Users/kunal/Downloads/Agentic/Scrol
python3 serve.py            # default port 8000
# then open:
#   http://localhost:8000/                 (redirects to home)
#   http://localhost:8000/scrollix.framer.website/contact.html
#   http://localhost:8000/scrollix.framer.website/case-studies.html
```

Use a different port with `python3 serve.py 9000`. Stop with `Ctrl+C`.

## What works
- All 9 pages: home, contact, case-studies index, and 6 case studies
  (velocity, nova, pulse, zenith, aura, flow).
- Inter-page navigation (links rewritten to local `.html` files).
- **Animations**: Framer Motion hydration runs locally — verified 172 `Element.animate()`
  calls fire on home, identical to the live site (hero word-stagger, scroll reveals,
  testimonial auto-rotate, etc. — see `scrollix-animations.md`).
- All images, fonts, and JS modules served from `./site`. **0 HTTP 404s on every page.**

## Why serve.py (not plain `python3 -m http.server`)
The `wget` mirror has two quirks that a plain static server trips on:
1. **Mangled `srcset`** — wget corrupted Framer's responsive-image URLs, so requested
   variant filenames don't exist. `serve.py` falls back to any file matching the image
   hash (the part before `@`), so every image resolves.
2. **MIME types** — forces `.mjs` → `application/javascript` so ES modules hydrate.
   It also redirects `/` to the home page.

## How the mirror was built
```bash
mkdir site && cd site
wget --recursive --level=2 --page-requisites --convert-links --adjust-extension \
  --span-hosts --domains=scrollix.framer.website,framerusercontent.com,events.framer.com,api.framer.com \
  --no-parent -e robots=off --restrict-file-names=windows -U "Mozilla/5.0 ..." \
  https://scrollix.framer.website/
# a couple of dynamically-imported JS modules were then fetched directly from
# framerusercontent.com into site/framerusercontent.com/sites/2RfepDH3rdNhqmzD9jgbpQ/
```

## Notes
- Analytics calls to `events.framer.com` are harmless if blocked offline; the page
  does not depend on them.
- The site is a Framer template with placeholder content (email `testing@gmail.com`,
  phone `+1 (555) 123-4567`); see `scrollix-full-crawl.md` for the full content.
