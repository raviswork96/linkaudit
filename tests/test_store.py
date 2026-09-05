import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from store import LinkStore, export_csv

SAMPLE = [
    {"path": "a", "target": "missing", "kind": "broken", "resolved": None},
    {"path": "b", "target": "/srv/data", "kind": "absolute", "resolved": "/srv/data"},
]


class LinkStoreTest(unittest.TestCase):
    def setUp(self):
        self.store = LinkStore(":memory:")

    def tearDown(self):
        self.store.close()

    def test_add_many_returns_row_count(self):
        self.assertEqual(self.store.add_many("scan-1", SAMPLE), 2)

    def test_counts_group_by_kind(self):
        self.store.add_many("scan-1", SAMPLE)
        self.assertEqual(self.store.counts("scan-1"), {"broken": 1, "absolute": 1})

    def test_counts_are_scoped_to_scan(self):
        self.store.add_many("scan-1", SAMPLE)
        self.store.add_many("scan-2", SAMPLE[:1])
        self.assertEqual(self.store.counts("scan-2"), {"broken": 1})

    def test_paths_filter_by_kind(self):
        self.store.add_many("scan-1", SAMPLE)
        self.assertEqual(self.store.paths("scan-1", "absolute"), ["b"])

    def test_paths_are_sorted(self):
        self.store.add_many("scan-1", list(reversed(SAMPLE)))
        self.assertEqual(self.store.paths("scan-1"), ["a", "b"])


class ExportCsvTest(unittest.TestCase):
    def test_export_writes_header_and_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "findings.csv"
            written = export_csv(SAMPLE, target)
            self.assertEqual(written, 2)
            with target.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual([row["path"] for row in rows], ["a", "b"])
            self.assertEqual(rows[0]["kind"], "broken")


if __name__ == "__main__":
    unittest.main()
