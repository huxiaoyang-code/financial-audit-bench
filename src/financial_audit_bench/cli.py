from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from financial_audit_bench.benchmark.build import MARKER, prepare
from financial_audit_bench.benchmark.dataset import DATASET_REVISION, resolve_dataset
from financial_audit_bench.benchmark.grading.local import (
    copy_job,
    grade_job,
    require_libreoffice,
)
from financial_audit_bench.benchmark.grading.recalculation_cache import (
    RecalculationCache,
)
from financial_audit_bench.defaults import DEFAULT_MAX_MODEL_CALLS
from financial_audit_bench.synthetic_binders.models import (
    SUPPORTED_BUSINESS_TYPES,
    SyntheticBinderConfig,
)

DEFAULT_BINDERS_DIR = "generated_binders"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fab", description="FinancialAuditBench（中文汉化版）命令行工具"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_generate_synthetic_binder_parser(subparsers)
    add_run_parser(subparsers)
    add_regrade_parser(subparsers)
    return parser


def add_dataset_arguments(parser: argparse.ArgumentParser) -> None:
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--tasks-dir", type=Path,
                        help="使用本地数据集（需包含 tasks/、review_tasks/ 和 inputs/）代替 Hugging Face。")
    source.add_argument("--dataset-revision", default=DATASET_REVISION,
                        help=f"Hugging Face 任务数据集版本（默认：{DATASET_REVISION}）。")


def add_run_parser(subparsers) -> None:
    parser = subparsers.add_parser("run", help="重建任务并使用 Harbor 运行基准测试。")
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--model",
                           help="模型名称，例如 gpt-6-astra 或 openrouter/google/gemini-3.8-flash。")
    selection.add_argument("--agent", choices=("oracle", "nop"), help="运行 Harbor 诊断对照项，而非模型。")
    parser.add_argument("--reasoning-effort", default="medium", help="模型推理强度（默认：medium）。")
    parser.add_argument("--temperature", type=float, help="采样温度；默认不设置。")
    parser.add_argument("--review", action="store_true", help="使用复核任务目录。")
    parser.add_argument("--task", action="append", dest="task_ids", help="任务 ID；可重复指定以选择多个任务。")
    parser.add_argument("--binder", help="输入资料包名称，例如 manufacturing_v1_01。")
    parser.add_argument("--limit", type=int, help="任务数量上限。")
    parser.add_argument("--max-model-calls", type=int, default=DEFAULT_MAX_MODEL_CALLS,
                        help="单次试验的最大模型调用次数。")
    parser.add_argument("--num-workers", type=int, default=4,
                        help="并发任务数（默认：4）。")
    parser.add_argument("--n-attempts", type=int, default=1,
                        help="每个任务的重复尝试次数（默认：1）。")
    parser.add_argument("--grade", action="store_true", help="执行结束后在本地为已保存的工作簿评分。")
    add_dataset_arguments(parser)
    parser.set_defaults(func=run_benchmark)


def run_benchmark(args: argparse.Namespace) -> None:
    from harbor.models.job.config import JobConfig

    from financial_audit_bench.benchmark.tasks import load_tasks

    root = Path.cwd()
    if args.agent == "oracle" and args.tasks_dir is None:
        raise ValueError("已发布的数据集不包含参考答案。"
                         "Oracle 对照项需要通过 --tasks-dir 提供本地参考答案文件。")
    model_id = args.agent or args.model
    job_suffix = re.sub(r"[^A-Za-z0-9_.-]+", "-", model_id).strip(".-")
    if not job_suffix:
        raise ValueError("模型名称必须包含字母或数字")

    dataset_root = resolve_dataset(args.tasks_dir, revision=args.dataset_revision)
    tasks = load_tasks(dataset_root / ("review_tasks" if args.review else "tasks"))
    if args.task_ids:
        tasks = [task for task in tasks if task.short_name in args.task_ids]
    if args.binder:
        tasks = [task for task in tasks if task.config.metadata["binder"] == args.binder]
    if not tasks:
        raise ValueError("没有任务匹配所选的资料包和任务 ID")
    pending = [task.short_name for task in tasks if task.config.metadata.get("grading") == "pending"]
    if pending and (args.grade or args.agent == "oracle"):
        raise ValueError("以下任务尚未开放评分和 oracle 对照：" + ", ".join(pending)
                         + "。请在不使用 --grade 且使用模型或 nop 智能体的方式下运行这些任务。")

    if args.grade:
        require_libreoffice()
    run_id = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    output = root / "jobs"
    experiment = root / "experiments" / run_id
    model_kwargs = {"reasoning_effort": args.reasoning_effort}
    if args.temperature is not None:
        model_kwargs["temperature"] = args.temperature
    agent = ({"name": args.agent} if args.agent else {
        "import_path": "financial_audit_bench.benchmark.agent:AuditAgent",
        "model_name": args.model,
        "kwargs": {"max_model_calls": args.max_model_calls, "model_kwargs": model_kwargs},
    })
    config = JobConfig.model_validate({
        "job_name": f"{run_id}-{job_suffix}", "jobs_dir": "jobs",
        "n_concurrent_trials": args.num_workers, "n_attempts": args.n_attempts,
        "retry": {"max_retries": 0}, "verifier": {"disable": True},
        "datasets": [{"path": "artifacts/harbor", "n_tasks": args.limit}],
        "agents": [agent],
    })
    prepared = prepare(tasks, root, dataset_root=dataset_root)
    output.mkdir(parents=True, exist_ok=True)
    experiment.mkdir(parents=True)
    shutil.copy2(prepared / MARKER, experiment / MARKER)
    print(f"已准备 {len(tasks)} 个任务，输出目录：{prepared}", flush=True)
    print(f"任务结果将保存到 {output}；实验元数据将保存到 {experiment}", flush=True)
    config_path = experiment / (config.job_name + ".json")
    config_path.write_text(config.model_dump_json(indent=2, exclude_none=True) + "\n")
    (experiment / "run.json").write_text(json.dumps({
        "kind": "benchmark_run", "run_id": run_id, "local_grading": args.grade,
        "dataset_path": str(dataset_root),
        "task_ids": [task.short_name for task in tasks],
        "jobs": [{"model_id": model_id, "path": f"jobs/{config.job_name}",
                  "config": config_path.name}],
    }, indent=2) + "\n")

    with ExitStack() as stack:
        recalculation_cache = None
        if args.grade:
            directory = stack.enter_context(tempfile.TemporaryDirectory(prefix="fab-grade-cache-"))
            recalculation_cache = RecalculationCache(Path(directory))
        subprocess.run([sys.executable, "-m", "harbor.cli.main", "run", "-c", str(config_path), "-y"],
                       cwd=root, check=True)
        if args.grade:
            from financial_audit_bench.benchmark.tasks import load_tasks
            grade_job(output / config.job_name, load_tasks(prepared), args.num_workers,
                      recalculation_cache=recalculation_cache)
        require_completed_job(output / config.job_name)


def require_completed_job(path: Path) -> None:
    result = json.loads((path / "result.json").read_text())
    stats = result["stats"]
    if stats["n_errored_trials"] or stats["n_completed_trials"] != result["n_total_trials"]:
        raise RuntimeError(f"Incomplete Harbor job（Harbor 任务未完成）: {path}")


def add_regrade_parser(subparsers) -> None:
    parser = subparsers.add_parser("regrade", help="使用当前评分细则在本地重新评分已保存的 Harbor 任务。")
    parser.add_argument("source", type=Path, help="原始 Harbor 任务目录（包含 config.json 和 result.json）。")
    parser.add_argument("--review", action="store_true", help="使用复核任务目录。")
    parser.add_argument("--num-workers", type=int, default=4,
                        help="并发评分进程数（默认：4）。")
    add_dataset_arguments(parser)
    parser.set_defaults(func=regrade_benchmark)


def regrade_benchmark(args: argparse.Namespace) -> None:
    from financial_audit_bench.benchmark.tasks import load_tasks

    root = Path.cwd()
    source = args.source.resolve()
    require_libreoffice()
    source_id = json.loads((source / "result.json").read_text())["id"]
    dataset_root = resolve_dataset(args.tasks_dir, revision=args.dataset_revision)
    tasks = load_tasks(dataset_root / ("review_tasks" if args.review else "tasks"))
    run_id = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    name = f"{run_id}-regrade-{source_id[:8]}"
    output = root / "jobs" / name
    experiment = root / "experiments" / run_id
    experiment.mkdir(parents=True)
    (experiment / "run.json").write_text(json.dumps({
        "kind": "regrade", "run_id": run_id,
        "dataset_path": str(dataset_root),
        "source_job": {"path": str(source), "id": source_id},
        "jobs": [{"path": f"jobs/{name}"}],
        "task_ids": [task.short_name for task in tasks], "grading": "local",
    }, indent=2) + "\n")
    print(f"正在重新评分 {source}；Harbor 原生结果将保存到 {output}", flush=True)
    copy_job(source, output)
    grade_job(output, tasks, args.num_workers)
    require_completed_job(output)


def add_generate_synthetic_binder_parser(subparsers):
    synthetic_parser = subparsers.add_parser(
        "generate-synthetic-binder",
        help="使用内置先验数据和规则生成合成审计资料包。",
    )
    synthetic_parser.add_argument(
        "business_type", choices=sorted(SUPPORTED_BUSINESS_TYPES),
        help="业务类型：manufacturing（制造业）或 staffing_services（人员派遣服务）。",
    )
    synthetic_parser.add_argument(
        "output_dir",
        nargs="?",
        type=Path,
        help="输出目录（默认：generated_binders/<business_type>）。",
    )
    synthetic_parser.add_argument("--seed", type=int, default=42,
                                  help="随机种子（默认：42）。")
    synthetic_parser.add_argument("--run-id", help="自定义运行 ID。")
    synthetic_parser.set_defaults(func=generate_synthetic_binder_command)


def generate_synthetic_binder_command(args: argparse.Namespace) -> None:
    from financial_audit_bench.synthetic_binders.fsm import run_synthetic_binder

    output_dir = args.output_dir or Path(DEFAULT_BINDERS_DIR) / args.business_type
    manifest = run_synthetic_binder(
        SyntheticBinderConfig(
            business_type=args.business_type,
            seed=args.seed,
            output_dir=output_dir,
            run_id=args.run_id,
        )
    )
    print(f"已生成合成审计资料包 {manifest['run_id']}，输出目录：{output_dir}")


def main():
    parser = build_parser()
    args = parser.parse_args()
    load_dotenv(Path.cwd() / ".env")
    try:
        args.func(args)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
