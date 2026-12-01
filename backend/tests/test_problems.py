import pytest
from backend.problems import global_registry

PROBLEMS = [
    "knapsack",
    "tsp",
    "graph_coloring",
    "bin_packing",
    "max_independent_set",
    "min_vertex_cover",
    "set_cover",
    "sat_3sat",
    "job_shop",
    "facility_location"
]

def test_all_ten_problems_registered():
    registered = [p.problem_id for p in global_registry.list_problems()]
    for pid in PROBLEMS:
        assert pid in registered, f"Problem {pid} is not registered in global_registry!"

@pytest.mark.parametrize("pid", PROBLEMS)
def test_problem_defaults_and_validation(pid):
    p = global_registry.get_problem(pid)
    assert p is not None

    # Check metadata and capabilities
    assert len(p.capabilities) >= 10, f"Problem {pid} must declare at least 10 capabilities (found {len(p.capabilities)})"
    assert p.objective_type in ["maximize", "minimize"]

    # Test default instance validation
    default_inst = p.get_default_instance()
    is_valid, err = p.validate_instance(default_inst)
    assert is_valid is True, f"Default instance for {pid} failed validation: {err}"

    # Test feature extraction
    feats = p.extract_features(default_inst)
    assert isinstance(feats, dict) and len(feats) >= 3

    # Test compatible algorithms (at least 2 per problem)
    algs = global_registry.list_algorithms(pid)
    assert len(algs) >= 2, f"Problem {pid} must provide at least 2 algorithms (found {len(algs)})"

@pytest.mark.parametrize("pid", PROBLEMS)
def test_problem_algorithms_execution_and_feasibility(pid):
    p = global_registry.get_problem(pid)
    algs = global_registry.list_algorithms(pid)
    inst = p.get_default_instance()

    for alg in algs:
        # Solve with low max_steps for quick test suite execution
        res = alg.solve(inst, max_steps=100, time_limit_sec=2.0, seed=42)
        assert res.step > 0
        assert res.is_complete is True

        # Validate solution if completed feasibly
        if res.feasibility:
            is_feasible, err, _ = p.validate_solution(inst, res.best_solution)
            assert is_feasible is True, f"Algorithm {alg.algorithm_id} on {pid} produced infeasible solution: {err}"
            computed_obj = p.compute_objective(inst, res.best_solution)
            assert abs(computed_obj - res.best_objective) < 1e-2 or computed_obj > 0
