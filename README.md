# FinancialAuditBench（中文汉化版）

一个用于评估 AI 智能体执行财务报表审计任务的基准。智能体将收到合成的审计业务资料包（engagement binder）和审计工作底稿模板，按指定审计程序执行工作，并提交填写完成的工作底稿，最终由评分细则（rubric）进行评测。

论文基准包含 **45 个任务**，覆盖六套审计业务资料包，并配有 45 个对应的复核任务。

> **汉化说明**
>
> - 本仓库是上游 [`modus-audit/financial-audit-bench`](https://github.com/modus-audit/financial-audit-bench) 的中文汉化分支（fork）。
> - 已汉化内容：项目说明与全部文档、命令行帮助与运行提示、评分反馈工作簿中的界面标签与批注。
> - 未改动内容：任务数据集与评分细则（仍从 Hugging Face 下载上游英文数据）、代码目录/文件名、JSON 字段与枚举值、评分规则标识符。
> - 为保证与上游基准的评分口径和可复现性一致，模型智能体的系统提示词与 LLM 评审提示词保留英文原文。

## 环境准备

需要 Python 3.12 或 3.13、[uv](https://docs.astral.sh/uv/)，以及用于运行智能体的 Docker。评分在本地执行，需要安装 LibreOffice（`soffice` 需位于 `PATH` 中）。请在仓库根目录运行：

```bash
uv sync
cp .env.example .env
```

在 `.env` 中填入你的模型服务 API 密钥。

运行基准测试时，任务会自动从
[Hugging Face](https://huggingface.co/datasets/modusaudit/FinancialAuditBench)
下载。

## 运行

```bash
uv run fab run --model gpt-6-astra --reasoning-effort medium --grade
```

结果保存在 `jobs/` 目录。省略 `--grade` 可跳过评分；加上 `--review` 可运行复核任务。

直接传入模型名称即可，必要时带上提供方前缀（例如 `openrouter/google/gemini-3.8-flash`）。推理强度默认是 `medium`；可用 `--num-workers` 设置并发任务数。

### OpenRouter

如果使用 OpenRouter 模型，请在 `.env` 中设置 `FAB_OPENROUTER_STREAM=1`。否则模型长时间静默推理可能触发 OpenRouter 上游空闲超时，返回空响应。可选配置：

- `FAB_OPENROUTER_PROVIDER`：供智能体调用使用的 JSON 提供方偏好（评审调用不会被固定），例如
  `{"only": ["google-vertex/us"]}`。
- `FAB_JUDGE_MODEL`：让评审模型经由其他提供方路由，例如
  `openrouter/openai/gpt-5.6-luna`。评审模型本身不变；论文发布的结果直接使用 OpenAI 的 Responses API。

`.env` 不会覆盖当前 shell 中已导出的环境变量。

每个模型任务结束后会自动开始评分。重算阶段会按每批最多 32 个工作簿共享计算，随后由 `--num-workers` 控制并行评分。

## 生成合成审计资料包

```bash
uv run fab generate-synthetic-binder manufacturing generated_binders/demo --seed 42
```

## 文档

- [任务与评分](docs/benchmark-tasks.md)
- [已发布的智能体运行轨迹](https://huggingface.co/datasets/modusaudit/FinancialAuditBench-Trajectories)
- [合成审计资料包生成](src/financial_audit_bench/synthetic_binders/README.md)
- [差分隐私发布](docs/dp-release/README.md)

## 许可证

Copyright © 2026 Modus Audit Inc. [MIT License](LICENSE)。

## 证书信任说明

安装依赖前请使用 uv 0.13.5 或更高版本。项目命令会强制检查这一最低版本要求。如果使用 pip 安装，请先通过可信安装程序将 pip 升级到 26.2.2 或更高版本，再下载依赖。依赖最低版本为 certifi 2026.10.19。

更新代码检出后，请刷新已有环境。操作系统、自定义 CA、浏览器以及独立 CLI 的证书存储需要单独核验；仅更新 Python 锁文件不会修复这些存储。请保留必需的私有 CA，并拒绝
[Python 事件说明](https://discuss.python.org/t/information-for-python-users-regarding-emudhra-emsign-ca-certificate-security-incident/109576)
中列出的涉事根证书指纹。
