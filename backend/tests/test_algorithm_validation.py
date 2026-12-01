import math
import pytest
from typing import Dict, Any, List

from backend.problems import global_registry
from backend.problems.knapsack import (
    KnapsackAdapter, KnapsackDPAlgorithm, KnapsackBranchAndBound, KnapsackGreedyAlgorithm, safe_item_ratio
)
from backend.problems.tsp import (
    TSPAdapter, TSPHeldKarp, TSP2Opt, TSPNearestNeighbor, calculate_tour_length
)
from backend.problems.graph_coloring import (
    GraphColoringAdapter, GreedyGraphColoring, BacktrackingGraphColoring, MinConflictsGraphColoring, find_conflicts
)
from backend.problems.bin_packing import (
    BinPackingAdapter, FirstFitBinPacking, FirstFitDecreasingBinPacking, BestFitBinPacking
)
from backend.problems.max_independent_set import (
    MaxIndependentSetAdapter, BranchAndBoundMIS, GreedyMIS
)
from backend.problems.min_vertex_cover import (
    MinVertexCoverAdapter, MaximalMatching2ApproxMVC, BranchAndBoundMVC, GreedyDegreeMVC
)
from backend.problems.set_cover import (
    SetCoverAdapter, GreedySetCover, ExactBranchAndBoundSetCover
)
from backend.problems.sat_3sat import (
    BooleanSATAdapter, DPLLAlgorithm, WalkSATAlgorithm, evaluate_clause
)
from backend.problems.job_shop import (
    JobShopAdapter, PriorityRuleJobShop, LocalSearchJobShop, build_schedule_from_sequence
)
from backend.problems.facility_location import (
    FacilityLocationAdapter, GreedyAddFacilityLocation, LocalSearchFacilityLocation, get_total_fl_cost
)


# ==============================================================================
# 1. KNAPSACK VALIDATION
# ==============================================================================

def test_knapsack_known_optimum():
    """Validates DP and B&B against proven optimum on standard benchmark instance."""
    adapter = KnapsackAdapter()
    instance = {
        "capacity": 50,
        "items": [
            {"id": 0, "weight": 10, "value": 60},
            {"id": 1, "weight": 20, "value": 100},
            {"id": 2, "weight": 30, "value": 120}
        ]
    }
    # Optimal: items 1 and 2 (wt=20+30=50, val=100+120=220)
    dp_alg = KnapsackDPAlgorithm()
    bb_alg = KnapsackBranchAndBound()
    greedy_alg = KnapsackGreedyAlgorithm()

    res_dp = dp_alg.solve(instance)
    res_bb = bb_alg.solve(instance)
    res_greedy = greedy_alg.solve(instance)

    assert res_dp.best_objective == 220.0
    assert res_bb.best_objective == 220.0
    assert res_dp.is_optimal is True
    assert res_bb.is_optimal is True

    # Feasibility validation
    feasible_dp, err_dp, _ = adapter.validate_solution(instance, res_dp.best_solution)
    assert feasible_dp is True
    assert err_dp is None

    feasible_bb, err_bb, _ = adapter.validate_solution(instance, res_bb.best_solution)
    assert feasible_bb is True
    assert err_bb is None

    # Greedy should also find a feasible solution (ratio for item 0: 6.0, item 1: 5.0, item 2: 4.0)
    feasible_gr, err_gr, _ = adapter.validate_solution(instance, res_greedy.best_solution)
    assert feasible_gr is True

def test_knapsack_edge_cases():
    """Checks zero-weight items, overweight items, capacity zero, and ratio division safety."""
    adapter = KnapsackAdapter()

    # Zero-weight item with positive value
    inst_zero_wt = {
        "capacity": 20,
        "items": [
            {"id": 0, "weight": 0, "value": 50},
            {"id": 1, "weight": 20, "value": 100}
        ]
    }
    dp = KnapsackDPAlgorithm()
    res = dp.solve(inst_zero_wt)
    assert res.best_objective == 150.0  # Takes both
    assert safe_item_ratio(inst_zero_wt["items"][0]) == float("inf")

    # Overweight items (weight > capacity)
    inst_overweight = {
        "capacity": 10,
        "items": [
            {"id": 0, "weight": 50, "value": 500},
            {"id": 1, "weight": 5, "value": 30}
        ]
    }
    res_ow = dp.solve(inst_overweight)
    assert res_ow.best_objective == 30.0
    assert res_ow.best_solution[0] == 0
    assert res_ow.best_solution[1] == 1

    # Capacity zero
    inst_cap_zero = {
        "capacity": 0,
        "items": [
            {"id": 0, "weight": 10, "value": 100},
            {"id": 1, "weight": 0, "value": 40}
        ]
    }
    is_valid, _ = adapter.validate_instance(inst_cap_zero)
    assert is_valid is True
    res_zero = dp.solve(inst_cap_zero)
    assert res_zero.best_objective == 40.0


# ==============================================================================
# 2. TRAVELING SALESPERSON VALIDATION
# ==============================================================================

def test_tsp_held_karp_exact_square():
    """Held-Karp must find the exact 4-city perimeter tour on a square."""
    adapter = TSPAdapter()
    instance = {
        "cities": [
            {"id": 0, "name": "A", "x": 0.0, "y": 0.0},
            {"id": 1, "name": "B", "x": 0.0, "y": 10.0},
            {"id": 2, "name": "C", "x": 10.0, "y": 10.0},
            {"id": 3, "name": "D", "x": 10.0, "y": 0.0}
        ],
        "start_city": 0
    }
    hk = TSPHeldKarp()
    res = hk.solve(instance)
    # Perimeter of 10x10 square is 40.0
    assert math.isclose(res.best_objective, 40.0, abs_tol=0.1)

    # Valid Hamiltonian cycle
    is_valid, err, details = adapter.validate_solution(instance, res.best_solution)
    assert is_valid is True
    assert details["is_valid_hamiltonian_cycle"] is True
    assert len(set(res.best_solution)) == 4

def test_tsp_edge_cases():
    """Tests 1-city, 2-city, and duplicate coordinates."""
    adapter = TSPAdapter()
    hk = TSPHeldKarp()
    nn = TSPNearestNeighbor()
    opt2 = TSP2Opt()

    # 1-city instance
    inst_1 = {"cities": [{"id": 0, "x": 5.0, "y": 5.0}], "start_city": 0}
    is_valid, _ = adapter.validate_instance(inst_1)
    assert is_valid is True
    res_1 = hk.solve(inst_1)
    assert res_1.best_objective == 0.0
    assert res_1.best_solution == [0]

    # 2-city instance
    inst_2 = {
        "cities": [
            {"id": 0, "x": 0.0, "y": 0.0},
            {"id": 1, "x": 3.0, "y": 4.0}  # dist = 5.0
        ],
        "start_city": 0
    }
    res_2 = hk.solve(inst_2)
    # Tour: 0 -> 1 -> 0 = 2 * 5.0 = 10.0
    assert math.isclose(res_2.best_objective, 10.0, abs_tol=0.1)
    assert sorted(res_2.best_solution) == [0, 1]

    # Duplicate coordinates
    inst_dup = {
        "cities": [
            {"id": 0, "x": 10.0, "y": 10.0},
            {"id": 1, "x": 10.0, "y": 10.0},
            {"id": 2, "x": 10.0, "y": 20.0}
        ],
        "start_city": 0
    }
    res_dup = hk.solve(inst_dup)
    assert res_dup.best_objective > 0.0
    assert len(set(res_dup.best_solution)) == 3

def test_tsp_2opt_never_worsens():
    """Verify 2-opt never accepts a non-improving move."""
    adapter = TSPAdapter()
    inst = adapter.get_default_instance()
    opt2 = TSP2Opt()

    gen = opt2.solve_generator(inst, max_steps=200)
    prev_obj = float('inf')
    for step_res in gen:
        if step_res.is_improvement:
            assert step_res.best_objective <= prev_obj + 1e-6
            prev_obj = step_res.best_objective


# ==============================================================================
# 3. GRAPH COLORING VALIDATION
# ==============================================================================

def test_graph_coloring_known_topologies():
    """Test triangle (K3), path (P4), complete graph (K5), and disconnected graph."""
    bt = BacktrackingGraphColoring()
    wp = GreedyGraphColoring()

    # Triangle K3 -> chi(G) = 3
    k3 = {
        "vertices": [{"id": i} for i in range(3)],
        "edges": [[0, 1], [1, 2], [2, 0]]
    }
    res_k3 = bt.solve(k3)
    assert res_k3.best_objective == 3

    # Path P4 (0-1-2-3) -> bipartite, chi(G) = 2
    p4 = {
        "vertices": [{"id": i} for i in range(4)],
        "edges": [[0, 1], [1, 2], [2, 3]]
    }
    res_p4 = bt.solve(p4)
    assert res_p4.best_objective == 2

    # Complete graph K5 -> chi(G) = 5
    k5 = {
        "vertices": [{"id": i} for i in range(5)],
        "edges": [[i, j] for i in range(5) for j in range(i + 1, 5)]
    }
    res_k5 = bt.solve(k5)
    assert res_k5.best_objective == 5

    # Disconnected components (two disjoint triangles) -> chi(G) = 3
    disjoint = {
        "vertices": [{"id": i} for i in range(6)],
        "edges": [[0, 1], [1, 2], [2, 0], [3, 4], [4, 5], [5, 3]]
    }
    res_disjoint = bt.solve(disjoint)
    assert res_disjoint.best_objective == 3

def test_graph_coloring_conflict_counter():
    """Verify conflict counter accurately detects edge violations."""
    adj = {0: {1}, 1: {0, 2}, 2: {1}}
    # Conflicting colors: node 0 and node 1 have color 0
    colors = {0: 0, 1: 0, 2: 1}
    conflicts = find_conflicts(adj, colors)
    assert len(conflicts) == 1
    assert (0, 1) in conflicts or (1, 0) in conflicts


# ==============================================================================
# 4. BIN PACKING VALIDATION
# ==============================================================================

def test_bin_packing_known_optimum_and_constraints():
    """Items [50, 50, 30, 70, 40, 60] with capacity 100 fits in exactly 3 bins."""
    adapter = BinPackingAdapter()
    instance = {
        "bin_capacity": 100,
        "items": [
            {"id": 0, "size": 50},
            {"id": 1, "size": 50},
            {"id": 2, "size": 30},
            {"id": 3, "size": 70},
            {"id": 4, "size": 40},
            {"id": 5, "size": 60}
        ]
    }
    ffd = FirstFitDecreasingBinPacking()
    bf = BestFitBinPacking()
    ff = FirstFitBinPacking()

    for solver in [ffd, bf, ff]:
        res = solver.solve(instance)
        # Validate constraint: every item in exactly one bin and no overflow
        is_feasible, err, details = adapter.validate_solution(instance, res.best_solution)
        assert is_feasible is True
        assert err is None
        # Check against L1 theoretical lower bound
        total_size = sum(it["size"] for it in instance["items"])
        l1 = math.ceil(total_size / instance["bin_capacity"])
        assert res.best_objective >= l1

    # FFD should achieve exactly 3 bins
    res_ffd = ffd.solve(instance)
    assert res_ffd.best_objective == 3


# ==============================================================================
# 5. MAXIMUM INDEPENDENT SET VALIDATION
# ==============================================================================

def test_mis_known_topologies():
    """Tests empty graph, complete graph, cycle C5, and bipartite graph."""
    bb = BranchAndBoundMIS()
    greedy = GreedyMIS()

    # Empty graph (5 vertices, 0 edges) -> MIS is 5
    empty = {"vertices": [{"id": i} for i in range(5)], "edges": []}
    res_empty = bb.solve(empty)
    assert res_empty.best_objective == 5

    # Complete graph K5 -> MIS is 1
    k5 = {
        "vertices": [{"id": i} for i in range(5)],
        "edges": [[i, j] for i in range(5) for j in range(i + 1, 5)]
    }
    res_k5 = bb.solve(k5)
    assert res_k5.best_objective == 1

    # Cycle C5 -> MIS is 2
    c5 = {
        "vertices": [{"id": i} for i in range(5)],
        "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]]
    }
    res_c5 = bb.solve(c5)
    assert res_c5.best_objective == 2

    # Verify no two vertices in solution are adjacent
    adj = {i: set() for i in range(5)}
    for u, v in c5["edges"]:
        adj[u].add(v); adj[v].add(u)
    sol_set = set(res_c5.best_solution)
    for u in sol_set:
        assert len(adj[u] & sol_set) == 0


# ==============================================================================
# 6. MINIMUM VERTEX COVER VALIDATION
# ==============================================================================

def test_mvc_topologies_and_2approx():
    """Test star graph, complete graph, and 2-approximation maximal matching bound."""
    adapter = MinVertexCoverAdapter()
    approx = MaximalMatching2ApproxMVC()
    bb = BranchAndBoundMVC()

    # Star graph S5 (node 0 connected to 1, 2, 3, 4) -> OPT = 1 (node 0)
    star = {
        "vertices": [{"id": i} for i in range(5)],
        "edges": [[0, 1], [0, 2], [0, 3], [0, 4]]
    }
    res_bb = bb.solve(star)
    assert res_bb.best_objective == 1

    res_approx = approx.solve(star)
    # 2-approx must be <= 2 * OPT = 2
    assert res_approx.best_objective <= 2

    # Every edge has at least one endpoint in cover
    is_feas, err, _ = adapter.validate_solution(star, res_approx.best_solution)
    assert is_feas is True


# ==============================================================================
# 7. SET COVER VALIDATION
# ==============================================================================

def test_set_cover_exact_and_chvatal():
    """Universe {e1, e2, e3, e4, e5, e6} covered with optimal cost 2."""
    adapter = SetCoverAdapter()
    instance = {
        "universe": ["e1", "e2", "e3", "e4", "e5", "e6"],
        "sets": [
            {"id": 0, "name": "S0", "cost": 1, "elements": ["e1", "e2", "e3"]},
            {"id": 1, "name": "S1", "cost": 1, "elements": ["e4", "e5", "e6"]},
            {"id": 2, "name": "S2", "cost": 5, "elements": ["e1", "e2", "e3", "e4", "e5", "e6"]}
        ]
    }
    bb = ExactBranchAndBoundSetCover()
    greedy = GreedySetCover()

    res_bb = bb.solve(instance)
    assert res_bb.best_objective == 2.0  # S0 + S1 = 2
    assert sorted(res_bb.best_solution) == [0, 1]

    res_gr = greedy.solve(instance)
    assert res_gr.best_objective == 2.0

    is_feas, _, _ = adapter.validate_solution(instance, res_bb.best_solution)
    assert is_feas is True


# ==============================================================================
# 8. BOOLEAN 3-SAT VALIDATION
# ==============================================================================

def test_3sat_dpll_and_walksat():
    """Test satisfiable and unsatisfiable formulas with DPLL and WalkSAT."""
    adapter = BooleanSATAdapter()
    dpll = DPLLAlgorithm()
    walksat = WalkSATAlgorithm()

    # Satisfiable instance: (x1 or x2) and (not x1 or x3)
    sat_inst = {
        "variables": [1, 2, 3],
        "clauses": [[1, 2], [-1, 3]]
    }
    res_dpll = dpll.solve(sat_inst)
    assert res_dpll.feasibility is True
    assert res_dpll.is_optimal is True

    # Unsatisfiable instance: (x1) and (not x1)
    unsat_inst = {
        "variables": [1],
        "clauses": [[1], [-1]]
    }
    res_unsat = dpll.solve(unsat_inst)
    assert res_unsat.feasibility is False

    # WalkSAT on satisfiable instance
    res_walk = walksat.solve(sat_inst, max_steps=500, seed=42)
    assert res_walk.best_objective == len(sat_inst["clauses"])


# ==============================================================================
# 9. JOB-SHOP SCHEDULING VALIDATION
# ==============================================================================

def test_job_shop_constraints():
    """Verify precedence constraints, non-overlapping machine schedules, and makespan."""
    adapter = JobShopAdapter()
    instance = {
        "num_machines": 2,
        "jobs": [
            {
                "id": 0,
                "name": "Job 0",
                "operations": [
                    {"machine": 0, "duration": 3},
                    {"machine": 1, "duration": 2}
                ]
            },
            {
                "id": 1,
                "name": "Job 1",
                "operations": [
                    {"machine": 0, "duration": 2},
                    {"machine": 1, "duration": 4}
                ]
            }
        ]
    }
    spt = PriorityRuleJobShop("SPT")
    res = spt.solve(instance)

    # Validate solution
    is_feas, err, details = adapter.validate_solution(instance, res.best_solution)
    assert is_feas is True
    assert err is None

    # Check precedence: op 1 of Job 0 starts >= end of op 0 of Job 0
    ops = res.best_solution
    j0_ops = [op for op in ops if op["job_id"] == 0]
    j0_ops.sort(key=lambda x: x["op_index"])
    assert j0_ops[1]["start_time"] >= j0_ops[0]["end_time"]

    # Check machine non-overlap
    m0_ops = [op for op in ops if op["machine"] == 0]
    m0_ops.sort(key=lambda x: x["start_time"])
    assert m0_ops[1]["start_time"] >= m0_ops[0]["end_time"]


# ==============================================================================
# 10. FACILITY LOCATION VALIDATION
# ==============================================================================

def test_facility_location_cost_and_assignment():
    """Verify total cost = opening cost + service distances, all customers served."""
    adapter = FacilityLocationAdapter()
    instance = {
        "facilities": [
            {"id": 0, "name": "F0", "x": 0.0, "y": 0.0, "opening_cost": 10.0},
            {"id": 1, "name": "F1", "x": 10.0, "y": 10.0, "opening_cost": 10.0}
        ],
        "customers": [
            {"id": 0, "x": 0.0, "y": 1.0},
            {"id": 1, "x": 10.0, "y": 9.0}
        ]
    }
    greedy_add = GreedyAddFacilityLocation()
    res = greedy_add.solve(instance)

    is_feas, err, details = adapter.validate_solution(instance, res.best_solution)
    assert is_feas is True
    assert err is None
    assert len(res.best_solution) >= 1

    # Verify objective computation independently
    tot, op_c, serv_c, _ = get_total_fl_cost(set(res.best_solution), instance["facilities"], instance["customers"])
    assert math.isclose(res.best_objective, tot, abs_tol=0.1)

