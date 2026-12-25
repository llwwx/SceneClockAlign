import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sceneclockalign import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "sceneclockalign",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "sceneclockalign", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_greedy_trap(self):
        r = analyze(GOOD, ROOT)
        self.assertEqual(r["summary"]["total_seconds"], 5)
        self.assertEqual(r["summary"]["pairs"], 2)

    def test_unmatched(self):
        self.assertEqual(analyze(BAD, ROOT)["summary"]["pairs"], 1)

    def test_naive_time(self):
        with self.assertRaises(ValueError):
            analyze(dict(GOOD, left=[{"id": "x", "time": "2024-01-01"}]), ROOT)

    def test_exhaustive_small_matching(self):
        import itertools
        from datetime import datetime, timedelta, timezone

        base = datetime(2024, 1, 1, tzinfo=timezone.utc)
        for a, b in itertools.product(itertools.combinations(range(6), 3), repeat=2):
            for tol in (0, 1, 2):
                best = (0, 0)
                for k in range(1, 4):
                    for left in itertools.combinations(a, k):
                        for right in itertools.permutations(b, k):
                            ds = [abs(x - y) for x, y in zip(left, right, strict=True)]
                            if max(ds) <= tol:
                                best = max(best, (k, -sum(ds)))

                def make(nums):
                    return [
                        {"id": str(x), "time": (base + timedelta(seconds=x)).isoformat()}
                        for x in nums
                    ]

                r = analyze({"left": make(a), "right": make(b), "tolerance_seconds": tol}, ROOT)[
                    "summary"
                ]
                self.assertEqual((r["pairs"], -r["total_seconds"]), best)
