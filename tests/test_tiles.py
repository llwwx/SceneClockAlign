"""Regression cases for tiles."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import sceneclockalign as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="tiles"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class TilesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("tiles.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "tiles.json"), "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_crossed_acquisition_order(self):
        result = check()
        self.assertEqual(
            [(r["left"], r["right"], r["seconds"]) for r in result["details"]["pairs"]],
            [("a", "d", 1), ("b", "c", 6)],
        )
        self.assertEqual(result["summary"]["total_seconds"], 7)
        self.assertEqual(result, check(right=load()["right"][::-1]))

    def test_one_sided_group(self):
        result = check(left=load()["left"][:1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["details"]["groups"][1]["unmatched_right"], ["c"])

    def test_microsecond_threshold(self):
        left = [dict(id="a", time="2026-01-01T00:00:00.000001Z", tile="a")]
        right = [dict(id="b", time="2026-01-01T00:00:00Z", tile="a")]
        self.assertTrue(check(left=left, right=right, tolerance_seconds=1e-6)["ok"])
        self.assertFalse(check(left=left, right=right, tolerance_seconds=9e-7)["ok"])

    def test_field_and_group_validation(self):
        for field in ("", False, None, "absent"):
            with self.assertRaises(ValueError):
                check(match_by=field)
        with self.assertRaises(ValueError):
            check(left=load()["left"] * 251)
