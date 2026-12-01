import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Tuple
from backend.core.base_problem import ProblemAdapter, is_real_number
from backend.core.base_algorithm import Algorithm, StepResult

class FirstFitBinPacking(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "bin_packing_ff"

    @property
    def name(self) -> str:
        return "First Fit (Constructive)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(N * B)"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Places each item into the first bin that has sufficient remaining capacity. Opens a new bin if none fit."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = instance["bin_capacity"]
        n = len(items)
        start_time = time.time()

        # bins: list of lists of item indices
        bins: List[List[int]] = []
        bin_weights: List[int] = []

        for step, (idx, it) in enumerate(enumerate(items), start=1):
            if stop_check and stop_check():
                break
            size = it["size"]
            placed = False

            for b_idx in range(len(bins)):
                if bin_weights[b_idx] + size <= capacity:
                    bins[b_idx].append(idx)
                    bin_weights[b_idx] += size
                    placed = True
                    target_bin = b_idx
                    break

            if not placed:
                bins.append([idx])
                bin_weights.append(size)
                target_bin = len(bins) - 1

            elapsed = (time.time() - start_time) * 1000.0
            yield StepResult(
                step=step,
                current_solution=[list(b) for b in bins],
                current_objective=len(bins),
                best_solution=[list(b) for b in bins],
                best_objective=len(bins),
                is_improvement=False,
                is_complete=(step == n),
                is_optimal=False,
                feasibility=True,
                log_message=f"Placed Item {idx} (size {size}) into Bin #{target_bin + 1} (Fill: {bin_weights[target_bin]}/{capacity})",
                metrics={"bins_opened": len(bins), "current_bin_fill": bin_weights[target_bin]},
                state_data={"bins": [list(b) for b in bins], "bin_weights": list(bin_weights)},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=n,
            current_solution=bins,
            current_objective=len(bins),
            best_solution=bins,
            best_objective=len(bins),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"First Fit complete: Used {len(bins)} bins for {n} items.",
            metrics={"final_bins": len(bins)},
            state_data={"bins": bins, "bin_weights": bin_weights},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class FirstFitDecreasingBinPacking(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "bin_packing_ffd"

    @property
    def name(self) -> str:
        return "First Fit Decreasing (11/9 Approximation)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(N log N + N * B)"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Sorts items in non-increasing size order, then applies First Fit. Guarantees <= (11/9)*OPT + 6/9 bins."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = instance["bin_capacity"]
        n = len(items)
        start_time = time.time()

        # Sort items descending by size
        sorted_indices = sorted(range(n), key=lambda i: items[i]["size"], reverse=True)

        bins: List[List[int]] = []
        bin_weights: List[int] = []

        for step, orig_idx in enumerate(sorted_indices, start=1):
            if stop_check and stop_check():
                break
            size = items[orig_idx]["size"]
            placed = False

            for b_idx in range(len(bins)):
                if bin_weights[b_idx] + size <= capacity:
                    bins[b_idx].append(orig_idx)
                    bin_weights[b_idx] += size
                    placed = True
                    target_bin = b_idx
                    break

            if not placed:
                bins.append([orig_idx])
                bin_weights.append(size)
                target_bin = len(bins) - 1

            elapsed = (time.time() - start_time) * 1000.0
            yield StepResult(
                step=step,
                current_solution=[list(b) for b in bins],
                current_objective=len(bins),
                best_solution=[list(b) for b in bins],
                best_objective=len(bins),
                is_improvement=False,
                is_complete=(step == n),
                is_optimal=False,
                feasibility=True,
                log_message=f"FFD: Placed sorted item {orig_idx} (size {size}) into Bin #{target_bin + 1}",
                metrics={"bins_opened": len(bins), "bin_fill": bin_weights[target_bin]},
                state_data={"bins": [list(b) for b in bins], "bin_weights": list(bin_weights)},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=n,
            current_solution=bins,
            current_objective=len(bins),
            best_solution=bins,
            best_objective=len(bins),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"First Fit Decreasing complete: Used {len(bins)} bins.",
            metrics={"final_bins": len(bins)},
            state_data={"bins": bins, "bin_weights": bin_weights},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class BestFitBinPacking(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "bin_packing_bf"

    @property
    def name(self) -> str:
        return "Best Fit (Tightest Residual Capacity)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(N * B)"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Places each item into the bin that will have the smallest remaining capacity after placement."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        items = instance["items"]
        capacity = instance["bin_capacity"]
        n = len(items)
        start_time = time.time()

        bins: List[List[int]] = []
        bin_weights: List[int] = []

        for step, (idx, it) in enumerate(enumerate(items), start=1):
            if stop_check and stop_check():
                break
            size = it["size"]

            best_bin = -1
            min_residual = float('inf')

            for b_idx in range(len(bins)):
                residual = capacity - (bin_weights[b_idx] + size)
                if residual >= 0 and residual < min_residual:
                    min_residual = residual
                    best_bin = b_idx

            if best_bin != -1:
                bins[best_bin].append(idx)
                bin_weights[best_bin] += size
                target_bin = best_bin
            else:
                bins.append([idx])
                bin_weights.append(size)
                target_bin = len(bins) - 1

            elapsed = (time.time() - start_time) * 1000.0
            yield StepResult(
                step=step,
                current_solution=[list(b) for b in bins],
                current_objective=len(bins),
                best_solution=[list(b) for b in bins],
                best_objective=len(bins),
                is_improvement=False,
                is_complete=(step == n),
                is_optimal=False,
                feasibility=True,
                log_message=f"Best Fit: Placed item {idx} (size {size}) into Bin #{target_bin + 1} (Residual: {capacity - bin_weights[target_bin]})",
                metrics={"bins_opened": len(bins), "residual": capacity - bin_weights[target_bin]},
                state_data={"bins": [list(b) for b in bins], "bin_weights": list(bin_weights)},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=n,
            current_solution=bins,
            current_objective=len(bins),
            best_solution=bins,
            best_objective=len(bins),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Best Fit complete: Used {len(bins)} bins.",
            metrics={"final_bins": len(bins)},
            state_data={"bins": bins, "bin_weights": bin_weights},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class BinPackingAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "bin_packing"

    @property
    def name(self) -> str:
        return "Bin Packing"

    @property
    def category(self) -> str:
        return "Packing & Approximation Algorithms"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Strongly NP-Complete)"

    @property
    def description(self) -> str:
        return "Pack objects of various sizes into the minimum number of identical bins of capacity C without exceeding capacity."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Editable item size list with add, remove, and duplicate controls",
            "Configurable bin capacity with live residual meter",
            "Distribution generators: Uniform random, Heavy items, Small items, and Bimodal",
            "Animated visual bin rack with multi-colored item blocks and fill percentages",
            "Capacity utilization gauge per bin with red overflow warnings",
            "Theoretical lower bound calculation L_1 = ceil(sum(s_i) / C)",
            "First Fit (FF) online constructive baseline",
            "First Fit Decreasing (FFD) proven 11/9-approximation algorithm",
            "Best Fit (BF) residual-minimizing placement strategy",
            "Feasibility checker validating no bin exceeds capacity and all items packed",
            "Adaptive algorithm recommendation based on item size variance and capacity ratio",
            "Export bin assignments and packing efficiency metrics"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "bin_capacity": 100,
            "items": [
                {"id": 0, "size": 45, "name": "Server Rack A"},
                {"id": 1, "size": 35, "name": "UPS Unit 1"},
                {"id": 2, "size": 55, "name": "Storage SAN"},
                {"id": 3, "size": 20, "name": "Network Switch"},
                {"id": 4, "size": 40, "name": "Cooling Fan Block"},
                {"id": 5, "size": 60, "name": "Compute Node 1"},
                {"id": 6, "size": 30, "name": "Firewall Blade"},
                {"id": 7, "size": 25, "name": "Patch Panel"},
                {"id": 8, "size": 50, "name": "Compute Node 2"},
                {"id": 9, "size": 15, "name": "PDU Strip"}
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_items = int(params.get("num_items", 15))
        capacity = int(params.get("bin_capacity", 100))
        dist = params.get("distribution", "uniform")  # uniform, heavy, small

        items = []
        for i in range(num_items):
            if dist == "heavy":
                sz = random.randint(int(capacity * 0.45), int(capacity * 0.85))
            elif dist == "small":
                sz = random.randint(int(capacity * 0.05), int(capacity * 0.35))
            else:
                sz = random.randint(int(capacity * 0.1), int(capacity * 0.7))
            items.append({"id": i, "size": sz, "name": f"Module #{i+1}"})

        return {"bin_capacity": capacity, "items": items}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if not isinstance(instance, dict):
            return False, "Instance must be a JSON object."
        if "bin_capacity" not in instance or not is_real_number(instance["bin_capacity"]) or instance["bin_capacity"] <= 0:
            return False, "Bin capacity must be a positive number."
        if "items" not in instance or not isinstance(instance["items"], list) or len(instance["items"]) == 0:
            return False, "Instance must contain at least one item."
        cap = instance["bin_capacity"]
        for idx, it in enumerate(instance["items"]):
            if not isinstance(it, dict) or "size" not in it or not is_real_number(it["size"]) or it["size"] <= 0:
                return False, f"Item {idx} has invalid size."
            if it["size"] > cap:
                return False, f"Item {idx} size {it['size']} exceeds total bin capacity {cap}."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return float('inf')
        return float(len(solution))

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        capacity = instance["bin_capacity"]
        items = instance["items"]
        n = len(items)

        if not isinstance(solution, list):
            return False, "Solution must be a list of bins containing item indices.", {"violation": "type_error"}

        packed_indices = set()
        for b_idx, b in enumerate(solution):
            b_wt = sum(items[i]["size"] for i in b if 0 <= i < n)
            if b_wt > capacity:
                return False, f"Bin #{b_idx + 1} overflowed! Weight {b_wt} exceeds capacity {capacity}.", {
                    "overflow_bin": b_idx, "weight": b_wt, "capacity": capacity
                }
            for i in b:
                if i in packed_indices:
                    return False, f"Item {i} packed into multiple bins!", {"duplicate_item": i}
                packed_indices.add(i)

        if len(packed_indices) != n:
            missing = set(range(n)) - packed_indices
            return False, f"Not all items packed! Missing: {list(missing)}", {"missing_items": list(missing)}

        total_size = sum(it["size"] for it in items)
        lower_bound = math.ceil(total_size / capacity)
        return True, None, {
            "bins_used": len(solution),
            "theoretical_lower_bound_L1": lower_bound,
            "overall_utilization_percent": round(total_size / max(1, len(solution) * capacity) * 100, 2)
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        items = instance["items"]
        n = len(items)
        capacity = instance["bin_capacity"]
        sizes = [it["size"] for it in items]
        total_size = sum(sizes)
        mean_size = sum(sizes) / max(1, n)
        var_size = sum((s - mean_size) ** 2 for s in sizes) / max(1, n)
        l1 = math.ceil(total_size / capacity)

        return {
            "num_items": float(n),
            "bin_capacity": float(capacity),
            "mean_item_size": float(mean_size),
            "item_size_variance": float(var_size),
            "lower_bound_L1": float(l1),
            "size_to_capacity_ratio": float(mean_size / capacity)
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "bin_packing_ffd",
                "name": "First Fit Decreasing (11/9 Approximation)",
                "type": "greedy",
                "time_complexity": "O(N log N + N * B)",
                "space_complexity": "O(N)",
                "description": "Sorts items by size descending, then applies First Fit. Proven approximation ratio 11/9."
            },
            {
                "algorithm_id": "bin_packing_bf",
                "name": "Best Fit (Tightest Residual)",
                "type": "greedy",
                "time_complexity": "O(N * B)",
                "space_complexity": "O(N)",
                "description": "Inserts item into bin that leaves the least leftover space."
            },
            {
                "algorithm_id": "bin_packing_ff",
                "name": "First Fit (Constructive)",
                "type": "greedy",
                "time_complexity": "O(N * B)",
                "space_complexity": "O(N)",
                "description": "Inserts item into the first bin with sufficient remaining capacity."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        items = instance["items"]
        capacity = instance["bin_capacity"]
        bins_data = solution or []

        rendered_bins = []
        for b_idx, b in enumerate(bins_data):
            bin_items = []
            cur_weight = 0
            for it_idx in b:
                if it_idx < len(items):
                    it = items[it_idx]
                    cur_weight += it["size"]
                    bin_items.append({
                        "id": it["id"],
                        "size": it["size"],
                        "name": it.get("name", f"Item {it_idx}")
                    })
            rendered_bins.append({
                "bin_id": b_idx,
                "items": bin_items,
                "current_weight": cur_weight,
                "capacity": capacity,
                "utilization": round(cur_weight / max(1, capacity) * 100, 1),
                "is_overflow": cur_weight > capacity
            })

        total_sz = sum(it["size"] for it in items)
        return {
            "type": "bin_packing_2d",
            "capacity": capacity,
            "bins": rendered_bins,
            "lower_bound_L1": math.ceil(total_sz / capacity),
            "step_data": step_data or {}
        }
