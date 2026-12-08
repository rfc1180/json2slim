"""Unit tests for json2slim."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from json2slim.cli import main
from json2slim.core import compute_stats, format_slim_text, infer_object_array_schema, slim_value


class Json2SlimTests(unittest.TestCase):
    def test_collapses_repetitive_object_array_with_schema_and_samples(self) -> None:
        payload = {
            "users": [
                {"id": i, "name": f"user-{i}", "active": (i % 2 == 0), "bio": None if i == 0 else "hi"}
                for i in range(50)
            ]
        }
        slimmed = slim_value(payload, max_items=2, max_str=120, max_depth=4)
        users = slimmed["users"]
        self.assertEqual(users["_type"], "collapsed_object_array")
        self.assertEqual(users["_count"], 50)
        self.assertEqual(users["_omitted"], 48)
        self.assertEqual(len(users["_sample"]), 2)
        self.assertEqual(users["_schema"]["id"], "int")
        self.assertEqual(users["_schema"]["bio"], "null|str")

    def test_truncates_long_strings(self) -> None:
        long_text = "a" * 200
        slimmed = slim_value({"msg": long_text}, max_str=20)
        self.assertTrue(slimmed["msg"].startswith("a" * 20))
        self.assertIn("+180 chars", slimmed["msg"])

    def test_caps_nesting_depth(self) -> None:
        nested = {"l1": {"l2": {"l3": {"l4": {"secret": "deep"}}}}}
        slimmed = slim_value(nested, max_depth=2)
        self.assertIsInstance(slimmed["l1"]["l2"], str)
        self.assertIn("<object with 1 keys", slimmed["l1"]["l2"])

    def test_format_slim_text_and_stats_savings(self) -> None:
        raw_obj = {"events": [{"id": i, "payload": "x" * 100} for i in range(40)]}
        raw_str = json.dumps(raw_obj)
        slimmed = slim_value(raw_obj, max_items=2, max_str=30, max_depth=4)
        text = format_slim_text(slimmed)
        self.assertIn("[array: 40 objects", text)
        stats = compute_stats(raw_str, text)
        self.assertGreater(stats.reduction_pct, 80.0)
        self.assertGreater(stats.saved_tokens_est, 0)

    def test_cli_reads_file_and_outputs_json_with_stats(self) -> None:
        payload = {"items": [{"k": i, "v": "z" * 80} for i in range(25)]}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "data.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main([str(p), "--max-items", "1", "--max-str", "10", "--json", "--stats"])
            self.assertEqual(rc, 0)
            out = json.loads(buf.getvalue())
            self.assertEqual(out["data"]["items"]["_count"], 25)
            self.assertEqual(len(out["data"]["items"]["_sample"]), 1)
            self.assertGreater(out["stats"]["reduction_pct"], 70.0)

    def test_infer_object_array_schema_preserves_key_order(self) -> None:
        schema = infer_object_array_schema([{"z": 1, "a": "x"}, {"a": 2, "m": True}])
        self.assertEqual(list(schema.keys()), ["z", "a", "m"])
        self.assertEqual(schema["a"], "int|str")


if __name__ == "__main__":
    unittest.main()
