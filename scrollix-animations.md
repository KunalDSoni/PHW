# Scrollix — Animation & Interaction Report (rendered capture)

**Method:** Live render in headless Chromium (Playwright) with JS executing. Animations captured by hooking the Web Animations API (`Element.prototype.animate`) **before** page scripts ran, then scrolling each page to trigger reveals. This is the ground truth, not inference.

**Captured calls:** Home = 172 animate() calls (42 unique) · Contact = 122 (20) · Case Studies = 121 (20) · Velocity = 105 (15). All case-study detail pages share Velocity's pattern.

**Artifacts produced:**
- `animation-capture/waapi-animations.json` — every captured animation (keyframes + timing).
- `animation-capture/animation-data.json` — keyframes/structure/dims/named components per page.
- `animation-capture/shots/` — 67 screenshots (`<page>-step0..N` scroll frames + `<page>-full` full-page).

---

## Engine
- Built with **Framer**; animations run through **Framer Motion** via the native Web Animations API.
- Reveal motion uses a **spring**, serialized to a CSS `linear(…)` easing function (≈40 sampled points), e.g. `linear(0, 0.0144, 0.0483, 0.0921, … 1)`. Visually: a smooth ease-out with a tiny settle, no bounce/overshoot.
- Opacity always animates `0.001 → 1` (Framer's convention to keep the element composited).
- `fill: "both"`, `iterations: 1`, `direction: "normal"` on all entrance animations.
- One persistent keyframe in CSS: `__framer-loading-spin` (0°→360°) — the loading spinner only.

---

## 1. Hero entrance (on load)

### Headline — word-by-word fade-in
"Drive results through social media mastery." Each **word** is a separate `<span>` that fades `opacity 0.001 → 1`.
- **Duration:** 1350 ms per word
- **Stagger:** +50 ms per word — Drive `100ms` · results `150ms` · through `200ms` · social `250ms` · media `300ms` · mastery `350ms`
- **Easing:** spring `linear(…)`, ease-out

Some headings (e.g. badge "4", and section headings like "Why…") animate **letter-by-letter** (`W`, `b`, …) at **1150–1550 ms** with the same 50 ms stagger.

### Supporting hero elements (staggered after headline)
| Element | Motion | Duration | Delay |
|---|---|---|---|
| Rating "4.9/5 from 1k reviews" | opacity fade | 850 ms | 0 ms |
| Stars wrapper | fade | 900 ms | 100 ms |
| Buttons ("Explore Services" / "Contact us") | fade | 850 ms | 200 ms |
| Phone mockup ("Image content wrapper") | **slide up** `translateY(150px) → 0` + fade | 890 ms | 300 ms |

### Navbar
- Floating pill navbar: fades + drops in `translateY(-20px) → 0`, **770 ms**, delay 0.
- A long `opacity` hold (`duration: 10000ms`, linear) is Framer keeping the navbar mounted/visible — not a visible effect.

---

## 2. Scroll-reveal pattern (every section, on enter viewport)

Sections below the fold reveal as they scroll into view. Two repeating primitives:

**A. Fade + rise**
- `opacity 0.001 → 1` and `transform: translateY(150px) → 0` (cards/images), **880–900 ms**, spring easing.

**B. Fade + slide-in (horizontal)**
- `opacity 0.001 → 1` and `transform: translateX(-12px) → 0`, **880 ms**.
- Used for grouped items (stat rows, badges, list items) with a **stagger of 0 → 100 → 150 → 200 → 250 ms** across siblings.

This drives: the "Why Scrollix" feature cards (Platform Mastery / Expert Squad / Fast Growth / Clear Analytics), the analytics line-chart card, process steps, service blocks, case-study cards, pricing cards, team cards, testimonial cards, and FAQ rows.

---

## 3. Components with continuous / interactive motion

- **Testimonial / social-proof carousel:** auto-rotating slider confirmed live (`autoChangingTracks = 1` on home; "1/3" indicator + follower-notification cards "Benjamin has followed", "Angeline has followed" that pop in). Other pages have no auto-rotating track.
- **Phone mockup (hero):** floating UI — profile card, follower badges, and small icon chips layered over a phone showing a creator; these ride the slide-up reveal and sit in a soft-shadow float.
- **Video/preview cards** (e.g. "Organic Reach", "550k+ New leads" panel, lifestyle images) carry a **pause (⏸) control** overlay and view/like counters ("06M+", "15K+") — styled as playing media tiles.
- **Hover transitions:** buttons and cards use short CSS transitions (color/scale/arrow shift) on hover; the named structure includes hover variants ("White", "Blue", "Transparent" button states; "Tabs interaction").
- **Anchor nav:** in-page links (`#about`, `#services`, `#process`, `#pricing`, `#testimonials`) smooth-scroll; navbar is a fixed floating pill.
- **Loading spinner:** `__framer-loading-spin` (continuous 360° rotation) during asset load only.

---

## 4. Per-page motion summary

| Page | Height | Dominant motion |
|---|---|---|
| **Home** | 14,365 px | Word-stagger hero, phone slide-up, auto-rotating testimonials, section reveals throughout (rise + horizontal slide-in stagger) |
| **Contact** | 3,514 px | Heading fade/letters, form + FAQ reveal-on-scroll, metrics row slide-in |
| **Case Studies** | 4,170 px | Heading reveal, portfolio cards rise+fade with stagger |
| **Velocity / Nova / Pulse / Zenith / Aura / Flow** | ~5,400 px | Identical template: hero heading reveal, "Case study overview" + paired images rise/fade, stat blocks slide-in stagger, CTA + FAQ reveal |

---

## 5. Visual design (from rendered screenshots)

- **Hero:** soft blue radial-gradient background, subtle line-grid texture; white floating pill navbar with the Scrollix cursor-arrow logo; dark navy headline; two pill CTAs (white "Explore Services", blue "Contact us"). Centered phone-in-hand mockup with floating glassy UI chips.
- **Body sections:** clean white background, rounded cards with soft shadows, generous spacing, small pill section-labels ("Our Process"), large bold display headings.
- **Accent color:** bright blue (`#2E7CF6`-ish) for primary buttons, highlight panels (e.g. the blue "550k+ New leads" tile), and the logo.
- **Imagery:** lifestyle/creator photography in media tiles with pause controls and engagement-count overlays; data viz (line chart) in the analytics card.
- **Footer attribution:** "Made in Framer" / "Made with Framer" badge bottom-right.

---

## Reproduction cheat-sheet (to rebuild these animations)

```
Entrance fade:        opacity 0 → 1
Rise-in (cards/img):  translateY(150px) → 0   + fade,  ~880–900ms
Slide-in (list/row):  translateX(-12px) → 0   + fade,  ~880ms, stagger 50ms (0,100,150,200,250)
Navbar drop:          translateY(-20px) → 0   + fade,  770ms
Hero words:           fade per-word,           1350ms, stagger 50ms
Easing everywhere:    spring → ~ cubic ease-out (no overshoot); CSS: linear(0,0.014,0.048,…,1)
Trigger:              on load for hero; on-enter-viewport for the rest
```
