# 评分

```bash
uv run fab run --model gpt-6-astra --grade
```

需要安装 LibreOffice 并配置评审模型 API 凭据。评分器会重算工作簿副本、校验模板，并执行确定性检查与基于 LLM 的评分细则检查。未改动的模板内容不会得分。

每次试验的分数与反馈保存在 `verifier/report.json`，带批注的工作簿保存在 `verifier/annotated/`。评审配置见 [judge.py](judge.py)。
