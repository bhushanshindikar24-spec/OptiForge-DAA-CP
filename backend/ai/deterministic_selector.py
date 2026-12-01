from typing import Any, Dict, List, Optional, Tuple
from backend.core.base_problem import ProblemAdapter
from backend.adaptive.selector import global_selector
from backend.ai.schemas import AlgorithmEligibilityDetail, AlgorithmSelectionResult


EXACT_ALG_TYPES = {"exact", "backtracking", "branch_and_bound"}

APPROXIMATION_GUARANTEES: Dict[str, str] = {
    "bin_packing_ffd": "First-Fit Decreasing proven bound: <= (11/9) * OPT + 6/9 bins",
    "mvc_2approx": "Maximal Matching proven bound: cover size <= 2 * OPT",
    "set_cover_greedy": "Chvatal Greedy logarithmic bound: cost <= H(|U|) * OPT",
}

# Documented fallback priority order per problem when RF recommendation or preference is ineligible
FALLBACK_PRIORITY: Dict[str, List[str]] = {
    "knapsack": ["knapsack_dp", "knapsack_bb", "knapsack_greedy"],
    "tsp": ["tsp_held_karp", "tsp_2opt", "tsp_nn"],
    "graph_coloring": ["coloring_backtracking", "coloring_greedy", "coloring_min_conflicts"],
    "bin_packing": ["bin_packing_ffd", "bin_packing_bf", "bin_packing_ff"],
    "max_independent_set": ["mis_bb", "mis_greedy"],
    "min_vertex_cover": ["mvc_bb", "mvc_2approx", "mvc_greedy"],
    "set_cover": ["set_cover_exact", "set_cover_greedy"],
    "sat_3sat": ["sat_dpll", "sat_walksat"],
    "job_shop": ["job_shop_local_search", "job_shop_spt", "job_shop_lpt"],
    "facility_location": ["facility_local_search", "facility_greedy_add"],
}


class NoEligibleAlgorithmError(Exception):
    """Raised when every candidate algorithm fails deterministic eligibility preconditions."""

    def __init__(
        self,
        problem_id: str,
        message: str,
        eligibility_checks: List[AlgorithmEligibilityDetail],
    ):
        super().__init__(message)
        self.problem_id = problem_id
        self.message = message
        self.eligibility_checks = eligibility_checks


def _is_int_like(val: Any) -> bool:
    if isinstance(val, bool):
        return False
    if isinstance(val, int):
        return True
    if isinstance(val, float):
        return val.is_integer()
    return False


def check_algorithm_eligibility(
    problem_id: str,
    alg_meta: Dict[str, Any],
    instance: Dict[str, Any],
    features: Dict[str, float],
    problem: Optional[ProblemAdapter] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Deterministic precondition, constraint, and computational safeguard layer.
    Verifies whether an algorithm can safely and validly execute on the given instance.
    """
    if problem is not None:
        is_inst_valid, inst_err = problem.validate_instance(instance)
        if not is_inst_valid:
            return False, f"Instance precondition failed: {inst_err}"

    alg_id = alg_meta["algorithm_id"]

    if problem_id == "knapsack":
        items = instance.get("items", [])
        if not items or "capacity" not in instance or instance["capacity"] < 0:
            return False, "Knapsack requires non-negative capacity and at least one item."
        cap = instance["capacity"]
        n = len(items)
        if alg_id == "knapsack_dp":
            if not _is_int_like(cap) or any(not _is_int_like(it.get("weight", 0)) for it in items):
                return False, "DP table indexing requires integer weights and integer capacity; non-integer values detected."
            if n * int(cap) > 250000:
                return False, f"DP table size (N*W = {n * int(cap)}) exceeds 250,000-cell memory/runtime safeguard."
        elif alg_id == "knapsack_bb":
            if n > 35:
                return False, f"Item count N={n} exceeds exact Branch & Bound safeguard (N <= 35)."

    elif problem_id == "tsp":
        cities = instance.get("cities", [])
        n = len(cities)
        if n < 1:
            return False, "TSP requires at least 1 city."
        if alg_id == "tsp_held_karp":
            if n > 18:
                return False, f"Held-Karp bitmask DP strictly requires N <= 18 cities (got N={n})."
            if n > 15:
                return False, f"Held-Karp state count (N={n}, 2^{n} states) exceeds fast interactive budget (N <= 15); local search recommended."

    elif problem_id == "graph_coloring":
        vertices = instance.get("vertices", [])
        edges = instance.get("edges", [])
        v_count = len(vertices)
        if v_count < 1:
            return False, "Graph coloring requires at least 1 vertex."
        max_deg = features.get("max_degree", 0.0)
        density = features.get("density", 0.0)
        if alg_id == "coloring_backtracking":
            if v_count > 16:
                return False, f"Exact chromatic backtracking is restricted to V <= 16 (got V={v_count}) to prevent exponential timeout."
        elif alg_id == "coloring_min_conflicts":
            if v_count >= 7 and max_deg >= 6 and density > 0.55:
                return False, "Min-Conflicts caps colors at k <= 6, risking conflict infeasibility on dense graphs with degree >= 6; Welsh-Powell guarantees valid coloring."
            if len(edges) == 0:
                return True, None

    elif problem_id == "bin_packing":
        cap = instance.get("bin_capacity", 0)
        items = instance.get("items", [])
        if cap <= 0 or not items:
            return False, "Bin packing requires positive bin_capacity and non-empty items."
        if any(it.get("size", 0) <= 0 or it.get("size", 0) > cap for it in items):
            return False, "All item sizes must satisfy 0 < size <= bin_capacity."

    elif problem_id == "max_independent_set":
        v_count = len(instance.get("vertices", []))
        if v_count < 1:
            return False, "Maximum Independent Set requires at least 1 vertex."
        if alg_id == "mis_bb" and v_count > 25:
            return False, f"Exact MIS Branch & Bound safeguard restricted to V <= 25 (got V={v_count})."

    elif problem_id == "min_vertex_cover":
        v_count = len(instance.get("vertices", []))
        if v_count < 1:
            return False, "Minimum Vertex Cover requires at least 1 vertex."
        if alg_id == "mvc_bb" and v_count > 22:
            return False, f"Exact MVC Branch & Bound safeguard restricted to V <= 22 (got V={v_count})."

    elif problem_id == "set_cover":
        s_count = len(instance.get("sets", []))
        u_count = len(instance.get("universe", []))
        if u_count < 1 or s_count < 1:
            return False, "Set Cover requires non-empty universe and candidate sets."
        if alg_id == "set_cover_exact" and s_count > 18:
            return False, f"Exact Set Cover search safeguard restricted to |S| <= 18 sets (got {s_count})."

    elif problem_id == "sat_3sat":
        v_count = len(instance.get("variables", []))
        c_count = len(instance.get("clauses", []))
        if v_count < 1 or c_count < 1:
            return False, "Boolean SAT requires non-empty variables and clauses."
        if alg_id == "sat_dpll" and v_count > 22:
            return False, f"Exact DPLL search safeguard restricted to V <= 22 variables (got {v_count})."

    elif problem_id == "job_shop":
        jobs = instance.get("jobs", [])
        num_machines = instance.get("num_machines", 0)
        total_ops = sum(len(j.get("operations", [])) for j in jobs)
        if num_machines <= 0 or not jobs or total_ops < 1:
            return False, "Job-Shop Scheduling requires positive num_machines and at least 1 operation."
        if alg_id == "job_shop_local_search" and total_ops < 2:
            return False, f"Critical Operation Swap requires at least 2 total operations (got {total_ops})."

    elif problem_id == "facility_location":
        facilities = instance.get("facilities", [])
        customers = instance.get("customers", [])
        if not facilities or not customers:
            return False, "Facility Location requires at least one candidate facility and one customer."

    return True, None


class HybridAlgorithmSelector:
    """
    Combines OptiForge's existing scikit-learn Random Forest selector with
    strict deterministic DAA eligibility checks.
    Never selects or executes an algorithm that fails eligibility checks.
    """

    def select(
        self,
        problem: ProblemAdapter,
        instance: Dict[str, Any],
        preferred_algorithm_id: Optional[str] = None,
    ) -> AlgorithmSelectionResult:
        pid = problem.problem_id
        compatible_list = problem.get_compatible_algorithms()
        alg_meta_map: Dict[str, Dict[str, Any]] = {
            a["algorithm_id"]: a for a in compatible_list
        }

        # Step 1: Invoke the preserved Random Forest empirical selector
        rf_result = global_selector.extract_and_predict(problem, instance)
        features: Dict[str, float] = rf_result.get("extracted_features", {})
        rf_pred_id: str = rf_result.get("predicted_best_algorithm", compatible_list[0]["algorithm_id"])
        rf_conf: Optional[float] = rf_result.get("confidence")
        rf_fallback_used: bool = bool(rf_result.get("fallback_policy_used", False))
        rf_rationale: str = rf_result.get("rationale", "")
        feature_importance: Dict[str, float] = rf_result.get("feature_importance", {})

        # Step 2: Deterministic eligibility checks on EVERY compatible algorithm
        eligibility_checks: List[AlgorithmEligibilityDetail] = []
        eligible_ids: List[str] = []

        for alg_meta in compatible_list:
            aid = alg_meta["algorithm_id"]
            is_exact = alg_meta.get("type", "") in EXACT_ALG_TYPES
            eligible, reason = check_algorithm_eligibility(
                pid, alg_meta, instance, features, problem=problem
            )
            detail = AlgorithmEligibilityDetail(
                algorithm_id=aid,
                name=alg_meta["name"],
                algorithm_type=alg_meta.get("type", "heuristic"),
                is_exact=is_exact,
                eligible=eligible,
                rejection_reason=reason,
                time_complexity=alg_meta.get("time_complexity", "N/A"),
                space_complexity=alg_meta.get("space_complexity", "N/A"),
            )
            eligibility_checks.append(detail)
            if eligible:
                eligible_ids.append(aid)

        # If ZERO algorithms pass eligibility checks, stop safely instead of forcing any candidate
        if not eligible_ids:
            reasons = "; ".join(
                f"{d.algorithm_id}: {d.rejection_reason}" for d in eligibility_checks
            )
            raise NoEligibleAlgorithmError(
                problem_id=pid,
                message=f"No eligible algorithm available for '{pid}'. All candidates failed deterministic preconditions ({reasons}).",
                eligibility_checks=eligibility_checks,
            )

        # Step 3: Select ONLY among verified eligible candidates
        deterministic_override = False
        chosen_id: Optional[str] = None
        override_reason = ""

        if preferred_algorithm_id:
            if preferred_algorithm_id not in alg_meta_map:
                deterministic_override = True
                override_reason = (
                    f"Requested algorithm '{preferred_algorithm_id}' is not compatible with problem '{pid}'. "
                )
            else:
                pref_detail = next(d for d in eligibility_checks if d.algorithm_id == preferred_algorithm_id)
                if pref_detail.eligible:
                    chosen_id = preferred_algorithm_id
                else:
                    deterministic_override = True
                    override_reason = (
                        f"Requested algorithm '{preferred_algorithm_id}' failed deterministic eligibility: {pref_detail.rejection_reason} "
                    )

        if chosen_id is None:
            rf_detail = next((d for d in eligibility_checks if d.algorithm_id == rf_pred_id), None)
            if rf_detail and rf_detail.eligible:
                chosen_id = rf_pred_id
                if deterministic_override:
                    override_reason += f"Selected eligible Random Forest recommendation '{chosen_id}'."
            else:
                deterministic_override = True
                rej_msg = rf_detail.rejection_reason if rf_detail else "not compatible with this problem"
                override_reason += (
                    f"Random Forest candidate '{rf_pred_id}' rejected by deterministic eligibility checks ({rej_msg}). "
                )
                # Strict eligible-only documented fallback search (never selects ineligible candidates)
                priority_order = FALLBACK_PRIORITY.get(pid, []) + [a["algorithm_id"] for a in compatible_list]
                for cand_id in priority_order:
                    if cand_id in eligible_ids:
                        chosen_id = cand_id
                        break
                if chosen_id is None:
                    raise NoEligibleAlgorithmError(
                        problem_id=pid,
                        message=f"All fallback candidates failed eligibility for '{pid}'.",
                        eligibility_checks=eligibility_checks,
                    )
                override_reason += f"Selected verified eligible fallback '{chosen_id}'."

        chosen_meta = alg_meta_map[chosen_id]
        is_exact_chosen = chosen_meta.get("type", "") in EXACT_ALG_TYPES

        if not deterministic_override:
            if preferred_algorithm_id and preferred_algorithm_id == chosen_id:
                selection_rationale = (
                    f"User-selected '{chosen_meta['name']}' passed all deterministic compatibility and precondition checks. "
                    f"(Random Forest recommendation: '{rf_pred_id}'.)"
                )
            else:
                selection_rationale = (
                    f"{rf_rationale} Deterministic eligibility checks verified '{chosen_meta['name']}' satisfies all preconditions and scale safeguards."
                )
        else:
            selection_rationale = override_reason

        rejected_alternatives = [
            d for d in eligibility_checks if d.algorithm_id != chosen_id
        ]

        return AlgorithmSelectionResult(
            problem_id=pid,
            selected_algorithm_id=chosen_id,
            selected_algorithm_name=chosen_meta["name"],
            selected_algorithm_type=chosen_meta.get("type", "heuristic"),
            is_exact_algorithm=is_exact_chosen,
            time_complexity=chosen_meta.get("time_complexity", "N/A"),
            space_complexity=chosen_meta.get("space_complexity", "N/A"),
            rf_predicted_algorithm=rf_pred_id,
            rf_confidence=rf_conf,
            rf_fallback_used=rf_fallback_used,
            rf_rationale=rf_rationale,
            deterministic_override=deterministic_override,
            selection_rationale=selection_rationale,
            extracted_features=features,
            feature_importance=feature_importance,
            eligibility_checks=eligibility_checks,
            rejected_alternatives=rejected_alternatives,
        )


global_hybrid_selector = HybridAlgorithmSelector()
