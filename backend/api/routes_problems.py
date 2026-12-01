from fastapi import APIRouter, HTTPException
from typing import Any, Dict, List
from backend.problems import global_registry
from backend.core.models import (
    ProblemMeta, GenerateInstanceRequest, ValidateSolutionRequest, ValidateSolutionResponse
)

router = APIRouter(prefix="/api", tags=["problems"])

@router.get("/problems", response_model=List[ProblemMeta])
def list_problems():
    problems = global_registry.list_problems()
    return [
        ProblemMeta(
            problem_id=p.problem_id,
            name=p.name,
            category=p.category,
            objective_type=p.objective_type,
            complexity_class=p.complexity_class,
            description=p.description,
            capabilities=p.capabilities,
            compatible_algorithms=p.get_compatible_algorithms()
        )
        for p in problems
    ]

@router.get("/problems/{problem_id}/metadata")
def get_problem_metadata(problem_id: str):
    p = global_registry.get_problem(problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{problem_id}' not found.")
    return {
        "problem_id": p.problem_id,
        "name": p.name,
        "category": p.category,
        "objective_type": p.objective_type,
        "complexity_class": p.complexity_class,
        "description": p.description,
        "capabilities": p.capabilities,
        "default_instance": p.get_default_instance(),
        "compatible_algorithms": p.get_compatible_algorithms()
    }

@router.post("/instances/generate")
def generate_instance(req: GenerateInstanceRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")
    instance = p.generate_instance(req.params, seed=req.seed)
    is_valid, err = p.validate_instance(instance)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Generated instance failed validation: {err}")
    return {"problem_id": p.problem_id, "instance": instance, "seed": req.seed}

@router.post("/instances/validate")
def validate_instance(payload: Dict[str, Any]):
    pid = payload.get("problem_id")
    instance = payload.get("instance")
    p = global_registry.get_problem(pid)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{pid}' not found.")
    is_valid, err = p.validate_instance(instance)
    return {"is_valid": is_valid, "error": err}

@router.post("/solutions/validate", response_model=ValidateSolutionResponse)
def validate_solution(req: ValidateSolutionRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")

    is_feasible, err_msg, details = p.validate_solution(req.instance, req.solution)
    obj = p.compute_objective(req.instance, req.solution) if is_feasible else 0.0

    return ValidateSolutionResponse(
        is_feasible=is_feasible,
        objective=obj,
        error_message=err_msg,
        violations=details
    )

@router.post("/visualizations")
def get_visualization(payload: Dict[str, Any]):
    pid = payload.get("problem_id")
    instance = payload.get("instance")
    solution = payload.get("solution")
    step_data = payload.get("step_data")

    p = global_registry.get_problem(pid)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{pid}' not found.")
    return p.get_visualization_data(instance, solution, step_data)
