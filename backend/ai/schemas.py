from pydantic import BaseModel, Field
from typing import Any, Dict, List, Literal, Optional


SUPPORTED_PROBLEM_IDS = [
    "knapsack",
    "tsp",
    "graph_coloring",
    "bin_packing",
    "max_independent_set",
    "min_vertex_cover",
    "set_cover",
    "sat_3sat",
    "job_shop",
    "facility_location",
]


class AIStatusResponse(BaseModel):
    ai_provider: str = "llama_cpp"
    ai_enabled: bool = True
    service_available: bool
    model_available: bool
    configured_model: str = "qwen3-4b"
    base_url: str = "http://127.0.0.1:8080"
    available_models: List[str] = Field(default_factory=list)
    status_code: Literal["ready", "model_missing", "service_unavailable", "error"]
    message: str
    setup_instructions: List[str] = Field(default_factory=list)


class ClarificationQuestion(BaseModel):
    field_id: str
    question: str
    expected_format: str = ""
    required: bool = True


class StructuredFormulation(BaseModel):
    problem_title: str = ""
    problem_description: str = ""
    domain: str = ""
    problem_id: str = ""
    problem_type: str = ""
    objective: str = ""
    optimization_type: str = "unknown"  # maximize | minimize | satisfiability | unknown
    variables: Dict[str, Any] = Field(default_factory=dict)
    constraints: Dict[str, Any] = Field(default_factory=dict)
    input_data: Dict[str, Any] = Field(default_factory=dict)
    user_supplied_data: Dict[str, Any] = Field(default_factory=dict)
    missing_information: List[str] = Field(default_factory=list)
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)
    explicit_facts: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    candidate_algorithms: List[str] = Field(default_factory=list)
    confidence: Optional[float] = None


class AlgorithmEligibilityDetail(BaseModel):
    algorithm_id: str
    name: str
    algorithm_type: str
    is_exact: bool
    eligible: bool
    rejection_reason: Optional[str] = None
    time_complexity: str
    space_complexity: str


class AlgorithmSelectionResult(BaseModel):
    problem_id: str
    selected_algorithm_id: str
    selected_algorithm_name: str
    selected_algorithm_type: str
    is_exact_algorithm: bool
    time_complexity: str
    space_complexity: str
    rf_predicted_algorithm: str
    rf_confidence: Optional[float] = None
    rf_fallback_used: bool = False
    rf_rationale: str = ""
    deterministic_override: bool = False
    selection_rationale: str = ""
    extracted_features: Dict[str, float] = Field(default_factory=dict)
    feature_importance: Dict[str, float] = Field(default_factory=dict)
    eligibility_checks: List[AlgorithmEligibilityDetail] = Field(default_factory=list)
    rejected_alternatives: List[AlgorithmEligibilityDetail] = Field(default_factory=list)


class AnalyzeProblemRequest(BaseModel):
    problem_text: str = Field(..., min_length=5, max_length=15000)
    structured_data: Optional[Dict[str, Any]] = None
    raw_numerical_notes: Optional[str] = Field(default=None, max_length=15000)


class ClarifyProblemRequest(BaseModel):
    session_id: Optional[str] = None
    previous_formulation: Optional[StructuredFormulation] = None
    problem_text: Optional[str] = Field(default=None, max_length=15000)
    answers: Dict[str, str] = Field(default_factory=dict)
    structured_data: Optional[Dict[str, Any]] = None


class AnalyzeResponse(BaseModel):
    session_id: str
    analysis_status: Literal[
        "ready_to_solve",
        "clarification_required",
        "unsupported_problem",
        "invalid_input",
        "ai_unavailable",
    ]
    supported: bool
    unsupported_reason: Optional[str] = None
    recommended_adapter_needed: Optional[str] = None
    formulation: Optional[StructuredFormulation] = None
    adapter_validation: Dict[str, Any] = Field(
        default_factory=lambda: {"is_valid": False, "error": None}
    )
    selection_preview: Optional[AlgorithmSelectionResult] = None
    error_message: Optional[str] = None


ExplanationLanguage = Literal["en", "hi", "mr", "hinglish"]


class ExplanationKeyMetric(BaseModel):
    label: str
    value: str


class RecommendedSolutionDetail(BaseModel):
    summary_points: List[str] = Field(default_factory=list)
    key_metrics: List[ExplanationKeyMetric] = Field(default_factory=list)


class ExplainGeneralSolutionResponse(BaseModel):
    experiment_id: Optional[str] = None
    provenance_verified: bool = True
    explanation_available: bool
    language: ExplanationLanguage = "en"
    translated_from: Optional[str] = None
    translation_failed: bool = False
    # Human-centric structured sections (A-F)
    problem_question: str = ""
    your_answer: str = ""
    recommended_solution: RecommendedSolutionDetail = Field(default_factory=RecommendedSolutionDetail)
    why_this_solution: str = ""
    what_this_means: str = ""
    important_things_to_know: List[str] = Field(default_factory=list)
    next_steps: List[str] = Field(default_factory=list)
    technical_details: Dict[str, Any] = Field(default_factory=dict)
    # Backward-compatible fields preserved for existing API callers and tests
    summary: str = ""
    decision_breakdown: List[str] = Field(default_factory=list)
    complexity_note: str = ""
    limitations_and_alternatives: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None


class ExplainGeneralSolutionRequest(BaseModel):
    experiment_id: str = Field(..., min_length=1, max_length=64)
    problem_description: Optional[str] = Field(default=None, max_length=15000)
    language: ExplanationLanguage = "en"
    source_explanation: Optional[ExplainGeneralSolutionResponse] = None
    force_refresh: bool = False
    # Optional cross-check fields: verified strictly against stored authoritative record if provided
    problem_id: Optional[str] = None
    selected_algorithm_id: Optional[str] = None
    objective_value: Optional[float] = None
    solution: Optional[Any] = None
    is_feasible: Optional[bool] = None
    is_optimal: Optional[bool] = None
    solution_quality_classification: Optional[str] = None


class SolveGeneralProblemRequest(BaseModel):
    session_id: Optional[str] = None
    problem_id: str
    instance: Dict[str, Any]
    preferred_algorithm_id: Optional[str] = None
    run_comparison: bool = False
    max_steps: int = Field(default=2000, ge=10, le=50000)
    time_limit_sec: float = Field(default=10.0, gt=0.1, le=60.0)
    seed: Optional[int] = 42
    auto_explain: bool = True
    explanation_language: ExplanationLanguage = "en"
    problem_text: Optional[str] = Field(default=None, max_length=15000)
    formulation: Optional[StructuredFormulation] = None


class ExecutionStepSnapshot(BaseModel):
    step: int
    action: str
    current_objective: float
    best_objective: float
    is_feasible: bool = True
    is_improvement: bool = False
    is_optimal: bool = False
    solution_snapshot: Any = None


class SolveGeneralProblemResponse(BaseModel):
    experiment_id: str
    execution_status: Literal["COMPLETED", "TIMEOUT", "INFEASIBLE", "FAILED"]
    termination_reason: str
    problem_id: str
    problem_name: str
    objective_type: str
    selection: AlgorithmSelectionResult
    solution: Any
    objective_value: float
    is_feasible: bool
    validation_error: Optional[str] = None
    validation_details: Dict[str, Any] = Field(default_factory=dict)
    is_optimal_proven: bool
    solution_quality_classification: Literal[
        "Proven Optimal",
        "Feasible Solution",
        "Approximate Solution",
        "Heuristic Solution",
        "No Valid Solution",
    ]
    approximation_guarantee: Optional[str] = None
    elapsed_ms: float
    step_count: int
    metrics: Dict[str, Any] = Field(default_factory=dict)
    logs: List[str] = Field(default_factory=list)
    step_trace: List[ExecutionStepSnapshot] = Field(default_factory=list)
    visualization_data: Optional[Dict[str, Any]] = None
    comparison_results: Optional[List[Dict[str, Any]]] = None
    explanation: Optional[ExplainGeneralSolutionResponse] = None
