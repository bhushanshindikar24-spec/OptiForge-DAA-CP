import math
import statistics
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from backend.core.base_algorithm import Algorithm, StepResult
from backend.core.base_problem import ProblemAdapter
from backend.persistence.database import save_benchmark

class BenchmarkRunner:
    """
    Executes multi-algorithm comparative benchmarks on identical problem instances.
    Provides rigorous statistical tracking of:
    - Success Condition: Completed without error, within time limit, producing a verified feasible solution.
    - Feasibility Rate: Percentage of trials satisfying all hard problem constraints.
    - Independent verification of mathematical objectives and constraints.
    - True wall-clock runtime distributions (mean, median, min, max, standard deviation).
    """

    def run_benchmark(
        self,
        problem: ProblemAdapter,
        algorithms: List[Algorithm],
        instance: Dict[str, Any],
        trials: int = 3,
        seed: Optional[int] = 42,
        max_steps: int = 1000,
        time_limit_sec: float = 5.0
    ) -> Dict[str, Any]:
        benchmark_id = str(uuid.uuid4())[:8]
        results_list = []

        # Find if there is an exact algorithm to serve as reference optimum
        reference_optimum = None
        exact_algs = [a for a in algorithms if a.algorithm_type in ["exact", "branch_and_bound"]]

        if exact_algs:
            ref_alg = exact_algs[0]
            try:
                ref_res = ref_alg.solve(instance, max_steps, time_limit_sec, seed)
                # Verify reference feasibility
                ref_feas, _, _ = problem.validate_solution(instance, ref_res.best_solution)
                if ref_feas and ref_res.is_complete:
                    reference_optimum = problem.compute_objective(instance, ref_res.best_solution)
            except Exception:
                pass

        for alg in algorithms:
            trial_objectives: List[float] = []
            trial_runtimes: List[float] = []
            history_curves = []
            raw_runs = []

            successful_runs = 0
            failed_runs = 0
            infeasible_runs = 0
            timeout_runs = 0

            for t in range(trials):
                t_seed = (seed + t * 100) if seed is not None else None
                t_start = time.time()
                curve = []
                last_step: Optional[StepResult] = None
                has_error = False
                err_msg = None
                is_timeout = False

                try:
                    # Run generator and record step curve
                    gen = alg.solve_generator(instance, max_steps, time_limit_sec, t_seed)
                    for step_res in gen:
                        last_step = step_res
                        if step_res.step % max(1, max_steps // 20) == 0 or step_res.is_improvement:
                            curve.append({
                                "step": step_res.step,
                                "objective": step_res.best_objective,
                                "elapsed_ms": step_res.elapsed_ms
                            })
                        # Check timeout boundary
                        if (time.time() - t_start) > time_limit_sec:
                            is_timeout = True
                            break
                except Exception as ex:
                    has_error = True
                    err_msg = str(ex)

                runtime_ms = (time.time() - t_start) * 1000.0
                if runtime_ms >= time_limit_sec * 1000.0:
                    is_timeout = True

                # Independent verification
                if last_step and not has_error:
                    is_feas, val_err, _ = problem.validate_solution(instance, last_step.best_solution)
                    verified_obj = problem.compute_objective(instance, last_step.best_solution) if is_feas else float(last_step.best_objective)
                    is_complete = bool(last_step.is_complete)
                    is_opt = bool(last_step.is_optimal and is_feas)
                else:
                    is_feas = False
                    verified_obj = 0.0
                    is_complete = False
                    is_opt = False

                # Documented success condition:
                # Completed without error, within time limit, producing a verified feasible solution
                is_success = (not has_error) and (not is_timeout) and is_feas and is_complete

                if has_error:
                    failed_runs += 1
                elif is_timeout:
                    timeout_runs += 1
                elif not is_feas:
                    infeasible_runs += 1

                if is_success:
                    successful_runs += 1

                trial_objectives.append(verified_obj)
                trial_runtimes.append(runtime_ms)
                history_curves.append(curve)

                raw_runs.append({
                    "trial": t + 1,
                    "seed": t_seed,
                    "objective": round(verified_obj, 2),
                    "runtime_ms": round(runtime_ms, 2),
                    "feasibility": is_feas,
                    "is_optimal": is_opt,
                    "is_success": is_success,
                    "is_timeout": is_timeout,
                    "error": err_msg
                })

            # Calculate rigorous metrics across trials
            total_t = max(1, trials)
            success_rate = successful_runs / total_t
            feas_rate = sum(1 for r in raw_runs if r["feasibility"]) / total_t

            valid_objectives = [r["objective"] for r in raw_runs if r["feasibility"]]
            calc_objs = valid_objectives if valid_objectives else trial_objectives

            if calc_objs:
                best_obj = min(calc_objs) if problem.objective_type == "minimize" else max(calc_objs)
                mean_obj = statistics.mean(calc_objs)
                median_obj = statistics.median(calc_objs)
                std_obj = statistics.stdev(calc_objs) if len(calc_objs) > 1 else 0.0
            else:
                best_obj = 0.0
                mean_obj = 0.0
                median_obj = 0.0
                std_obj = 0.0

            mean_rt = statistics.mean(trial_runtimes) if trial_runtimes else 0.0
            median_rt = statistics.median(trial_runtimes) if trial_runtimes else 0.0
            min_rt = min(trial_runtimes) if trial_runtimes else 0.0
            max_rt = max(trial_runtimes) if trial_runtimes else 0.0
            std_rt = statistics.stdev(trial_runtimes) if len(trial_runtimes) > 1 else 0.0

            # Optimality gap calculation safely handling zero reference optimum
            opt_gap = None
            if reference_optimum is not None and valid_objectives:
                if abs(reference_optimum) < 1e-9:
                    opt_gap = 0.0 if abs(mean_obj) < 1e-9 else round(abs(mean_obj) * 100.0, 2)
                else:
                    if problem.objective_type == "minimize":
                        opt_gap = max(0.0, ((mean_obj - reference_optimum) / abs(reference_optimum)) * 100.0)
                    else:
                        opt_gap = max(0.0, ((reference_optimum - mean_obj) / abs(reference_optimum)) * 100.0)

            results_list.append({
                "algorithm_id": alg.algorithm_id,
                "algorithm_name": alg.name,
                "algorithm_type": alg.algorithm_type,
                "best_objective": round(best_obj, 2),
                "mean_objective": round(mean_obj, 2),
                "median_objective": round(median_obj, 2),
                "std_objective": round(std_obj, 2),
                "mean_runtime_ms": round(mean_rt, 2),
                "median_runtime_ms": round(median_rt, 2),
                "min_runtime_ms": round(min_rt, 2),
                "max_runtime_ms": round(max_rt, 2),
                "std_runtime_ms": round(std_rt, 2),
                "success_rate": round(success_rate, 3),
                "feasibility_rate": round(feas_rate, 3),
                "successful_runs": successful_runs,
                "failed_runs": failed_runs,
                "infeasible_runs": infeasible_runs,
                "timeout_runs": timeout_runs,
                "optimality_gap_percent": round(opt_gap, 2) if opt_gap is not None else None,
                "history_curves": history_curves,
                "raw_runs": raw_runs
            })

        benchmark_data = {
            "id": benchmark_id,
            "problem_id": problem.problem_id,
            "instance": instance,
            "algorithms": [a.algorithm_id for a in algorithms],
            "reference_optimum": round(reference_optimum, 2) if reference_optimum is not None else None,
            "results": results_list,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        save_benchmark(benchmark_data)
        return benchmark_data

global_benchmarker = BenchmarkRunner()
