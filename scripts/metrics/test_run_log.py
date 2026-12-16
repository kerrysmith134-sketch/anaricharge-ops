#!/usr/bin/env python3
"""Tests for explicit skill/method evidence in Agent run logs."""
import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.metrics import run_log


class RunLogSkillEvidenceTests(unittest.TestCase):
    def test_append_records_skills_methods_cards_and_file_presence(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            skill = root / ".agents" / "skills" / "geo-ai-visibility" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("# runtime skill", encoding="utf-8")
            log = root / "08-execution" / "run-log.jsonl"
            args = argparse.Namespace(run_id="run-123", agent="GEO", task="audit", inputs="",
                output="out.md", sources="Google docs", risks="", qa="pass", approved_by="",
                published="", review_due="", note="", slot="", cards="card-a,card-b",
                skills="geo-ai-visibility,missing", methods="geo-ai-citation.md,measurement-zero-click.md")
            with patch.object(run_log, "WS", str(root)), patch.object(run_log, "LOG", str(log)):
                run_log.append(args)
            row = json.loads(log.read_text(encoding="utf-8").strip())
            self.assertEqual(row["skills_loaded"], ["geo-ai-visibility", "missing"])
            self.assertEqual(row["skill_files_present"], ["geo-ai-visibility"])
            self.assertEqual(row["cards_cited"], ["card-a", "card-b"])
            self.assertEqual(row["methods_used"], ["geo-ai-citation.md", "measurement-zero-click.md"])


if __name__ == "__main__":
    unittest.main()
