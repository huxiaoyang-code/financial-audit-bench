# 基准任务

任务数据集托管在 [Hugging Face](https://huggingface.co/datasets/modusaudit/FinancialAuditBench)。

## 目录结构

- `tasks/<task_id>/`：任务配置、任务说明、起始工作簿（`environment/workspace/`）以及评分细则（`tests/rubric.json`）。
- `review_tasks/<task_id>/`：以已完成的模型工作底稿为起点的复核任务。
- `inputs/<binder_id>/`：共享的 PBC 资料、直接提供给审计师的审计证据以及计划文档。

## 使用方式

环境准备与运行命令请参见[主 README](../README.md)。可用 `--task` 或 `--binder` 选择任务；用 `--n-attempts` 设置重复次数。每次运行都会重建 `artifacts/harbor/`；同一时间只能使用一个启动器。

## 评分与结果

每个任务只有一个 `tests/rubric.json`。

评审配置与提示词定义在
[judge.py](../src/financial_audit_bench/benchmark/grading/judge.py)。

结果保存在 `jobs/<job>/<trial>/` 下：提交文件位于 `artifacts/workspace/`，检查结果位于 `verifier/report.json`，带批注的评分副本位于 `verifier/annotated/`。启动配置保存在 `experiments/`。可使用 `uv run harbor view jobs` 浏览任务。
