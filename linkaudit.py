"""Audit symbolic links below a directory root.

The scanner reports two problem classes: links whose target does not
exist, and links that point at an absolute path. Results can be printed
as JSON, stored in SQLite, or exported to CSV.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from store import LinkStore, export_csv

BROKEN = "broken"
ABSOLUTE = "absolute"
OK = "ok"


def inspect_link(path, root):
    """Return a finding dict for a single symlink."""
    target = os.readlink(path)
    try:
        resolved = str(Path(path).resolve(strict=True))
        broken = False
    except (OSError, RuntimeError):
        resolved = None
        broken = True
    if broken:
        kind = BROKEN
    elif os.path.isabs(target):
        kind = ABSOLUTE
    else:
        kind = OK
    return {
        "path": str(Path(path).relative_to(root)),
        "target": target,
        "kind": kind,
        "resolved": resolved,
    }


def scan(root, include_ok=False):
    """Walk root without following links and collect findings."""
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    findings = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        for name in list(dirnames) + list(filenames):
            candidate = current / name
            if not candidate.is_symlink():
                continue
            finding = inspect_link(candidate, root)
            if finding["kind"] == OK and not include_ok:
                continue
            findings.append(finding)
    findings.sort(key=lambda item: item["path"])
    return findings


def summarize(findings):
    """Count findings per kind, keeping the healthy count visible."""
    counts = {BROKEN: 0, ABSOLUTE: 0, OK: 0}
    for finding in findings:
        counts[finding["kind"]] = counts.get(finding["kind"], 0) + 1
    return counts


def format_text(findings):
    """Render findings as one fixed-width line each."""
    lines = []
    for finding in findings:
        lines.append(f"{finding['kind']:<8} {finding['path']} -> {finding['target']}")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="linkaudit",
        description="Report broken and absolute symlinks under a root.",
    )
    parser.add_argument("root", help="directory to scan")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    parser.add_argument(
        "--include-ok",
        action="store_true",
        help="also list healthy relative links",
    )
    parser.add_argument("--db", metavar="PATH", help="store findings in a SQLite database")
    parser.add_argument("--csv", metavar="PATH", help="write findings to a CSV file")
    parser.add_argument("--scan-id", default="latest", help="label used for stored rows")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        findings = scan(args.root, include_ok=args.include_ok)
    except NotADirectoryError as exc:
        print(exc, file=sys.stderr)
        return 2
    counts = summarize(findings)
    if args.db:
        store = LinkStore(args.db)
        try:
            store.add_many(args.scan_id, findings)
        finally:
            store.close()
    if args.csv:
        export_csv(findings, args.csv)
    if args.json:
        payload = {
            "root": str(Path(args.root)),
            "counts": counts,
            "findings": findings,
        }
        print(json.dumps(payload, indent=2))
    else:
        text = format_text(findings)
        if text:
            print(text)
        print(f"broken={counts[BROKEN]} absolute={counts[ABSOLUTE]}", file=sys.stderr)
    return 1 if counts[BROKEN] else 0


if __name__ == "__main__":
    raise SystemExit(main())
