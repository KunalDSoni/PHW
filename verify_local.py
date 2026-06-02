import time
from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/scrollix.framer.website/index.html"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width":1440,"height":900})
    errors, failed = [], []
    pg.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
    pg.on("requestfailed", lambda r: failed.append(r.url))
    # count animate() calls to confirm animations run locally
    pg.add_init_script("window.__n=0; const a=Element.prototype.animate; Element.prototype.animate=function(){window.__n++; return a.apply(this,arguments);};")
    pg.goto(URL, wait_until="load", timeout=60000)
    time.sleep(2.5)
    title = pg.title()
    h1 = pg.evaluate("() => (document.querySelector('h1')?.innerText||'').trim()")
    text_len = pg.evaluate("() => document.body.innerText.length")
    anims = pg.evaluate("() => window.__n")
    pg.screenshot(path="/Users/kunal/Downloads/Agentic/Scrol/site-local-render.png")
    print("TITLE:", title)
    print("H1:", h1)
    print("body text chars:", text_len)
    print("animate() calls fired locally:", anims)
    print("console errors:", len(errors))
    for e in errors[:5]: print("  ERR:", e[:120])
    print("failed requests:", len(failed))
    for f in failed[:8]: print("  FAIL:", f[:110])
    b.close()
