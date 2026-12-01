from fastapi import APIRouter, HTTPException
from typing import Any, Dict, List
from pydantic import BaseModel
from backend.problems import global_registry
from backend.complexity.studio import global_complexity_studio

router = APIRouter(prefix="/api/complexity", tags=["complexity"])

class EmpiricalScalingRequest(BaseModel):
    problem_id: str
    algorithm_id: str
    n_values: List[int] = [5, 10, 15, 20, 25]

@router.get("/{problem_id}/{algorithm_id}")
def get_complexity_details(problem_id: str, algorithm_id: str):
    p = global_registry.get_problem(problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{problem_id}' not found.")
    alg = global_registry.get_algorithm(problem_id, algorithm_id)
    if not alg:
        raise HTTPException(status_code=404, detail=f"Algorithm '{algorithm_id}' not found.")

    return global_complexity_studio.get_algorithm_complexity(algorithm_id, p, alg)

@router.post("/empirical")
def run_empirical_scaling(req: EmpiricalScalingRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")
    alg = global_registry.get_algorithm(req.problem_id, req.algorithm_id)
    if not alg:
        raise HTTPException(status_code=404, detail=f"Algorithm '{req.algorithm_id}' not found.")

    points = global_complexity_studio.run_empirical_scaling(p, alg, req.n_values)
    return {
        "problem_id": req.problem_id,
        "algorithm_id": req.algorithm_id,
        "algorithm_name": alg.name,
        "scaling_points": points
    }
