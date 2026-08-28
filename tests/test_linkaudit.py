import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import linkaudit


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "real.txt").write_text("data", encoding="utf-8")
        (self.root / "nested").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def make_link(self, name, target):
        link = self.root / name
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        return link

    def test_healthy_relative_link_hidden_by_default(self):
        self.make_link("good", "real.txt")
        self.assertEqual(linkaudit.scan(self.root), [])

    def test_include_ok_lists_relative_link(self):
        self.make_link("good", "real.txt")
        findings = linkaudit.scan(self.root, include_ok=True)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], linkaudit.OK)

    def test_broken_link_reported(self):
        self.make_link("gone", "missing.txt")
        findings = linkaudit.scan(self.root)
        self.assertEqual([f["kind"] for f in findings], [linkaudit.BROKEN])
        self.assertIsNone(findings[0]["resolved"])

    def test_absolute_link_reported(self):
        self.make_link("abs", str(self.root / "real.txt"))
        findings = linkaudit.scan(self.root)
        self.assertEqual([f["kind"] for f in findings], [linkaudit.ABSOLUTE])

    def test_nested_link_path_is_relative_to_root(self):
        self.make_link("nested/deep", "../real.txt")
        findings = linkaudit.scan(self.root, include_ok=True)
        self.assertEqual(findings[0]["path"], "nested/deep")

    def test_summarize_counts(self):
        self.make_link("gone", "missing.txt")
        self.make_link("good", "real.txt")
        counts = linkaudit.summarize(linkaudit.scan(self.root, include_ok=True))
        self.assertEqual(counts[linkaudit.BROKEN], 1)
        self.assertEqual(counts[linkaudit.OK], 1)


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_root_exits_two(self):
        self.assertEqual(linkaudit.main([str(self.root / "nope")]), 2)

    def test_clean_tree_exits_zero(self):
        self.assertEqual(linkaudit.main([str(self.root)]), 0)


if __name__ == "__main__":
    unittest.main()
