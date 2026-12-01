import random
import time
from typing import Any, Dict, Generator, List, Optional, Tuple
from backend.core.base_problem import ProblemAdapter, is_real_number
from backend.core.base_algorithm import Algorithm, StepResult

def build_schedule_from_sequence(jobs: List[Dict[str, Any]], num_machines: int, job_order: List[int]) -> Tuple[List[Dict[str, Any]], float, List[str]]:
    """
    Builds a non-delay semi-active schedule given an operation dispatch sequence.
    Returns: (operations_with_times, makespan, list_of_conflicts)
    """
    # job_ptr[j] = index of next operation in job j
    job_ptr = {j["id"]: 0 for j in jobs}
    # machine_free_time[m] = earliest time machine m is free
    machine_free_time = [0] * num_machines
    # job_free_time[j] = earliest time next operation of job j can start
    job_free_time = {j["id"]: 0 for j in jobs}

    scheduled_ops = []
    job_map = {j["id"]: j for j in jobs}

    for j_id in job_order:
        op_idx = job_ptr[j_id]
        job = job_map[j_id]
        if op_idx >= len(job["operations"]):
            continue

        op = job["operations"][op_idx]
        machine = int(op["machine"])
        duration = int(op["duration"])

        # Operation can only start when BOTH its designated machine AND its job are free
        start_time = max(machine_free_time[machine], job_free_time[j_id])
        end_time = start_time + duration

        machine_free_time[machine] = end_time
        job_free_time[j_id] = end_time
        job_ptr[j_id] += 1

        scheduled_ops.append({
            "job_id": j_id,
            "op_index": op_idx,
            "machine": machine,
            "duration": duration,
            "start_time": start_time,
            "end_time": end_time
        })

    makespan = float(max(machine_free_time)) if machine_free_time else 0.0

    # Conflict checker: check for machine overlaps
    conflicts = []
    by_machine: Dict[int, List[Dict[str, Any]]] = {m: [] for m in range(num_machines)}
    for op in scheduled_ops:
        by_machine[op["machine"]].append(op)

    for m, m_ops in by_machine.items():
        m_ops.sort(key=lambda x: x["start_time"])
        for i in range(len(m_ops) - 1):
            if m_ops[i]["end_time"] > m_ops[i + 1]["start_time"]:
                conflicts.append(f"Machine {m} collision between Job {m_ops[i]['job_id']} and Job {m_ops[i+1]['job_id']}")

    return scheduled_ops, makespan, conflicts

class PriorityRuleJobShop(Algorithm):
    def __init__(self, rule_name: str = "SPT"):
        self._rule_name = rule_name  # SPT (Shortest Processing Time), LPT, FIFO

    @property
    def algorithm_id(self) -> str:
        return f"job_shop_{self._rule_name.lower()}"

    @property
    def name(self) -> str:
        return f"Priority Dispatch Rule: {self._rule_name}"

    @property
    def algorithm_type(self) -> str:
        return "greedy"

    @property
    def time_complexity(self) -> str:
        return "O(Total_Ops * log(Total_Ops))"

    @property
    def space_complexity(self) -> str:
        return "O(Total_Ops)"

    @property
    def description(self) -> str:
        return f"Dispatches operations to machines prioritizing {self._rule_name} rule for dynamic schedule construction."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        jobs = instance["jobs"]
        num_machines = int(instance["num_machines"])
        start_time = time.time()

        # Build list of all (job_id, op_idx, duration)
        all_ops = []
        for j in jobs:
            for op_idx, op in enumerate(j["operations"]):
                all_ops.append((j["id"], op_idx, op["duration"]))

        # Sort depending on rule
        if self._rule_name == "SPT":
            all_ops.sort(key=lambda x: x[2])
        elif self._rule_name == "LPT":
            all_ops.sort(key=lambda x: x[2], reverse=True)
        else:
            random.seed(seed or 42)
            random.shuffle(all_ops)

        # Create valid job order preserving job sequence
        job_order = [x[0] for x in all_ops]
        scheduled_ops, makespan, conflicts = build_schedule_from_sequence(jobs, num_machines, job_order)

        # Stream progressive construction
        total_ops = len(scheduled_ops)
        step = 0
        for i in range(1, total_ops + 1):
            if stop_check and stop_check():
                break
            step += 1
            partial_ops = scheduled_ops[:i]
            partial_span = max((op["end_time"] for op in partial_ops), default=0)
            elapsed = (time.time() - start_time) * 1000.0

            yield StepResult(
                step=step,
                current_solution=partial_ops,
                current_objective=float(partial_span),
                best_solution=partial_ops,
                best_objective=float(partial_span),
                is_improvement=False,
                is_complete=(i == total_ops),
                is_optimal=False,
                feasibility=len(conflicts) == 0,
                log_message=f"Dispatched op {i}/{total_ops}: Job {partial_ops[-1]['job_id']} on Machine {partial_ops[-1]['machine']} (t={partial_ops[-1]['start_time']}-{partial_ops[-1]['end_time']})",
                metrics={"scheduled_operations": i, "makespan": partial_span},
                state_data={"scheduled_ops": partial_ops, "makespan": partial_span},
                elapsed_ms=elapsed
            )

        final_res = StepResult(
            step=step,
            current_solution=scheduled_ops,
            current_objective=makespan,
            best_solution=scheduled_ops,
            best_objective=makespan,
            is_improvement=True,
            is_complete=True,
            is_optimal=False,
            feasibility=len(conflicts) == 0,
            log_message=f"{self._rule_name} Scheduling complete! Total makespan C_max = {makespan:.1f}.",
            metrics={"final_makespan": makespan, "total_conflicts": len(conflicts)},
            state_data={"scheduled_ops": scheduled_ops, "makespan": makespan},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class LocalSearchJobShop(Algorithm):
    @property
    def algorithm_id(self) -> str:
        return "job_shop_local_search"

    @property
    def name(self) -> str:
        return "Critical Operation Swap Local Search"

    @property
    def algorithm_type(self) -> str:
        return "local_search"

    @property
    def time_complexity(self) -> str:
        return "O(max_steps * Total_Ops)"

    @property
    def space_complexity(self) -> str:
        return "O(Total_Ops)"

    @property
    def description(self) -> str:
        return "Perturbs operation dispatch priority sequences to explore alternative machine queue assignments and minimize makespan."

    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        jobs = instance["jobs"]
        num_machines = int(instance["num_machines"])
        start_time = time.time()

        if seed is not None:
            random.seed(seed)

        # Initial sequence: list of job_ids repeated for each operation
        sequence = []
        for j in jobs:
            sequence.extend([j["id"]] * len(j["operations"]))

        best_ops, best_makespan, _ = build_schedule_from_sequence(jobs, num_machines, sequence)
        best_seq = list(sequence)

        step = 0
        n_ops = len(sequence)

        while step < max_steps:
            if stop_check and stop_check():
                break
            if time.time() - start_time > time_limit_sec:
                break

            step += 1
            # Swap two random positions in sequence
            i, j = random.sample(range(n_ops), 2)
            sequence[i], sequence[j] = sequence[j], sequence[i]

            cur_ops, cur_makespan, _ = build_schedule_from_sequence(jobs, num_machines, sequence)

            is_imp = cur_makespan < best_makespan
            if is_imp:
                best_makespan = cur_makespan
                best_ops = cur_ops
                best_seq = list(sequence)
            else:
                # Revert
                sequence[i], sequence[j] = sequence[j], sequence[i]

            if step % 15 == 0 or is_imp:
                elapsed = (time.time() - start_time) * 1000.0
                yield StepResult(
                    step=step,
                    current_solution=cur_ops,
                    current_objective=cur_makespan,
                    best_solution=best_ops,
                    best_objective=best_makespan,
                    is_improvement=is_imp,
                    is_complete=False,
                    is_optimal=False,
                    feasibility=True,
                    log_message=f"Iteration {step}: {'IMPROVED makespan to ' + str(best_makespan) if is_imp else 'Evaluated neighbor, current best: ' + str(best_makespan)}",
                    metrics={"best_makespan": best_makespan, "iteration": step},
                    state_data={"scheduled_ops": best_ops, "makespan": best_makespan},
                    elapsed_ms=elapsed
                )

        final_res = StepResult(
            step=step,
            current_solution=best_ops,
            current_objective=best_makespan,
            best_solution=best_ops,
            best_objective=best_makespan,
            is_improvement=False,
            is_complete=True,
            is_optimal=False,
            feasibility=True,
            log_message=f"Local Search Job Shop finished: Optimal makespan C_max = {best_makespan:.1f}.",
            metrics={"final_makespan": best_makespan, "iterations": step},
            state_data={"scheduled_ops": best_ops, "makespan": best_makespan},
            elapsed_ms=(time.time() - start_time) * 1000.0
        )
        yield final_res
        return final_res

class JobShopAdapter(ProblemAdapter):
    @property
    def problem_id(self) -> str:
        return "job_shop"

    @property
    def name(self) -> str:
        return "Job-Shop Scheduling"

    @property
    def category(self) -> str:
        return "Operations Research & Production Scheduling"

    @property
    def objective_type(self) -> str:
        return "minimize"

    @property
    def complexity_class(self) -> str:
        return "NP-Hard (Strongly NP-Hard for m >= 2 machines)"

    @property
    def description(self) -> str:
        return "Schedule a set of jobs comprising ordered operations onto dedicated machines to minimize the total completion time (makespan C_max)."

    @property
    def capabilities(self) -> List[str]:
        return [
            "Interactive Job and Machine editor with operation duration tuning",
            "Precedence constraint enforcement: operations within a job must complete in strict sequence",
            "Interactive multi-lane Gantt chart with time scale and job color tags",
            "Machine utilization metrics and idle-time analysis",
            "Machine collision detector (verifies no machine runs overlapping operations simultaneously)",
            "Makespan (C_max) real-time counter",
            "Shortest Processing Time (SPT) dispatch priority rule",
            "Longest Processing Time (LPT) dispatch priority rule",
            "Critical Operation Swap Local Search algorithm",
            "Schedule feasibility and precedence validator",
            "Adaptive algorithm recommendation based on job/machine ratio and duration variance",
            "Export Gantt schedule data and operation timeline in JSON and CSV"
        ]

    def get_default_instance(self) -> Dict[str, Any]:
        return {
            "num_machines": 3,
            "jobs": [
                {
                    "id": 0, "name": "Job Alpha",
                    "operations": [
                        {"machine": 0, "duration": 3},
                        {"machine": 1, "duration": 2},
                        {"machine": 2, "duration": 2}
                    ]
                },
                {
                    "id": 1, "name": "Job Beta",
                    "operations": [
                        {"machine": 0, "duration": 2},
                        {"machine": 2, "duration": 1},
                        {"machine": 1, "duration": 4}
                    ]
                },
                {
                    "id": 2, "name": "Job Gamma",
                    "operations": [
                        {"machine": 1, "duration": 4},
                        {"machine": 2, "duration": 3},
                        {"machine": 0, "duration": 1}
                    ]
                }
            ]
        }

    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        if seed is not None:
            random.seed(seed)
        num_jobs = int(params.get("num_jobs", 4))
        num_machines = int(params.get("num_machines", 3))

        jobs = []
        greek = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta"]
        for j in range(num_jobs):
            # Each job visits each machine in a random permutation
            machine_order = list(range(num_machines))
            random.shuffle(machine_order)
            ops = []
            for m in machine_order:
                ops.append({"machine": m, "duration": random.randint(1, 8)})
            jobs.append({
                "id": j,
                "name": f"Job {greek[j % len(greek)]}",
                "operations": ops
            })

        return {"num_machines": num_machines, "jobs": jobs}

    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        if not isinstance(instance, dict):
            return False, "Instance must be a JSON object."
        m = instance.get("num_machines")
        if not is_real_number(m) or int(m) != m or m <= 0:
            return False, "num_machines must be a positive integer."
        m = int(m)
        if "jobs" not in instance or not isinstance(instance["jobs"], list) or len(instance["jobs"]) == 0:
            return False, "Instance must contain at least one job."
        for j in instance["jobs"]:
            if not isinstance(j, dict) or "operations" not in j or not isinstance(j["operations"], list) or len(j["operations"]) == 0:
                return False, f"Job {j.get('id') if isinstance(j, dict) else '?'} has no operations."
            for op in j["operations"]:
                if not isinstance(op, dict) or not is_real_number(op.get("machine")) or int(op["machine"]) != op["machine"] or op["machine"] < 0 or op["machine"] >= m:
                    return False, f"Operation specifies invalid machine {op.get('machine') if isinstance(op, dict) else op} (valid: 0 to {m-1})."
                if not is_real_number(op.get("duration")) or op["duration"] <= 0:
                    return False, f"Operation has non-positive duration {op.get('duration')}."
        return True, None

    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        if not solution or not isinstance(solution, list):
            return float('inf')
        return float(max((op["end_time"] for op in solution), default=0.0))

    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        if not isinstance(solution, list):
            return False, "Solution must be a list of scheduled operations with start and end times.", {"violation": "type_error"}

        num_machines = instance["num_machines"]
        jobs = instance["jobs"]

        # 1. Check machine overlaps
        by_machine: Dict[int, List[Dict[str, Any]]] = {m: [] for m in range(num_machines)}
        for op in solution:
            by_machine[op["machine"]].append(op)

        machine_conflicts = []
        for m, ops in by_machine.items():
            ops.sort(key=lambda x: x["start_time"])
            for i in range(len(ops) - 1):
                if ops[i]["end_time"] > ops[i + 1]["start_time"]:
                    machine_conflicts.append(f"Machine {m} conflict: Job {ops[i]['job_id']} and Job {ops[i+1]['job_id']} overlap!")

        # 2. Check precedence constraints (within same job)
        precedence_conflicts = []
        by_job: Dict[int, List[Dict[str, Any]]] = {j["id"]: [] for j in jobs}
        for op in solution:
            by_job[op["job_id"]].append(op)

        for j_id, ops in by_job.items():
            ops.sort(key=lambda x: x["op_index"])
            for i in range(len(ops) - 1):
                if ops[i]["end_time"] > ops[i + 1]["start_time"]:
                    precedence_conflicts.append(f"Job {j_id} precedence violation: op {i} ends at {ops[i]['end_time']}, but op {i+1} starts at {ops[i+1]['start_time']}!")

        total_conflicts = machine_conflicts + precedence_conflicts
        if total_conflicts:
            return False, f"Schedule constraint violation! Found {len(total_conflicts)} conflicts.", {
                "conflicts": total_conflicts
            }

        makespan = max((op["end_time"] for op in solution), default=0.0)
        return True, None, {
            "is_valid_schedule": True,
            "makespan": makespan,
            "machine_conflicts": 0,
            "precedence_conflicts": 0
        }

    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        j_count = len(instance["jobs"])
        m_count = instance["num_machines"]
        durations = [op["duration"] for j in instance["jobs"] for op in j["operations"]]
        total_work = sum(durations)
        mean_dur = total_work / max(1, len(durations))

        return {
            "num_jobs": float(j_count),
            "num_machines": float(m_count),
            "total_operations": float(len(durations)),
            "job_to_machine_ratio": float(j_count / max(1, m_count)),
            "mean_operation_duration": float(mean_dur),
            "lower_bound_makespan": float(total_work / max(1, m_count))
        }

    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        return [
            {
                "algorithm_id": "job_shop_spt",
                "name": "Shortest Processing Time (SPT)",
                "type": "greedy",
                "time_complexity": "O(Total_Ops * log(Total_Ops))",
                "space_complexity": "O(Total_Ops)",
                "description": "Constructive dispatch prioritizing shortest duration operations to reduce work-in-progress queue times."
            },
            {
                "algorithm_id": "job_shop_lpt",
                "name": "Longest Processing Time (LPT)",
                "type": "greedy",
                "time_complexity": "O(Total_Ops * log(Total_Ops))",
                "space_complexity": "O(Total_Ops)",
                "description": "Dispatches longer tasks first to prevent long lagging operations at schedule tail."
            },
            {
                "algorithm_id": "job_shop_local_search",
                "name": "Critical Operation Swap Local Search",
                "type": "local_search",
                "time_complexity": "O(flips * Total_Ops)",
                "space_complexity": "O(Total_Ops)",
                "description": "Explores sequence neighborhood swapping operation priority dispatch orders."
            }
        ]

    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        num_machines = instance["num_machines"]
        jobs = instance["jobs"]
        scheduled = solution or []

        makespan = max((op["end_time"] for op in scheduled), default=0.0)

        # Machine timeline tracks
        lanes = [{"machine": m, "operations": []} for m in range(num_machines)]
        for op in scheduled:
            m = op["machine"]
            if 0 <= m < num_machines:
                lanes[m]["operations"].append({
                    "job_id": op["job_id"],
                    "op_index": op["op_index"],
                    "start": op["start_time"],
                    "end": op["end_time"],
                    "duration": op["duration"]
                })

        return {
            "type": "job_shop_gantt",
            "num_machines": num_machines,
            "jobs": jobs,
            "lanes": lanes,
            "makespan": makespan,
            "scheduled_count": len(scheduled),
            "step_data": step_data or {}
        }
