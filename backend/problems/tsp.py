import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Tuple
from backend.core.base_problem import ProblemAdapter, is_real_number
from backend.core.base_algorithm import Algorithm, StepResult

def euclidean_dist(c1: Dict[str, float], c2: Dict[str, float]) -> float:
    return math.hypot(c1["x"] - c2["x"], c1["y"] - c2["y"])

def calculate_tour_length(tour: List[int], cities: List[Dict[str, Any]]) -> float:
    if len(tour) < 2:
        return 0.0
    total = 0.0
    n = len(tour)
    for i in range(n):
        c1 = cities[tour[i]]
        c2 = cities[tour[(i + 1) % n]]
        total += euclidean_dist(c1, c2)
    return total

class TSPNearestNeighbor(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "tsp_nn"

    @property
    def name(self) -> str:
        return "Nearest Neighbor (Greedy)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(N^2)"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Constructs tour by repeatedly visiting the closest unvisited city from the current location."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        cities = instance["cities"]
        n = len(cities)
        start_city = int(instance.get("start_city", 0))
        start_time = time.time()

        visited = [False] * n
        tour = [start_city]
        visited[start_city] = True

        for step in range(1, n):
            if stop_check and stop_check():
                break
            current = tour[-1]
            best_dist = float('inf')
            next_city = -1

            for candidate in range(n):
                if not visited[candidate]:
                    d = euclidean_dist(cities[current], cities[candidate])
                    if d < best_dist:
                        best_dist = d
                        next_city = candidate

            visited[next_city] = True
            tour.append(next_city)
            cur_len = calculate_tour_length(tour, cities)
            elapsed = (time.time() - start_time) * 1000.0

            yield StepResult(
                step=step,
                current_solution=list(tour),
                current_objective=round(cur_len, 2),
                best_solution=list(tour),
                best_objective=round(cur_len, 2),
                is_improvement=True,
                is_complete=False,
                is_optimal=False,
                feasibility=True,
                log_message=f"Visited city {cities[next_city].get('name', next_city)} (dist: {best_dist:.1f}). Tour length: {cur_len:.1f}",
                metrics={"unvisited_count": n - len(tour), "last_leg_dist": round(best_dist, 2)},
                state_data={"active_city": next_city, "tour": list(tour)},
                elapsed_ms=elapsed
            )

        final_len = calculate_tour_length(tour, cities)
        final_res = StepResult(
            step=n,
            current_solution=tour,
            current_objective=round(final_len, 2),
            best_solution=tour,
            best_objective=round(final_len, 2),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Nearest Neighbor Tour Complete. Total tour distance: {final_len:.2f}",
            metrics={"total_cities": n, "tour_distance": round(final_len, 2)},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class TSP2Opt(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "tsp_2opt"

    @property
    def name(self) -> str:
        return "2-Opt Local Search (Improvement)"

    @property
    def algorithm_type(self) -> str:
        return "local_search"

    @property
    def time_complexity(self) -> str:
        return "O(N^2) per pass"

    @property
    def space_complexity(self) -> str:
        return "O(N)"

    @property
    def description(self) -> str:
        return "Iteratively uncrosses intersecting edges by reversing segments between pairs (i, j) whenever delta < 0."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        cities = instance["cities"]
        n = len(cities)
        start_time = time.time()

        # Initial tour from nearest neighbor or random permutation
        tour = list(range(n))
        if seed is not None:
            random.seed(seed)
            random.shuffle(tour)

        best_len = calculate_tour_length(tour, cities)
        step = 0
        improved = True

        while improved and step < max_steps:
            improved = False
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec:
                break

            for i in range(1, n - 1):
                for j in range(i + 1, n):
                    step += 1
                    if step > max_steps:
                        break
                    # Pre-check delta distance
                    c_i_prev = cities[tour[i - 1]]
                    c_i = cities[tour[i]]
                    c_j = cities[tour[j]]
                    c_j_next = cities[tour[(j + 1) % n]]

                    d_cur = euclidean_dist(c_i_prev, c_i) + euclidean_dist(c_j, c_j_next)
                    d_new = euclidean_dist(c_i_prev, c_j) + euclidean_dist(c_i, c_j_next)

                    if d_new < d_cur - 1e-6:
                        # 2-opt swap: reverse segment [i:j+1]
                        tour[i:j+1] = reversed(tour[i:j+1])
                        new_len = calculate_tour_length(tour, cities)
                        best_len = new_len
                        improved = True
                        elapsed = (time.time() - start_time) * 1000.0

                        yield StepResult(
                            step=step,
                            current_solution=list(tour),
                            current_objective=round(best_len, 2),
                            best_solution=list(tour),
                            best_objective=round(best_len, 2),
                            is_improvement=True,
                            is_complete=False,
                            is_optimal=False,
                            feasibility=True,
                            log_message=f"2-Opt swap between edges ({i-1},{i}) and ({j},{(j+1)%n}) reduced length by {(d_cur - d_new):.2f}",
                            metrics={"improvement_delta": round(d_cur - d_new, 3), "step": step},
                            state_data={"swapped_segment": [i, j], "tour": list(tour)},
                            elapsed_ms=elapsed
                        )
                        break
                if improved:
                    break

        final_res = StepResult(
            step=step,
            current_solution=tour,
            current_objective=round(best_len, 2),
            best_solution=tour,
            best_objective=round(best_len, 2),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"2-Opt finished at local optimum with distance {best_len:.2f} after {step} edge evaluations.",
            metrics={"final_distance": round(best_len, 2), "total_steps": step},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class TSPHeldKarp(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "tsp_held_karp"

    @property
    def name(self) -> str:
        return "Held-Karp Dynamic Programming (Exact)"

    @property
    def algorithm_type(self) -> str:
        return "exact"

    @property
    def time_complexity(self) -> str:
        return "O(N^2 * 2^N)"

    @property
    def space_complexity(self) -> str:
        return "O(N * 2^N)"

    @property
    def description(self) -> str:
        return "Exact Bellman-Held-Karp dynamic programming using bitmask subsets. Strictly practical for N <= 18."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        cities = instance["cities"]
        n = len(cities)
        start_time = time.time()

        if n <= 1:
            tour = [0] if n == 1 else []
            final_res = StepResult(
                step=1 if n == 1 else 0,
                current_solution=tour,
                current_objective=0.0,
                best_solution=tour,
                best_objective=0.0,
                is_improvement=True,
                is_complete=True,
                is_optimal=True,
                feasibility=True,
                log_message=f"Held-Karp: Tour of {n} city has distance 0.0.",
                metrics={"optimal_distance": 0.0, "states_explored": n},
                state_data={"tour": tour},
                elapsed_ms=(time.time() - start_time) * 1000.0
            )
            yield final_res
            return final_res

        if n > 18:
            # Safe guard against OOM / infinite loop
            raise ValueError(f"Held-Karp exact DP requires N <= 18 (current N={n}) to prevent exponential state explosion.")

        # Distance matrix
        dist = [[euclidean_dist(cities[i], cities[j]) for j in range(n)] for i in range(n)]

        # memo[mask][u] = min distance visiting subset 'mask' ending at 'u'
        memo: Dict[Tuple[int, int], Tuple[float, int]] = {}

        # Base cases: start at city 0
        for i in range(1, n):
            memo[(1 << i, i)] = (dist[0][i], 0)

        step = 0
        total_subsets = 1 << n

        for subset_size in range(2, n):
            if stop_check and stop_check():
                break
            for mask in range(1, total_subsets):
                if bin(mask).count('1') != subset_size or (mask & 1):
                    continue
                for u in range(1, n):
                    if not (mask & (1 << u)):
                        continue
                    prev_mask = mask ^ (1 << u)
                    best_cost = float('inf')
                    parent = -1
                    for v in range(1, n):
                        if (prev_mask & (1 << v)) and (prev_mask, v) in memo:
                            cost = memo[(prev_mask, v)][0] + dist[v][u]
                            if cost < best_cost:
                                best_cost = cost
                                parent = v
                    if parent != -1:
                        memo[(mask, u)] = (best_cost, parent)
                        step += 1

            if step % 20 == 0:
                elapsed = (time.time() - start_time) * 1000.0
                yield StepResult(
                    step=step,
                    current_solution=[0],
                    current_objective=0.0,
                    best_solution=[0],
                    best_objective=0.0,
                    is_improvement=False,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=True,
                    log_message=f"Held-Karp solved subproblems of size {subset_size}/{n}. Computed {len(memo)} DP states.",
                    metrics={"subsets_computed": len(memo), "current_subset_size": subset_size},
                    elapsed_ms=elapsed
                )

        # Complete tour back to city 0
        full_mask = ((1 << n) - 1) ^ 1
        opt_cost = float('inf')
        last_city = -1
        for u in range(1, n):
            if (full_mask, u) in memo:
                cost = memo[(full_mask, u)][0] + dist[u][0]
                if cost < opt_cost:
                    opt_cost = cost
                    last_city = u

        # Reconstruct tour
        curr_mask = full_mask
        curr_node = last_city
        tour = [0]
        nodes_rev = []
        while curr_node != 0:
            nodes_rev.append(curr_node)
            prev_node = memo[(curr_mask, curr_node)][1]
            curr_mask = curr_mask ^ (1 << curr_node)
            curr_node = prev_node
        nodes_rev.reverse()
        tour.extend(nodes_rev)

        # Yield progressive optimal leg reconstruction so step-by-step replay animates the route graph
        for k in range(2, len(tour) + 1):
            sub_tour = tour[:k]
            sub_len = calculate_tour_length(sub_tour, cities) if k < len(tour) else opt_cost
            yield StepResult(
                step=max(1, k - 1),
                current_solution=sub_tour,
                current_objective=round(sub_len, 2),
                best_solution=sub_tour,
                best_objective=round(sub_len, 2),
                is_improvement=True,
                is_complete=(k == len(tour)),
                is_optimal=(k == len(tour)),
                feasibility=True,
                log_message=f"Held-Karp Leg {k - 1}/{len(tour) - 1}: Connected {cities[sub_tour[-2]].get('name', sub_tour[-2])} -> {cities[sub_tour[-1]].get('name', sub_tour[-1])} (dist: {sub_len:.2f})",
                metrics={"cities_connected": k, "tour_distance": round(sub_len, 2)},
                state_data={"tour": sub_tour},
                elapsed_ms=(time.time() - start_time) * 1000.0,
            )

        final_res = StepResult(
            step=step,
            current_solution=tour,
            current_objective=round(opt_cost, 2),
            best_solution=tour,
            best_objective=round(opt_cost, 2),
            is_improvement=True,
            is_complete=True,
            is_optimal=True,
            feasibility=True,
            log_message=f"Held-Karp Exact DP Solved: Optimal tour distance {opt_cost:.2f} proven across {len(memo)} bitmask states.",
            metrics={"optimal_distance": round(opt_cost, 2), "states_explored": len(memo)},
            state_data={"tour": tour},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class TSPAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "tsp"

    @property
    def name(self) -> str:
        return "Traveling Salesperson Problem"

    @property
    def category(self) -> str:
        return "Graph Traversal & NP-Hard Combinatorial Optimization"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Strongly NP-Complete)"

    @property
    def description(self) -> str:
        return "Find a minimum-length Hamiltonian cycle visiting each city exactly once and returning to the starting point."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Interactive city canvas coordinate editor (click to add/drag cities)",
            "Coordinate presets: Clustered, Circular, Grid, and Uniform random layouts",
            "Configurable start city selector",
            "Real-time route animation with animated trajectory paths",
            "Selective 3D spatial terrain elevation view with camera controls",
            "Live tour length and edge weight metric tracker",
            "Held-Karp exact DP solver for small instances (N <= 18)",
            "2-Opt local search with animated edge uncrossing",
            "Nearest Neighbor fast constructive baseline comparator",
            "Permutation feasibility validation (Hamiltonian cycle check)",
            "Adaptive selection based on city count, aspect ratio, and clustering",
            "Tour and benchmark results export in JSON and CSV"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "cities": [
                {"id": 0, "name": "San Francisco", "x": 60, "y": 140},
                {"id": 1, "name": "Seattle", "x": 90, "y": 60},
                {"id": 2, "name": "Denver", "x": 220, "y": 150},
                {"id": 3, "name": "Chicago", "x": 340, "y": 120},
                {"id": 4, "name": "New York", "x": 440, "y": 110},
                {"id": 5, "name": "Atlanta", "x": 380, "y": 240},
                {"id": 6, "name": "Austin", "x": 250, "y": 270},
                {"id": 7, "name": "Los Angeles", "x": 70, "y": 220},
            ],
            "start_city": 0
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_cities = int(params.get("num_cities", 12))
        layout = params.get("layout", "uniform")  # uniform, circular, clustered
        width = int(params.get("width", 500))
        height = int(params.get("height", 350))

        cities = []
        if layout == "circular":
            cx, cy = width / 2, height / 2
            r = min(width, height) * 0.38
            for i in range(num_cities):
                theta = (2 * math.pi * i) / num_cities + random.uniform(-0.1, 0.1)
                x = cx + r * math.cos(theta)
                y = cy + r * math.sin(theta)
                cities.append({"id": i, "name": f"City {i+1}", "x": round(x, 1), "y": round(y, 1)})
        elif layout == "clustered":
            k = max(2, num_cities // 4)
            cluster_centers = [(random.randint(80, width - 80), random.randint(60, height - 60)) for _ in range(k)]
            for i in range(num_cities):
                cc = cluster_centers[i % k]
                x = max(20, min(width - 20, cc[0] + random.gauss(0, 35)))
                y = max(20, min(height - 20, cc[1] + random.gauss(0, 35)))
                cities.append({"id": i, "name": f"City {i+1}", "x": round(x, 1), "y": round(y, 1)})
        else:
            for i in range(num_cities):
                x = random.randint(30, width - 30)
                y = random.randint(30, height - 30)
                cities.append({"id": i, "name": f"City {i+1}", "x": round(x, 1), "y": round(y, 1)})

        return {"cities": cities, "start_city": 0}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if not isinstance(instance, dict):
            return False, "Instance must be a JSON object."
        if "cities" not in instance or not isinstance(instance["cities"], list) or len(instance["cities"]) < 1:
            return False, "TSP requires at least 1 city."
        for idx, c in enumerate(instance["cities"]):
            if not isinstance(c, dict) or not is_real_number(c.get("x")) or not is_real_number(c.get("y")):
                return False, f"City at index {idx} lacks valid finite x or y coordinates."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return 0.0
        return round(calculate_tour_length(solution, instance["cities"]), 2)

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        cities = instance["cities"]
        n = len(cities)
        if not isinstance(solution, list) or len(solution) != n:
            return False, f"Solution tour length {len(solution) if isinstance(solution, list) else 0} must match city count {n}", {"violation": "length_mismatch"}

        if sorted(solution) != list(range(n)):
            missing = set(range(n)) - set(solution)
            return False, f"Tour is not a valid permutation of all {n} cities. Missing: {list(missing)}", {"missing_cities": list(missing)}

        tour_len = calculate_tour_length(solution, cities)
        return True, None, {
            "is_valid_hamiltonian_cycle": True,
            "tour_length": round(tour_len, 2),
            "city_count": n
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        cities = instance["cities"]
        n = len(cities)
        xs = [c["x"] for c in cities]
        ys = [c["y"] for c in cities]
        w = max(xs) - min(xs) if xs else 1
        h = max(ys) - min(ys) if ys else 1

        # Nearest neighbor dispersion ratio
        min_dists = []
        if n > 1:
            for i in range(n):
                d = min(euclidean_dist(cities[i], cities[j]) for j in range(n) if i != j)
                min_dists.append(d)
        else:
            min_dists = [0.0]

        avg_nn_dist = float(sum(min_dists) / max(1, n))
        return {
            "num_cities": float(n),
            "bounding_aspect_ratio": float(w / max(1, h)),
            "avg_nn_distance": avg_nn_dist,
            "area": float(w * h),
            "density": float(n / max(1, w * h)) * 1000.0
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "tsp_held_karp",
                "name": "Held-Karp Dynamic Programming (Exact)",
                "type": "exact",
                "time_complexity": "O(N^2 * 2^N)",
                "space_complexity": "O(N * 2^N)",
                "description": "Exact Bellman-Held-Karp bitmask dynamic programming. Finds proven optimal tour for N <= 18."
            },
            {
                "algorithm_id": "tsp_2opt",
                "name": "2-Opt Local Search (Improvement)",
                "type": "local_search",
                "time_complexity": "O(N^2) per pass",
                "space_complexity": "O(N)",
                "description": "Iteratively reverses sub-tours to eliminate crossing edges until reaching a 2-optimal cycle."
            },
            {
                "algorithm_id": "tsp_nn",
                "name": "Nearest Neighbor (Greedy)",
                "type": "greedy",
                "time_complexity": "O(N^2)",
                "space_complexity": "O(N)",
                "description": "Constructive heuristic connecting the closest unvisited city at each step."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        cities = instance["cities"]
        tour = solution or list(range(len(cities)))
        return {
            "type": "tsp_2d",
            "cities": cities,
            "tour": tour,
            "tour_length": round(calculate_tour_length(tour, cities), 2),
            "start_city": instance.get("start_city", 0),
            "step_data": step_data or {}
        }
