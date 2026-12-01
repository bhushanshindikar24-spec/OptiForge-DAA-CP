import math
import time
from typing import Any, Dict, List
from backend.core.base_algorithm import Algorithm
from backend.core.base_problem import ProblemAdapter

ALGORITHM_COMPLEXITY_METADATA: Dict[str, Dict[str, Any]] = {
    "knapsack_dp": {
        "theoretical_time_best": "O(N * W)",
        "theoretical_time_avg": "O(N * W)",
        "theoretical_time_worst": "O(N * W)",
        "theoretical_space": "O(N * W) or O(W) space-optimized",
        "assumptions": "Integer capacities and item weights. No negative weights or negative values.",
        "invariants": "dp[i][w] holds the maximum profit achievable using a subset of the first i items under capacity limit w.",
        "pseudocode": """for i from 1 to N:
    for w from 0 to W:
        if weight[i] <= w:
            dp[i][w] = max(dp[i-1][w], dp[i-1][w - weight[i]] + value[i])
        else:
            dp[i][w] = dp[i-1][w]
return dp[N][W]"""
    },
    "knapsack_bb": {
        "theoretical_time_best": "O(N log N) when first greedy path prunes all nodes",
        "theoretical_time_avg": "O(1.5^N) empirically pruned",
        "theoretical_time_worst": "O(2^N) when all item ratios identical",
        "theoretical_space": "O(N) recursion stack / branch tree",
        "assumptions": "Fractional knapsack upper bound relaxation dominates optimal 0/1 subproblem.",
        "invariants": "Upper bound(node) >= optimal objective in subtree rooted at node.",
        "pseudocode": """def branch_and_bound(node):
    if node.weight > W: return
    if node.value > best_val: best_val = node.value
    if bound(node) <= best_val: return # PRUNE
    branch_and_bound(node.with_item)
    branch_and_bound(node.without_item)"""
    },
    "tsp_held_karp": {
        "theoretical_time_best": "O(N^2 * 2^N)",
        "theoretical_time_avg": "O(N^2 * 2^N)",
        "theoretical_time_worst": "O(N^2 * 2^N)",
        "theoretical_space": "O(N * 2^N)",
        "assumptions": "Complete pairwise distance matrix. Triangle inequality not strictly required.",
        "invariants": "C(S, j) is the minimum cost path visiting every vertex in subset S exactly once, starting at vertex 1 and ending at vertex j.",
        "pseudocode": """for s from 2 to N:
    for each subset S of {1..N} containing 1 with |S| = s:
        for each j in S (j != 1):
            C(S, j) = min_{i in S, i != j} { C(S\\{j}, i) + dist(i, j) }
opt_tour = min_{j != 1} { C({1..N}, j) + dist(j, 1) }"""
    },
    "tsp_2opt": {
        "theoretical_time_best": "O(N^2) if already 2-optimal",
        "theoretical_time_avg": "O(N^2 * iterations) typically ~ O(N^2.2)",
        "theoretical_time_worst": "O(2^N) exponential worst-case instances exist",
        "theoretical_space": "O(N)",
        "assumptions": "Symmetric distance metric between cities.",
        "invariants": "Every accepted 2-opt swap strictly decreases tour length (strict monotone descent).",
        "pseudocode": """repeat
    improved = false
    for i from 1 to N-1:
        for j from i+1 to N:
            delta = dist(i-1, j) + dist(i, j+1) - (dist(i-1, i) + dist(j, j+1))
            if delta < 0:
                reverse_tour_segment(i, j)
                improved = true
until not improved"""
    },
    "coloring_greedy": {
        "theoretical_time_best": "O(V + E)",
        "theoretical_time_avg": "O(V^2 + E)",
        "theoretical_time_worst": "O(V^2 + E)",
        "theoretical_space": "O(V + E)",
        "assumptions": "Unweighted undirected graph.",
        "invariants": "Welsh-Powell order assigns each vertex the lowest available non-conflicting color integer.",
        "pseudocode": """sort vertices by degree descending
for each vertex u in sorted_order:
    forbidden = { color[v] for v in neighbors(u) if v is colored }
    color[u] = min(c >= 0 such that c not in forbidden)"""
    },
    "coloring_backtracking": {
        "theoretical_time_best": "O(V + E) if graph is bipartite and 2-colorable",
        "theoretical_time_avg": "O(k^V) with MRV pruning",
        "theoretical_time_worst": "O(k^V)",
        "theoretical_space": "O(V + E)",
        "assumptions": "Exact graph coloring testing k from 1 upward.",
        "invariants": "Partial coloring remains strictly proper at every search tree depth.",
        "pseudocode": """def backtrack(vertex_idx, k):
    if vertex_idx == V: return true
    for c from 0 to k-1:
        if is_safe(vertex_idx, c):
            color[vertex_idx] = c
            if backtrack(vertex_idx + 1, k): return true
            color[vertex_idx] = -1
    return false"""
    },
    "bin_packing_ffd": {
        "theoretical_time_best": "O(N log N)",
        "theoretical_time_avg": "O(N log N + N * B)",
        "theoretical_time_worst": "O(N^2)",
        "theoretical_space": "O(N)",
        "assumptions": "All item sizes s_i <= bin capacity C.",
        "invariants": "Items placed in non-increasing size order into first bin with residual >= s_i.",
        "pseudocode": """sort items descending: s_1 >= s_2 >= ... >= s_n
for each item s_i:
    placed = false
    for each open bin b:
        if b.weight + s_i <= C:
            b.add(s_i); placed = true; break
    if not placed:
        open_new_bin(s_i)"""
    },
    "sat_dpll": {
        "theoretical_time_best": "O(C) when unit propagation solves entire formula",
        "theoretical_time_avg": "O(1.3^V) to O(1.6^V) depending on alpha ratio",
        "theoretical_time_worst": "O(2^V)",
        "theoretical_space": "O(V + C)",
        "assumptions": "Conjunctive Normal Form (CNF) formula representation.",
        "invariants": "Unit propagation strictly deduces necessary literal assignments before branching.",
        "pseudocode": """def DPLL(clauses, assignment):
    while has_unit_clause(clauses):
        propagate_unit_literal()
    if all clauses satisfied: return SAT
    if any clause unsatisfied: return UNSAT # BACKTRACK
    x = choose_unassigned_variable()
    return DPLL(clauses + [x]) or DPLL(clauses + [-x])"""
    }
}

class ComplexityStudio:
    """Provides theoretical DAA metadata and runs empirical empirical runtime scaling benchmarks."""

    def get_algorithm_complexity(self, algorithm_id: str, problem: ProblemAdapter, algorithm: Algorithm) -> Dict[str, Any]:
        meta = ALGORITHM_COMPLEXITY_METADATA.get(algorithm_id, {
            "theoretical_time_best": "O(N)",
            "theoretical_time_avg": algorithm.time_complexity,
            "theoretical_time_worst": algorithm.time_complexity,
            "theoretical_space": algorithm.space_complexity,
            "assumptions": "Standard instance constraints verified prior to search.",
            "invariants": "Objective value remains valid and strictly adheres to problem definition.",
            "pseudocode": f"// Execution trace for {algorithm.name}\nsolve(instance)"
        })

        return {
            "algorithm_id": algorithm_id,
            "name": algorithm.name,
            "problem_id": problem.problem_id,
            "algorithm_type": algorithm.algorithm_type,
            "theoretical_time_best": meta["theoretical_time_best"],
            "theoretical_time_avg": meta["theoretical_time_avg"],
            "theoretical_time_worst": meta["theoretical_time_worst"],
            "theoretical_space": meta["theoretical_space"],
            "assumptions": meta["assumptions"],
            "invariants": meta["invariants"],
            "pseudocode": meta["pseudocode"]
        }

    def run_empirical_scaling(self, problem: ProblemAdapter, algorithm: Algorithm, n_values: List[int]) -> List[Dict[str, Any]]:
        points = []
        for n in n_values:
            params = {}
            if problem.problem_id == "knapsack":
                params = {"num_items": n, "capacity": n * 10}
            elif problem.problem_id == "tsp":
                params = {"num_cities": min(n, 16 if "exact" in algorithm.algorithm_type else n)}
            elif problem.problem_id == "graph_coloring":
                params = {"num_vertices": min(n, 12 if "backtracking" in algorithm.algorithm_id else n)}
            elif problem.problem_id == "bin_packing":
                params = {"num_items": n, "bin_capacity": 100}
            elif problem.problem_id in ["max_independent_set", "min_vertex_cover"]:
                params = {"num_vertices": min(n, 14 if "bb" in algorithm.algorithm_id else n)}
            elif problem.problem_id == "set_cover":
                params = {"universe_size": n, "num_sets": max(4, n // 2)}
            elif problem.problem_id == "sat_3sat":
                params = {"num_variables": min(n, 15 if "dpll" in algorithm.algorithm_id else n)}
            elif problem.problem_id == "job_shop":
                params = {"num_jobs": max(2, n // 3), "num_machines": 3}
            elif problem.problem_id == "facility_location":
                params = {"num_facilities": max(3, n // 4), "num_customers": n}

            instance = problem.generate_instance(params, seed=42)

            t0 = time.time()
            try:
                res = algorithm.solve(instance, max_steps=500, time_limit_sec=2.0, seed=42)
                elapsed_ms = (time.time() - t0) * 1000.0
            except Exception:
                elapsed_ms = 0.0

            # Theoretical reference op count approximation
            theo_ops = float(n)
            if "N^2" in algorithm.time_complexity:
                theo_ops = float(n ** 2)
            elif "2^N" in algorithm.time_complexity or "2^V" in algorithm.time_complexity:
                theo_ops = float(2 ** min(n, 20))
            elif "N log N" in algorithm.time_complexity:
                theo_ops = float(n * max(1.0, math.log2(n)))

            points.append({
                "n": n,
                "mean_runtime_ms": round(elapsed_ms, 3),
                "theoretical_op_count": theo_ops
            })
        return points

global_complexity_studio = ComplexityStudio()
