from abc import ABC, abstractmethod
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np


def is_real_number(val: Any) -> bool:
    """Returns True for finite int/float numbers (excluding booleans, NaN, and Inf)."""
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)

class ProblemAdapter(ABC):
    """
    Abstract base class for all 10 optimization problem adapters in OptiForge.
    Enforces complete input schema, validation, objective calculation, feature extraction,
    and visualization payloads.
    """

    @property
    @abstractmethod
    def problem_id(self) -> str:
        """Unique problem identifier."""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable problem name."""
        pass

    @property
    @abstractmethod
    def category(self) -> str:
        """DAA category (e.g. Dynamic Programming, Graph Theory, Combinatorial Search)."""
        pass

    @property
    @abstractmethod
    def objective_type(self) -> str:
        """'maximize' or 'minimize'."""
        pass

    @property
    @abstractmethod
    def complexity_class(self) -> str:
        """E.g. 'NP-Hard (Weakly)', 'NP-Hard (Strongly)', 'P', etc."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Formal description of the problem and its constraints."""
        pass

    @property
    @abstractmethod
    def capabilities(self) -> List[str]:
        """List of at least 10 problem-specific interactive capabilities/controls."""
        pass

    @abstractmethod
    def get_default_instance(self) -> Dict[str, Any]:
        """Returns a verified, default benchmark instance for quick experimentation."""
        pass

    @abstractmethod
    def generate_instance(self, params: Dict[str, Any], seed: Optional[int] = None) -> Dict[str, Any]:
        """Generates a randomized or parameter-guided problem instance with reproducible seed."""
        pass

    @abstractmethod
    def validate_instance(self, instance: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validates that instance data is complete, strictly typed, and non-empty."""
        pass

    @abstractmethod
    def compute_objective(self, instance: Dict[str, Any], solution: Any) -> float:
        """Computes the exact objective value (e.g. profit, tour length, chromatic number)."""
        pass

    @abstractmethod
    def validate_solution(self, instance: Dict[str, Any], solution: Any) -> Tuple[bool, Optional[str], Dict[str, Any]]:
        """
        Validates solution constraints.
        Returns: (is_feasible, error_reason_if_any, violation_details_dict)
        """
        pass

    @abstractmethod
    def extract_features(self, instance: Dict[str, Any]) -> Dict[str, float]:
        """
        Extracts structural, numerical features from instance for Adaptive Algorithm Selection.
        E.g. size N, density, variance, constraint ratios.
        """
        pass

    @abstractmethod
    def get_compatible_algorithms(self) -> List[Dict[str, Any]]:
        """Returns list of algorithms compatible with this problem, their complexity, and description."""
        pass

    @abstractmethod
    def get_visualization_data(self, instance: Dict[str, Any], solution: Optional[Any] = None, step_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generates rich 2D and 3D visualization payloads specific to this problem."""
        pass
