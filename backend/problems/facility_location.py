import math
import random
import time
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from backend.core.base_problem import ProblemAdapter, is_real_number
from backend.core.base_algorithm import Algorithm, StepResult

def get_total_fl_cost(open_facilities: Set[int], facilities: List[Dict[str, Any]], customers: List[Dict[str, Any]]) -> Tuple[float, float, float, Dict[int, int]]:
    """
    Returns: (total_cost, opening_cost, service_cost, customer_assignments)
    """
    if not open_facilities:
        return float('inf'), 0.0, float('inf'), {}

    opening_cost = sum(facilities[i]["opening_cost"] for i in open_facilities)
    service_cost = 0.0
    assignments: Dict[int, int] = {}

    for c in customers:
        best_dist = float('inf')
        best_fac = -1
        for f_idx in open_facilities:
            f = facilities[f_idx]
            d = math.hypot(c["x"] - f["x"], c["y"] - f["y"])
            if d < best_dist:
                best_dist = d
                best_fac = f_idx
        service_cost += best_dist
        assignments[c["id"]] = best_fac

    total_cost = opening_cost + service_cost
    return round(total_cost, 2), round(opening_cost, 2), round(service_cost, 2), assignments

class GreedyAddFacilityLocation(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "facility_greedy_add"

    @property
    def name(self) -> str:
        return "Greedy Add (Myopic Facility Opening)"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(|F|^2 * |C|)"

    @property
    def space_complexity(self) -> str:
        return "O(|F| + |C|)"

    @property
    def description(self) -> str:
        return "Starts with no open facilities and greedily opens the facility that yields the greatest cost reduction until no further improvement is possible."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        facilities = instance["facilities"]
        customers = instance["customers"]
        n_fac = len(facilities)
        start_time = time.time()

        open_facilities: Set[int] = set()
        best_cost = float('inf')
        best_open: Set[int] = set()
        step = 0

        # Step 1: Evaluate all facilities individually and open the best initial hub
        best_initial = -1
        for i in range(n_fac):
            cost, op_c, serv_c, _ = get_total_fl_cost({i}, facilities, customers)
            if cost < best_cost:
                best_cost = cost
                best_initial = i

        if best_initial != -1:
            open_facilities.add(best_initial)
            best_open = set(open_facilities)
            step = 1
            tot, op_c, serv_c, assign = get_total_fl_cost(open_facilities, facilities, customers)
            fac_name = facilities[best_initial].get("name") or f"Facility #{best_initial}"
            yield StepResult(
                step=step,
                current_solution=list(open_facilities),
                current_objective=tot,
                best_solution=list(best_open),
                best_objective=tot,
                is_improvement=True,
                is_complete=False,
                is_optimal=False,
                feasibility=True,
                log_message=f"Opened initial best station {fac_name} (Opening: {op_c:.1f}, Service: {serv_c:.1f}, Total: {tot:.1f})",
                metrics={"open_count": len(open_facilities), "opening_cost": op_c, "service_cost": serv_c},
                state_data={"open_facilities": list(open_facilities), "assignments": assign},
                elapsed_ms=(time.time() - start_time) * 1000.0,
            )

        while step < max_steps:
            if stop_check and stop_check():
                break
            step += 1

            best_candidate = -1
            candidate_cost = best_cost

            for f_idx in range(n_fac):
                if f_idx not in open_facilities:
                    trial_open = open_facilities | {f_idx}
                    cost, _, _, _ = get_total_fl_cost(trial_open, facilities, customers)
                    if cost < candidate_cost:
                        candidate_cost = cost
                        best_candidate = f_idx

            if best_candidate != -1 and candidate_cost < best_cost - 1e-4:
                open_facilities.add(best_candidate)
                best_cost = candidate_cost
                best_open = set(open_facilities)
                tot, op_c, serv_c, assign = get_total_fl_cost(open_facilities, facilities, customers)
                elapsed = (time.time() - start_time) * 1000.0

                yield StepResult(
                    step=step,
                    current_solution=list(open_facilities),
                    current_objective=tot,
                    best_solution=list(best_open),
                    best_objective=tot,
                    is_improvement=True,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=True,
                    log_message=f"Opened Facility #{best_candidate} ({facilities[best_candidate].get('name', '')}). Total cost reduced to {tot:.1f}",
                    metrics={"open_count": len(open_facilities), "opening_cost": op_c, "service_cost": serv_c},
                    state_data={"open_facilities": list(open_facilities), "assignments": assign},
                    elapsed_ms=elapsed
                )
            else:
                if n_fac > len(open_facilities):
                    tot, op_c, serv_c, assign = get_total_fl_cost(best_open, facilities, customers)
                    yield StepResult(
                        step=step,
                        current_solution=list(best_open),
                        current_objective=tot,
                        best_solution=list(best_open),
                        best_objective=tot,
                        is_improvement=False,
                        is_complete=False,
                        is_optimal=False,
                        feasibility=True,
                        log_message=f"Tested adding extra facilities; keeping {len(best_open)} optimal greedy station(s) minimizes cost at {tot:.1f}",
                        metrics={"open_count": len(best_open), "opening_cost": op_c, "service_cost": serv_c},
                        state_data={"open_facilities": list(best_open), "assignments": assign},
                        elapsed_ms=(time.time() - start_time) * 1000.0,
                    )
                break

        tot, op_c, serv_c, assign = get_total_fl_cost(best_open, facilities, customers)
        final_res = StepResult(
            step=step,
            current_solution=list(best_open),
            current_objective=tot,
            best_solution=list(best_open),
            best_objective=tot,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Greedy Add finished: Opened {len(best_open)} facilities. Total cost: {tot:.1f} (Opening: {op_c:.1f}, Service: {serv_c:.1f}).",
            metrics={"final_cost": tot, "open_facilities": list(best_open)},
            state_data={"open_facilities": list(best_open), "assignments": assign},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class LocalSearchFacilityLocation(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "facility_local_search"

    @property
    def name(self) -> str:
        return "Swap/Interchange Local Search"

    @property
    def algorithm_type(self) -> str:
        return "local_search"

    @property
    def time_complexity(self) -> str:
        return "O(max_steps * |F| * |C|)"

    @property
    def space_complexity(self) -> str:
        return "O(|F| + |C|)"

    @property
    def description(self) -> str:
        return "Explores 1-swap and open/close neighborhoods to escape local optima and minimize combined opening and service cost."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        facilities = instance["facilities"]
        customers = instance["customers"]
        n_fac = len(facilities)
        start_time = time.time()

        if seed is not None:
            random.seed(seed)

        # Initial: open a random facility
        open_fac = {random.randint(0, n_fac - 1)}
        best_cost, _, _, _ = get_total_fl_cost(open_fac, facilities, customers)
        best_sol = set(open_fac)
        step = 0

        while step < max_steps:
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec:
                break

            step += 1
            # Neighborhood move: toggle a facility state
            toggle_idx = random.randint(0, n_fac - 1)
            trial = set(open_fac)
            if toggle_idx in trial:
                if len(trial) > 1:  # Must keep at least 1 open
                    trial.remove(toggle_idx)
            else:
                trial.add(toggle_idx)

            cur_cost, op_c, serv_c, assign = get_total_fl_cost(trial, facilities, customers)
            is_imp = cur_cost < best_cost

            if is_imp or (random.random() < 0.05):  # small acceptance for downhill search
                open_fac = trial
                if is_imp:
                    best_cost = cur_cost
                    best_sol = set(trial)

            if step % 10 == 0 or is_imp:
                elapsed = (time.time() - start_time) * 1000.0
                yield StepResult(
                    step=step,
                    current_solution=list(open_fac),
                    current_objective=cur_cost,
                    best_solution=list(best_sol),
                    best_objective=best_cost,
                    is_improvement=is_imp,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=True,
                    log_message=f"Iteration {step}: Best Cost = {best_cost:.1f} ({len(best_sol)} open facilities)",
                    metrics={"best_cost": best_cost, "open_count": len(best_sol)},
                    state_data={"open_facilities": list(best_sol), "assignments": assign},
                    elapsed_ms=elapsed
                )

        tot, op_c, serv_c, assign = get_total_fl_cost(best_sol, facilities, customers)
        final_res = StepResult(
            step=step,
            current_solution=list(best_sol),
            current_objective=tot,
            best_solution=list(best_sol),
            best_objective=tot,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Local Search complete: Best cost = {tot:.1f} ({len(best_sol)} facilities).",
            metrics={"final_cost": tot},
            state_data={"open_facilities": list(best_sol), "assignments": assign},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class FacilityLocationAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "facility_location"

    @property
    def name(self) -> str:
        return "Facility Location (Uncapacitated)"

    @property
    def category(self) -> str:
        return "Location Science & Network Design"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Set Cover generalization)"

    @property
    def description(self) -> str:
        return "Choose which candidate facilities to open and assign each customer to the nearest open facility to minimize the sum of opening and service/connection costs."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Interactive 2D spatial canvas with facilities (hexagons) and customers (dots)",
            "Configurable facility opening costs and customer connection distances",
            "Customer assignment link lines connecting each customer to its serving facility",
            "Live cost breakdown meter: Total Opening Cost vs Total Service Cost",
            "Manual facility open/closed state toggles for human-in-the-loop experimentation",
            "Greedy Add constructive baseline algorithm",
            "Swap/Interchange local search optimizer",
            "Feasibility checker validating that at least one facility is open and all customers are served",
            "3D spatial terrain elevation view with facility towers and connection beams",
            "Capacity assumption indicator: Explicitly uncapacitated (UFL)",
            "Adaptive algorithm recommendation based on candidate count and opening cost variance",
            "Export facility locations, customer assignments, and cost matrices in JSON and CSV"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "facilities": [
                {"id": 0, "name": "North Hub", "x": 120, "y": 70, "opening_cost": 50},
                {"id": 1, "name": "East Depot", "x": 380, "y": 100, "opening_cost": 45},
                {"id": 2, "name": "Central Center", "x": 250, "y": 180, "opening_cost": 80},
                {"id": 3, "name": "South Terminal", "x": 160, "y": 260, "opening_cost": 40},
                {"id": 4, "name": "West Base", "x": 340, "y": 270, "opening_cost": 55}
            ],
            "customers": [
                {"id": 0, "name": "Client A", "x": 80, "y": 90},
                {"id": 1, "name": "Client B", "x": 140, "y": 110},
                {"id": 2, "name": "Client C", "x": 360, "y": 70},
                {"id": 3, "name": "Client D", "x": 420, "y": 130},
                {"id": 4, "name": "Client E", "x": 230, "y": 150},
                {"id": 5, "name": "Client F", "x": 270, "y": 200},
                {"id": 6, "name": "Client G", "x": 120, "y": 280},
                {"id": 7, "name": "Client H", "x": 190, "y": 240},
                {"id": 8, "name": "Client I", "x": 310, "y": 290},
                {"id": 9, "name": "Client J", "x": 380, "y": 250}
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_fac = int(params.get("num_facilities", 6))
        num_cust = int(params.get("num_customers", 15))
        width, height = 500, 350

        facilities = []
        for i in range(num_fac):
            facilities.append({
                "id": i,
                "name": f"Facility #{i+1}",
                "x": random.randint(40, width - 40),
                "y": random.randint(40, height - 40),
                "opening_cost": random.randint(30, 90)
            })

        customers = []
        for j in range(num_cust):
            customers.append({
                "id": j,
                "name": f"Client #{j+1}",
                "x": random.randint(20, width - 20),
                "y": random.randint(20, height - 20)
            })

        return {"facilities": facilities, "customers": customers}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if not isinstance(instance, dict):
            return False, "Instance must be a JSON object."
        if "facilities" not in instance or not isinstance(instance["facilities"], list) or len(instance["facilities"]) == 0:
            return False, "Instance must contain at least one candidate facility."
        if "customers" not in instance or not isinstance(instance["customers"], list) or len(instance["customers"]) == 0:
            return False, "Instance must contain at least one customer."
        for idx, f in enumerate(instance["facilities"]):
            if (
                not isinstance(f, dict)
                or "opening_cost" not in f
                or not is_real_number(f["opening_cost"])
                or f["opening_cost"] < 0
                or not is_real_number(f.get("x"))
                or not is_real_number(f.get("y"))
            ):
                return False, f"Facility {idx} has invalid coordinates or opening cost."
        for idx, c in enumerate(instance["customers"]):
            if not isinstance(c, dict) or not is_real_number(c.get("x")) or not is_real_number(c.get("y")):
                return False, f"Customer {idx} has invalid coordinates."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return float('inf')
        open_set = set(solution)
        tot, _, _, _ = get_total_fl_cost(open_set, instance["facilities"], instance["customers"])
        return tot

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        if not isinstance(solution, list):
            return False, "Solution must be a list of open facility indices.", {"violation": "type_error"}

        open_set = set(solution)
        if not open_set:
            return False, "No facilities are open! Customers cannot be serviced.", {"violation": "empty_facilities"}

        n_fac = len(instance["facilities"])
        invalid = [f for f in open_set if f < 0 or f >= n_fac]
        if invalid:
            return False, f"Solution contains invalid facility indices: {invalid}", {"invalid_facilities": invalid}

        tot, op_c, serv_c, assignments = get_total_fl_cost(open_set, instance["facilities"], instance["customers"])
        return True, None, {
            "is_valid_facility_allocation": True,
            "total_cost": tot,
            "opening_cost": op_c,
            "service_cost": serv_c,
            "open_facilities_count": len(open_set),
            "customers_serviced": len(assignments)
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        n_fac = len(instance["facilities"])
        n_cust = len(instance["customers"])
        op_costs = [f["opening_cost"] for f in instance["facilities"]]
        mean_op = sum(op_costs) / max(1, n_fac)

        return {
            "num_facilities": float(n_fac),
            "num_customers": float(n_cust),
            "customer_to_facility_ratio": float(n_cust / max(1, n_fac)),
            "mean_opening_cost": float(mean_op),
            "opening_cost_variance": float(sum((c - mean_op) ** 2 for c in op_costs) / max(1, n_fac))
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "facility_greedy_add",
                "name": "Greedy Add (Myopic Facility Opening)",
                "type": "greedy",
                "time_complexity": "O(|F|^2 * |C|)",
                "space_complexity": "O(|F| + |C|)",
                "description": "Constructive heuristic opening the facility yielding greatest immediate total cost drop."
            },
            {
                "algorithm_id": "facility_local_search",
                "name": "Swap/Interchange Local Search",
                "type": "local_search",
                "time_complexity": "O(max_steps * |F| * |C|)",
                "space_complexity": "O(|F| + |C|)",
                "description": "Iterative local search exploring single-facility open/close and swap perturbations."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        facilities = instance["facilities"]
        customers = instance["customers"]
        open_set = set(solution) if solution else {0}
        tot, op_c, serv_c, assignments = get_total_fl_cost(open_set, facilities, customers)

        rendered_facilities = []
        for f in facilities:
            rendered_facilities.append({
                "id": f["id"],
                "name": f.get("name", f"Facility {f['id']}"),
                "x": f["x"],
                "y": f["y"],
                "opening_cost": f["opening_cost"],
                "is_open": f["id"] in open_set
            })

        rendered_customers = []
        for c in customers:
            served_by = assignments.get(c["id"], None)
            fac_coord = facilities[served_by] if served_by is not None and 0 <= served_by < len(facilities) else None
            rendered_customers.append({
                "id": c["id"],
                "name": c.get("name", f"Client {c['id']}"),
                "x": c["x"],
                "y": c["y"],
                "served_by_facility": served_by,
                "line_to": {"x": fac_coord["x"], "y": fac_coord["y"]} if fac_coord else None
            })

        return {
            "type": "facility_location_2d",
            "facilities": rendered_facilities,
            "customers": rendered_customers,
            "total_cost": tot,
            "opening_cost": op_c,
            "service_cost": serv_c,
            "open_count": len(open_set),
            "step_data": step_data or {}
        }
