# linkaudit

`linkaudit` walks a directory tree without following links and reports two
kinds of problems: symlinks whose target is missing, and symlinks that point
at an absolute path. Anything else counts as a healthy relative link.

It is a small learning project, so the layout stays flat: one scanner module,
one SQLite store, and a handful of unit tests.

## Quick start

python linkaudit.py /srv --json

## Flags

| Flag | Default | What it does |
| --- | --- | --- |
| `root` | required | directory to walk |
| `--json` | off | print findings as JSON instead of text |
| `--include-ok` | off | also list healthy relative links |
| `--db PATH` | off | store findings in a SQLite file |
| `--csv PATH` | off | write findings to a CSV file |
| `--scan-id NAME` | `latest` | label used for stored rows |

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | scan finished, no broken links |
| `1` | scan finished, at least one broken link |
| `2` | the root was not a directory |

## Sample output

$ python linkaudit.py /srv --json
{
  "root": "/srv",
  "counts": {"broken": 1, "absolute": 1, "ok": 0},
  "findings": [
    {"path": "www/current", "target": "/srv/releases/42", "kind": "absolute", "resolved": "/srv/releases/42"},
    {"path": "www/logs", "target": "../var/log", "kind": "broken", "resolved": null}
  ]
}

Without `--json` the same rows print as plain text and the totals go to stderr.

## Keeping a history

python linkaudit.py /srv --db audits.db --scan-id nightly --csv nightly.csv

Findings land in a `findings` table keyed by `scan_id`, so a later scan can be
compared against an older one without losing the earlier rows.

## Tests

python -m unittest discover -s tests -v
