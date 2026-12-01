from fastapi import APIRouter, HTTPException, Response
from typing import Any, Dict, List, Optional
from backend.problems import global_registry
from backend.benchmarks.runner import global_benchmarker
from backend.persistence.database import get_benchmark, list_benchmarks
from backend.reports.exporter import export_benchmark_to_csv, export_benchmark_to_markdown
from backend.core.models import BenchmarkRequest, BenchmarkResponse

router = APIRouter(prefix="/api/benchmarks", tags=["benchmarks"])

@router.get("")
def get_benchmarks(problem_id: Optional[str] = None, limit: int = 50):
    return list_benchmarks(problem_id=problem_id, limit=limit)

@router.post("", response_model=BenchmarkResponse)
def run_benchmark(req: BenchmarkRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")

    is_valid, err = p.validate_instance(req.instance)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid benchmark instance: {err}")

    algs = []
    for alg_id in req.algorithm_ids:
        alg = global_registry.get_algorithm(req.problem_id, alg_id)
        if not alg:
            raise HTTPException(status_code=404, detail=f"Algorithm '{alg_id}' not found for problem '{req.problem_id}'.")
        algs.append(alg)

    benchmark_data = global_benchmarker.run_benchmark(
        problem=p,
        algorithms=algs,
        instance=req.instance,
        trials=req.trials,
        seed=req.seed,
        max_steps=req.max_steps,
        time_limit_sec=req.time_limit_sec
    )
    return benchmark_data

@router.get("/{benchmark_id}")
def retrieve_benchmark(benchmark_id: str):
    data = get_benchmark(benchmark_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Benchmark '{benchmark_id}' not found.")
    return data

@router.get("/{benchmark_id}/export/csv")
def export_csv(benchmark_id: str):
    data = get_benchmark(benchmark_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Benchmark '{benchmark_id}' not found.")
    csv_str = export_benchmark_to_csv(data)
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=optiforge_benchmark_{benchmark_id}.csv"}
    )

@router.get("/{benchmark_id}/export/markdown")
def export_markdown(benchmark_id: str):
    data = get_benchmark(benchmark_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Benchmark '{benchmark_id}' not found.")
    md_str = export_benchmark_to_markdown(data)
    return Response(
        content=md_str,
        media_type="text/markdown",
        headers={"Content-Disposition": f"attachment; filename=optiforge_report_{benchmark_id}.md"}
    )
