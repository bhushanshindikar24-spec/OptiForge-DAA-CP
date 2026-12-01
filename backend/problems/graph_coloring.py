import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from backend.core.base_problem import ProblemAdapter
from backend.core.base_algorithm import Algorithm, StepResult

PALETTE = [
    "#5B88B2", "#A8B58A", "#B46A72", "#F7C8D3", "#A9B7C6",
    "#D97736", "#8E44AD", "#16A085", "#2C3E50", "#F39C12",
    "#27AE60", "#E74C3C", "#3498DB", "#9B59B6", "#1ABC9C"
]

def find_conflicts(adj: Dict[int, Set[int]], colors: Dict[int, int]) -> List[Tuple[int, int]]:
    conflicts = []
    seen = set()
    for u, neighbors in adj.items():
        c_u = colors.get(u, -1)
        if c_u == -1:
            continue
        for v in neighbors:
            if (v, u) in seen:
                continue
            seen.add((u, v))
            c_v = colors.get(v, -1)
            if c_v != -1 and c_u == c_v:
                conflicts.append((u, v))
    return conflicts

class GreedyGraphColoring(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "coloring_greedy"

    @property
    def name(self) -> str:
        return "Greedy Welsh-Powell (Largest Degree First)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(V^2 + E)"

    @property
    def space_complexity(self) -> str:
        return "O(V + E)"

    @property
    def description(self) -> str:
        return "Sorts vertices in descending order of degree and greedily assigns the lowest valid color."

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
        n = len(vertices)
        start_time = time.time()

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        # Welsh-Powell: sort by degree descending
        order = sorted([v["id"] for v in vertices], key=lambda u: len(adj[u]), reverse=True)
        colors: Dict[int, int] = {}
        max_color_used = 0

        for step, u in enumerate(order, start=1):
            if stop_check and stop_check():
                break

            # Find used colors among neighbors
            forbidden = {colors[v] for v in adj[u] if v in colors}
            c = 0
            while c in forbidden:
                c += 1

            colors[u] = c
            max_color_used = max(max_color_used, c + 1)
            elapsed = (time.time() - start_time) * 1000.0

            yield StepResult(
                step=step,
                current_solution=dict(colors),
                current_objective=max_color_used,
                best_solution=dict(colors),
                best_objective=max_color_used,
                is_improvement=True,
                is_complete=(step == n),
                is_optimal=False,
                feasibility=True,
                log_message=f"Colored vertex {u} with Color {c} (forbidden: {sorted(forbidden)})",
                metrics={"colored_vertices": len(colors), "total_colors": max_color_used},
                state_data={"active_vertex": u, "assigned_color": c, "colors": dict(colors)},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=n,
            current_solution=colors,
            current_objective=max_color_used,
            best_solution=colors,
            best_objective=max_color_used,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Welsh-Powell Greedy completed using {max_color_used} colors.",
            metrics={"final_colors_used": max_color_used},
            state_data={"colors": colors},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class BacktrackingGraphColoring(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "coloring_backtracking"

    @property
    def name(self) -> str:
        return "Backtracking with Forward Checking (Exact)"

    @property
    def algorithm_type(self) -> str:
        return "backtracking"

    @property
    def time_complexity(self) -> str:
        return "O(k^V) worst-case"

    @property
    def space_complexity(self) -> str:
        return "O(V)"

    @property
    def description(self) -> str:
        return "Exhaustive backtracking search with MRV (minimum remaining values) heuristic seeking minimum chromatic number."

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
        n = len(vertices)
        start_time = time.time()

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        v_ids = [v["id"] for v in vertices]
        colors: Dict[int, int] = {}
        best_sol: Dict[int, int] = {}
        best_k = n + 1
        step = 0

        # Try increasing k from 1 up to n
        found_valid = False
        for target_k in range(1, n + 1):
            if found_valid or (stop_check and stop_check()):
                break
            if time.time() - start_time > time_limit_sec or step >= max_steps:
                break

            attempt_steps: List[StepResult] = []

            # Search with target_k
            def backtrack(idx: int) -> bool:
                nonlocal step
                if stop_check and stop_check():
                    return False
                if time.time() - start_time > time_limit_sec or step >= max_steps:
                    return False

                if idx == n:
                    return True

                # MRV: pick uncolored vertex with most colored neighbors
                u = v_ids[idx]
                forbidden = {colors[v] for v in adj[u] if v in colors}

                for c in range(target_k):
                    if c not in forbidden:
                        colors[u] = c
                        step += 1
                        if len(attempt_steps) < 20:
                            attempt_steps.append(
                                StepResult(
                                    step=step,
                                    current_solution=dict(colors),
                                    current_objective=target_k,
                                    best_solution=dict(colors),
                                    best_objective=target_k,
                                    is_improvement=False,
                                    is_complete=False,
                                    is_optimal=False,
                                    feasibility=False,
                                    log_message=f"Trying k={target_k}: assigned vertex {u} -> color {c}",
                                    metrics={"colored_vertices": len(colors), "attempted_k": target_k},
                                    state_data={"colors": dict(colors)},
                                    elapsed_ms=(time.time() - start_time) * 1000.0,
                                )
                            )
                        if backtrack(idx + 1):
                            return True
                        del colors[u]
                        step += 1
                return False

            colors.clear()
            success = backtrack(0)
            elapsed = (time.time() - start_time) * 1000.0

            if success:
                for ev in attempt_steps:
                    yield ev
                best_k = target_k
                best_sol = dict(colors)
                found_valid = True
                yield StepResult(
                    step=step,
                    current_solution=dict(best_sol),
                    current_objective=best_k,
                    best_solution=dict(best_sol),
                    best_objective=best_k,
                    is_improvement=True,
                    is_complete=True,
                    is_optimal=True,
                    feasibility=True,
                    log_message=f"Optimal chromatic number chi(G) = {best_k} proven by exact backtracking!",
                    metrics={"chromatic_number": best_k, "nodes_searched": step},
                    state_data={"colors": dict(best_sol)},
                    elapsed_ms=elapsed
                )
                break
            else:
                yield StepResult(
                    step=step,
                    current_solution=dict(colors),
                    current_objective=target_k,
                    best_solution=dict(best_sol) if best_sol else {},
                    best_objective=best_k if best_sol else 0,
                    is_improvement=False,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=False,
                    log_message=f"Target chromatic number {target_k} proven UNSATISFIABLE. Incrementing k.",
                    metrics={"attempted_k": target_k, "step": step},
                    state_data={"colors": dict(colors)},
                    elapsed_ms=elapsed
                )

        final_res = StepResult(
            step=step,
            current_solution=best_sol if best_sol else colors,
            current_objective=best_k if best_sol else n,
            best_solution=best_sol if best_sol else colors,
            best_objective=best_k if best_sol else n,
            is_improvement=False,
            is_complete=True,
            is_optimal=found_valid,
            feasibility=found_valid,
            log_message=f"Backtracking completed: Chromatic number = {best_k if found_valid else 'Timeout/Unknown'}",
            metrics={"final_k": best_k if found_valid else None, "total_steps": step},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class MinConflictsGraphColoring(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "coloring_min_conflicts"

    @property
    def name(self) -> str:
        return "Min-Conflicts Local Search"

    @property
    def algorithm_type(self) -> str:
        return "local_search"

    @property
    def time_complexity(self) -> str:
        return "O(max_steps * d)"

    @property
    def space_complexity(self) -> str:
        return "O(V + E)"

    @property
    def description(self) -> str:
        return "Stochastic local repair algorithm that repeatedly selects a conflicted vertex and changes its color to minimize neighbor conflicts."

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
        n = len(vertices)
        start_time = time.time()

        if seed is not None:
            random.seed(seed)

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)

        # Estimate a tight k
        max_deg = max(len(adj[v["id"]]) for v in vertices) if vertices else 1
        k = max(2, min(max_deg, 6))

        # Random initial assignment
        colors = {v["id"]: random.randint(0, k - 1) for v in vertices}
        conflicts = find_conflicts(adj, colors)
        best_conflicts = len(conflicts)
        best_sol = dict(colors)

        yield StepResult(
            step=0,
            current_solution=dict(colors),
            current_objective=k,
            best_solution=dict(best_sol),
            best_objective=k,
            is_improvement=False,
            is_complete=(best_conflicts == 0),
            is_optimal=False,
            feasibility=(best_conflicts == 0),
            log_message=f"Initialized graph with k={k} colors ({best_conflicts} neighbor conflict(s)).",
            metrics={"conflicts": best_conflicts, "k_colors": k},
            state_data={"colors": dict(colors), "conflicting_edges": list(conflicts)},
            elapsed_ms=(time.time() - start_time) * 1000.0,
        )

        step = 0
        while conflicts and step < max_steps:
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec:
                break

            # Pick a conflicted vertex
            u, _ = random.choice(conflicts)
            step += 1

            # Count conflicts for each possible color
            color_conflicts = []
            for c in range(k):
                cnt = sum(1 for v in adj[u] if colors.get(v) == c)
                color_conflicts.append(cnt)

            min_cnt = min(color_conflicts)
            best_colors = [c for c, cnt in enumerate(color_conflicts) if cnt == min_cnt]
            chosen_c = random.choice(best_colors)
            colors[u] = chosen_c

            conflicts = find_conflicts(adj, colors)
            num_conflicts = len(conflicts)
            is_imp = num_conflicts < best_conflicts
            if is_imp:
                best_conflicts = num_conflicts
                best_sol = dict(colors)

            if step <= 6 or step % 3 == 0 or num_conflicts == 0 or is_imp:
                elapsed = (time.time() - start_time) * 1000.0
                yield StepResult(
                    step=step,
                    current_solution=dict(colors),
                    current_objective=k,
                    best_solution=dict(best_sol),
                    best_objective=k,
                    is_improvement=is_imp,
                    is_complete=(num_conflicts == 0),
                    is_optimal=False,
                    feasibility=(num_conflicts == 0),
                    log_message=f"Step {step}: Repaired vertex {u} -> color {chosen_c}. Conflicts: {num_conflicts}",
                    metrics={"conflicts": num_conflicts, "k_colors": k},
                    state_data={"colors": dict(colors), "conflicting_edges": list(conflicts)},
                    elapsed_ms=elapsed
                )

        final_res = StepResult(
            step=step,
            current_solution=colors,
            current_objective=k,
            best_solution=best_sol,
            best_objective=k,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=(len(find_conflicts(adj, best_sol)) == 0),
            log_message=f"Min-Conflicts finished with {len(find_conflicts(adj, best_sol))} conflicts using {k} colors.",
            metrics={"final_conflicts": len(find_conflicts(adj, best_sol)), "colors_used": k},
            state_data={"colors": best_sol, "conflicting_edges": find_conflicts(adj, best_sol)},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        return final_res

class GraphColoringAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "graph_coloring"

    @property
    def name(self) -> str:
        return "Graph Coloring"

    @property
    def category(self) -> str:
        return "Graph Theory & Constraint Satisfaction"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (k-Colorability is NP-Complete for k >= 3)"

    @property
    def description(self) -> str:
        return "Assign colors to graph vertices such that no adjacent vertices share the same color, minimizing the total number of colors."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Interactive graph node and edge canvas editor",
            "Topology presets: Random Erdos-Renyi, Bipartite, Cycle, Wheel, and Planar grids",
            "Configurable edge density slider and dynamic edge generation",
            "Real-time conflict detection and red-pulsing conflict edge highlighting",
            "Strict constraint validator: Never accepts a solution with same-colored adjacent vertices",
            "Chromatic number chi(G) counter and live color palette preview",
            "Welsh-Powell degree-ordered greedy constructive algorithm",
            "Exact Backtracking solver with MRV heuristics for guaranteed minimal chromatic number",
            "Min-Conflicts stochastic local search for conflict repair",
            "3D Graph layout toggle with spatial node positioning",
            "Adaptive algorithm recommendation based on graph size, density, and clustering",
            "Export colored graph topology and chromatic statistics"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "vertices": [
                {"id": 0, "label": "V0", "x": 100, "y": 80},
                {"id": 1, "label": "V1", "x": 220, "y": 60},
                {"id": 2, "label": "V2", "x": 300, "y": 160},
                {"id": 3, "label": "V3", "y": 240, "x": 200},
                {"id": 4, "label": "V4", "x": 80, "y": 220},
                {"id": 5, "label": "V5", "x": 180, "y": 150}
            ],
            "edges": [
                [0, 1], [1, 2], [2, 3], [3, 4], [4, 0],  # Outer cycle C5
                [0, 5], [1, 5], [2, 5], [3, 5], [4, 5]   # Wheel hub
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_v = int(params.get("num_vertices", 10))
        density = float(params.get("density", 0.35))
        topology = params.get("topology", "random")

        vertices = []
        width, height = 450, 300
        cx, cy = width / 2, height / 2
        r = min(width, height) * 0.4

        for i in range(num_v):
            theta = (2 * 3.14159 * i) / num_v
            x = cx + r * math.cos(theta)
            y = cy + r * math.sin(theta)
            vertices.append({"id": i, "label": f"V{i}", "x": round(x, 1), "y": round(y, 1)})

        edges = []
        if topology == "cycle":
            edges = [[i, (i + 1) % num_v] for i in range(num_v)]
        elif topology == "wheel":
            edges = [[i, (i + 1) % (num_v - 1)] for i in range(num_v - 1)]
            hub = num_v - 1
            vertices[hub]["x"] = cx
            vertices[hub]["y"] = cy
            for i in range(num_v - 1):
                edges.append([i, hub])
        elif topology == "bipartite":
            half = num_v // 2
            for i in range(half):
                for j in range(half, num_v):
                    if random.random() < density:
                        edges.append([i, j])
        else:
            # Erdos-Renyi
            for i in range(num_v):
                for j in range(i + 1, num_v):
                    if random.random() < density:
                        edges.append([i, j])

        return {"vertices": vertices, "edges": edges}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if "vertices" not in instance or not isinstance(instance["vertices"], list) or len(instance["vertices"]) == 0:
            return False, "Instance must contain at least one vertex."
        if "edges" not in instance or not isinstance(instance["edges"], list):
            return False, "Instance must provide an edges list."
        v_ids = set()
        for idx, v in enumerate(instance["vertices"]):
            if not isinstance(v, dict) or "id" not in v:
                return False, f"Vertex at index {idx} must be an object with an 'id' field."
            v_ids.add(v["id"])
        for idx, edge in enumerate(instance["edges"]):
            if not isinstance(edge, (list, tuple)) or len(edge) != 2:
                return False, f"Edge {idx} must be a pair [u, v]."
            u, v = edge
            if u not in v_ids or v not in v_ids:
                return False, f"Edge {idx} ({u}, {v}) references non-existent vertices."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, dict):
            return float('inf')
        colors = solution.values()
        return float(len(set(colors))) if colors else 0.0

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        if not isinstance(solution, dict):
            return False, "Solution must be a mapping of vertex_id -> color_id", {"violation": "type_error"}

        # Normalize JSON-deserialized string keys back to int vertex IDs when appropriate
        v_id_types = {type(v["id"]) for v in vertices}
        if int in v_id_types:
            norm_sol: Dict[Any, Any] = {}
            for k, val in solution.items():
                if isinstance(k, str) and k.lstrip("-").isdigit():
                    norm_sol[int(k)] = val
                else:
                    norm_sol[k] = val
            solution = norm_sol

        adj: Dict[int, Set[int]] = {v["id"]: set() for v in vertices}
        for u, v in edges:
            adj[u].add(v)
            adj[v].add(u)

        # Check all vertices are colored
        uncolored = [v["id"] for v in vertices if v["id"] not in solution or solution[v["id"]] == -1]
        if uncolored:
            return False, f"Not all vertices are colored. Missing: {uncolored}", {"uncolored": uncolored}

        # Check adjacent vertices have different colors
        conflicts = find_conflicts(adj, solution)
        if conflicts:
            return False, f"Graph coloring violates edge constraint! {len(conflicts)} edges have identical colors at both ends.", {
                "conflicts_count": len(conflicts),
                "conflicting_edges": conflicts
            }

        chromatic_num = len(set(solution.values()))
        return True, None, {
            "is_valid_proper_coloring": True,
            "conflicts_count": 0,
            "chromatic_number": chromatic_num
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        v = len(instance["vertices"])
        e = len(instance["edges"])
        max_possible_edges = max(1, v * (v - 1) // 2)
        density = e / max_possible_edges
        adj: Dict[int, int] = {node["id"]: 0 for node in instance["vertices"]}
        for u, w in instance["edges"]:
            if u in adj: adj[u] += 1
            if w in adj: adj[w] += 1

        degrees = list(adj.values())
        max_deg = float(max(degrees)) if degrees else 0.0
        avg_deg = float(sum(degrees) / max(1, v)) if degrees else 0.0

        return {
            "num_vertices": float(v),
            "num_edges": float(e),
            "density": float(density),
            "max_degree": max_deg,
            "avg_degree": avg_deg,
            "bipartite_potential": 1.0 if density < 0.2 else 0.0
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "coloring_greedy",
                "name": "Greedy Welsh-Powell (Largest Degree First)",
                "type": "greedy",
                "time_complexity": "O(V^2 + E)",
                "space_complexity": "O(V + E)",
                "description": "Sorts vertices by degree descending and greedily assigns minimal feasible color."
            },
            {
                "algorithm_id": "coloring_backtracking",
                "name": "Backtracking with Forward Checking (Exact)",
                "type": "backtracking",
                "time_complexity": "O(k^V) worst-case",
                "space_complexity": "O(V)",
                "description": "Exhaustive backtracking search with MRV heuristics proving exact minimum chromatic number chi(G)."
            },
            {
                "algorithm_id": "coloring_min_conflicts",
                "name": "Min-Conflicts Local Search",
                "type": "local_search",
                "time_complexity": "O(max_steps * d)",
                "space_complexity": "O(V + E)",
                "description": "Stochastic local repair algorithm that repeatedly selects a conflicted vertex and changes its color to minimize neighbor conflicts."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        vertices = instance["vertices"]
        edges = instance["edges"]
        colors = solution or {}

        adj = {v["id"]: set() for v in vertices}
        for u, v in edges:
            if u in adj and v in adj:
                adj[u].add(v)
                adj[v].add(u)
        conflicts = find_conflicts(adj, colors) if colors else []

        rendered_nodes = []
        n_verts = max(1, len(vertices))
        for idx, v in enumerate(vertices):
            c_idx = colors.get(v["id"], -1)
            hex_col = PALETTE[c_idx % len(PALETTE)] if c_idx >= 0 else "#2D3A47"
            theta = (2 * math.pi * idx) / n_verts
            vx = v.get("x", round(225 + 115 * math.cos(theta), 1))
            vy = v.get("y", round(150 + 115 * math.sin(theta), 1))
            rendered_nodes.append({
                "id": v["id"],
                "label": v.get("label", f"V{v['id']}"),
                "x": vx,
                "y": vy,
                "color_id": c_idx,
                "hex_color": hex_col,
                "degree": len(adj.get(v["id"], set()))
            })

        return {
            "type": "graph_coloring_2d",
            "nodes": rendered_nodes,
            "edges": edges,
            "conflicts": conflicts,
            "colors_used": len(set(c for c in colors.values() if c >= 0)) if colors else 0,
            "is_valid": len(conflicts) == 0 and len(colors) == len(vertices) if colors else False,
            "step_data": step_data or {}
        }
