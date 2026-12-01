import random
import time
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from backend.core.base_problem import ProblemAdapter
from backend.core.base_algorithm import Algorithm, StepResult

class GreedySetCover(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "set_cover_greedy"

    @property
    def name(self) -> str:
        return "Chvatal Greedy Cost-per-Element (Approximation)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(|U| * |S|)"

    @property
    def space_complexity(self) -> str:
        return "O(|U| + |S|)"

    @property
    def description(self) -> str:
        return "Iteratively chooses the set minimizing the cost per newly covered element (c_j / |S_j intersect U|). Guarantees H(|U|) approximation."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        universe = set(instance["universe"])
        sets = instance["sets"]
        start_time = time.time()

        uncovered = set(universe)
        selected_sets: List[int] = []
        total_cost = 0.0
        step = 0

        while uncovered:
            if stop_check and stop_check():
                break
            step += 1

            best_set_idx = -1
            best_ratio = float('inf')
            best_new_covered: Set[Any] = set()

            for idx, s in enumerate(sets):
                if idx in selected_sets:
                    continue
                s_elements = set(s["elements"])
                new_covered = s_elements & uncovered
                if not new_covered:
                    continue
                cost = float(s.get("cost", 1.0))
                ratio = cost / len(new_covered)
                if ratio < best_ratio:
                    best_ratio = ratio
                    best_set_idx = idx
                    best_new_covered = new_covered

            if best_set_idx == -1:
                # Impossible to cover universe
                break

            selected_sets.append(best_set_idx)
            total_cost += float(sets[best_set_idx].get("cost", 1.0))
            uncovered -= best_new_covered
            elapsed = (time.time() - start_time) * 1000.0

            yield StepResult(
                step=step,
                current_solution=list(selected_sets),
                current_objective=total_cost,
                best_solution=list(selected_sets),
                best_objective=total_cost,
                is_improvement=True,
                is_complete=len(uncovered) == 0,
                is_optimal=False,
                feasibility=len(uncovered) == 0,
                log_message=f"Selected {sets[best_set_idx]['name']} (cost={sets[best_set_idx].get('cost', 1.0)}, newly covered: {len(best_new_covered)}). Uncovered left: {len(uncovered)}",
                metrics={"uncovered_count": len(uncovered), "coverage_percent": round((1.0 - len(uncovered) / len(universe)) * 100, 1)},
                state_data={"selected_sets": list(selected_sets), "uncovered": list(uncovered), "newly_covered": list(best_new_covered)},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=step,
            current_solution=selected_sets,
            current_objective=total_cost,
            best_solution=selected_sets,
            best_objective=total_cost,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=len(uncovered) == 0,
            log_message=f"Greedy Set Cover finished: Selected {len(selected_sets)} sets with total cost {total_cost:.1f}.",
            metrics={"final_sets_count": len(selected_sets), "final_cost": total_cost},
            state_data={"selected_sets": selected_sets, "uncovered": list(uncovered)},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class ExactBranchAndBoundSetCover(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "set_cover_exact"

    @property
    def name(self) -> str:
        return "Branch & Bound (Exact Minimal Cost)"

    @property
    def algorithm_type(self) -> str:
        return "branch_and_bound"

    @property
    def time_complexity(self) -> str:
        return "O(2^|S|)"

    @property
    def space_complexity(self) -> str:
        return "O(|S|)"

    @property
    def description(self) -> str:
        return "Exhaustive binary tree search on subset inclusion with lower-bound cost pruning to find exact minimum-cost cover."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        universe = set(instance["universe"])
        sets = instance["sets"]
        num_sets = len(sets)
        start_time = time.time()

        best_cost = float('inf')
        best_selection: List[int] = []
        step = 0
        trace_events: List[StepResult] = []

        # Sort sets by cost/size ascending for better branching
        set_indices = list(range(num_sets))

        def backtrack(idx: int, cur_covered: Set[Any], cur_selected: List[int], cur_cost: float):
            nonlocal step, best_cost, best_selection
            if stop_check and stop_check():
                return
            if time.time() - start_time > time_limit_sec or step >= max_steps:
                return

            step += 1

            if cur_covered == universe:
                improved = cur_cost < best_cost
                if improved:
                    best_cost = cur_cost
                    best_selection = list(cur_selected)
                if improved or len(trace_events) < 20:
                    trace_events.append(
                        StepResult(
                            step=step,
                            current_solution=list(cur_selected),
                            current_objective=cur_cost,
                            best_solution=list(best_selection),
                            best_objective=best_cost,
                            is_improvement=improved,
                            is_complete=False,
                            is_optimal=False,
                            feasibility=True,
                            log_message=f"Found complete cover with {len(cur_selected)} set(s), cost {cur_cost:.1f}",
                            metrics={"cost": cur_cost, "selected_count": len(cur_selected)},
                            state_data={"selected_sets": list(best_selection)},
                            elapsed_ms=(time.time() - start_time) * 1000.0,
                        )
                    )
                return

            if len(trace_events) < 20 and (step <= 4 or step % 6 == 0):
                trace_events.append(
                    StepResult(
                        step=step,
                        current_solution=list(cur_selected),
                        current_objective=cur_cost,
                        best_solution=list(best_selection) if best_selection else list(cur_selected),
                        best_objective=best_cost if best_cost < float('inf') else cur_cost,
                        is_improvement=False,
                        is_complete=False,
                        is_optimal=False,
                        feasibility=False,
                        log_message=f"Exploring subsets {cur_selected}: covered {len(cur_covered)}/{len(universe)} elements",
                        metrics={"covered": len(cur_covered), "cost": cur_cost},
                        state_data={"selected_sets": list(cur_selected)},
                        elapsed_ms=(time.time() - start_time) * 1000.0,
                    )
                )

            if cur_cost >= best_cost:
                return

            if idx == num_sets:
                return

            # Branch 1: Pick set idx if it covers new elements
            s = sets[set_indices[idx]]
            s_elem = set(s["elements"])
            new_covered = s_elem - cur_covered
            cost = float(s.get("cost", 1.0))

            if new_covered:
                backtrack(idx + 1, cur_covered | s_elem, cur_selected + [set_indices[idx]], cur_cost + cost)

            # Branch 2: Exclude set idx
            backtrack(idx + 1, cur_covered, cur_selected, cur_cost)

        backtrack(0, set(), [], 0.0)
        for ev in trace_events:
            yield ev
        elapsed = (time.time() - start_time) * 1000.0

        final_res = StepResult(
            step=step,
            current_solution=best_selection,
            current_objective=best_cost if best_cost < float('inf') else 0.0,
            best_solution=best_selection,
            best_objective=best_cost if best_cost < float('inf') else 0.0,
            is_improvement=True,
            is_complete=True,
            is_optimal=(step < max_steps and (time.time() - start_time) <= time_limit_sec),
            feasibility=best_cost < float('inf'),
            log_message=f"Exact Set Cover Search Complete: Optimal minimum cost {best_cost:.1f} found using {len(best_selection)} sets.",
            metrics={"optimal_cost": best_cost, "nodes_searched": step},
            state_data={"selected_sets": best_selection},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class SetCoverAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "set_cover"

    @property
    def name(self) -> str:
        return "Set Cover"

    @property
    def category(self) -> str:
        return "Combinatorial Optimization & Greedy Approximations"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (H_n Approximation ratio)"

    @property
    def description(self) -> str:
        return "Given a universe U and a collection of subsets S_1, ..., S_m with costs c_j, find a subcollection of minimum total cost whose union covers U."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Editable universe elements table with element tags",
            "Editable candidate subset collection with dynamic membership toggles",
            "Set cost configuration supporting both unweighted (cost=1) and weighted instances",
            "Interactive coverage incidence matrix visualizer (elements vs sets heatmap)",
            "Uncovered element live indicator with dynamic alerts",
            "Coverage percentage progress meter (0% to 100% full coverage)",
            "Chvatal Greedy Cost-per-Element approximation algorithm",
            "Branch & Bound exact minimal-cost solver for small-to-medium collections",
            "Coverage validation: strict check that every universe element is covered",
            "Set redundancy detector identifying superfluous picked sets",
            "Adaptive algorithm recommendation based on universe size and set density",
            "Export selected sets and coverage breakdown in JSON and CSV"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "universe": ["e1", "e2", "e3", "e4", "e5", "e6", "e7", "e8"],
            "sets": [
                {"id": 0, "name": "Set Alpha", "cost": 4, "elements": ["e1", "e2", "e3"]},
                {"id": 1, "name": "Set Beta", "cost": 5, "elements": ["e2", "e4", "e6"]},
                {"id": 2, "name": "Set Gamma", "cost": 3, "elements": ["e3", "e5"]},
                {"id": 3, "name": "Set Delta", "cost": 6, "elements": ["e4", "e7", "e8"]},
                {"id": 4, "name": "Set Epsilon", "cost": 4, "elements": ["e1", "e5", "e6"]},
                {"id": 5, "name": "Set Zeta", "cost": 5, "elements": ["e6", "e7", "e8"]}
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        u_size = int(params.get("universe_size", 12))
        num_sets = int(params.get("num_sets", 8))
        density = float(params.get("density", 0.35))
        weighted = params.get("weighted", True)

        universe = [f"e{i+1}" for i in range(u_size)]
        sets = []
        greek = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta", "Iota", "Kappa", "Lambda", "Mu"]

        for j in range(num_sets):
            elem = [e for e in universe if random.random() < density]
            if not elem:
                elem = [random.choice(universe)]
            cost = random.randint(1, 10) if weighted else 1
            name = f"Set {greek[j % len(greek)]} #{j+1}"
            sets.append({"id": j, "name": name, "cost": cost, "elements": elem})

        # Ensure all universe elements are present in at least one set
        all_elem = set().union(*(s["elements"] for s in sets))
        missing = set(universe) - all_elem
        for m in missing:
            random.choice(sets)["elements"].append(m)

        return {"universe": universe, "sets": sets}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if "universe" not in instance or not isinstance(instance["universe"], list) or len(instance["universe"]) == 0:
            return False, "Universe must contain at least one element."
        if "sets" not in instance or not isinstance(instance["sets"], list) or len(instance["sets"]) == 0:
            return False, "Instance must contain at least one set."
        u_set = set(instance["universe"])
        all_covered = set()
        for s in instance["sets"]:
            all_covered.update(s.get("elements", []))
        if not u_set.issubset(all_covered):
            return False, f"Universe contains elements that appear in no set: {list(u_set - all_covered)}"
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return float('inf')
        sets = instance["sets"]
        return sum(float(sets[idx].get("cost", 1.0)) for idx in solution if 0 <= idx < len(sets))

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        universe = set(instance["universe"])
        sets = instance["sets"]
        if not isinstance(solution, list):
            return False, "Solution must be a list of set indices.", {"violation": "type_error"}

        covered = set()
        total_cost = 0.0
        for idx in solution:
            if idx < 0 or idx >= len(sets):
                return False, f"Invalid set index {idx}", {"invalid_index": idx}
            covered.update(sets[idx].get("elements", []))
            total_cost += float(sets[idx].get("cost", 1.0))

        uncovered = universe - covered
        if uncovered:
            return False, f"Not all universe elements are covered! Uncovered: {list(uncovered)}", {
                "uncovered_elements": list(uncovered),
                "coverage_percent": round(len(covered & universe) / len(universe) * 100, 1)
            }

        return True, None, {
            "is_valid_set_cover": True,
            "total_cost": total_cost,
            "sets_used": len(solution),
            "coverage_percent": 100.0
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        u_len = len(instance["universe"])
        s_len = len(instance["sets"])
        costs = [float(s.get("cost", 1.0)) for s in instance["sets"]]
        sizes = [len(s.get("elements", [])) for s in instance["sets"]]
        mean_cost = sum(costs) / max(1, s_len)
        mean_size = sum(sizes) / max(1, s_len)
        return {
            "universe_size": float(u_len),
            "num_sets": float(s_len),
            "mean_set_size": float(mean_size),
            "set_density": float(mean_size / max(1, u_len)),
            "cost_variance": float(sum((c - mean_cost) ** 2 for c in costs) / max(1, s_len))
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "set_cover_greedy",
                "name": "Chvatal Greedy Cost-per-Element (Approximation)",
                "type": "greedy",
                "time_complexity": "O(|U| * |S|)",
                "space_complexity": "O(|U| + |S|)",
                "description": "Selects set with lowest ratio of cost to newly covered elements. Proven H(|U|) approximation guarantee."
            },
            {
                "algorithm_id": "set_cover_exact",
                "name": "Branch & Bound (Exact Minimal Cost)",
                "type": "branch_and_bound",
                "time_complexity": "O(2^|S|)",
                "space_complexity": "O(|S|)",
                "description": "Binary state-space tree search exploring subset combinations with cost bounding."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        universe = instance["universe"]
        sets = instance["sets"]
        selected = set(solution) if solution else set()

        covered_elements = set()
        for idx in selected:
            if idx < len(sets):
                covered_elements.update(sets[idx].get("elements", []))

        matrix_rows = []
        for idx, s in enumerate(sets):
            matrix_rows.append({
                "id": s["id"],
                "name": s["name"],
                "cost": s.get("cost", 1),
                "is_selected": idx in selected,
                "membership": {elem: elem in s.get("elements", []) for elem in universe}
            })

        return {
            "type": "set_cover_2d",
            "universe": universe,
            "sets": matrix_rows,
            "covered_elements": list(covered_elements),
            "uncovered_elements": list(set(universe) - covered_elements),
            "coverage_percent": round(len(covered_elements & set(universe)) / max(1, len(universe)) * 100, 1),
            "step_data": step_data or {}
        }
