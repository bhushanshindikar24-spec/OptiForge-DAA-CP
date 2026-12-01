import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Tuple
from backend.core.base_problem import ProblemAdapter, is_real_number
from backend.core.base_algorithm import Algorithm, StepResult

def safe_item_ratio(item: Dict[str, Any]) -> float:
    w = item.get("weight", 0)
    v = item.get("value", 0.0)
    if w <= 0:
        return float('inf') if v > 0 else 0.0
    return float(v) / float(w)

class KnapsackDPAlgorithm(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "knapsack_dp"

    @property
    def name(self) -> str:
        return "Dynamic Programming (Exact)"

    @property
    def algorithm_type(self) -> str:
        return "exact"

    @property
    def time_complexity(self) -> str:
        return "O(N * W)"

    @property
    def space_complexity(self) -> str:
        return "O(N * W)"

    @property
    def description(self) -> str:
        return "Bottom-up dynamic programming constructing a memoization matrix dp[i][w], guaranteeing optimal solution."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = int(instance["capacity"])
        n = len(items)
        start_time = time.time()

        # DP table initialization
        dp = [[0] * (capacity + 1) for _ in range(n + 1)]
        current_best_val = 0
        best_sol = [0] * n

        # Fill table with step reporting
        step = 0
        sample_rate = max(1, (n * capacity) // 80)  # Stream ~80 progress updates for smooth UI

        for i in range(1, n + 1):
            wt = int(items[i - 1]["weight"])
            val = float(items[i - 1]["value"])
            for w in range(capacity + 1):
                if stop_check and stop_check():
                    break
                if wt <= w:
                    dp[i][w] = max(dp[i - 1][w], dp[i - 1][w - wt] + val)
                else:
                    dp[i][w] = dp[i - 1][w]

                step += 1
                if step % sample_rate == 0 or (i == n and w == capacity):
                    elapsed = (time.time() - start_time) * 1000.0
                    yield StepResult(
                        step=step,
                        current_solution=[1 if k < i else 0 for k in range(n)],
                        current_objective=dp[i][w],
                        best_solution=[1 if k < i else 0 for k in range(n)],
                        best_objective=dp[i][w],
                        is_improvement=dp[i][w] > current_best_val,
                        is_complete=False,
                        is_optimal=False,
                        feasibility=True,
                        log_message=f"Filled DP row {i}/{n}, capacity {w}/{capacity} -> Subproblem opt: {dp[i][w]:.1f}",
                        metrics={"rows_computed": i, "capacity_col": w, "dp_cell_value": dp[i][w]},
                        state_data={"active_row": i, "active_col": w, "table_sample": [row[:min(capacity+1, 25)] for row in dp[:min(n+1, 15)]]},
                        elapsed_ms=elapsed
                    )

        # Backtrack to reconstruct optimal solution
        w_rem = capacity
        opt_selection = [0] * n
        for i in range(n, 0, -1):
            if dp[i][w_rem] != dp[i - 1][w_rem]:
                opt_selection[i - 1] = 1
                w_rem -= int(items[i - 1]["weight"])

        opt_val = dp[n][capacity]
        elapsed = (time.time() - start_time) * 1000.0
        final_res = StepResult(
            step=step,
            current_solution=opt_selection,
            current_objective=opt_val,
            best_solution=opt_selection,
            best_objective=opt_val,
            is_improvement=True,
            is_complete=True,
            is_optimal=True,
            feasibility=True,
            log_message=f"DP Exact Search Complete: Optimal value {opt_val:.1f} found with {sum(opt_selection)} items.",
            metrics={"total_cells_computed": n * (capacity + 1), "optimal_items_count": sum(opt_selection)},
            state_data={"optimal_indices": [i for i, x in enumerate(opt_selection) if x == 1]},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class KnapsackGreedyAlgorithm(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "knapsack_greedy"

    @property
    def name(self) -> str:
        return "Greedy Value/Weight Ratio (Heuristic)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(N log N)"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Sorts items by value-to-weight ratio in descending order and greedily picks items that fit. Fast approximation."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = instance["capacity"]
        n = len(items)
        start_time = time.time()

        indexed_items = list(enumerate(items))
        indexed_items.sort(key=lambda x: safe_item_ratio(x[1]), reverse=True)

        solution = [0] * n
        total_weight = 0
        total_value = 0.0

        for step, (orig_idx, item) in enumerate(indexed_items, start=1):
            if stop_check and stop_check():
                break
            wt = item["weight"]
            val = item["value"]
            ratio = safe_item_ratio(item)

            fits = (total_weight + wt <= capacity)
            is_imp = False
            if fits:
                solution[orig_idx] = 1
                total_weight += wt
                total_value += val
                is_imp = True
                msg = f"Accepted Item {orig_idx} (wt={wt}, val={val}, ratio={ratio:.2f}). Total weight: {total_weight}/{capacity}"
            else:
                msg = f"Rejected Item {orig_idx} (wt={wt} exceeds remaining capacity {capacity - total_weight})"

            elapsed = (time.time() - start_time) * 1000.0
            yield StepResult(
                step=step,
                current_solution=list(solution),
                current_objective=total_value,
                best_solution=list(solution),
                best_objective=total_value,
                is_improvement=is_imp,
                is_complete=(step == n),
                is_optimal=False,
                feasibility=True,
                log_message=msg,
                metrics={"current_weight": total_weight, "remaining_capacity": capacity - total_weight},
                state_data={"considered_item": orig_idx, "accepted": fits, "ratio": ratio},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=n,
            current_solution=solution,
            current_objective=total_value,
            best_solution=solution,
            best_objective=total_value,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Greedy Knapsack finished with total value {total_value:.1f} and weight {total_weight}/{capacity}.",
            metrics={"final_weight": total_weight, "utilization": round(total_weight / max(1, capacity) * 100, 2)},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class KnapsackBranchAndBound(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "knapsack_bb"

    @property
    def name(self) -> str:
        return "Branch & Bound with Fractional Upper Bound (Exact)"

    @property
    def algorithm_type(self) -> str:
        return "branch_and_bound"

    @property
    def time_complexity(self) -> str:
        return "O(2^N) worst-case, pruned average"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "State-space tree search with fractional knapsack upper bound for aggressive pruning."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = instance["capacity"]
        n = len(items)
        start_time = time.time()

        # Sort items by value/weight ratio
        indexed_items = sorted(list(enumerate(items)), key=lambda x: safe_item_ratio(x[1]), reverse=True)

        def bound(i, cur_wt, cur_val):
            if cur_wt > capacity:
                return 0.0
            total_bound = cur_val
            w = cur_wt
            for j in range(i, n):
                orig_idx, item = indexed_items[j]
                item_w = item["weight"]
                item_v = item["value"]
                if w + item_w <= capacity:
                    w += item_w
                    total_bound += item_v
                else:
                    if item_w > 0:
                        total_bound += (capacity - w) * (item_v / item_w)
                    break
            return total_bound

        best_val = 0.0
        best_sol = [0] * n
        stack = [(0, 0, 0.0, [0] * n)]  # (level, weight, value, current_sol)
        step = 0
        pruned_nodes = 0

        while stack:
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec or step >= max_steps:
                break

            level, cur_wt, cur_val, cur_sol = stack.pop()
            step += 1

            if cur_wt <= capacity and cur_val > best_val:
                best_val = cur_val
                best_sol = list(cur_sol)
                yield StepResult(
                    step=step,
                    current_solution=list(cur_sol),
                    current_objective=cur_val,
                    best_solution=list(best_sol),
                    best_objective=best_val,
                    is_improvement=True,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=True,
                    log_message=f"B&B improved lower bound to {best_val:.1f} at tree depth {level}",
                    metrics={"pruned_nodes": pruned_nodes, "stack_size": len(stack)},
                    state_data={"tree_level": level, "action": "improved_bound"},
                    elapsed_ms=(time.time() - start_time) * 1000.0
                )

            if level >= n or cur_wt > capacity:
                continue

            # Upper bound check
            ub = bound(level, cur_wt, cur_val)
            if ub <= best_val:
                pruned_nodes += 1
                continue

            orig_idx, item = indexed_items[level]
            # Branch right: exclude item
            stack.append((level + 1, cur_wt, cur_val, list(cur_sol)))

            # Branch left: include item if fits
            if cur_wt + item["weight"] <= capacity:
                inc_sol = list(cur_sol)
                inc_sol[orig_idx] = 1
                stack.append((level + 1, cur_wt + item["weight"], cur_val + item["value"], inc_sol))

        elapsed = (time.time() - start_time) * 1000.0
        final_res = StepResult(
            step=step,
            current_solution=best_sol,
            current_objective=best_val,
            best_solution=best_sol,
            best_objective=best_val,
            is_improvement=False,
            is_complete=True,
            is_optimal=True if step < max_steps and (time.time() - start_time) <= time_limit_sec else False,
            feasibility=True,
            log_message=f"B&B terminated: Best objective {best_val:.1f}, explored {step} nodes, pruned {pruned_nodes} branches.",
            metrics={"nodes_explored": step, "pruned_branches": pruned_nodes},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class KnapsackAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "knapsack"

    @property
    def name(self) -> str:
        return "0/1 Knapsack"

    @property
    def category(self) -> str:
        return "Dynamic Programming & Branch-and-Bound"

    @property
    def objective_type(self) -> str:
        return "maximize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Weakly NP-Complete; pseudo-polynomial DP)"

    @property
    def description(self) -> str:
        return "Select a subset of items each with weight w_i and value v_i to maximize total value without exceeding capacity W."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Editable item table with weight, value, and item names",
            "Add, duplicate, delete, and modify items dynamically",
            "Adjustable knapsack capacity with instant utilization meter",
            "Reproducible pseudo-random instance generation with distribution seeds",
            "Real-time item selection rack visualization with accepted/rejected state",
            "Live capacity utilization gauge and overflow protection",
            "Dynamic Programming matrix visualization for subproblem tracking",
            "Branch & Bound state-space exploration tree and pruning counter",
            "Greedy value/weight density ranking comparator",
            "Solution feasibility and exact constraint verification",
            "Adaptive algorithm recommendation based on instance dimensions",
            "Solution export in JSON and Markdown benchmark format"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "capacity": 50,
            "items": [
                {"id": 0, "name": "Titanium Battery", "weight": 10, "value": 60},
                {"id": 1, "name": "Quantum Sensor", "weight": 20, "value": 100},
                {"id": 2, "name": "Cryo Shield", "weight": 30, "value": 120},
                {"id": 3, "name": "Signal Booster", "weight": 15, "value": 75},
                {"id": 4, "name": "Nano Repair Kit", "weight": 8, "value": 55},
                {"id": 5, "name": "Solar Core", "weight": 12, "value": 70},
                {"id": 6, "name": "Telemetry Pod", "weight": 25, "value": 90},
                {"id": 7, "name": "Plasma Torch", "weight": 18, "value": 85}
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_items = int(params.get("num_items", 12))
        max_wt = int(params.get("max_weight", 30))
        max_val = int(params.get("max_value", 100))
        corr = params.get("correlation", "uncorrelated")  # uncorrelated, weakly, strongly

        items = []
        total_wt = 0
        names = ["Aero Wing", "Plasma Cell", "Flux Node", "Optical Cable", "Bio Probe",
                 "Logic Core", "Gravity Coil", "Pulse Laser", "Shield Mesh", "Ion Emitter",
                 "Cryo Tube", "Beacon Unit", "Resonance Ring", "Matrix Switch", "Data Vault"]

        for i in range(num_items):
            wt = random.randint(3, max_wt)
            if corr == "strongly":
                val = wt + 20
            elif corr == "weakly":
                val = max(1, wt + random.randint(-10, 25))
            else:
                val = random.randint(10, max_val)

            name = names[i % len(names)] + f" #{i+1}"
            items.append({"id": i, "name": name, "weight": wt, "value": val})
            total_wt += wt

        capacity = int(params.get("capacity", int(total_wt * 0.45)))
        return {"capacity": capacity, "items": items}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if not isinstance(instance, dict):
            return False, "Instance must be a JSON object."
        if "capacity" not in instance or not is_real_number(instance["capacity"]) or instance["capacity"] < 0:
            return False, "Capacity must be a non-negative finite number."
        if "items" not in instance or not isinstance(instance["items"], list) or len(instance["items"]) == 0:
            return False, "Instance must contain at least one item."
        for idx, item in enumerate(instance["items"]):
            if not isinstance(item, dict):
                return False, f"Item {idx} must be an object."
            if "weight" not in item or not is_real_number(item["weight"]) or item["weight"] < 0:
                return False, f"Item {idx} has invalid weight."
            if "value" not in item or not is_real_number(item["value"]) or item["value"] < 0:
                return False, f"Item {idx} has invalid value."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        items = instance["items"]
        if not solution or len(solution) != len(items):
            return 0.0
        return sum(item["value"] for item, picked in zip(items, solution) if picked)

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        items = instance["items"]
        capacity = instance["capacity"]
        if not isinstance(solution, list) or len(solution) != len(items):
            return False, f"Solution length {len(solution) if isinstance(solution, list) else 0} must match item count {len(items)}", {"violation": "dimension_mismatch"}

        total_wt = sum(item["weight"] for item, picked in zip(items, solution) if picked)
        total_val = sum(item["value"] for item, picked in zip(items, solution) if picked)

        if total_wt > capacity:
            return False, f"Total weight {total_wt} exceeds capacity {capacity} by {total_wt - capacity}", {
                "total_weight": total_wt, "capacity": capacity, "overflow": total_wt - capacity
            }

        return True, None, {
            "total_weight": total_wt,
            "capacity": capacity,
            "remaining_capacity": capacity - total_wt,
            "utilization_percent": round(total_wt / capacity * 100, 2) if capacity > 0 else 0.0,
            "total_value": total_val
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        items = instance["items"]
        n = len(items)
        capacity = instance["capacity"]
        weights = [float(it["weight"]) for it in items]
        values = [float(it["value"]) for it in items]
        ratios = [v / max(1e-5, w) for v, w in zip(values, weights)]
        total_weight = sum(weights)

        mean_wt = float(sum(weights) / max(1, n))
        mean_val = float(sum(values) / max(1, n))
        mean_ratio = float(sum(ratios) / max(1, n))
        var_ratio = float(sum((r - mean_ratio) ** 2 for r in ratios) / max(1, n))
        std_ratio = math.sqrt(var_ratio)
        ratio_cv = float(std_ratio / max(1e-5, mean_ratio))

        cov = sum((w - mean_wt) * (v - mean_val) for w, v in zip(weights, values))
        wt_ss = sum((w - mean_wt) ** 2 for w in weights)
        val_ss = sum((v - mean_val) ** 2 for v in values)
        denom = math.sqrt(wt_ss * val_ss)
        wv_corr = float(cov / denom) if denom > 1e-9 else 1.0

        return {
            "num_items": float(n),
            "capacity": float(capacity),
            "capacity_ratio": float(capacity / max(1.0, total_weight)),
            "mean_weight": mean_wt,
            "mean_value": mean_val,
            "ratio_variance": var_ratio,
            "ratio_cv": ratio_cv,
            "weight_value_correlation": wv_corr,
            "state_space_size": float(n * capacity)
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "knapsack_dp",
                "name": "Dynamic Programming (Exact)",
                "type": "exact",
                "time_complexity": "O(N * W)",
                "space_complexity": "O(N * W)",
                "description": "Constructs complete memoization table. Guarantees global optimality for integer capacities."
            },
            {
                "algorithm_id": "knapsack_bb",
                "name": "Branch & Bound (Exact)",
                "type": "branch_and_bound",
                "time_complexity": "O(2^N) pruned",
                "space_complexity": "O(N)",
                "description": "Explores binary state-space with fractional continuous knapsack relaxation bounding."
            },
            {
                "algorithm_id": "knapsack_greedy",
                "name": "Greedy Value/Weight Ratio (Heuristic)",
                "type": "greedy",
                "time_complexity": "O(N log N)",
                "space_complexity": "O(N)",
                "description": "Sorts items by value density and greedily inserts items until capacity is filled."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        items = instance["items"]
        capacity = instance["capacity"]
        sol = solution or [0] * len(items)

        item_render_list = []
        total_w = 0
        total_v = 0
        for idx, (it, picked) in enumerate(zip(items, sol)):
            is_picked = bool(picked)
            if is_picked:
                total_w += it["weight"]
                total_v += it["value"]
            item_render_list.append({
                "id": it.get("id", idx),
                "name": it.get("name", f"Item {idx+1}"),
                "weight": it["weight"],
                "value": it["value"],
                "ratio": round(it["value"] / max(1e-5, it["weight"]), 2),
                "is_selected": is_picked
            })

        return {
            "type": "knapsack_2d",
            "capacity": capacity,
            "current_weight": total_w,
            "current_value": total_v,
            "utilization": round(total_w / max(1, capacity) * 100, 1),
            "items": item_render_list,
            "step_data": step_data or {}
        }
