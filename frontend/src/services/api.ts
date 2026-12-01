import {
  ProblemMeta,
  ValidationResponse,
  BenchmarkResponse,
  AdaptivePredictResponse,
  ComplexityDetails,
  ComplexityScalingPoint,
  AIStatusResponse,
  AnalyzeResponse,
  ExplanationLanguage,
  StructuredFormulation,
  SolveGeneralProblemResponse,
  ExplainGeneralSolutionResponse
} from '../types';

const API_BASE = '/api';

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_BASE}/health`);
    return res.ok;
  } catch {
    return false;
  }
}

export async function fetchProblems(): Promise<ProblemMeta[]> {
  const res = await fetch(`${API_BASE}/problems`);
  if (!res.ok) throw new Error('Failed to load problems');
  return res.json();
}

export async function fetchProblemMetadata(problemId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/problems/${problemId}/metadata`);
  if (!res.ok) throw new Error(`Failed to load metadata for ${problemId}`);
  return res.json();
}

export async function generateInstance(problemId: string, params: Record<string, any> = {}, seed?: number): Promise<any> {
  const res = await fetch(`${API_BASE}/instances/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ problem_id: problemId, params, seed }),
  });
  if (!res.ok) throw new Error('Failed to generate instance');
  return res.json();
}

export async function validateSolution(problemId: string, instance: any, solution: any): Promise<ValidationResponse> {
  const res = await fetch(`${API_BASE}/solutions/validate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ problem_id: problemId, instance, solution }),
  });
  if (!res.ok) throw new Error('Failed to validate solution');
  return res.json();
}

export async function getVisualizationData(problemId: string, instance: any, solution?: any, stepData?: any): Promise<any> {
  const res = await fetch(`${API_BASE}/visualizations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ problem_id: problemId, instance, solution, step_data: stepData }),
  });
  if (!res.ok) throw new Error('Failed to load visualization data');
  return res.json();
}

export async function createExperiment(
  problemId: string,
  algorithmId: string,
  instance: any,
  maxSteps: number = 1000,
  timeLimitSec: number = 10,
  seed?: number,
  stepDelayMs: number = 50
): Promise<{ experiment_id: string; status: string }> {
  const res = await fetch(`${API_BASE}/experiments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      problem_id: problemId,
      algorithm_id: algorithmId,
      instance,
      max_steps: maxSteps,
      time_limit_sec: timeLimitSec,
      seed,
      step_delay_ms: stepDelayMs,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to create experiment' }));
    throw new Error(err.detail || 'Failed to create experiment');
  }
  return res.json();
}

export async function startExperiment(experimentId: string): Promise<void> {
  await fetch(`${API_BASE}/experiments/${experimentId}/start`, { method: 'POST' });
}

export async function pauseExperiment(experimentId: string): Promise<void> {
  await fetch(`${API_BASE}/experiments/${experimentId}/pause`, { method: 'POST' });
}

export async function resumeExperiment(experimentId: string): Promise<void> {
  await fetch(`${API_BASE}/experiments/${experimentId}/resume`, { method: 'POST' });
}

export async function stepExperiment(experimentId: string): Promise<void> {
  await fetch(`${API_BASE}/experiments/${experimentId}/step`, { method: 'POST' });
}

export async function cancelExperiment(experimentId: string): Promise<void> {
  await fetch(`${API_BASE}/experiments/${experimentId}/cancel`, { method: 'POST' });
}

export function connectExperimentWebSocket(
  experimentId: string,
  onMessage: (event: any) => void,
  onError?: (err: any) => void,
  onClose?: () => void
): WebSocket {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws/experiments/ws/${experimentId}`;
  const ws = new WebSocket(wsUrl);

  ws.onmessage = (msg) => {
    try {
      const data = JSON.parse(msg.data);
      onMessage(data);
    } catch (e) {
      console.error('Failed to parse WebSocket message', e);
    }
  };

  if (onError) ws.onerror = onError;
  if (onClose) ws.onclose = onClose;

  return ws;
}

export async function runBenchmark(
  problemId: string,
  algorithmIds: string[],
  instance: any,
  trials: number = 3,
  seed: number = 42
): Promise<BenchmarkResponse> {
  const res = await fetch(`${API_BASE}/benchmarks`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      problem_id: problemId,
      algorithm_ids: algorithmIds,
      instance,
      trials,
      seed,
    }),
  });
  if (!res.ok) throw new Error('Benchmark execution failed');
  return res.json();
}

export async function fetchBenchmarks(problemId?: string): Promise<any[]> {
  const url = problemId ? `${API_BASE}/benchmarks?problem_id=${problemId}` : `${API_BASE}/benchmarks`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to load benchmarks');
  return res.json();
}

export async function fetchBenchmark(benchmarkId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/benchmarks/${benchmarkId}`);
  if (!res.ok) throw new Error(`Failed to load benchmark ${benchmarkId}`);
  return res.json();
}

export async function predictAdaptive(problemId: string, instance: any): Promise<AdaptivePredictResponse> {
  const res = await fetch(`${API_BASE}/adaptive/predict`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ problem_id: problemId, instance }),
  });
  if (!res.ok) throw new Error('Adaptive prediction failed');
  return res.json();
}

export async function fetchComplexity(problemId: string, algorithmId: string): Promise<ComplexityDetails> {
  const res = await fetch(`${API_BASE}/complexity/${problemId}/${algorithmId}`);
  if (!res.ok) throw new Error('Failed to load complexity data');
  return res.json();
}

export async function runEmpiricalScaling(
  problemId: string,
  algorithmId: string,
  nValues: number[]
): Promise<{ scaling_points: ComplexityScalingPoint[] }> {
  const res = await fetch(`${API_BASE}/complexity/empirical`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      problem_id: problemId,
      algorithm_id: algorithmId,
      n_values: nValues,
    }),
  });
  if (!res.ok) throw new Error('Failed to run empirical scaling');
  return res.json();
}

export async function fetchHistory(problemId?: string, limit: number = 50): Promise<any[]> {
  const url = problemId ? `${API_BASE}/history?problem_id=${problemId}&limit=${limit}` : `${API_BASE}/history?limit=${limit}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to load history');
  return res.json();
}

export async function rerunExperiment(experimentId: string): Promise<any> {
  const res = await fetch(`${API_BASE}/history/${experimentId}/rerun`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reproduce experiment');
  return res.json();
}

export class AIServiceUnavailableError extends Error {
  setupInstructions: string[];
  constructor(message: string, setupInstructions: string[] = []) {
    super(message);
    this.name = 'AIServiceUnavailableError';
    this.setupInstructions = setupInstructions;
  }
}

export async function fetchAIStatus(): Promise<AIStatusResponse> {
  const res = await fetch(`${API_BASE}/ai/status`);
  if (!res.ok) throw new Error('Failed to check AI service status');
  return res.json();
}

export async function analyzeGeneralProblem(
  problemText: string,
  structuredData?: Record<string, any> | null,
  rawNumericalNotes?: string
): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/general-solver/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      problem_text: problemText,
      structured_data: structuredData || null,
      raw_numerical_notes: rawNumericalNotes || null,
    }),
  });
  if (res.status === 503) {
    const err = await res.json().catch(() => ({ detail: 'Local llama.cpp AI service unavailable' }));
    throw new AIServiceUnavailableError(err.detail || 'Local llama.cpp AI service unavailable', err.setup_instructions || []);
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Problem analysis failed' }));
    throw new Error(err.detail || 'Problem analysis failed');
  }
  return res.json();
}

export async function clarifyGeneralProblem(
  sessionId: string,
  previousFormulation: StructuredFormulation | null,
  problemText: string,
  answers: Record<string, string>,
  structuredData?: Record<string, any> | null
): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/general-solver/clarify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      previous_formulation: previousFormulation,
      problem_text: problemText,
      answers,
      structured_data: structuredData || null,
    }),
  });
  if (res.status === 503) {
    const err = await res.json().catch(() => ({ detail: 'Local llama.cpp AI service unavailable' }));
    throw new AIServiceUnavailableError(err.detail || 'Local llama.cpp AI service unavailable', err.setup_instructions || []);
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Clarification processing failed' }));
    throw new Error(err.detail || 'Clarification processing failed');
  }
  return res.json();
}

export async function solveGeneralProblem(payload: {
  session_id?: string;
  problem_id: string;
  instance: Record<string, any>;
  preferred_algorithm_id?: string | null;
  run_comparison?: boolean;
  max_steps?: number;
  time_limit_sec?: number;
  seed?: number;
  auto_explain?: boolean;
  explanation_language?: ExplanationLanguage;
  problem_text?: string;
  formulation?: StructuredFormulation | null;
}): Promise<SolveGeneralProblemResponse> {
  const res = await fetch(`${API_BASE}/general-solver/solve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Optimization execution failed' }));
    throw new Error(err.detail || 'Optimization execution failed');
  }
  return res.json();
}

export async function explainGeneralSolution(payload: {
  experiment_id: string;
  problem_description?: string;
  language?: ExplanationLanguage;
  source_explanation?: ExplainGeneralSolutionResponse | null;
  force_refresh?: boolean;
  problem_id?: string;
  selected_algorithm_id?: string;
  objective_value?: number;
  is_feasible?: boolean;
  is_optimal?: boolean;
  solution_quality_classification?: string;
}): Promise<ExplainGeneralSolutionResponse> {
  const res = await fetch(`${API_BASE}/general-solver/explain`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Explanation request failed' }));
    throw new Error(err.detail || 'Explanation request failed');
  }
  return res.json();
}
