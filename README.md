# Evidence Verifier

本仓库是 Xpert 分阶段取证与评分协议的公开复现。通过合成工单和简化的评分权重，验证加权分与关键决策正确率为何会出现分歧。真实工单、私有归档、参考解和容器用于受控评测，公开后会暴露评分依据并影响后续评测。

输入科研工单和结构化提交，输出逐案判定、评分分项和批次汇总。项目使用 Python 标准库，支持 Python 3.10 及以上版本。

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

## 混合评分

确定性 Verifier 先验收请求、回执与最终动作。仅通过程序校验且提供书面解释的案例进入 LLM Judge，按独立 Rubric 检查解释是否引用真实证据、是否支持已提交的动作。报告区分证据充分、解释不足、证据错误及未评分。模型判定不会覆盖程序校验失败。

```shell
python -B hybrid.py prompt --cases data/cases.json --submissions data/submissions.json --explanations data/judge_explanations.json
python -B hybrid.py report --cases data/cases.json --submissions data/submissions.json --explanations data/judge_explanations.json --judgments data/judge_verdicts.json
```

首条命令生成待评提示。可以将提示交给任意支持 JSON Schema 的模型并按 `data/judge_output_schema.json` 保存判定。第二条命令回放随仓样例判定，也可用 `--judgments` 传入新判定。模型评审接口参考 [Inspect AI Model Grading](https://inspect.aisi.org.uk/model-graded.html) 和 [OpenAI Evals 模型评分模板](https://github.com/openai/evals/blob/main/docs/eval-templates.md)。

## LLM Judge 小样本实测

2026-12-05 使用 GPT-6.2 Sol，经 Codex CLI 对同一批 5 份合成解释运行两次。每种输入条件各试评一遍，Rubric、提交和模型相同，第二组只在回执中补充获批取证方式。

| 给 Judge 的上下文 | Python 联合正确 | 解释通过 | 解释不足 | 解释与证据冲突 |
| --- | ---: | ---: | ---: | ---: |
| 仅回执 ID 和对照计数 | 5/5 | 2/5 | 1/5 | 2/5 |
| 补充获批取证方式 | 5/5 | 3/5 | 1/5 | 1/5 |

S4 的解释提到「独立面板」。首次试评的 Judge 在回执里找不到这一信息，将解释判为不受证据支持。补充 Python 已核验的取证方式后，同一个解释获通过。S2 的空泛解释和 S3 写反的证据方向在两组中均未通过。

- 试评原始判定分别保存在 [不含取证方式](data/judge_verdicts_no_request.json) 和 [含取证方式](data/judge_verdicts.json)。
- 生成第一组提示时，在上述提示生成命令末尾加 --omit-request-context。两份判定都可用上述报告命令回放。上表是单批合成样例的诊断记录。

## 基准回放

下表来自仓库中 5 份合成工单及两种脚本策略。两种策略都申请回执并报告差值，只有回执策略用新增证据选择最终动作。

| 策略 | 加权均分 | 联合正确 | 终局门槛均分 |
| --- | ---: | ---: | ---: |
| 仅按初筛决策 | 94.00 | 2/5 | 40.00 |
| 按回执证据决策 | 100.00 | 5/5 | 100.00 |

`verifier.py` 实现评分规则，`contracts.py` 校验输入，`report.py` 生成报告，`replay.py` 定义对照策略。样例数据和基准结果均来自本仓库的合成工单与离线回放。工具可在本地直接运行，也可由模型评测流水线将结构化提交文件传入。
