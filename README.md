# SceneClockAlign

**Maximize one-to-one scene matches, then minimize timestamp distance.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Dynamic programming over two sorted UTC sequences finds maximum-cardinality, minimum-total-absolute-time-difference assignments within tolerance; missing acquisitions are explicit.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
sceneclockalign examples/clean.json
sceneclockalign examples/flagged.json --json
```

Or run without installing: `python sceneclockalign.py examples/clean.json`.

## Input contract

left/right lists {id,time} with ISO offset-aware timestamps; tolerance_seconds >=0; maximum 500 entries each. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from sceneclockalign import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
pairs: 2
unmatched_left: 0
unmatched_right: 0
total_seconds: 5.0
exit: 0
```
### Flagged fixture

```text
pairs: 1
unmatched_left: 1
unmatched_right: 1
total_seconds: 1.0
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Pairs only by time, not spatial overlap; chronological noncrossing matching. No timezone guessing.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
