import json
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from typing import Any, Dict
from backend.problems import global_registry
from backend.core.engine import global_engine
from backend.core.models import StartExperimentRequest

router = APIRouter(prefix="/api/experiments", tags=["experiments"])

@router.post("")
def create_experiment(req: StartExperimentRequest):
    p = global_registry.get_problem(req.problem_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' not found.")
    alg = global_registry.get_algorithm(req.problem_id, req.algorithm_id)
    if not alg:
        raise HTTPException(status_code=404, detail=f"Algorithm '{req.algorithm_id}' not found for problem '{req.problem_id}'.")

    is_valid, err = p.validate_instance(req.instance)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Invalid instance: {err}")

    exp = global_engine.create_experiment(
        problem=p,
        algorithm=alg,
        instance=req.instance,
        max_steps=req.max_steps,
        time_limit_sec=req.time_limit_sec,
        seed=req.seed,
        step_delay_ms=req.step_delay_ms
    )
    return {
        "experiment_id": exp.experiment_id,
        "status": exp.status,
        "problem_id": req.problem_id,
        "algorithm_id": req.algorithm_id
    }

@router.get("/{experiment_id}")
def get_experiment_status(experiment_id: str):
    exp = global_engine.get_experiment(experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail=f"Experiment '{experiment_id}' not found.")
    return {
        "experiment_id": exp.experiment_id,
        "problem_id": exp.problem.problem_id,
        "algorithm_id": exp.algorithm.algorithm_id,
        "status": exp.status,
        "step": exp.step_count,
        "current_solution": exp.current_solution,
        "current_objective": exp.current_objective,
        "best_solution": exp.best_solution,
        "best_objective": exp.best_objective,
        "feasibility": exp.feasibility,
        "is_optimal": exp.is_optimal,
        "elapsed_ms": exp.elapsed_ms,
        "metrics": exp.metrics,
        "state_data": exp.state_data,
        "logs": exp.logs[-20:]
    }

@router.post("/{experiment_id}/start")
async def start_experiment(experiment_id: str):
    exp = global_engine.get_experiment(experiment_id)
    if not exp:
        raise HTTPException(status_code=404, detail=f"Experiment '{experiment_id}' not found.")
    await global_engine.start(experiment_id)
    return {"status": "started", "experiment_id": experiment_id}

@router.post("/{experiment_id}/pause")
async def pause_experiment(experiment_id: str):
    await global_engine.pause(experiment_id)
    return {"status": "paused", "experiment_id": experiment_id}

@router.post("/{experiment_id}/resume")
async def resume_experiment(experiment_id: str):
    await global_engine.resume(experiment_id)
    return {"status": "resumed", "experiment_id": experiment_id}

@router.post("/{experiment_id}/step")
async def step_experiment(experiment_id: str):
    await global_engine.step(experiment_id)
    return {"status": "stepped", "experiment_id": experiment_id}

@router.post("/{experiment_id}/cancel")
async def cancel_experiment(experiment_id: str):
    await global_engine.cancel(experiment_id)
    return {"status": "cancelled", "experiment_id": experiment_id}

@router.websocket("/ws/{experiment_id}")
async def experiment_websocket_endpoint(websocket: WebSocket, experiment_id: str):
    await websocket.accept()
    try:
        queue = await global_engine.subscribe(experiment_id)
    except ValueError:
        await websocket.send_json({"error": f"Experiment {experiment_id} not active"})
        await websocket.close()
        return

    try:
        while True:
            event = await queue.get()
            await websocket.send_json(event)
            if event.get("status") in ["COMPLETED", "CANCELLED", "FAILED"]:
                break
    except WebSocketDisconnect:
        pass
    finally:
        global_engine.unsubscribe(experiment_id, queue)
