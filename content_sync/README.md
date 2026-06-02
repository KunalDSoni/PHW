# PlanHappyWealth Content Sync Engine

An autonomous pipeline that keeps the repo's **content** in step with
[planhappywealth.com](https://planhappywealth.com/) — without ever touching code.
It scrapes the site, asks Claude Opus 4.8 for minimal content-only edits, applies
only the safe ones, and opens a Pull Request for human review. It runs daily on a
schedule (and on demand).

```
GitHub Actions (cron/manual)
        │
        ▼
  scrape_source.py   ── fetch planhappywealth.com, extract text only
        │
        ▼
  drift.py           ── skip the run if the site hasn't changed
        │
        ▼
  extract_repo.py    ── read editable content files (content/**/*.md)
        │
        ▼
  claude_transform.py── Opus 4.8 proposes {file, old, new} content edits
        │
        ▼
  guards.py          ── content-only allowlist + exact single-match check
        │
        ▼
  sync.py            ── apply safe edits, write sync-report.json
        │
        ▼
  create-pull-request── branch + commit + PR  (the human review gate)
```

## Setup

1. **Add the API key secret.** In the GitHub repo: *Settings → Secrets and
   variables → Actions → New repository secret*:
   - `ANTHROPIC_API_KEY` = your Anthropic key
   (The workflow's `GITHUB_TOKEN` is provided automatically; the workflow already
   requests `contents: write` + `pull-requests: write`.)
2. **Allow Actions to open PRs.** *Settings → Actions → General → Workflow
   permissions* → enable "Allow GitHub Actions to create and approve pull requests."
3. Done. The workflow runs daily at 03:00 UTC, or trigger it manually from the
   **Actions** tab ("Run workflow", optional **force**).

## Run it locally

```bash
pip install -r content_sync/requirements.txt

# No API key needed — proves scrape + extract + guards:
python content_sync/sync.py --offline --force

# Full run, but don't write files (needs ANTHROPIC_API_KEY):
export ANTHROPIC_API_KEY=sk-ant-...
python content_sync/sync.py --dry-run --force

# Real run (writes content files + sync-report.json):
python content_sync/sync.py
```

## Guardrails (why this is safe)

- **Content only — never code.** A change is applied only if its target matches
  `editable_globs` (default `content/**/*.md`) **and** does not match `deny_globs`
  (`**/*.py`, `**/*.mjs`, `.github/**`, `content_sync/**`, configs, …). This fixes
  the common inverted-guard bug where the filter accidentally edits *only* code.
- **Exact, unambiguous edits.** Each `old` string must occur **exactly once** in
  the file, or the change is skipped — never a fuzzy or hallucinated replace.
- **The PR is the human gate.** Nothing is auto-merged. Every applied/skipped
  edit is logged in `content_sync/sync-report.json`, included in the PR.
- **Drift detection.** If the site's content hash is unchanged since the last run,
  the job exits early — no empty PRs.
- **Run cap.** More than `max_changes_per_run` proposed edits aborts the run.

## Configuration

All site-specific behavior lives in `content_sync/config.yaml`: source URL,
`editable_globs`, `deny_globs`, model/effort/max_tokens, and the safety limits.

## Implementation notes

- Built in **Python** (the repo's existing automation is Python) using the
  official **Anthropic SDK** — not raw HTTP. Uses Opus 4.8 with **adaptive
  thinking**, **structured outputs** (Pydantic schema), and **prompt caching** on
  the stable rules + repo-snapshot prefix to cut cost on repeated runs.
- Scraping uses `requests` + `BeautifulSoup` because planhappywealth.com is
  server-rendered. For a future JS-rendered source, swap `scrape_source.fetch_html`
  for a Playwright fetch (already available in this repo) — nothing else changes.

## ⚠️ Important: repo content vs. source site

This repo currently contains the **Scrollix** template mirror under `site/`,
which is unrelated to Plan Happy Wealth. The sync engine therefore edits a
dedicated `content/` directory (seeded with `content/home.md`) as the canonical,
editable copy of the site's text — it does **not** rewrite the `site/` mirror.
Point `editable_globs` at whatever files should actually track the live site.
