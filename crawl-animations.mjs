import { chromium } from 'playwright';
import { mkdirSync, writeFileSync } from 'fs';

const BASE = 'https://scrollix.framer.website';
const PAGES = [
  ['home', '/'],
  ['contact', '/contact'],
  ['case-studies', '/case-studies'],
  ['velocity', '/case-studies/velocity'],
  ['nova', '/case-studies/nova'],
  ['pulse', '/case-studies/pulse'],
  ['zenith', '/case-studies/zenith'],
  ['aura', '/case-studies/aura'],
  ['flow', '/case-studies/flow'],
];

const OUT = '/Users/kunal/Downloads/Agentic/Scrol/animation-capture';
mkdirSync(OUT, { recursive: true });
mkdirSync(`${OUT}/shots`, { recursive: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Extract @keyframes + animation/transition usage + Framer Motion attrs from the live DOM
function extractAnimationData() {
  const data = { keyframes: [], animatedElements: [], framerAttrs: {}, marquees: [], carousels: [] };

  // 1. @keyframes from all stylesheets
  for (const sheet of Array.from(document.styleSheets)) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    if (!rules) continue;
    for (const rule of Array.from(rules)) {
      if (rule.type === CSSRule.KEYFRAMES_RULE) {
        const frames = Array.from(rule.cssRules).map((k) => `${k.keyText} { ${k.style.cssText} }`);
        data.keyframes.push({ name: rule.name, frames });
      }
    }
  }

  // 2. Elements using CSS animation or transition, plus their computed values
  const seenTransitions = new Set();
  const seenAnimations = new Set();
  for (const el of Array.from(document.querySelectorAll('*')).slice(0, 6000)) {
    const cs = getComputedStyle(el);
    const anim = cs.animationName;
    const trans = cs.transitionProperty;
    if (anim && anim !== 'none') {
      const sig = `${anim}|${cs.animationDuration}|${cs.animationTimingFunction}|${cs.animationIterationCount}`;
      if (!seenAnimations.has(sig)) {
        seenAnimations.add(sig);
        data.animatedElements.push({
          kind: 'css-animation',
          tag: el.tagName.toLowerCase(),
          name: anim,
          duration: cs.animationDuration,
          timing: cs.animationTimingFunction,
          iteration: cs.animationIterationCount,
          direction: cs.animationDirection,
          sampleText: (el.textContent || '').trim().slice(0, 40),
        });
      }
    }
    if (trans && trans !== 'all' && trans !== 'none') {
      const sig = `${trans}|${cs.transitionDuration}|${cs.transitionTimingFunction}`;
      if (cs.transitionDuration !== '0s' && !seenTransitions.has(sig)) {
        seenTransitions.add(sig);
        data.animatedElements.push({
          kind: 'css-transition',
          tag: el.tagName.toLowerCase(),
          property: trans,
          duration: cs.transitionDuration,
          timing: cs.transitionTimingFunction,
          sampleText: (el.textContent || '').trim().slice(0, 40),
        });
      }
    }
  }

  // 3. Framer Motion / Framer-specific attributes
  const attrCount = {};
  for (const el of Array.from(document.querySelectorAll('[data-framer-appear-id], [data-framer-name], [data-framer-component-type], [style*="will-change"]'))) {
    for (const a of el.getAttributeNames()) {
      if (a.startsWith('data-framer')) attrCount[a] = (attrCount[a] || 0) + 1;
    }
  }
  data.framerAttrs = attrCount;

  // 4. Named Framer components (gives section/animation semantics)
  data.namedComponents = Array.from(document.querySelectorAll('[data-framer-name]'))
    .map((el) => el.getAttribute('data-framer-name'))
    .filter((v, i, arr) => v && arr.indexOf(v) === i)
    .slice(0, 200);

  // 5. Detect marquee-like elements (transform: translateX animation w/ infinite)
  for (const el of Array.from(document.querySelectorAll('*')).slice(0, 6000)) {
    const cs = getComputedStyle(el);
    if (cs.animationName !== 'none' && cs.animationIterationCount === 'infinite') {
      data.marquees.push({
        animationName: cs.animationName,
        duration: cs.animationDuration,
        timing: cs.animationTimingFunction,
        text: (el.textContent || '').trim().slice(0, 60),
      });
    }
  }
  // dedupe marquees
  const mseen = new Set();
  data.marquees = data.marquees.filter((m) => {
    const k = m.animationName + m.text;
    if (mseen.has(k)) return false; mseen.add(k); return true;
  }).slice(0, 20);

  return data;
}

// Detect scroll-reveal by sampling opacity/transform of appear-tagged elements before/after scroll
function snapshotAppearState() {
  const els = Array.from(document.querySelectorAll('[data-framer-appear-id]')).slice(0, 400);
  return els.map((el) => {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    return {
      id: el.getAttribute('data-framer-appear-id'),
      opacity: cs.opacity,
      transform: cs.transform,
      top: Math.round(r.top),
      text: (el.textContent || '').trim().slice(0, 30),
    };
  });
}

const results = {};

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const page = await ctx.newPage();

for (const [name, path] of PAGES) {
  const url = BASE + path;
  console.log(`\n=== ${name} (${url}) ===`);
  await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  await sleep(1500); // let entry animations settle

  const pageData = { url, title: await page.title() };

  // Capture animation data
  pageData.animation = await page.evaluate(extractAnimationData);

  // Scroll-reveal detection: state at top vs after scrolling element into view
  const beforeTop = await page.evaluate(snapshotAppearState);
  const initiallyHidden = beforeTop.filter((e) => parseFloat(e.opacity) < 0.99 || (e.transform !== 'none' && e.transform !== 'matrix(1, 0, 0, 1, 0, 0)'));
  pageData.scrollRevealCandidatesAtTop = initiallyHidden.length;
  pageData.scrollRevealSamples = initiallyHidden.slice(0, 15);

  // Full-page height
  const dims = await page.evaluate(() => ({ scrollHeight: document.body.scrollHeight, innerHeight: window.innerHeight }));
  pageData.dims = dims;

  // Scroll through page in steps, screenshot each viewport (captures reveal sequence)
  const steps = Math.min(8, Math.ceil(dims.scrollHeight / dims.innerHeight));
  for (let i = 0; i < steps; i++) {
    await page.evaluate((y) => window.scrollTo({ top: y, behavior: 'instant' }), i * dims.innerHeight);
    await sleep(900); // allow reveal animations to fire
    await page.screenshot({ path: `${OUT}/shots/${name}-step${i}.png` });
  }

  // After full scroll, re-check appear state (should now be revealed)
  const afterScroll = await page.evaluate(snapshotAppearState);
  const stillHidden = afterScroll.filter((e) => parseFloat(e.opacity) < 0.99);
  pageData.stillHiddenAfterScroll = stillHidden.length;

  // Carousel/auto-rotate detection: watch a region for text/transform changes over 4s
  pageData.autoRotate = await page.evaluate(async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    // find elements that look like slider tracks (multiple children, overflow hidden)
    const candidates = Array.from(document.querySelectorAll('div')).filter((d) => {
      const cs = getComputedStyle(d);
      return cs.overflow === 'hidden' && d.children.length >= 2;
    }).slice(0, 30);
    const sample = () => candidates.map((c) => getComputedStyle(c.firstElementChild || c).transform);
    const t0 = sample();
    await sleep(3500);
    const t1 = sample();
    let changed = 0;
    for (let i = 0; i < t0.length; i++) if (t0[i] !== t1[i]) changed++;
    return { trackCandidates: candidates.length, autoChangingTracks: changed };
  });

  // Full-page screenshot
  await page.evaluate(() => window.scrollTo(0, 0));
  await sleep(500);
  await page.screenshot({ path: `${OUT}/shots/${name}-full.png`, fullPage: true });

  results[name] = pageData;
  console.log(`  keyframes:${pageData.animation.keyframes.length} animatedEls:${pageData.animation.animatedElements.length} marquees:${pageData.animation.marquees.length} revealAtTop:${pageData.scrollRevealCandidatesAtTop} autoTracks:${pageData.autoRotate.autoChangingTracks}`);
}

writeFileSync(`${OUT}/animation-data.json`, JSON.stringify(results, null, 2));
console.log(`\nWrote ${OUT}/animation-data.json`);
await browser.close();
