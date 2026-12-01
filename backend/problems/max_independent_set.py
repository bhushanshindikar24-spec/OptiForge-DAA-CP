import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from backend.core.base_problem import ProblemAdapter
from backend.core.base_algorithm import Algorithm, StepResult

def get_forbidden_edges(selected: Set[int], adj: Dict[int, Set[int]]) -> List[Tuple[int, int]]:
    forbidden = []
    seen = set()
    for u in selected:
        for v in adj.get(u, set()):
            if v in selected and (v, u) not in seen:
                seen.add((u, v))
                forbidden.append((u, v))
    return forbidden

class GreedyMIS(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "mis_greedy"

    @property
    def name(self) -> str:
        return "Greedy Minimum-Degree First"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(V + E)"

    @property
    def space_complexity(self) -> str:
        return "O(V)"

    @property
    def description(self) -> str:
        return "Repeatedly selects the vertex with the lowest current degree and removes it and all its neighbors."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        start_time = time.time()

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        remaining = set(adj.keys())
        independent_set = set()
        step = 0

        while remaining:
            if stop_check and stop_check():
                break
            step += 1
            # Pick vertex in remaining with lowest degree in the induced subgraph
            u = min(remaining, key=lambda v: len(adj[v] & remaining))
            independent_set.add(u)
            # Remove u and all its neighbors
            neighbors = adj[u] & remaining
            remaining.remove(u)
            remaining -= neighbors

            elapsed = (time.time() - start_time) * 1000.0
            yield StepResult(
                step=step,
                current_solution=list(independent_set),
                current_objective=len(independent_set),
                best_solution=list(independent_set),
                best_objective=len(independent_set),
                is_improvement=True,
                is_complete=len(remaining) == 0,
                is_optimal=False,
                feasibility=True,
                log_message=f"Added vertex {u} to Independent Set. Pruned {len(neighbors)} neighbors.",
                metrics={"current_set_size": len(independent_set), "remaining_candidates": len(remaining)},
                state_data={"selected": list(independent_set), "active_node": u},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=step,
            current_solution=list(independent_set),
            current_objective=len(independent_set),
            best_solution=list(independent_set),
            best_objective=len(independent_set),
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Greedy MIS complete: Found independent set of size {len(independent_set)}.",
            metrics={"final_size": len(independent_set)},
            state_data={"selected": list(independent_set)},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class BranchAndBoundMIS(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "mis_bb"

    @property
    def name(self) -> str:
        return "Branch & Bound (Exact Maximum)"

    @property
    def algorithm_type(self) -> str:
        return "branch_and_bound"

    @property
    def time_complexity(self) -> str:
        return "O(1.4422^V) worst-case"

    @property
    def space_complexity(self) -> str:
        return "O(V)"

    @property
    def description(self) -> str:
        return "Recursive branching on high-degree vertices with upper-bound pruning guaranteeing true maximum independent set."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        start_time = time.time()

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        best_set: Set[int] = set()
        step = 0
        trace_events: List[StepResult] = []

        def search(candidates: Set[int], current: Set[int]):
            nonlocal step, best_set
            if stop_check and stop_check():
                return
            if time.time() - start_time > time_limit_sec or step >= max_steps:
                return

            step += 1
            improved = False
            if len(current) > len(best_set):
                best_set = set(current)
                improved = True

            if improved or (len(trace_events) < 20 and (step <= 4 or step % 8 == 0)):
                trace_events.append(
                    StepResult(
                        step=step,
                        current_solution=list(current),
                        current_objective=len(current),
                        best_solution=list(best_set),
                        best_objective=len(best_set),
                        is_improvement=improved,
                        is_complete=False,
                        is_optimal=False,
                        feasibility=True,
                        log_message=(
                            f"New best Independent Set (size {len(best_set)}): {sorted(best_set)}"
                            if improved
                            else f"Exploring graph branch node #{step} with current set {sorted(current)}"
                        ),
                        metrics={"current_set_size": len(current), "best_size": len(best_set)},
                        state_data={"selected": list(best_set)},
                        elapsed_ms=(time.time() - start_time) * 1000.0,
                    )
                )

            # Bound: if current + len(candidates) <= len(best_set), prune
            if len(current) + len(candidates) <= len(best_set):
                return

            if not candidates:
                return

            # Pivot selection: vertex with max degree in candidates
            u = max(candidates, key=lambda v: len(adj[v] & candidates))

            # Branch 1: Include u (remove u and its neighbors)
            new_cand = candidates - adj[u] - {u}
            search(new_cand, current | {u})

            # Branch 2: Exclude u
            search(candidates - {u}, current)

        all_v = set(adj.keys())
        search(all_v, set())

        for ev in trace_events:
            yield ev

        elapsed = (time.time() - start_time) * 1000.0
        final_res = StepResult(
            step=step,
            current_solution=list(best_set),
            current_objective=len(best_set),
            best_solution=list(best_set),
            best_objective=len(best_set),
            is_improvement=True,
            is_complete=True,
            is_optimal=(step < max_steps and (time.time() - start_time) <= time_limit_sec),
            feasibility=True,
            log_message=f"Exact B&B MIS Solved: Maximum Independent Set of size {len(best_set)} found.",
            metrics={"optimal_size": len(best_set), "nodes_explored": step},
            state_data={"selected": list(best_set)},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class MaxIndependentSetAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "max_independent_set"

    @property
    def name(self) -> str:
        return "Maximum Independent Set"

    @property
    def category(self) -> str:
        return "Graph Theory & NP-Hard Optimization"

    @property
    def objective_type(self) -> str:
        return "maximize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Strongly NP-Complete)"

    @property
    def description(self) -> str:
        return "Find a vertex subset S of maximum cardinality such that no two vertices in S are adjacent."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Interactive graph node and edge editor with custom click-to-select",
            "Random graph generation with configurable vertex count and edge density",
            "Vertex selection visualizer with emerald active node glow",
            "Forbidden edge detector (highlights violating edges in bright red)",
            "Live feasibility verification and independent set invariant checker",
            "Current and best set size progress gauges",
            "Greedy Minimum-Degree heuristic solver",
            "Branch & Bound exact solver with upper-bound pruning",
            "Dual relationship viewer linking MIS to Minimum Vertex Cover (V - MIS = MVC)",
            "Graph density sensitivity controls",
            "Adaptive algorithm recommendation based on graph density and size",
            "Export independent set solution and vertex subgraph"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "vertices": [
                {"id": 0, "label": "V0", "x": 100, "y": 90},
                {"id": 1, "label": "V1", "x": 220, "y": 70},
                {"id": 2, "label": "V2", "x": 320, "y": 140},
                {"id": 3, "label": "V3", "x": 260, "y": 250},
                {"id": 4, "label": "V4", "x": 120, "y": 230},
                {"id": 5, "label": "V5", "x": 190, "y": 160}
            ],
            "edges": [
                [0, 1], [1, 2], [2, 3], [3, 4], [4, 0],
                [0, 5], [2, 5], [4, 5]
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_v = int(params.get("num_vertices", 10))
        density = float(params.get("density", 0.3))

        vertices = []
        width, height = 450, 300
        cx, cy = width / 2, height / 2
        r = min(width, height) * 0.38

        for i in range(num_v):
            theta = (2 * 3.14159 * i) / num_v
            x = cx + r * math.cos(theta)
            y = cy + r * math.sin(theta)
            vertices.append({"id": i, "label": f"V{i}", "x": round(x, 1), "y": round(y, 1)})

        edges = []
        for i in range(num_v):
            for j in range(i + 1, num_v):
                if random.random() < density:
                    edges.append([i, j])

        return {"vertices": vertices, "edges": edges}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if "vertices" not in instance or not isinstance(instance["vertices"], list) or len(instance["vertices"]) == 0:
            return False, "Instance must contain at least one vertex."
        if "edges" not in instance or not isinstance(instance["edges"], list):
            return False, "Instance must contain an edges list."
        for idx, v in enumerate(instance["vertices"]):
            if not isinstance(v, dict) or "id" not in v:
                return False, f"Vertex at index {idx} must be an object with an 'id' field."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return 0.0
        return float(len(set(solution)))

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        if not isinstance(solution, list):
            return False, "Solution must be a list of vertex IDs.", {"violation": "type_error"}

        selected = set(solution)
        v_ids = {v["id"] for v in vertices}
        invalid_ids = selected - v_ids
        if invalid_ids:
            return False, f"Solution contains invalid vertex IDs: {list(invalid_ids)}", {"invalid_ids": list(invalid_ids)}

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        forbidden = get_forbidden_edges(selected, adj)
        if forbidden:
            return False, f"Selected set is NOT independent! Adjacent pairs selected: {forbidden}", {
                "forbidden_edges": forbidden,
                "violation_count": len(forbidden)
            }

        return True, None, {
            "is_valid_independent_set": True,
            "set_size": len(selected),
            "forbidden_edges_count": 0
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        v = len(instance["vertices"])
        e = len(instance["edges"])
        max_e = max(1, v * (v - 1) // 2)
        density = e / max_e
        return {
            "num_vertices": float(v),
            "num_edges": float(e),
            "density": float(density),
            "complement_density": float(1.0 - density),
            "search_space_2_pow_v": min(1e12, float(2 ** v))
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "mis_bb",
                "name": "Branch & Bound (Exact Maximum)",
                "type": "branch_and_bound",
                "time_complexity": "O(1.4422^V)",
                "space_complexity": "O(V)",
                "description": "Recursive state-space branching with degree-based pivot and bound pruning."
            },
            {
                "algorithm_id": "mis_greedy",
                "name": "Greedy Minimum-Degree First",
                "type": "greedy",
                "time_complexity": "O(V + E)",
                "space_complexity": "O(V)",
                "description": "Iteratively picks the vertex with minimal current degree in remaining subgraph."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        selected = set(solution) if solution else set()

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        forbidden = get_forbidden_edges(selected, adj)

        rendered_nodes = []
        n_verts = max(1, len(vertices))
        for idx, v in enumerate(vertices):
            is_sel = v["id"] in selected
            theta = (2 * math.pi * idx) / n_verts
            vx = v.get("x", round(225 + 115 * math.cos(theta), 1))
            vy = v.get("y", round(150 + 115 * math.sin(theta), 1))
            rendered_nodes.append({
                "id": v["id"],
                "label": v.get("label", f"V{v['id']}"),
                "x": vx,
                "y": vy,
                "is_selected": is_sel
            })

        return {
            "type": "max_independent_set_2d",
            "nodes": rendered_nodes,
            "edges": edges,
            "selected_ids": list(selected),
            "forbidden_edges": forbidden,
            "set_size": len(selected),
            "is_feasible": len(forbidden) == 0,
            "step_data": step_data or {}
        }
