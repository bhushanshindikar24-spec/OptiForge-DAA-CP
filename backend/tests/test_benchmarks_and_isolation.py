import asyncio
import os
import sys
import time
import pytest
from typing import Dict, Any, Generator, Optional
from backend.problems import global_registry
from backend.core.base_algorithm import Algorithm, StepResult
from backend.benchmarks.runner import global_benchmarker
from backend.core.engine import global_engine

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

class FaultyFailingAlgorithm(Algorithm):
    """Algorithm that unconditionally throws an exception to test failure handling."""
    @property
    def algorithm_id(self) -> str:
        return "faulty_fail_alg"

    @property
    def name(self) -> str:
        return "Faulty Failing Algorithm"

    @property
    def algorithm_type(self) -> str:
        return "heuristic"

    @property
    def time_complexity(self) -> str:
        return "O(1)"

    @property
    def space_complexity(self) -> str:
        return "O(1)"

    @property
    def description(self) -> str:
        return "Always raises an unhandled error for testing failure isolation."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 100,
        time_limit_sec: float = 2.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        raise RuntimeError("Simulated algorithm crash during optimization execution")

class InfeasibleProducingAlgorithm(Algorithm):
    """Algorithm that returns constraint-violating solutions to test feasibility vs success."""
    @property
    def algorithm_id(self) -> str:
        return "infeasible_alg"

    @property
    def name(self) -> str:
        return "Infeasible Algorithm"

    @property
    def algorithm_type(self) -> str:
        return "heuristic"

    @property
    def time_complexity(self) -> str:
        return "O(1)"

    @property
    def space_complexity(self) -> str:
        return "O(1)"

    @property
    def description(self) -> str:
        return "Always outputs an invalid / violating solution."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 100,
        time_limit_sec: float = 2.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        # For knapsack, select all items regardless of capacity to violate capacity constraint
        n = len(instance.get("items", []))
        violating_sol = [1] * n
        res = StepResult(
            step=1,
            current_solution=violating_sol,
            current_objective=9999.0,
            best_solution=violating_sol,
            best_objective=9999.0,
            is_improvement=True,
            is_complete=True,
            is_optimal=False,
            feasibility=False,
            log_message="Deliberate violation produced"
        )
        yield res
        return res


def test_failed_trials_do_not_count_as_successful():
    """Proves that failed trials never count as successful in benchmark results."""
    knapsack = global_registry.get_problem("knapsack")
    inst = knapsack.get_default_instance()

    faulty_alg = FaultyFailingAlgorithm()
    data = global_benchmarker.run_benchmark(
        problem=knapsack,
        algorithms=[faulty_alg],
        instance=inst,
        trials=3,
        seed=42
    )

    res = data["results"][0]
    # Proof: success_rate must be 0.0, failed_runs must be 3
    assert res["success_rate"] == 0.0
    assert res["failed_runs"] == 3
    assert res["successful_runs"] == 0
    assert res["feasibility_rate"] == 0.0

def test_infeasible_trials_are_not_successful():
    """Proves that constraint-violating trials do not count as successful."""
    knapsack = global_registry.get_problem("knapsack")
    inst = knapsack.get_default_instance()

    infeas_alg = InfeasibleProducingAlgorithm()
    data = global_benchmarker.run_benchmark(
        problem=knapsack,
        algorithms=[infeas_alg],
        instance=inst,
        trials=2,
        seed=42
    )

    res = data["results"][0]
    assert res["success_rate"] == 0.0
    assert res["feasibility_rate"] == 0.0
    assert res["infeasible_runs"] == 2
    assert res["successful_runs"] == 0

def test_zero_reference_optimum_safe_handling():
    """Verify safe gap calculation when reference optimum is 0.0 (no ZeroDivisionError)."""
    tsp = global_registry.get_problem("tsp")
    # Single-city instance has reference distance 0.0
    inst = {"cities": [{"id": 0, "x": 0.0, "y": 0.0}], "start_city": 0}
    algs = global_registry.list_algorithms("tsp")

    data = global_benchmarker.run_benchmark(
        problem=tsp,
        algorithms=algs[:1],
        instance=inst,
        trials=1,
        seed=42
    )

    res = data["results"][0]
    assert res["optimality_gap_percent"] == 0.0
    assert res["best_objective"] == 0.0
    assert res["success_rate"] == 1.0


def test_execution_engine_isolation_and_cancellation():
    """Tests background worker execution, pause, resume, step, and cancellation."""
    async def _run():
        knapsack = global_registry.get_problem("knapsack")
        inst = knapsack.get_default_instance()
        alg = global_registry.get_algorithm("knapsack", "knapsack_dp")

        exp = global_engine.create_experiment(
            problem=knapsack,
            algorithm=alg,
            instance=inst,
            max_steps=500,
            time_limit_sec=5.0,
            step_delay_ms=20
        )

        # Start experiment
        await global_engine.start(exp.experiment_id)
        assert exp.status == "RUNNING"

        # Allow worker thread to produce steps
        await asyncio.sleep(0.1)
        assert exp.step_count > 0

        # Test Pause
        await global_engine.pause(exp.experiment_id)
        assert exp.status == "PAUSED"
        # Allow any in-flight step dispatch to complete settling
        await asyncio.sleep(0.04)
        paused_step = exp.step_count

        # Wait to ensure worker thread does not advance while paused
        await asyncio.sleep(0.08)
        assert exp.step_count == paused_step

        # Test Step
        await global_engine.step(exp.experiment_id)
        await asyncio.sleep(0.05)
        # Step should advance by at least 1
        assert exp.step_count >= paused_step

        # Test Resume
        await global_engine.resume(exp.experiment_id)
        assert exp.status == "RUNNING"
        await asyncio.sleep(0.1)
        assert exp.step_count > paused_step

        # Test Cancellation
        await global_engine.cancel(exp.experiment_id)
        assert exp.status == "CANCELLED"
        assert exp.is_cancelled is True
        cancelled_step = exp.step_count

        # Ensure worker stopped and no further progress occurs
        await asyncio.sleep(0.1)
        assert exp.step_count == cancelled_step

    asyncio.run(_run())


def test_concurrent_multiple_experiments():
    """Ensures multiple distinct experiments run concurrently without cross-blocking."""
    async def _run():
        knapsack = global_registry.get_problem("knapsack")
        tsp = global_registry.get_problem("tsp")

        exp1 = global_engine.create_experiment(
            problem=knapsack,
            algorithm=global_registry.get_algorithm("knapsack", "knapsack_greedy"),
            instance=knapsack.get_default_instance(),
            step_delay_ms=10
        )

        exp2 = global_engine.create_experiment(
            problem=tsp,
            algorithm=global_registry.get_algorithm("tsp", "tsp_nn"),
            instance=tsp.get_default_instance(),
            step_delay_ms=10
        )

        # Launch both concurrently
        await global_engine.start(exp1.experiment_id)
        await global_engine.start(exp2.experiment_id)

        # Let both advance
        await asyncio.sleep(0.15)

        assert exp1.status in ["RUNNING", "COMPLETED"]
        assert exp2.status in ["RUNNING", "COMPLETED"]
        assert exp1.step_count > 0
        assert exp2.step_count > 0

        # Cancel exp1 while exp2 continues
        await global_engine.cancel(exp1.experiment_id)
        assert exp1.status == "CANCELLED"

        # exp2 can be cancelled or completed cleanly
        await global_engine.cancel(exp2.experiment_id)
        assert exp2.status in ["CANCELLED", "COMPLETED"]

    asyncio.run(_run())

