export interface AlgorithmMeta {
  algorithm_id: string;
  name: string;
  type: 'exact' | 'greedy' | 'backtracking' | 'branch_and_bound' | 'local_search' | 'heuristic';
  time_complexity: string;
  space_complexity: string;
  description: string;
}

export interface ProblemMeta {
  problem_id: string;
  name: string;
  category: string;
  objective_type: 'maximize' | 'minimize';
  complexity_class: string;
  description: string;
  capabilities: string[];
  compatible_algorithms: AlgorithmMeta[];
  default_instance?: any;
}

export interface ValidationResponse {
  is_feasible: boolean;
  objective: number;
  error_message?: string;
  violations: Record<string, any>;
}

export interface ExperimentEvent {
  event_type: 'started' | 'step' | 'improvement' | 'paused' | 'resumed' | 'completed' | 'cancelled' | 'error';
  experiment_id: string;
  status: 'IDLE' | 'PREPARING' | 'RUNNING' | 'PAUSED' | 'COMPLETED' | 'CANCELLED' | 'FAILED';
  step: number;
  current_solution: any;
  current_objective: number;
  best_solution: any;
  best_objective: number;
  feasibility: boolean;
  is_optimal: boolean;
  elapsed_ms: number;
  metrics: Record<string, any>;
  state_data: Record<string, any>;
  log: string;
}

export interface AlgorithmBenchmarkResult {
  algorithm_id: string;
  algorithm_name: string;
  algorithm_type: string;
  best_objective: number;
  mean_objective: number;
  median_objective: number;
  std_objective: number;
  mean_runtime_ms: number;
  median_runtime_ms: number;
  success_rate: number;
  feasibility_rate: number;
  optimality_gap_percent?: number;
  history_curves: { step: number; objective: number; elapsed_ms: number }[][];
  raw_runs: {
    trial: number;
    seed?: number;
    objective: number;
    runtime_ms: number;
    feasibility: boolean;
    is_optimal: boolean;
  }[];
}

export interface BenchmarkResponse {
  id: string;
  problem_id: string;
  instance: any;
  reference_optimum?: number;
  results: AlgorithmBenchmarkResult[];
  created_at: string;
}

export interface AdaptivePredictResponse {
  problem_id: string;
  extracted_features: Record<string, number>;
  predicted_best_algorithm: string;
  confidence: number;
  feature_importance: Record<string, number>;
  rationale: string;
  fallback_policy_used: boolean;
}

export interface ComplexityDetails {
  algorithm_id: string;
  name: string;
  problem_id: string;
  algorithm_type: string;
  theoretical_time_best: string;
  theoretical_time_avg: string;
  theoretical_time_worst: string;
  theoretical_space: string;
  assumptions: string;
  invariants: string;
  pseudocode: string;
}

export interface ComplexityScalingPoint {
  n: number;
  mean_runtime_ms: number;
  theoretical_op_count: number;
}

export interface AIStatusResponse {
  ai_provider: string;
  ai_enabled: boolean;
  service_available: boolean;
  model_available: boolean;
  configured_model: string;
  base_url: string;
  available_models: string[];
  status_code: 'ready' | 'model_missing' | 'service_unavailable' | 'error';
  message: string;
  setup_instructions: string[];
}

export interface ClarificationQuestion {
  field_id: string;
  question: string;
  expected_format: string;
  required: boolean;
}

export interface StructuredFormulation {
  problem_title: string;
  problem_description: string;
  domain: string;
  problem_id: string;
  problem_type: string;
  objective: string;
  optimization_type: string;
  variables: Record<string, any>;
  constraints: Record<string, any>;
  input_data: Record<string, any>;
  user_supplied_data: Record<string, any>;
  missing_information: string[];
  clarification_questions: ClarificationQuestion[];
  assumptions: string[];
  candidate_algorithms: string[];
  confidence?: number | null;
}

export interface AlgorithmEligibilityDetail {
  algorithm_id: string;
  name: string;
  algorithm_type: string;
  is_exact: boolean;
  eligible: boolean;
  rejection_reason?: string | null;
  time_complexity: string;
  space_complexity: string;
}

export interface AlgorithmSelectionResult {
  problem_id: string;
  selected_algorithm_id: string;
  selected_algorithm_name: string;
  selected_algorithm_type: string;
  is_exact_algorithm: boolean;
  time_complexity: string;
  space_complexity: string;
  rf_predicted_algorithm: string;
  rf_confidence?: number | null;
  rf_fallback_used: boolean;
  rf_rationale: string;
  deterministic_override: boolean;
  selection_rationale: string;
  extracted_features: Record<string, number>;
  feature_importance: Record<string, number>;
  eligibility_checks: AlgorithmEligibilityDetail[];
  rejected_alternatives: AlgorithmEligibilityDetail[];
}

export type GeneralAnalysisStatus =
  | 'ready_to_solve'
  | 'clarification_required'
  | 'unsupported_problem'
  | 'invalid_input'
  | 'ai_unavailable';

export interface AnalyzeResponse {
  session_id: string;
  analysis_status: GeneralAnalysisStatus;
  supported: boolean;
  unsupported_reason?: string | null;
  recommended_adapter_needed?: string | null;
  formulation?: StructuredFormulation | null;
  adapter_validation: {
    is_valid: boolean;
    error?: string | null;
  };
  selection_preview?: AlgorithmSelectionResult | null;
  error_message?: string | null;
}

export type ExplanationLanguage = 'en' | 'hi' | 'mr' | 'hinglish';

export interface ExplanationKeyMetric {
  label: string;
  value: string;
}

export interface RecommendedSolutionDetail {
  summary_points: string[];
  key_metrics: ExplanationKeyMetric[];
}

export interface ExplainGeneralSolutionResponse {
  experiment_id?: string | null;
  provenance_verified?: boolean;
  explanation_available: boolean;
  language?: ExplanationLanguage;
  translated_from?: string | null;
  translation_failed?: boolean;
  problem_question?: string;
  your_answer?: string;
  recommended_solution?: RecommendedSolutionDetail;
  why_this_solution?: string;
  what_this_means?: string;
  important_things_to_know?: string[];
  next_steps?: string[];
  technical_details?: Record<string, any>;
  summary: string;
  decision_breakdown: string[];
  complexity_note: string;
  limitations_and_alternatives: string[];
  error_message?: string | null;
}

export type SolutionQualityClassification =
  | 'Proven Optimal'
  | 'Feasible Solution'
  | 'Approximate Solution'
  | 'Heuristic Solution'
  | 'No Valid Solution';

export interface ExecutionStepSnapshot {
  step: number;
  action: string;
  current_objective: number;
  best_objective: number;
  is_feasible: boolean;
  is_improvement: boolean;
  is_optimal: boolean;
  solution_snapshot: any;
}

export interface SolveGeneralProblemResponse {
  experiment_id: string;
  execution_status: 'COMPLETED' | 'TIMEOUT' | 'INFEASIBLE' | 'FAILED';
  termination_reason: string;
  problem_id: string;
  problem_name: string;
  objective_type: 'maximize' | 'minimize';
  selection: AlgorithmSelectionResult;
  solution: any;
  objective_value: number;
  is_feasible: boolean;
  validation_error?: string | null;
  validation_details: Record<string, any>;
  is_optimal_proven: boolean;
  solution_quality_classification: SolutionQualityClassification;
  approximation_guarantee?: string | null;
  elapsed_ms: number;
  step_count: number;
  metrics: Record<string, any>;
  logs: string[];
  step_trace?: ExecutionStepSnapshot[];
  visualization_data?: Record<string, any> | null;
  comparison_results?: AlgorithmBenchmarkResult[] | null;
  explanation?: ExplainGeneralSolutionResponse | null;
}
