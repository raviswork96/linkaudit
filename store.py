"""SQLite persistence and CSV export for link audit findings."""

import csv
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id TEXT NOT NULL,
    path TEXT NOT NULL,
    target TEXT NOT NULL,
    kind TEXT NOT NULL,
    resolved TEXT
);
CREATE INDEX IF NOT EXISTS findings_scan ON findings (scan_id);
"""

FIELDS = ("path", "target", "kind", "resolved")


class LinkStore:
    """Thin wrapper around a SQLite database of findings."""

    def __init__(self, path):
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    def add_many(self, scan_id, findings):
        """Insert every finding under one scan label and return the row count."""
        rows = [
            (scan_id, f["path"], f["target"], f["kind"], f["resolved"])
            for f in findings
        ]
        with self.conn:
            self.conn.executemany(
                "INSERT INTO findings (scan_id, path, target, kind, resolved)"
                " VALUES (?, ?, ?, ?, ?)",
                rows,
            )
        return len(rows)

    def counts(self, scan_id):
        """Return a kind to row count mapping for one scan."""
        cursor = self.conn.execute(
            "SELECT kind, COUNT(*) FROM findings WHERE scan_id = ? GROUP BY kind",
            (scan_id,),
        )
        return {kind: total for kind, total in cursor}

    def paths(self, scan_id, kind=None):
        """List stored paths for a scan, optionally filtered by kind."""
        if kind is None:
            cursor = self.conn.execute(
                "SELECT path FROM findings WHERE scan_id = ? ORDER BY path",
                (scan_id,),
            )
        else:
            cursor = self.conn.execute(
                "SELECT path FROM findings WHERE scan_id = ? AND kind = ? ORDER BY path",
                (scan_id, kind),
            )
        return [row[0] for row in cursor]

    def close(self):
        self.conn.close()


def export_csv(findings, destination):
    """Write findings to a CSV file and return how many rows were written."""
    with open(destination, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS))
        writer.writeheader()
        for finding in findings:
            writer.writerow({field: finding.get(field) for field in FIELDS})
    return len(findings)
