from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional, Union

class ProblemMeta(BaseModel):
    problem_id: str
    name: str
    category: str
    objective_type: str
    complexity_class: str
    description: str
    capabilities: List[str]
    compatible_algorithms: List[Dict[str, Any]]

class GenerateInstanceRequest(BaseModel):
    problem_id: str
    params: Dict[str, Any] = Field(default_factory=dict)
    seed: Optional[int] = None

class ValidateSolutionRequest(BaseModel):
    problem_id: str
    instance: Dict[str, Any]
    solution: Any

class ValidateSolutionResponse(BaseModel):
    is_feasible: bool
    objective: float
    error_message: Optional[str] = None
    violations: Dict[str, Any] = Field(default_factory=dict)

class StartExperimentRequest(BaseModel):
    problem_id: str
    algorithm_id: str
    instance: Dict[str, Any]
    max_steps: int = 1000
    time_limit_sec: float = 10.0
    seed: Optional[int] = None
    step_delay_ms: int = 50

class ExperimentEvent(BaseModel):
    event_type: str  # 'step', 'improvement', 'completed', 'paused', 'cancelled', 'error'
    experiment_id: str
    step: int
    current_solution: Optional[Any] = None
    current_objective: Optional[float] = None
    best_solution: Optional[Any] = None
    best_objective: Optional[float] = None
    is_improvement: bool = False
    is_optimal: bool = False
    feasibility: bool = True
    elapsed_ms: float = 0.0
    log_message: str = ""
    metrics: Dict[str, Any] = Field(default_factory=dict)
    state_data: Dict[str, Any] = Field(default_factory=dict)

class BenchmarkRequest(BaseModel):
    problem_id: str
    algorithm_ids: List[str]
    instance: Dict[str, Any]
    trials: int = 3
    seed: Optional[int] = 42
    max_steps: int = 1000
    time_limit_sec: float = 5.0

class AlgorithmBenchmarkResult(BaseModel):
    algorithm_id: str
    algorithm_name: str
    algorithm_type: str
    best_objective: float
    mean_objective: float
    median_objective: float
    std_objective: float
    mean_runtime_ms: float
    median_runtime_ms: float
    min_runtime_ms: float = 0.0
    max_runtime_ms: float = 0.0
    std_runtime_ms: float = 0.0
    success_rate: float
    feasibility_rate: float
    successful_runs: int = 0
    failed_runs: int = 0
    infeasible_runs: int = 0
    timeout_runs: int = 0
    optimality_gap_percent: Optional[float] = None
    history_curves: List[List[Dict[str, Any]]] = Field(default_factory=list)
    raw_runs: List[Dict[str, Any]] = Field(default_factory=list)

class BenchmarkResponse(BaseModel):
    id: str
    problem_id: str
    instance: Dict[str, Any]
    reference_optimum: Optional[float] = None
    results: List[AlgorithmBenchmarkResult]
    created_at: str

class AdaptivePredictRequest(BaseModel):
    problem_id: str
    instance: Dict[str, Any]

class AdaptivePredictResponse(BaseModel):
    problem_id: str
    extracted_features: Dict[str, float]
    predicted_best_algorithm: str
    confidence: float
    feature_importance: Dict[str, float]
    rationale: str
    fallback_policy_used: bool

class ComplexityCurvePoint(BaseModel):
    n: int
    mean_runtime_ms: float
    theoretical_op_count: float

class ComplexityReport(BaseModel):
    algorithm_id: str
    name: str
    problem_id: str
    theoretical_time_best: str
    theoretical_time_avg: str
    theoretical_time_worst: str
    theoretical_space: str
    assumptions: str
    invariants: str
    pseudocode: str
    scaling_curve: List[ComplexityCurvePoint] = Field(default_factory=list)
