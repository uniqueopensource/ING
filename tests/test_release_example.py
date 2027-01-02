import json
import unittest
from pathlib import Path

from ing import capture, plan


class ReleaseExampleTests(unittest.TestCase):
    def test_revised_notes_only_invalidate_release_copy(self):
        root = Path(__file__).resolve().parents[1] / "examples" / "release"
        original = json.loads((root / "original.ing").read_text(encoding="utf-8"))
        changed = json.loads((root / "changed.ing").read_text(encoding="utf-8"))
        result = plan(capture(original, root), changed, root)
        self.assertEqual(
            {task["id"]: task["status"] for task in result["tasks"]},
            {"package": "reuse", "checksums": "reuse", "notes": "redo", "announcement": "redo"},
        )
