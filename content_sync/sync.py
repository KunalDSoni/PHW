"""Orchestrator for the PlanHappyWealth content sync.

Pipeline:  scrape  ->  drift check  ->  extract repo content  ->  Claude
           ->  vet (content-only + exact-match)  ->  apply  ->  report

It only mutates content files and writes `sync-report.json`. Git branch/commit/
push and PR creation are handled by the GitHub Actions workflow (the PR is the
human review gate — nothing is ever auto-merged).

Modes:
  --dry-run   Scrape + extract + (optionally) call Claude, but DO NOT write files.
  --offline   Skip the Claude call entirely (no API key needed). Useful to test
              scraping/extraction/guards in CI or locally.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import drift  # noqa: E402
import extract_repo  # noqa: E402
import scrape_source  # noqa: E402
from guards import vet_change  # noqa: E402


def load_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> int:
    ap = argparse.ArgumentParser(description="Website -> repo content sync")
    ap.add_argument("--config", default=os.path.join(HERE, "config.yaml"))
    ap.add_argument("--repo-root", default=os.path.abspath(os.path.join(HERE, "..")))
    ap.add_argument("--dry-run", action="store_true", help="do not write files")
    ap.add_argument("--offline", action="store_true", help="skip the Claude API call")
    ap.add_argument("--force", action="store_true", help="ignore drift, run anyway")
    args = ap.parse_args()

    cfg = load_config(args.config)
    repo_root = args.repo_root
    state_path = os.path.join(repo_root, cfg["state_file"])

    report = {
        "source_url": cfg["source_url"],
        "drift": None,
        "proposed": 0,
        "applied": [],
        "skipped": [],
        "changed_files": [],
    }

    # 1. Scrape
    print(f"Scraping {cfg['source_url']} ...")
    source = scrape_source.scrape(cfg["source_url"])
    print(f"  title={source['title']!r}  headings={len(source['headings'])}  "
          f"paragraphs={len(source['paragraphs'])}  hash={source['content_hash'][:12]}")

    # 2. Drift check
    last = drift.load_last_hash(state_path)
    changed = source["content_hash"] != last
    report["drift"] = {"changed": changed, "last_hash": last, "new_hash": source["content_hash"]}
    if not changed and not args.force:
        print("No source drift since last run — nothing to do.")
        _write_report(repo_root, report)
        return 0

    # 3. Extract editable repo content
    units = extract_repo.collect(repo_root, cfg["editable_globs"], cfg["deny_globs"])
    print(f"Editable content units: {len(units)} -> {[u['file'] for u in units]}")
    if not units:
        print("No editable content files matched editable_globs. Nothing to sync.")
        _write_report(repo_root, report)
        return 0

    # 4. Claude transform
    if args.offline:
        print("--offline: skipping Claude; no changes proposed.")
        changes = []
    else:
        import claude_transform  # imported lazily so --offline needs no SDK/key
        diff = claude_transform.propose_changes(
            source, units,
            model=cfg["model"], effort=cfg["effort"], max_tokens=cfg["max_tokens"],
        )
        changes = diff.changes
    report["proposed"] = len(changes)
    print(f"Claude proposed {len(changes)} change(s).")

    if len(changes) > cfg["max_changes_per_run"]:
        print(f"Refusing: {len(changes)} > max_changes_per_run ({cfg['max_changes_per_run']}).")
        _write_report(repo_root, report)
        return 1

    # 5. Vet (content-only + exact single-match) and 6. apply
    file_cache: dict[str, str | None] = {}
    changed_files: set[str] = set()
    for ch in changes:
        if ch.file not in file_cache:
            file_cache[ch.file] = extract_repo.read_file(repo_root, ch.file)
        decision = vet_change(
            ch.file, ch.old, ch.new, ch.reason, file_cache[ch.file],
            cfg["editable_globs"], cfg["deny_globs"], cfg["required_old_occurrences"],
        )
        if not decision.allowed:
            report["skipped"].append({"file": ch.file, "reason": decision.note})
            print(f"  SKIP {ch.file}: {decision.note}")
            continue
        if not args.dry_run:
            text = file_cache[ch.file]
            text = text.replace(ch.old, ch.new, cfg["required_old_occurrences"])
            file_cache[ch.file] = text
            with open(os.path.join(repo_root, ch.file), "w", encoding="utf-8") as f:
                f.write(text)
        changed_files.add(ch.file)
        report["applied"].append({"file": ch.file, "reason": ch.reason})
        print(f"  {'WOULD APPLY' if args.dry_run else 'APPLIED'} {ch.file}: {ch.reason}")

    report["changed_files"] = sorted(changed_files)

    # 7. Persist drift state only when we actually changed files (or dry-run off).
    if changed_files and not args.dry_run:
        drift.save_hash(state_path, source["content_hash"], cfg["source_url"])
        report["changed_files"].append(cfg["state_file"])

    _write_report(repo_root, report)
    print(f"Done. applied={len(report['applied'])} skipped={len(report['skipped'])} "
          f"changed_files={report['changed_files']}")
    return 0


def _write_report(repo_root: str, report: dict) -> None:
    with open(os.path.join(repo_root, "content_sync", "sync-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
