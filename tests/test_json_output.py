import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import linkaudit


class JsonOutputTest(unittest.TestCase):
    def test_json_payload_contains_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            try:
                os.symlink("missing.txt", root / "gone")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = linkaudit.main([str(root), "--json"])
            payload = json.loads(buffer.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual(payload["counts"]["broken"], 1)
            self.assertEqual(payload["findings"][0]["path"], "gone")


if __name__ == "__main__":
    unittest.main()
