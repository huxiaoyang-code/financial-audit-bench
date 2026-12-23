# 合成审计资料包生成器

使用内置的差分隐私先验数据和人工编写的规则，生成制造业或人员派遣服务的审计资料包：

```bash
uv run fab generate-synthetic-binder staffing_services generated_binders/staffing --seed 42
```

生成的文件会写入 `pbc_package/`、`direct_to_auditor/` 和 `planning/`，并附带 `generation_manifest.json`。如果输出目录中已存在资料包，会被替换。生成过程无需调用 API。

详见[生成器数据说明](data/README.md)。
