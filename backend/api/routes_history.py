from fastapi import APIRouter, HTTPException, Query
from typing import Any, Dict, List, Optional
from backend.persistence.database import list_experiments, get_experiment
from backend.problems import global_registry

router = APIRouter(prefix="/api/history", tags=["history"])

@router.get("")
def get_history(problem_id: Optional[str] = Query(None), limit: int = Query(50)):
    return list_experiments(problem_id=problem_id, limit=limit)

@router.get("/{experiment_id}")
def get_historical_experiment(experiment_id: str):
    data = get_experiment(experiment_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Experiment '{experiment_id}' not found in database.")
    return data

@router.post("/{experiment_id}/rerun")
def rerun_experiment(experiment_id: str):
    data = get_experiment(experiment_id)
    if not data:
        raise HTTPException(status_code=404, detail=f"Experiment '{experiment_id}' not found in database.")

    pid = data["problem_id"]
    alg_id = data["algorithm_id"]
    instance = data["instance"]
    seed = data.get("seed")

    p = global_registry.get_problem(pid)
    alg = global_registry.get_algorithm(pid, alg_id)
    if not p or not alg:
        raise HTTPException(status_code=400, detail="Cannot rerun: Problem or algorithm adapter no longer registered.")

    # Execute synchronously for reproducibility verification
    res = alg.solve(instance, max_steps=1000, time_limit_sec=10.0, seed=seed)
    return {
        "status": "reproduced",
        "original_experiment_id": experiment_id,
        "original_objective": data.get("best_objective"),
        "reproduced_objective": res.best_objective,
        "is_deterministic_match": (data.get("best_objective") == res.best_objective),
        "reproduced_solution": res.best_solution,
        "elapsed_ms": res.elapsed_ms
    }
