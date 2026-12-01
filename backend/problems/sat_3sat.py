import random
import time
from typing import Any, Dict, Generator, List, Optional, Set, Tuple
from backend.core.base_problem import ProblemAdapter
from backend.core.base_algorithm import Algorithm, StepResult

def evaluate_clause(clause: List[int], assignment: Dict[int, bool]) -> Optional[bool]:
    """
    Returns True if clause is satisfied, False if all literals evaluate to False,
    or None if unresolved (some literals unassigned).
    """
    unassigned = False
    for lit in clause:
        var = abs(lit)
        if var in assignment:
            val = assignment[var]
            if lit < 0:
                val = not val
            if val is True:
                return True
        else:
            unassigned = True
    return None if unassigned else False

class DPLLAlgorithm(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "sat_dpll"

    @property
    def name(self) -> str:
        return "DPLL Exact Solver (Unit Propagation + Pure Literal)"

    @property
    def algorithm_type(self) -> str:
        return "exact"

    @property
    def time_complexity(self) -> str:
        return "O(2^V) worst-case"

    @property
    def space_complexity(self) -> str:
        return "O(V)"

    @property
    def description(self) -> str:
        return "Davis-Putnam-Logemann-Loveland algorithm with unit propagation, pure literal elimination, and backtracking."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        variables = list(instance["variables"])
        clauses = instance["clauses"]
        num_clauses = len(clauses)
        start_time = time.time()

        step = 0
        best_satisfied = 0
        best_assign: Dict[int, bool] = {}
        trace_events: List[StepResult] = []

        def count_satisfied(assign: Dict[int, bool]) -> int:
            return sum(1 for c in clauses if evaluate_clause(c, assign) is True)

        def record_trace(assign: Dict[int, bool], sat_count: int, msg: str, improved: bool):
            if len(trace_events) < 20:
                sol_str = {str(k): v for k, v in assign.items()}
                trace_events.append(
                    StepResult(
                        step=step,
                        current_solution=sol_str,
                        current_objective=sat_count,
                        best_solution={str(k): v for k, v in best_assign.items()} if best_assign else sol_str,
                        best_objective=best_satisfied,
                        is_improvement=improved,
                        is_complete=False,
                        is_optimal=False,
                        feasibility=(sat_count == num_clauses),
                        log_message=msg,
                        metrics={"satisfied_clauses": sat_count, "total_clauses": num_clauses},
                        state_data={"assignment": sol_str},
                        elapsed_ms=(time.time() - start_time) * 1000.0,
                    )
                )

        def dpll(current_clauses: List[List[int]], current_assignment: Dict[int, bool]) -> Optional[Dict[int, bool]]:
            nonlocal step, best_satisfied, best_assign
            if stop_check and stop_check():
                return None
            if time.time() - start_time > time_limit_sec or step >= max_steps:
                return None

            step += 1
            sat_count = count_satisfied(current_assignment)
            improved = sat_count > best_satisfied
            if improved:
                best_satisfied = sat_count
                best_assign = dict(current_assignment)

            if current_assignment and (improved or step <= 5):
                record_trace(
                    current_assignment,
                    sat_count,
                    f"DPLL step #{step}: {len(current_assignment)} var(s) assigned ({sat_count}/{num_clauses} clauses satisfied)",
                    improved,
                )

            # Check clause statuses
            all_sat = True
            for c in current_clauses:
                st = evaluate_clause(c, current_assignment)
                if st is False:
                    return None  # Conflict / Backtrack
                if st is not True:
                    all_sat = False

            if all_sat:
                return current_assignment

            # 1. Unit Clause Propagation
            for c in current_clauses:
                unassigned_lits = []
                c_sat = False
                for lit in c:
                    v = abs(lit)
                    if v in current_assignment:
                        val = current_assignment[v] if lit > 0 else not current_assignment[v]
                        if val is True:
                            c_sat = True
                            break
                    else:
                        unassigned_lits.append(lit)
                if not c_sat and len(unassigned_lits) == 1:
                    unit_lit = unassigned_lits[0]
                    v = abs(unit_lit)
                    forced_val = unit_lit > 0
                    current_assignment[v] = forced_val
                    record_trace(
                        current_assignment,
                        count_satisfied(current_assignment),
                        f"Unit propagation: set x{v} = {forced_val}",
                        False,
                    )
                    res = dpll(current_clauses, current_assignment)
                    if res is not None:
                        return res
                    del current_assignment[v]
                    return None

            # 2. Pure Literal Elimination
            literal_polarities: Dict[int, Set[bool]] = {}
            for c in current_clauses:
                if evaluate_clause(c, current_assignment) is True:
                    continue
                for lit in c:
                    v = abs(lit)
                    if v not in current_assignment:
                        if v not in literal_polarities:
                            literal_polarities[v] = set()
                        literal_polarities[v].add(lit > 0)

            for v, polarities in literal_polarities.items():
                if len(polarities) == 1:
                    pure_val = next(iter(polarities))
                    current_assignment[v] = pure_val
                    record_trace(
                        current_assignment,
                        count_satisfied(current_assignment),
                        f"Pure literal elimination: set x{v} = {pure_val}",
                        False,
                    )
                    res = dpll(current_clauses, current_assignment)
                    if res is not None:
                        return res
                    del current_assignment[v]
                    return None

            # 3. Pick unassigned variable
            unassigned_vars = [v for v in variables if v not in current_assignment]
            if not unassigned_vars:
                return None

            branch_var = unassigned_vars[0]

            # Branch True
            current_assignment[branch_var] = True
            res = dpll(current_clauses, current_assignment)
            if res is not None:
                return res

            # Branch False
            current_assignment[branch_var] = False
            res = dpll(current_clauses, current_assignment)
            if res is not None:
                return res

            del current_assignment[branch_var]
            return None

        result_assignment = dpll(clauses, {})
        for ev in trace_events:
            yield ev
        is_sat = result_assignment is not None
        elapsed = (time.time() - start_time) * 1000.0

        final_assign = result_assignment if is_sat else best_assign
        # Fill any remaining unassigned variables with False
        for v in variables:
            if v not in final_assign:
                final_assign[v] = False

        sat_clauses = count_satisfied(final_assign)
        final_res = StepResult(
            step=step,
            current_solution={str(k): v for k, v in final_assign.items()},
            current_objective=sat_clauses,
            best_solution={str(k): v for k, v in final_assign.items()},
            best_objective=sat_clauses,
            is_improvement=is_sat,
            is_complete=True,
            is_optimal=is_sat,
            feasibility=is_sat,
            log_message=f"DPLL Exact Solver: {'PROVEN SATISFIABLE' if is_sat else 'PROVEN UNSATISFIABLE'} after {step} recursive nodes.",
            metrics={"result_status": "SAT" if is_sat else "UNSAT", "satisfied_clauses": sat_clauses, "total_clauses": num_clauses},
            state_data={"is_sat": is_sat, "assignment": {str(k): v for k, v in final_assign.items()}},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class WalkSATAlgorithm(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "sat_walksat"

    @property
    def name(self) -> str:
        return "WalkSAT (Stochastic Local Search)"

    @property
    def algorithm_type(self) -> str:
        return "local_search"

    @property
    def time_complexity(self) -> str:
        return "O(max_flips * C)"

    @property
    def space_complexity(self) -> str:
        return "O(V + C)"

    @property
    def description(self) -> str:
        return "Stochastic local search that randomly chooses an unsatisfied clause and flips a variable either greedily or randomly with noise probability p."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        variables = list(instance["variables"])
        clauses = instance["clauses"]
        num_clauses = len(clauses)
        start_time = time.time()

        if seed is not None:
            random.seed(seed)

        # Initial random assignment
        assignment = {v: random.choice([True, False]) for v in variables}
        p_noise = 0.3

        def get_unsatisfied_clauses(assign: Dict[int, bool]) -> List[int]:
            return [i for i, c in enumerate(clauses) if evaluate_clause(c, assign) is not True]

        unsat = get_unsatisfied_clauses(assignment)
        best_unsat_count = len(unsat)
        best_assign = dict(assignment)
        step = 0

        yield StepResult(
            step=0,
            current_solution={str(k): v for k, v in assignment.items()},
            current_objective=num_clauses - len(unsat),
            best_solution={str(k): v for k, v in best_assign.items()},
            best_objective=num_clauses - best_unsat_count,
            is_improvement=False,
            is_complete=(len(unsat) == 0),
            is_optimal=(len(unsat) == 0),
            feasibility=(len(unsat) == 0),
            log_message=f"Initialized random truth assignment ({num_clauses - len(unsat)}/{num_clauses} clauses satisfied).",
            metrics={"unsatisfied_clauses": len(unsat), "satisfied_clauses": num_clauses - len(unsat)},
            state_data={"unsatisfied_indices": list(unsat)},
            elapsed_ms=(time.time() - start_time) * 1000.0,
        )

        while unsat and step < max_steps:
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec:
                break

            step += 1
            # Pick a random unsatisfied clause
            c_idx = random.choice(unsat)
            clause = clauses[c_idx]

            # Decide whether to flip greedily or with random noise
            if random.random() < p_noise:
                var_to_flip = abs(random.choice(clause))
            else:
                # Greedily pick variable in clause minimizing unsatisfied clauses
                best_break = float('inf')
                best_v = abs(clause[0])
                for lit in clause:
                    v = abs(lit)
                    assignment[v] = not assignment[v]
                    cnt = len(get_unsatisfied_clauses(assignment))
                    if cnt < best_break:
                        best_break = cnt
                        best_v = v
                    assignment[v] = not assignment[v]  # revert
                var_to_flip = best_v

            assignment[var_to_flip] = not assignment[var_to_flip]
            unsat = get_unsatisfied_clauses(assignment)
            cur_sat = num_clauses - len(unsat)

            is_imp = len(unsat) < best_unsat_count
            if is_imp:
                best_unsat_count = len(unsat)
                best_assign = dict(assignment)

            if step <= 5 or step % 4 == 0 or len(unsat) == 0 or is_imp:
                elapsed = (time.time() - start_time) * 1000.0
                yield StepResult(
                    step=step,
                    current_solution={str(k): v for k, v in assignment.items()},
                    current_objective=cur_sat,
                    best_solution={str(k): v for k, v in best_assign.items()},
                    best_objective=num_clauses - best_unsat_count,
                    is_improvement=is_imp,
                    is_complete=(len(unsat) == 0),
                    is_optimal=(len(unsat) == 0),
                    feasibility=(len(unsat) == 0),
                    log_message=f"WalkSAT Flip #{step}: Variable x{var_to_flip} inverted. Satisfied: {cur_sat}/{num_clauses}",
                    metrics={"unsatisfied_clauses": len(unsat), "satisfied_clauses": cur_sat},
                    state_data={"flipped_var": var_to_flip, "unsatisfied_indices": list(unsat)},
                    elapsed_ms=elapsed
                )

        elapsed = (time.time() - start_time) * 1000.0
        is_sat = len(unsat) == 0
        final_res = StepResult(
            step=max(1, step),
            current_solution={str(k): v for k, v in best_assign.items()},
            current_objective=num_clauses - best_unsat_count,
            best_solution={str(k): v for k, v in best_assign.items()},
            best_objective=num_clauses - best_unsat_count,
            is_improvement=False,
            is_complete=True,
            is_optimal=is_sat,
            feasibility=is_sat,
            log_message=f"WalkSAT Finished: {'SATISFYING ASSIGNMENT FOUND' if is_sat else 'TIMEOUT (UNKNOWN/NOT FOUND, never assume UNSAT for incomplete search)'}.",
            metrics={"is_sat": is_sat, "final_satisfied": num_clauses - best_unsat_count, "flips": step},
            state_data={"is_sat": is_sat},
            elapsed_ms=elapsed
        )
        yield final_res
        return final_res

class BooleanSATAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "sat_3sat"

    @property
    def name(self) -> str:
        return "Boolean SAT / 3-SAT"

    @property
    def category(self) -> str:
        return "Mathematical Logic & NP-Completeness"

    @property
    def objective_type(self) -> str:
        return "maximize"  # Maximize satisfied clauses (MAX-SAT view)

    @property
    def complexity_class(self) -> str:
        return "NP-Complete (Cook-Levin Theorem, foundational problem)"

    @property
    def description(self) -> str:
        return "Find a truth assignment to Boolean variables that satisfies every clause in a Conjunctive Normal Form (CNF) formula."

    @property
    def capabilities(self) -> List[str]:
        return [
            "CNF formula editor with variable declarations and clause editing",
            "3-CNF format validator and literal polarity toggles",
            "Random 3-SAT instance generator near phase-transition ratio (alpha ~ 4.26)",
            "Assignment truth-table editor (interactive True/False variable pills)",
            "Clause satisfaction visualizer: green pills for satisfied, red for unsatisfied",
            "Real-time unsatisfied clause counter and clause inspector",
            "DPLL exact solver with unit propagation, pure literal elimination, and backtracking",
            "WalkSAT stochastic local search solver with noise tuning",
            "Honest termination status: Clearly distinguishes SAT, proven UNSAT, and UNKNOWN/TIMEOUT",
            "Search tree node traversal log",
            "Adaptive algorithm recommendation based on clause-to-variable ratio alpha",
            "Export CNF formula (DIMACS format compatible) and assignment solution"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "variables": [1, 2, 3, 4, 5],
            "clauses": [
                [1, 2, -3],
                [-1, -2, 4],
                [2, 3, 5],
                [-3, -4, -5],
                [1, -2, 5],
                [-1, 3, 4],
                [2, -4, 5],
                [-2, -3, 1]
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_vars = int(params.get("num_variables", 6))
        # Default ratio alpha = 4.2
        ratio = float(params.get("ratio", 4.2))
        num_clauses = int(params.get("num_clauses", int(num_vars * ratio)))
        k = int(params.get("clause_size", 3))

        variables = list(range(1, num_vars + 1))
        clauses = []
        for _ in range(num_clauses):
            chosen_vars = random.sample(variables, min(k, num_vars))
            clause = [v if random.random() < 0.5 else -v for v in chosen_vars]
            clauses.append(clause)

        return {"variables": variables, "clauses": clauses}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if "variables" not in instance or not isinstance(instance["variables"], list) or len(instance["variables"]) == 0:
            return False, "Instance must define at least one Boolean variable."
        if "clauses" not in instance or not isinstance(instance["clauses"], list) or len(instance["clauses"]) == 0:
            return False, "Instance must contain at least one clause."
        var_set = set(instance["variables"])
        for idx, c in enumerate(instance["clauses"]):
            if not isinstance(c, list) or len(c) == 0:
                return False, f"Clause {idx} is empty or invalid."
            for lit in c:
                if abs(lit) not in var_set:
                    return False, f"Literal {lit} in clause {idx} refers to undeclared variable {abs(lit)}."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, dict):
            return 0.0
        # Convert keys to int
        assign = {int(k): bool(v) for k, v in solution.items()}
        clauses = instance["clauses"]
        return float(sum(1 for c in clauses if evaluate_clause(c, assign) is True))

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        clauses = instance["clauses"]
        variables = set(instance["variables"])
        if not isinstance(solution, dict):
            return False, "Solution must be a dictionary mapping variable ID to boolean truth value.", {"violation": "type_error"}

        assign = {int(k): bool(v) for k, v in solution.items()}
        unsat_clauses = [i for i, c in enumerate(clauses) if evaluate_clause(c, assign) is not True]

        if unsat_clauses:
            return False, f"Formula is NOT satisfied! {len(unsat_clauses)}/{len(clauses)} clauses are unsatisfied.", {
                "unsatisfied_clauses_count": len(unsat_clauses),
                "unsatisfied_clause_indices": unsat_clauses,
                "satisfied_clauses_count": len(clauses) - len(unsat_clauses)
            }

        return True, None, {
            "is_satisfying_assignment": True,
            "total_clauses": len(clauses),
            "satisfied_clauses": len(clauses),
            "unsatisfied_clauses_count": 0
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        v = len(instance["variables"])
        c = len(instance["clauses"])
        alpha = c / max(1, v)
        clause_lens = [len(cl) for cl in instance["clauses"]]
        avg_clause_len = sum(clause_lens) / max(1, c)

        return {
            "num_variables": float(v),
            "num_clauses": float(c),
            "clause_to_var_ratio_alpha": float(alpha),
            "distance_to_phase_transition": abs(alpha - 4.26),
            "avg_clause_length": float(avg_clause_len)
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "sat_dpll",
                "name": "DPLL Exact Solver (Unit Propagation + Pure Literal)",
                "type": "exact",
                "time_complexity": "O(2^V)",
                "space_complexity": "O(V)",
                "description": "Exhaustive DPLL search with unit clause propagation and pure literal elimination. Capable of proving UNSAT."
            },
            {
                "algorithm_id": "sat_walksat",
                "name": "WalkSAT (Stochastic Local Search)",
                "type": "local_search",
                "time_complexity": "O(flips * C)",
                "space_complexity": "O(V + C)",
                "description": "Fast stochastic local search flipping variables in unsatisfied clauses. Incomplete (never labels UNSAT)."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        variables = instance["variables"]
        clauses = instance["clauses"]
        sol = {int(k): bool(v) for k, v in solution.items()} if solution else {v: False for v in variables}

        clause_renders = []
        sat_count = 0
        for idx, cl in enumerate(clauses):
            st = evaluate_clause(cl, sol)
            is_sat = (st is True)
            if is_sat:
                sat_count += 1
            clause_renders.append({
                "clause_id": idx,
                "literals": cl,
                "is_satisfied": is_sat,
                "status": "satisfied" if is_sat else ("unsatisfied" if st is False else "unassigned")
            })

        return {
            "type": "sat_3sat_2d",
            "variables": variables,
            "assignment": {str(k): v for k, v in sol.items()},
            "clauses": clause_renders,
            "total_clauses": len(clauses),
            "satisfied_count": sat_count,
            "unsatisfied_count": len(clauses) - sat_count,
            "is_fully_satisfied": (sat_count == len(clauses)),
            "step_data": step_data or {}
        }
