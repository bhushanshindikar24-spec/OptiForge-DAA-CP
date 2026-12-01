import asyncio
import concurrent.futures
import copy
import queue
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass, field
from backend.core.base_algorithm import Algorithm, StepResult
from backend.core.base_problem import ProblemAdapter
from backend.persistence.database import save_experiment

_SENTINEL = object()
_EMPTY = object()

@dataclass
class ActiveExperiment:
    experiment_id: str
    problem: ProblemAdapter
    algorithm: Algorithm
    instance: Dict[str, Any]
    max_steps: int
    time_limit_sec: float
    seed: Optional[int]
    step_delay_ms: int
    status: str = "IDLE"  # IDLE, PREPARING, RUNNING, PAUSED, COMPLETED, CANCELLED, FAILED
    step_count: int = 0
    current_solution: Any = None
    current_objective: float = 0.0
    best_solution: Any = None
    best_objective: float = 0.0
    feasibility: bool = True
    is_optimal: bool = False
    start_time: float = 0.0
    elapsed_ms: float = 0.0
    logs: List[str] = field(default_factory=list)
    step_trace: List[Dict[str, Any]] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    state_data: Dict[str, Any] = field(default_factory=dict)
    event_subscribers: Set[asyncio.Queue] = field(default_factory=set)
    task: Optional[asyncio.Task] = None
    pause_event: asyncio.Event = field(default_factory=asyncio.Event)
    is_cancelled: bool = False
    step_queue: Optional[queue.Queue] = None
    worker_stop_event: threading.Event = field(default_factory=threading.Event)
    worker_future: Optional[concurrent.futures.Future] = None

    def __post_init__(self):
        self.pause_event.set()

class ExecutionEngine:
    """
    Asynchronous Execution Engine managing isolated background workers, state machines,
    stepping, pausing, cancellation, and real-time WebSocket progress broadcasting.
    Ensures expensive computations run in worker threads without blocking API requests.
    """

    def __init__(self, max_workers: int = 16):
        self.experiments: Dict[str, ActiveExperiment] = {}
        self._executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="optiforge_worker"
        )

    def create_experiment(
        self,
        problem: ProblemAdapter,
        algorithm: Algorithm,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        step_delay_ms: int = 50
    ) -> ActiveExperiment:
        exp_id = str(uuid.uuid4())[:8]
        exp = ActiveExperiment(
            experiment_id=exp_id,
            problem=problem,
            algorithm=algorithm,
            instance=instance,
            max_steps=max_steps,
            time_limit_sec=time_limit_sec,
            seed=seed,
            step_delay_ms=step_delay_ms
        )
        self.experiments[exp_id] = exp
        return exp

    def get_experiment(self, exp_id: str) -> Optional[ActiveExperiment]:
        return self.experiments.get(exp_id)

    async def subscribe(self, exp_id: str) -> asyncio.Queue:
        exp = self.get_experiment(exp_id)
        if not exp:
            raise ValueError(f"Experiment {exp_id} not found")
        q = asyncio.Queue()
        exp.event_subscribers.add(q)
        return q

    def unsubscribe(self, exp_id: str, q: asyncio.Queue):
        exp = self.get_experiment(exp_id)
        if exp and q in exp.event_subscribers:
            exp.event_subscribers.remove(q)

    async def broadcast(self, exp: ActiveExperiment, event_type: str, details: Dict[str, Any] = None):
        payload = {
            "event_type": event_type,
            "experiment_id": exp.experiment_id,
            "status": exp.status,
            "step": exp.step_count,
            "current_solution": exp.current_solution,
            "current_objective": exp.current_objective,
            "best_solution": exp.best_solution,
            "best_objective": exp.best_objective,
            "feasibility": exp.feasibility,
            "is_optimal": exp.is_optimal,
            "elapsed_ms": exp.elapsed_ms,
            "metrics": exp.metrics,
            "state_data": exp.state_data,
            "log": exp.logs[-1] if exp.logs else ""
        }
        if details:
            payload.update(details)

        dead_queues = set()
        for q in exp.event_subscribers:
            try:
                q.put_nowait(payload)
            except Exception:
                dead_queues.add(q)
        for dq in dead_queues:
            exp.event_subscribers.discard(dq)

    async def start(self, exp_id: str):
        exp = self.get_experiment(exp_id)
        if not exp:
            raise ValueError(f"Experiment {exp_id} not found")
        if exp.status in ["RUNNING"]:
            return

        exp.status = "RUNNING"
        exp.start_time = time.time()
        exp.pause_event.set()
        exp.is_cancelled = False
        exp.worker_stop_event.clear()
        exp.step_queue = queue.Queue(maxsize=1)

        # Offload algorithm generation to isolated background worker thread
        exp.worker_future = self._executor.submit(
            self._algorithm_worker_thread,
            exp,
            exp.step_queue
        )
        exp.task = asyncio.create_task(self._run_loop(exp))

    def _algorithm_worker_thread(self, exp: ActiveExperiment, step_q: queue.Queue):
        """Runs the synchronous generator in a background thread."""
        try:
            gen = exp.algorithm.solve_generator(
                instance=exp.instance,
                max_steps=exp.max_steps,
                time_limit_sec=exp.time_limit_sec,
                seed=exp.seed,
                stop_check=lambda: exp.is_cancelled or exp.worker_stop_event.is_set()
            )
            for step_res in gen:
                if exp.is_cancelled or exp.worker_stop_event.is_set():
                    break
                # Put with timeout loop so we can react promptly to cancellation even when paused
                while not (exp.is_cancelled or exp.worker_stop_event.is_set()):
                    try:
                        step_q.put(step_res, timeout=0.05)
                        break
                    except queue.Full:
                        continue

            step_q.put(_SENTINEL, timeout=0.5)
        except Exception as ex:
            try:
                step_q.put(ex, timeout=0.5)
            except Exception:
                pass

    async def pause(self, exp_id: str):
        exp = self.get_experiment(exp_id)
        if exp and exp.status == "RUNNING":
            exp.status = "PAUSED"
            exp.pause_event.clear()
            await self.broadcast(exp, "paused")

    async def resume(self, exp_id: str):
        exp = self.get_experiment(exp_id)
        if exp and exp.status == "PAUSED":
            exp.status = "RUNNING"
            exp.pause_event.set()
            await self.broadcast(exp, "resumed")

    async def step(self, exp_id: str):
        """Advances exactly one step when paused."""
        exp = self.get_experiment(exp_id)
        if exp and exp.status == "PAUSED":
            exp.pause_event.set()
            await asyncio.sleep(0.02)
            exp.pause_event.clear()

    async def cancel(self, exp_id: str):
        exp = self.get_experiment(exp_id)
        if exp:
            exp.is_cancelled = True
            exp.worker_stop_event.set()
            exp.status = "CANCELLED"
            exp.pause_event.set()
            # Drain queue to unblock any pending put
            if exp.step_queue:
                while not exp.step_queue.empty():
                    try:
                        exp.step_queue.get_nowait()
                    except Exception:
                        break
            if exp.task and not exp.task.done():
                exp.task.cancel()
            await self.broadcast(exp, "cancelled")
            self._save_to_db(exp)

    def _save_to_db(self, exp: ActiveExperiment):
        try:
            save_experiment({
                "id": exp.experiment_id,
                "problem_id": exp.problem.problem_id,
                "algorithm_id": exp.algorithm.algorithm_id,
                "status": exp.status,
                "seed": exp.seed,
                "instance": exp.instance,
                "best_solution": exp.best_solution,
                "best_objective": exp.best_objective,
                "feasibility": exp.feasibility,
                "is_optimal": exp.is_optimal,
                "elapsed_ms": exp.elapsed_ms,
                "step_count": exp.step_count,
                "metrics": exp.metrics,
                "logs": exp.logs
            })
        except Exception as e:
            print(f"Error saving experiment to DB: {e}")

    @staticmethod
    def _get_queue_item(q: queue.Queue, timeout: float = 0.1) -> Any:
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return _EMPTY

    async def _run_loop(self, exp: ActiveExperiment):
        await self.broadcast(exp, "started")
        try:
            while not exp.is_cancelled:
                # Respect pause state
                await exp.pause_event.wait()
                if exp.is_cancelled:
                    exp.status = "CANCELLED"
                    break

                # Poll worker thread queue without blocking the asyncio loop
                item = await asyncio.to_thread(self._get_queue_item, exp.step_queue, 0.05)
                if item is _EMPTY:
                    continue
                if item is _SENTINEL:
                    break
                if isinstance(item, Exception):
                    raise item

                step_res: StepResult = item

                exp.step_count = step_res.step
                exp.current_solution = step_res.current_solution
                exp.current_objective = step_res.current_objective
                exp.best_solution = step_res.best_solution
                exp.best_objective = step_res.best_objective
                exp.feasibility = step_res.feasibility
                exp.is_optimal = step_res.is_optimal
                exp.metrics = step_res.metrics
                exp.state_data = step_res.state_data
                exp.elapsed_ms = (time.time() - exp.start_time) * 1000.0

                if step_res.log_message:
                    exp.logs.append(step_res.log_message)

                snapshot_sol = (
                    step_res.current_solution
                    if step_res.current_solution is not None
                    else step_res.best_solution
                )
                try:
                    snapshot_copy = copy.deepcopy(snapshot_sol)
                except Exception:
                    snapshot_copy = snapshot_sol

                step_entry = {
                    "step": int(step_res.step),
                    "action": step_res.log_message or f"Iteration {step_res.step}",
                    "current_objective": float(step_res.current_objective or 0.0),
                    "best_objective": float(step_res.best_objective or 0.0),
                    "is_feasible": bool(step_res.feasibility),
                    "is_improvement": bool(step_res.is_improvement),
                    "is_optimal": bool(step_res.is_optimal),
                    "solution_snapshot": snapshot_copy,
                }
                if len(exp.step_trace) < 60:
                    exp.step_trace.append(step_entry)
                elif step_res.is_improvement or step_res.is_optimal:
                    if len(exp.step_trace) < 90:
                        exp.step_trace.append(step_entry)
                    else:
                        exp.step_trace[-1] = step_entry
                else:
                    # Keep non-improvement terminal progress updated without overwriting an improvement snapshot
                    if len(exp.step_trace) == 60:
                        exp.step_trace.append(step_entry)
                    elif not exp.step_trace[-1].get("is_improvement") and not exp.step_trace[-1].get("is_optimal"):
                        exp.step_trace[-1] = step_entry
                    elif len(exp.step_trace) < 100:
                        exp.step_trace.append(step_entry)

                event_name = "improvement" if step_res.is_improvement else "step"
                await self.broadcast(exp, event_name)

                # Delay for pacing if requested
                if exp.step_delay_ms > 0:
                    await asyncio.sleep(exp.step_delay_ms / 1000.0)

            if exp.status != "CANCELLED":
                exp.status = "COMPLETED"
                await self.broadcast(exp, "completed")

        except asyncio.CancelledError:
            exp.status = "CANCELLED"
            await self.broadcast(exp, "cancelled")
        except Exception as err:
            exp.status = "FAILED"
            exp.logs.append(f"Execution Error: {str(err)}")
            await self.broadcast(exp, "error", {"error": str(err)})
        finally:
            exp.worker_stop_event.set()
            self._save_to_db(exp)

# Global execution engine singleton
global_engine = ExecutionEngine()
