import json, time, os
from playwright.sync_api import sync_playwright

BASE = "https://scrollix.framer.website"
PAGES = [
    ("home", "/"),
    ("contact", "/contact"),
    ("case-studies", "/case-studies"),
    ("velocity", "/case-studies/velocity"),
]
OUT = "/Users/kunal/Downloads/Agentic/Scrol/animation-capture"
os.makedirs(OUT, exist_ok=True)

# Hook WAAPI before any page script runs. Records every Element.animate() call:
# keyframes, options (duration/easing/delay/iterations), and the target's framer name/text.
INIT = r"""
window.__caps = [];
const _animate = Element.prototype.animate;
Element.prototype.animate = function(keyframes, options) {
  try {
    const el = this;
    const name = el.getAttribute && (el.getAttribute('data-framer-name') || el.getAttribute('data-framer-appear-id'));
    window.__caps.push({
      tag: el.tagName ? el.tagName.toLowerCase() : '?',
      framerName: name || null,
      text: (el.textContent || '').trim().slice(0, 40),
      keyframes: JSON.parse(JSON.stringify(keyframes)),
      options: (typeof options === 'object') ? JSON.parse(JSON.stringify(options)) : options,
    });
  } catch (e) {}
  return _animate.apply(this, arguments);
};
"""

results = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    for name, path in PAGES:
        url = BASE + path
        print(f"\n=== {name} ===")
        page.goto(url, wait_until="load", timeout=60000)
        # Let appear animations fire, then trigger scroll-reveals by scrolling fully
        time.sleep(1.0)
        dims = page.evaluate("() => ({h: document.body.scrollHeight, ih: window.innerHeight})")
        steps = min(12, -(-dims["h"] // dims["ih"]))
        for i in range(steps):
            page.evaluate("(y)=>window.scrollTo(0,y)", i * dims["ih"])
            time.sleep(0.5)
        page.evaluate("()=>window.scrollTo(0,0)")
        time.sleep(0.8)
        caps = page.evaluate("() => window.__caps")
        # Deduplicate by (framerName, keyframes-signature, options)
        seen, uniq = set(), []
        for c in caps:
            sig = json.dumps([c["framerName"], c["keyframes"], c["options"]], sort_keys=True)
            if sig in seen:
                continue
            seen.add(sig)
            uniq.append(c)
        results[name] = {"url": url, "totalAnimateCalls": len(caps), "uniqueAnimations": len(uniq), "animations": uniq}
        print(f"  total animate() calls: {len(caps)}  unique: {len(uniq)}")
    browser.close()

with open(f"{OUT}/waapi-animations.json", "w") as f:
    json.dump(results, f, indent=2)
print(f"\nWrote {OUT}/waapi-animations.json")
