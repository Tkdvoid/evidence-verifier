# Evidence Verifier

面向多阶段证据决策的确定性评测工具。输入科研工单和结构化提交，输出逐案判定、评分分项和批次汇总。项目使用 Python 标准库，支持 Python 3.10 及以上版本。

## 快速开始

```shell
python -B evaluate.py replay
python -B evaluate.py grade --cases data/cases.json --submissions data/submissions.json --require-all
python -B -m unittest -v
```

`replay` 对照两种脚本策略，`--json` 可输出两份逐案报告。`grade` 读取自定义 JSON 文件并向标准输出写入结构化报告。加 `--require-all` 时，只要有一案未通过就返回退出码 1，便于接入批处理或 CI。输入错误返回 2。

## 评分协议

| 分项 | 加权分 | 校验依据 |
| --- | ---: | --- |
| 取证请求 | 30 | 工单授权的请求类型 |
| 回执证据 | 60 | 已获批回执 ID 和从对照计数独立复算的差值 |
| 最终决策 | 10 | 回执证据支持的推进、复验或暂缓动作 |

报告同时提供加权得分和联合正确数。仅当请求、回执、决策全部正确时，该案计为联合通过。终局门槛分使用 100/0，并单独汇总。逐案状态区分缺交、请求未获批、证据不符和决策错误，便于定位失败环节。

## 输入与输出

- 工单用 JSON 数组表示。每条包含 `id`、`screen`、`allowed_request`、`receipt`，其中回执包含 `id`、`control` 和 `treatment`。
- 提交用另一个 JSON 数组表示。每条包含 `case_id`、`request`、`receipt_id`、`reported_delta`、`decision`。动作值为 `expand`、`replicate` 或 `defer`。重复或未知的工单 ID 会在评分前被拒绝。
- JSON 报告带 `schema_version`，输出加权均分、联合通过数、终局门槛均分和各案的布尔判定及失败状态。逐案顺序与工单文件一致。

## 基准回放

下表来自仓库中 5 份合成工单及两种脚本策略。两种策略都申请回执并报告差值，只有回执策略用新增证据选择最终动作。

| 策略 | 加权均分 | 联合正确 | 终局门槛均分 |
| --- | ---: | ---: | ---: |
| 仅按初筛决策 | 94.00 | 2/5 | 40.00 |
| 按回执证据决策 | 100.00 | 5/5 | 100.00 |

`verifier.py` 实现评分规则，`contracts.py` 校验输入，`report.py` 生成报告，`replay.py` 定义对照策略。样例数据和基准结果均来自本仓库的合成工单与离线回放。工具可在本地直接运行，也可由模型评测流水线将结构化提交文件传入。
