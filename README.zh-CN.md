[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/SceneClockAlign/actions/workflows/ci.yml)

<img src="assets/banner.zh-CN.svg" alt="SceneClockAlign · 两套时钟，同一地块" width="100%">

**按时间容差匹配不同传感器的观测场景，限制同一地块或指定分组内的配对。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

两台传感器以相反顺序观测东西两块区域。直接按全局时间匹配会配错地块。指定 `match_by: "tile"` 后，每个场景只与同一地块的候选配对。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python sceneclockalign.py examples/tiles.json --json
```

[输入](examples/tiles.json) → [完整报告](examples/tiles.report.json)，`PASS`，退出码 `0`。

<img src="assets/concept.zh-CN.svg" alt="东区相差 1 秒。西区恰好相差 6 秒，达到容差边界，仍可配对。" width="100%">

> 先将时间统一到 UTC，再按地块比较，避免把时间接近却来自不同地点的观测配在一起。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"pairs":2,"unmatched_left":0,"unmatched_right":0,"total_seconds":7.0,"groups":2}
```

</details>

## 如何阅读分组时间线

指定一个在每条场景记录中都有非空字符串值的字段。工具把带时区的时间统一到 UTC，各组内分别排序，在包含边界的容差内先最大化配对数，再最小化总时间差。每侧总数仍限 500 条。省略 `match_by` 时整侧按一条时间线处理。

东区 `a → d` 相差 1 秒，西区 `b → c` 恰好相差 6 秒。结果先按组名再按时间排序。只出现在一侧的组会保留在 `details.groups` 中并触发复核。相同地块名不能代替地理重叠验证。

## 为什么用 SceneClockAlign

- 时区偏移掩盖匹配。
- 两个场景争用同一时间点。
- 贪心最近邻损失配对。

## 工作原理

left 和 right 每侧最多 500 条，包含 id 与带时区的 ISO 时间。统一为 UTC，在非负 tolerance_seconds 内先最大化配对数，再最小化总时间差。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python sceneclockalign.py examples/clean.json
python -m pip install .
sceneclockalign examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
sceneclockalign examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="SceneClockAlign 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "pairs": 1,
  "unmatched_left": 1,
  "unmatched_right": 1,
  "total_seconds": 1.0
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
sceneclockalign examples/clean.json --json > report.json
```

## 输入与输出

输入为 UTF-8 JSON 对象。各字段的约束见上方工作原理。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `left` | 数组 (2) | 数组 (2) |
| `right` | 数组 (2) | 数组 (2) |
| `tolerance_seconds` | `3` | `2` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `pairs` | `2` | `1` |
| `unmatched_left` | `0` | `1` |
| `unmatched_right` | `0` | `1` |
| `total_seconds` | `5.0` | `1.0` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
sceneclockalign [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

在各指定组内按时间匹配，空间重叠需另查。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
