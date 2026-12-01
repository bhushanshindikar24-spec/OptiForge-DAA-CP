import asyncio
from typing import Any, Dict, List, Optional, Tuple
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from backend.problems import global_registry
from backend.core.engine import global_engine
from backend.benchmarks.runner import global_benchmarker
from backend.persistence.database import get_experiment as db_get_experiment, save_experiment
from backend.ai.llama_cpp_client import (
    global_llama_cpp_client,
    AIConnectionError,
    AIModelNotLoadedError,
    AITimeoutError,
    AIMalformedResponseError,
    AIServiceError,
)
from backend.ai.schemas import (
    AIStatusResponse,
    AnalyzeProblemRequest,
    AnalyzeResponse,
    ClarifyProblemRequest,
    ExplainGeneralSolutionRequest,
    ExplainGeneralSolutionResponse,
    SolveGeneralProblemRequest,
    SolveGeneralProblemResponse,
)
from backend.ai.problem_interpreter import global_problem_interpreter
from backend.ai.deterministic_selector import (
    APPROXIMATION_GUARANTEES,
    EXACT_ALG_TYPES,
    NoEligibleAlgorithmError,
    global_hybrid_selector,
)
from backend.ai.explanation_service import global_explanation_service


router = APIRouter(tags=["general-solver", "ai"])


def _classify_solution_quality(
    algorithm_id: str,
    is_exact_algorithm: bool,
    is_feasible: bool,
    proven_optimal: bool,
) -> Tuple[str, Optional[str]]:
    """
    Produces mathematically honest classification distinguishing:
    - Proven Optimal
    - Approximate Solution (with theoretical bound)
    - Feasible Solution (constraints satisfied, optimality unproven)
    - Heuristic Solution
    - No Valid Solution
    """
    if not is_feasible:
        return "No Valid Solution", None
    if proven_optimal:
        return "Proven Optimal", None
    if algorithm_id in APPROXIMATION_GUARANTEES:
        return "Approximate Solution", APPROXIMATION_GUARANTEES[algorithm_id]
    if is_exact_algorithm:
        return "Feasible Solution", None
    return "Heuristic Solution", None


def _normalize_solution_for_comparison(problem_id: str, solution: Any) -> Any:
    """Normalizes int/str dict keys (e.g., from SQLite JSON reload) for deterministic equality checks."""
    if problem_id in {"graph_coloring", "sat_3sat"} and isinstance(solution, dict):
        return {str(k): v for k, v in solution.items()}
    return solution


def _load_authoritative_execution(experiment_id: str) -> Dict[str, Any]:
    """
    Retrieves an execution record strictly from backend state or SQLite persistence.
    Never creates fake records or trusts client payload data.
    """
    active = global_engine.get_experiment(experiment_id)
    if active is not None:
        sol = active.best_solution if active.best_solution is not None else active.current_solution
        return {
            "id": active.experiment_id,
            "problem_id": active.problem.problem_id,
            "algorithm_id": active.algorithm.algorithm_id,
            "status": active.status,
            "instance": active.instance,
            "best_solution": sol,
            "best_objective": active.best_objective,
            "feasibility": active.feasibility,
            "is_optimal": active.is_optimal,
            "elapsed_ms": active.elapsed_ms,
            "step_count": active.step_count,
            "metrics": active.metrics or {},
        }

    stored = db_get_experiment(experiment_id)
    if stored is not None:
        return stored

    raise HTTPException(
        status_code=404,
        detail=f"Unknown or unverified execution ID '{experiment_id}'. Explanations require a verified OptiForge execution record.",
    )


@router.get("/api/ai/status", response_model=AIStatusResponse)
async def get_ai_status():
    """Checks local llama.cpp server reachability and Qwen3 4B model readiness."""
    return await global_llama_cpp_client.check_status()


@router.post("/api/general-solver/analyze", response_model=AnalyzeResponse)
async def analyze_general_problem(req: AnalyzeProblemRequest):
    """Uses Qwen3 4B (via llama.cpp) to interpret natural language, map to a supported adapter, and check data completeness."""
    try:
        return await global_problem_interpreter.analyze_problem(req)
    except (AIConnectionError, AIModelNotLoadedError, AITimeoutError) as ex:
        return JSONResponse(
            status_code=503,
            content={
                "detail": str(ex),
                "analysis_status": "ai_unavailable",
                "setup_instructions": global_llama_cpp_client.setup_instructions(),
            },
        )
    except AIMalformedResponseError as ex:
        return JSONResponse(
            status_code=502,
            content={"detail": f"Invalid structured output from Qwen3: {str(ex)}"},
        )
    except AIServiceError as ex:
        return JSONResponse(
            status_code=503,
            content={"detail": str(ex), "analysis_status": "ai_unavailable"},
        )
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@router.post("/api/general-solver/clarify", response_model=AnalyzeResponse)
async def clarify_general_problem(req: ClarifyProblemRequest):
    """Integrates user clarification answers into the structured problem formulation."""
    try:
        return await global_problem_interpreter.clarify_problem(req)
    except (AIConnectionError, AIModelNotLoadedError, AITimeoutError) as ex:
        return JSONResponse(
            status_code=503,
            content={
                "detail": str(ex),
                "analysis_status": "ai_unavailable",
                "setup_instructions": global_llama_cpp_client.setup_instructions(),
            },
        )
    except AIMalformedResponseError as ex:
        return JSONResponse(
            status_code=502,
            content={"detail": f"Invalid structured output from Qwen3: {str(ex)}"},
        )
    except AIServiceError as ex:
        return JSONResponse(
            status_code=503,
            content={"detail": str(ex), "analysis_status": "ai_unavailable"},
        )
    except ValueError as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@router.post("/api/general-solver/solve", response_model=SolveGeneralProblemResponse)
async def solve_general_problem(req: SolveGeneralProblemRequest):
    """
    Validates problem instance via adapter, selects an eligible algorithm using
    Random Forest + strict deterministic eligibility checks, executes on the existing
    OptiForge engine, validates solution constraints, records provenance, and
    optionally requests a grounded Qwen3 explanation.
    """
    problem = global_registry.get_problem(req.problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail=f"Problem '{req.problem_id}' is not supported.")

    is_inst_valid, inst_err = problem.validate_instance(req.instance)
    if not is_inst_valid:
        raise HTTPException(status_code=400, detail=f"Invalid problem instance: {inst_err}")

    # Step 1: Random Forest + strict deterministic eligibility selection (stops safely if none eligible)
    try:
        selection = global_hybrid_selector.select(
            problem=problem,
            instance=req.instance,
            preferred_algorithm_id=req.preferred_algorithm_id,
        )
    except NoEligibleAlgorithmError as ex:
        return JSONResponse(
            status_code=422,
            content={
                "detail": ex.message,
                "error_code": "NO_ELIGIBLE_ALGORITHM",
                "problem_id": ex.problem_id,
                "eligibility_checks": [c.model_dump() for c in ex.eligibility_checks],
            },
        )

    algorithm = global_registry.get_algorithm(req.problem_id, selection.selected_algorithm_id)
    if not algorithm:
        raise HTTPException(
            status_code=500,
            detail=f"Selected algorithm '{selection.selected_algorithm_id}' missing from registry.",
        )

    # Step 2: Execute via existing OptiForge ExecutionEngine (background worker + persistence)
    exp = global_engine.create_experiment(
        problem=problem,
        algorithm=algorithm,
        instance=req.instance,
        max_steps=req.max_steps,
        time_limit_sec=req.time_limit_sec,
        seed=req.seed,
        step_delay_ms=0,
    )

    timed_out = False
    await global_engine.start(exp.experiment_id)
    try:
        if exp.task:
            await asyncio.wait_for(exp.task, timeout=req.time_limit_sec + 2.0)
    except asyncio.TimeoutError:
        timed_out = True
        await global_engine.cancel(exp.experiment_id)

    final_sol = exp.best_solution if exp.best_solution is not None else exp.current_solution
    if exp.status == "FAILED":
        err_log = exp.logs[-1] if exp.logs else "Algorithm execution failed unexpectedly."
        raise HTTPException(status_code=500, detail=err_log)

    # Step 3: Independent Solution & Constraint Validation via ProblemAdapter
    is_feasible, val_error, val_details = problem.validate_solution(req.instance, final_sol)
    computed_obj = (
        problem.compute_objective(req.instance, final_sol)
        if final_sol is not None
        else float(exp.best_objective)
    )

    hit_step_limit = exp.step_count >= req.max_steps
    hit_time_limit = timed_out or ((exp.elapsed_ms / 1000.0) >= req.time_limit_sec * 0.99)
    proven_optimal = bool(exp.is_optimal and is_feasible and selection.is_exact_algorithm and not timed_out)

    if timed_out or hit_time_limit:
        exec_status = "TIMEOUT" if is_feasible else "INFEASIBLE"
        term_reason = f"Time limit reached ({req.time_limit_sec:.1f}s); optimality is not proven."
    elif not is_feasible:
        exec_status = "INFEASIBLE"
        term_reason = val_error or "Returned candidate violated one or more problem constraints."
    elif proven_optimal:
        exec_status = "COMPLETED"
        term_reason = "Exact algorithm completed exhaustive verification and proved optimality."
    elif hit_step_limit:
        exec_status = "COMPLETED"
        term_reason = f"Stopped upon reaching max_steps={req.max_steps}; global optimality is not proven."
    else:
        exec_status = "COMPLETED"
        term_reason = "Algorithm satisfied completion criteria without proving global optimality."

    quality_cls, approx_guarantee = _classify_solution_quality(
        algorithm_id=selection.selected_algorithm_id,
        is_exact_algorithm=selection.is_exact_algorithm,
        is_feasible=is_feasible,
        proven_optimal=proven_optimal,
    )

    desc = req.problem_text or (req.formulation.problem_description if req.formulation else problem.description)

    # Record verified provenance in engine & SQLite so /explain validates strictly against authoritative state
    exp.best_solution = final_sol
    exp.best_objective = computed_obj
    exp.feasibility = is_feasible
    exp.is_optimal = proven_optimal
    if not isinstance(exp.metrics, dict):
        exp.metrics = {}
    exp.metrics.update({
        "provenance_source": "general_solver_verified",
        "verified_objective": computed_obj,
        "solution_quality_classification": quality_cls,
        "approximation_guarantee": approx_guarantee,
        "termination_reason": term_reason,
        "validation_error": val_error,
        "validation_details": val_details,
        "execution_status": exec_status,
        "problem_description": desc,
        "assumptions": list(req.formulation.assumptions) if req.formulation else [],
        "explicit_facts": list(req.formulation.explicit_facts) if req.formulation else [],
    })
    save_experiment({
        "id": exp.experiment_id,
        "problem_id": problem.problem_id,
        "algorithm_id": selection.selected_algorithm_id,
        "status": "COMPLETED" if is_feasible else "COMPLETED",
        "seed": req.seed,
        "instance": req.instance,
        "best_solution": final_sol,
        "best_objective": computed_obj,
        "feasibility": is_feasible,
        "is_optimal": proven_optimal,
        "elapsed_ms": exp.elapsed_ms,
        "step_count": exp.step_count,
        "metrics": exp.metrics,
        "logs": exp.logs,
    })

    viz_data = problem.get_visualization_data(req.instance, final_sol, exp.state_data)

    trace_steps = list(exp.step_trace or [])
    if not trace_steps:
        trace_steps = [
            {
                "step": max(1, int(exp.step_count or 1)),
                "action": term_reason,
                "current_objective": float(computed_obj if computed_obj is not None else 0.0),
                "best_objective": float(computed_obj if computed_obj is not None else 0.0),
                "is_feasible": bool(is_feasible),
                "is_improvement": bool(is_feasible),
                "is_optimal": bool(proven_optimal),
                "solution_snapshot": final_sol,
            }
        ]

    # Optional multi-algorithm head-to-head comparison over eligible solvers only
    comparison_results: Optional[List[Dict[str, Any]]] = None
    if req.run_comparison:
        eligible_algs = [
            global_registry.get_algorithm(req.problem_id, d.algorithm_id)
            for d in selection.eligibility_checks
            if d.eligible
        ]
        eligible_algs = [a for a in eligible_algs if a is not None]
        if eligible_algs:
            bench_out = await asyncio.to_thread(
                global_benchmarker.run_benchmark,
                problem,
                eligible_algs,
                req.instance,
                1,
                req.seed,
                req.max_steps,
                req.time_limit_sec,
            )
            comparison_results = bench_out.get("results", [])

    # Step 4: Optional grounded explanation (only for verified feasible executions)
    explanation: Optional[ExplainGeneralSolutionResponse] = None
    if req.auto_explain:
        if not is_feasible:
            explanation = ExplainGeneralSolutionResponse(
                experiment_id=exp.experiment_id,
                provenance_verified=True,
                explanation_available=False,
                error_message=f"Explanation omitted: solution failed constraint validation ({val_error or 'infeasible'}).",
            )
        else:
            explanation = await global_explanation_service.explain_verified_result(
                experiment_id=exp.experiment_id,
                problem_description=desc,
                problem_id=req.problem_id,
                selected_algorithm_id=selection.selected_algorithm_id,
                selected_algorithm_name=selection.selected_algorithm_name,
                algorithm_type=selection.selected_algorithm_type,
                time_complexity=selection.time_complexity,
                space_complexity=selection.space_complexity,
                solution=final_sol,
                objective_value=computed_obj,
                objective_type=problem.objective_type,
                is_feasible=is_feasible,
                is_optimal_proven=proven_optimal,
                solution_quality_classification=quality_cls,
                approximation_guarantee=approx_guarantee,
                termination_reason=term_reason,
                elapsed_ms=exp.elapsed_ms,
                validation_details=val_details,
                instance=req.instance,
                assumptions=list(req.formulation.assumptions) if req.formulation else [],
                explicit_facts=list(req.formulation.explicit_facts) if req.formulation else [],
                language=req.explanation_language,
            )

    return SolveGeneralProblemResponse(
        experiment_id=exp.experiment_id,
        execution_status=exec_status,
        termination_reason=term_reason,
        problem_id=req.problem_id,
        problem_name=problem.name,
        objective_type=problem.objective_type,
        selection=selection,
        solution=final_sol,
        objective_value=computed_obj,
        is_feasible=is_feasible,
        validation_error=val_error,
        validation_details=val_details,
        is_optimal_proven=proven_optimal,
        solution_quality_classification=quality_cls,
        approximation_guarantee=approx_guarantee,
        elapsed_ms=exp.elapsed_ms,
        step_count=exp.step_count,
        metrics=exp.metrics,
        logs=exp.logs[-30:],
        step_trace=trace_steps,
        visualization_data=viz_data,
        comparison_results=comparison_results,
        explanation=explanation,
    )


@router.post("/api/general-solver/explain", response_model=ExplainGeneralSolutionResponse)
async def explain_general_solution(req: ExplainGeneralSolutionRequest):
    """
    Generates a grounded Qwen3 explanation strictly from an authoritative backend execution record.
    Rejects unknown execution IDs, incomplete/failed executions, failed validation, or client tampering.
    """
    record = _load_authoritative_execution(req.experiment_id)

    status = record.get("status", "UNKNOWN")
    if status not in {"COMPLETED"}:
        raise HTTPException(
            status_code=409,
            detail=f"Execution '{req.experiment_id}' has status '{status}' and cannot be explained as a completed result.",
        )

    pid = record["problem_id"]
    aid = record["algorithm_id"]
    instance = record.get("instance")
    stored_solution = record.get("best_solution")
    stored_metrics = record.get("metrics") or {}

    problem = global_registry.get_problem(pid)
    algorithm = global_registry.get_algorithm(pid, aid)
    if not problem or not algorithm:
        raise HTTPException(
            status_code=400,
            detail=f"Execution record references unregistered problem/algorithm ('{pid}' / '{aid}').",
        )

    # Authoritatively re-validate instance & stored solution
    is_inst_valid, inst_err = problem.validate_instance(instance)
    if not is_inst_valid:
        raise HTTPException(
            status_code=422,
            detail=f"Stored instance for execution '{req.experiment_id}' failed validation: {inst_err}",
        )

    is_feasible_verified, val_err_verified, val_details_verified = problem.validate_solution(
        instance, stored_solution
    )
    if not is_feasible_verified or stored_solution is None:
        raise HTTPException(
            status_code=422,
            detail=f"Execution '{req.experiment_id}' did not produce a valid feasible solution ({val_err_verified or 'infeasible'}) and cannot be explained as verified.",
        )

    verified_obj = problem.compute_objective(instance, stored_solution)

    # Check consistency of stored record itself (guard against inconsistent DB edits)
    stored_best_obj = record.get("best_objective")
    if stored_best_obj is not None and abs(float(stored_best_obj) - float(verified_obj)) > 1e-3:
        raise HTTPException(
            status_code=422,
            detail=f"Stored objective ({stored_best_obj}) disagrees with recomputed verified objective ({verified_obj}).",
        )

    is_exact_alg = algorithm.algorithm_type in EXACT_ALG_TYPES
    verified_optimal = bool(record.get("is_optimal") and is_exact_alg and is_feasible_verified)
    verified_cls, approx_guarantee = _classify_solution_quality(
        algorithm_id=aid,
        is_exact_algorithm=is_exact_alg,
        is_feasible=is_feasible_verified,
        proven_optimal=verified_optimal,
    )

    # Strictly reject any caller-tampered fields that contradict verified execution provenance
    if req.problem_id is not None and req.problem_id != pid:
        raise HTTPException(
            status_code=422,
            detail=f"Altered 'problem_id' ('{req.problem_id}') does not match verified record ('{pid}').",
        )
    if req.selected_algorithm_id is not None and req.selected_algorithm_id != aid:
        raise HTTPException(
            status_code=422,
            detail=f"Altered 'selected_algorithm_id' ('{req.selected_algorithm_id}') does not match verified record ('{aid}').",
        )
    if req.objective_value is not None and abs(float(req.objective_value) - float(verified_obj)) > 1e-3:
        raise HTTPException(
            status_code=422,
            detail=f"Altered 'objective_value' ({req.objective_value}) does not match verified objective ({verified_obj}).",
        )
    if req.is_feasible is not None and bool(req.is_feasible) != bool(is_feasible_verified):
        raise HTTPException(
            status_code=422,
            detail="Altered 'is_feasible' claim does not match backend validation.",
        )
    if req.is_optimal is not None and bool(req.is_optimal) != bool(verified_optimal):
        raise HTTPException(
            status_code=422,
            detail="Altered 'is_optimal' claim does not match backend optimality proof.",
        )
    if (
        req.solution_quality_classification is not None
        and req.solution_quality_classification != verified_cls
    ):
        raise HTTPException(
            status_code=422,
            detail=f"Altered 'solution_quality_classification' ('{req.solution_quality_classification}') does not match verified classification ('{verified_cls}').",
        )
    if req.solution is not None:
        if _normalize_solution_for_comparison(pid, req.solution) != _normalize_solution_for_comparison(pid, stored_solution):
            raise HTTPException(
                status_code=422,
                detail="Altered 'solution' does not match verified execution result.",
            )

    description = (
        req.problem_description
        or stored_metrics.get("problem_description")
        or problem.description
    )
    term_reason = str(
        stored_metrics.get("termination_reason")
        or ("Exact verification complete." if verified_optimal else "Algorithm execution completed.")
    )

    return await global_explanation_service.explain_verified_result(
        experiment_id=req.experiment_id,
        problem_description=description,
        problem_id=pid,
        selected_algorithm_id=aid,
        selected_algorithm_name=algorithm.name,
        algorithm_type=algorithm.algorithm_type,
        time_complexity=algorithm.time_complexity,
        space_complexity=algorithm.space_complexity,
        solution=stored_solution,
        objective_value=verified_obj,
        objective_type=problem.objective_type,
        is_feasible=is_feasible_verified,
        is_optimal_proven=verified_optimal,
        solution_quality_classification=verified_cls,
        approximation_guarantee=approx_guarantee,
        termination_reason=term_reason,
        elapsed_ms=float(record.get("elapsed_ms", 0.0)),
        validation_details=val_details_verified,
        instance=instance,
        assumptions=stored_metrics.get("assumptions") or [],
        explicit_facts=stored_metrics.get("explicit_facts") or [],
        language=req.language,
        source_explanation=req.source_explanation,
        force_refresh=req.force_refresh,
    )
