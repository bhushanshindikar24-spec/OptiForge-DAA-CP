from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, Optional
import time

@dataclass
class StepResult:
    """Snapshot of an algorithm's execution state at a single step or batch."""
    step: int
    current_solution: Any
    current_objective: float
    best_solution: Any
    best_objective: float
    is_improvement: bool
    is_complete: bool
    is_optimal: bool
    feasibility: bool
    log_message: str
    metrics: Dict[str, Any] = field(default_factory=dict)
    state_data: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0

class Algorithm(ABC):
    """Abstract base class for all optimization algorithms in OptiForge."""

    @property
    @abstractmethod
    def algorithm_id(self) -> str:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def algorithm_type(self) -> str:
        """'exact', 'greedy', 'backtracking', 'branch_and_bound', 'local_search', 'heuristic'"""
        pass

    @property
    @abstractmethod
    def time_complexity(self) -> str:
        pass

    @property
    @abstractmethod
    def space_complexity(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    def solve_generator(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None,
        stop_check: Optional[Any] = None
    ) -> Generator[StepResult, None, StepResult]:
        """
        Yields intermediate StepResult updates during execution.
        Must respect stop_check callback/event and time_limit_sec.
        Returns final StepResult.
        """
        pass

    def solve(
        self,
        instance: Dict[str, Any],
        max_steps: int = 1000,
        time_limit_sec: float = 10.0,
        seed: Optional[int] = None
    ) -> StepResult:
        """Executes generator to completion and returns the final StepResult."""
        last_result = None
        for step in self.solve_generator(instance, max_steps, time_limit_sec, seed):
            last_result = step
        if last_result is None:
            raise RuntimeError(f"Algorithm {self.algorithm_id} produced no step results.")
        return last_result
