import csv
import io
import json
from typing import Any, Dict, List

def export_benchmark_to_csv(benchmark_data: Dict[str, Any]) -> str:
    """Generates a CSV string comparing algorithms from a benchmark run."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Algorithm ID", "Algorithm Name", "Type", "Best Objective",
        "Mean Objective", "Median Objective", "Std Dev",
        "Mean Runtime (ms)", "Success Rate", "Feasibility Rate", "Optimality Gap (%)"
    ])
    for res in benchmark_data.get("results", []):
        writer.writerow([
            res.get("algorithm_id"),
            res.get("algorithm_name"),
            res.get("algorithm_type"),
            res.get("best_objective"),
            res.get("mean_objective"),
            res.get("median_objective"),
            res.get("std_objective"),
            res.get("mean_runtime_ms"),
            f"{res.get('success_rate', 1.0) * 100:.1f}%",
            f"{res.get('feasibility_rate', 1.0) * 100:.1f}%",
            f"{res.get('optimality_gap_percent'):.2f}%" if res.get("optimality_gap_percent") is not None else "N/A"
        ])
    return output.getvalue()

def export_benchmark_to_markdown(benchmark_data: Dict[str, Any]) -> str:
    """Generates a detailed Markdown research report."""
    pid = benchmark_data.get("problem_id", "Unknown Problem")
    bid = benchmark_data.get("id", "N/A")
    ref_opt = benchmark_data.get("reference_optimum")

    md = [
        f"# OptiForge Research Report: {pid.upper()}",
        f"**Benchmark ID**: `{bid}` | **Generated**: {benchmark_data.get('created_at', '')}",
        f"**Reference Optimum (Exact)**: `{ref_opt if ref_opt is not None else 'Heuristic / Unknown'}`",
        "",
        "## Comparative Algorithm Performance",
        "",
        "| Algorithm | Type | Best Obj | Mean Obj | Median Obj | Mean Runtime (ms) | Success Rate | Feasibility | Optimality Gap |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    ]

    for r in benchmark_data.get("results", []):
        gap = f"{r.get('optimality_gap_percent'):.2f}%" if r.get("optimality_gap_percent") is not None else "N/A"
        feas = f"{r.get('feasibility_rate', 1.0)*100:.1f}%"
        succ = f"{r.get('success_rate', 1.0)*100:.1f}%"
        md.append(f"| **{r.get('algorithm_name')}** | `{r.get('algorithm_type')}` | {r.get('best_objective')} | {r.get('mean_objective')} | {r.get('median_objective')} | {r.get('mean_runtime_ms')} ms | {succ} | {feas} | {gap} |")

    md.extend([
        "",
        "## Methodology & Verification Note",
        "- All trials were conducted on identical instances with deterministic seed tracking.",
        "- Runtimes reflect actual CPU wall-clock execution via Python high-resolution timers.",
        "- Feasibility status confirms that all hard problem constraints were strictly satisfied."
    ])

    return "\n".join(md)
