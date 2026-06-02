import json, time, os
from playwright.sync_api import sync_playwright

BASE = "https://scrollix.framer.website"
PAGES = [
    ("home", "/"),
    ("contact", "/contact"),
    ("case-studies", "/case-studies"),
    ("velocity", "/case-studies/velocity"),
    ("nova", "/case-studies/nova"),
    ("pulse", "/case-studies/pulse"),
    ("zenith", "/case-studies/zenith"),
    ("aura", "/case-studies/aura"),
    ("flow", "/case-studies/flow"),
]
OUT = "/Users/kunal/Downloads/Agentic/Scrol/animation-capture"
os.makedirs(f"{OUT}/shots", exist_ok=True)

EXTRACT_JS = r"""
() => {
  const data = { keyframes: [], animatedElements: [], framerAttrs: {}, marquees: [], namedComponents: [] };
  for (const sheet of Array.from(document.styleSheets)) {
    let rules; try { rules = sheet.cssRules; } catch(e){ continue; }
    if (!rules) continue;
    for (const rule of Array.from(rules)) {
      if (rule.type === CSSRule.KEYFRAMES_RULE) {
        const frames = Array.from(rule.cssRules).map(k => `${k.keyText} { ${k.style.cssText} }`);
        data.keyframes.push({ name: rule.name, frames });
      }
    }
  }
  const seenT = new Set(), seenA = new Set();
  const all = Array.from(document.querySelectorAll('*')).slice(0, 7000);
  for (const el of all) {
    const cs = getComputedStyle(el);
    const anim = cs.animationName, trans = cs.transitionProperty;
    if (anim && anim !== 'none') {
      const sig = `${anim}|${cs.animationDuration}|${cs.animationTimingFunction}|${cs.animationIterationCount}`;
      if (!seenA.has(sig)) { seenA.add(sig);
        data.animatedElements.push({ kind:'css-animation', tag:el.tagName.toLowerCase(), name:anim,
          duration:cs.animationDuration, timing:cs.animationTimingFunction, iteration:cs.animationIterationCount,
          direction:cs.animationDirection, sampleText:(el.textContent||'').trim().slice(0,40) });
      }
      if (cs.animationIterationCount === 'infinite') {
        data.marquees.push({ animationName:anim, duration:cs.animationDuration, timing:cs.animationTimingFunction,
          text:(el.textContent||'').trim().slice(0,60) });
      }
    }
    if (trans && trans !== 'all' && trans !== 'none' && cs.transitionDuration !== '0s') {
      const sig = `${trans}|${cs.transitionDuration}|${cs.transitionTimingFunction}`;
      if (!seenT.has(sig)) { seenT.add(sig);
        data.animatedElements.push({ kind:'css-transition', tag:el.tagName.toLowerCase(), property:trans,
          duration:cs.transitionDuration, timing:cs.transitionTimingFunction, sampleText:(el.textContent||'').trim().slice(0,40) });
      }
    }
  }
  const ac = {};
  for (const el of Array.from(document.querySelectorAll('[data-framer-appear-id],[data-framer-name],[data-framer-component-type],[style*="will-change"]'))) {
    for (const a of el.getAttributeNames()) if (a.startsWith('data-framer')) ac[a]=(ac[a]||0)+1;
  }
  data.framerAttrs = ac;
  data.namedComponents = Array.from(document.querySelectorAll('[data-framer-name]'))
    .map(el=>el.getAttribute('data-framer-name')).filter((v,i,a)=>v&&a.indexOf(v)===i).slice(0,250);
  const mseen=new Set();
  data.marquees = data.marquees.filter(m=>{const k=m.animationName+m.text; if(mseen.has(k))return false; mseen.add(k); return true;}).slice(0,25);
  return data;
}
"""

SNAPSHOT_JS = r"""
() => {
  const els = Array.from(document.querySelectorAll('[data-framer-appear-id]')).slice(0,500);
  return els.map(el => {
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    return { id: el.getAttribute('data-framer-appear-id'), opacity: cs.opacity, transform: cs.transform,
             top: Math.round(r.top), text: (el.textContent||'').trim().slice(0,30) };
  });
}
"""

AUTOROTATE_JS = r"""
async () => {
  const sleep = ms => new Promise(r=>setTimeout(r,ms));
  const cands = Array.from(document.querySelectorAll('div')).filter(d=>{
    const cs=getComputedStyle(d); return cs.overflow==='hidden' && d.children.length>=2;
  }).slice(0,40);
  const sample = () => cands.map(c=>getComputedStyle(c.firstElementChild||c).transform);
  const t0 = sample(); await sleep(3500); const t1 = sample();
  let changed=0; for(let i=0;i<t0.length;i++) if(t0[i]!==t1[i]) changed++;
  return { trackCandidates: cands.length, autoChangingTracks: changed };
}
"""

results = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width":1440,"height":900}, device_scale_factor=1)
    page = ctx.new_page()
    for name, path in PAGES:
        url = BASE + path
        print(f"\n=== {name} ({url}) ===")
        page.goto(url, wait_until="networkidle", timeout=60000)
        time.sleep(1.5)
        pd = {"url": url, "title": page.title()}
        pd["animation"] = page.evaluate(EXTRACT_JS)
        before = page.evaluate(SNAPSHOT_JS)
        hidden = [e for e in before if float(e["opacity"]) < 0.99 or (e["transform"] not in ("none","matrix(1, 0, 0, 1, 0, 0)"))]
        pd["scrollRevealCandidatesAtTop"] = len(hidden)
        pd["scrollRevealSamples"] = hidden[:15]
        dims = page.evaluate("() => ({scrollHeight: document.body.scrollHeight, innerHeight: window.innerHeight})")
        pd["dims"] = dims
        steps = min(8, -(-dims["scrollHeight"] // dims["innerHeight"]))
        for i in range(steps):
            page.evaluate("(y)=>window.scrollTo({top:y,behavior:'instant'})", i*dims["innerHeight"])
            time.sleep(0.9)
            page.screenshot(path=f"{OUT}/shots/{name}-step{i}.png")
        after = page.evaluate(SNAPSHOT_JS)
        pd["stillHiddenAfterScroll"] = len([e for e in after if float(e["opacity"]) < 0.99])
        pd["autoRotate"] = page.evaluate(AUTOROTATE_JS)
        page.evaluate("()=>window.scrollTo(0,0)")
        time.sleep(0.5)
        page.screenshot(path=f"{OUT}/shots/{name}-full.png", full_page=True)
        results[name] = pd
        a = pd["animation"]
        print(f"  keyframes:{len(a['keyframes'])} animatedEls:{len(a['animatedElements'])} marquees:{len(a['marquees'])} revealAtTop:{pd['scrollRevealCandidatesAtTop']} autoTracks:{pd['autoRotate']['autoChangingTracks']}")
    browser.close()

with open(f"{OUT}/animation-data.json", "w") as f:
    json.dump(results, f, indent=2)
print(f"\nWrote {OUT}/animation-data.json")
