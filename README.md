**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/SceneClockAlign/actions/workflows/ci.yml)

<img src="assets/banner.svg" alt="SceneClockAlign · Same tile, different clocks" width="100%">

**Pair time-stamped scenes across sensors within a tolerance while keeping matches inside each tile or other chosen group.**

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

## One-minute demo

Two sensors visit east and west in opposite order. A global time match would cross tile boundaries. With `match_by: "tile"` each east scene pairs only with east, and likewise for west.

From the checkout with Python 3.11 or later

```bash
python sceneclockalign.py examples/tiles.json --json
```

[Input](examples/tiles.json) → [Full report](examples/tiles.report.json) · `PASS` · exit `0`.

<img src="assets/concept.svg" alt="The east pair is 1 second apart. The west pair is exactly 6 seconds apart and still qualifies at the tolerance boundary." width="100%">

> Normalize each timestamp to UTC, then compare within tiles. This avoids pairing nearby observations from different places.

<details>
<summary>Inspect the JSON example</summary>

Reported `summary`

```json
{"pairs":2,"unmatched_left":0,"unmatched_right":0,"total_seconds":7.0,"groups":2}
```

</details>

## Reading the grouped timeline

Choose a field with a nonblank string value on every scene. The matcher converts offset-aware times to UTC, sorts each group, then maximizes pair count and minimizes total distance within the inclusive tolerance. The 500-scene limit still applies to each entire side. With no `match_by`, the whole list forms one timeline.

The east pair `a → d` is 1 second apart. The west pair `b → c` is exactly 6 seconds apart. Pairs appear in group order, then time order. One-sided groups remain visible in `details.groups` and trigger review. A shared tile name does not verify geographic overlap.

## Why SceneClockAlign?

- Clock offsets mask a match.
- Two scenes compete for one timestamp.
- A nearest-first choice loses a pair.

## How it works

Dynamic programming over two sorted UTC sequences finds maximum-cardinality, minimum-total-absolute-time-difference assignments within tolerance; missing acquisitions are explicit.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python sceneclockalign.py examples/clean.json
python -m pip install .
sceneclockalign examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
sceneclockalign examples/flagged.json
```

<img src="assets/demo.svg" alt="SceneClockAlign terminal runs, clean.json exits 0 and flagged.json exits 1" width="100%">

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from sceneclockalign import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["tolerance_seconds"] = 1
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "pairs": 1,
  "unmatched_left": 1,
  "unmatched_right": 1,
  "total_seconds": 1.0
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
sceneclockalign examples/clean.json --json > report.json
```

## Input and output

left/right lists {id,time} with ISO offset-aware timestamps; tolerance_seconds >=0; maximum 500 entries each.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `left` | array (2) | array (2) |
| `right` | array (2) | array (2) |
| `tolerance_seconds` | `3` | `2` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `pairs` | `2` | `1` |
| `unmatched_left` | `0` | `1` |
| `unmatched_right` | `0` | `1` |
| `total_seconds` | `5.0` | `1.0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
sceneclockalign [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Matching uses timestamps within each declared group. Check spatial overlap independently. Every timestamp needs a timezone.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, standard library, v0.1.0, 0BSD" width="490">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
