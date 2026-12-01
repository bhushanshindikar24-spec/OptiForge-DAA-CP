import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Cpu,
  Download,
  ExternalLink,
  Globe,
  HelpCircle,
  Layers,
  Loader2,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Terminal,
  Wrench,
  XCircle,
} from 'lucide-react';
import { useApp } from '../context/AppContext';
import {
  ModelSceneCanvas,
  PROBLEM_PLAIN_DESCRIPTIONS,
} from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';
import { Cube3DAccent } from '../components/Cube3DAccent';
import { StepByStepPlayback } from '../components/StepByStepPlayback';
import { AlgorithmComparisonVisual } from '../components/AlgorithmComparisonVisual';
import { WorkedDerivationSheet } from '../components/WorkedDerivationSheet';
import {
  downloadJsonFile,
  exportGeneralSolutionPdf,
} from '../utils/reportExporter';
import {
  AIServiceUnavailableError,
  analyzeGeneralProblem,
  clarifyGeneralProblem,
  explainGeneralSolution,
  fetchAIStatus,
  solveGeneralProblem,
} from '../services/api';
import {
  AIStatusResponse,
  AnalyzeResponse,
  ExplainGeneralSolutionResponse,
  ExplanationLanguage,
  SolveGeneralProblemResponse,
} from '../types';

const EXPLANATION_LANGUAGES: { id: ExplanationLanguage; label: string; badge: string }[] = [
  { id: 'en', label: 'English', badge: 'EN' },
  { id: 'hi', label: 'हिन्दी (Hindi)', badge: 'HI' },
  { id: 'mr', label: 'मराठी (Marathi)', badge: 'MR' },
  { id: 'hinglish', label: 'Hinglish', badge: 'HG' },
];

const LOCALIZED_EXPLANATION_LABELS: Record<
  ExplanationLanguage,
  {
    panelTitle: string;
    questionHeading: string;
    secA: string;
    secB: string;
    secC: string;
    secD: string;
    secE: string;
    secF: string;
    translating: string;
    loadingDesc: string;
    refreshBtn: string;
  }
> = {
  en: {
    panelTitle: 'Plain-Language Interpretation',
    questionHeading: 'Your Question',
    secA: 'A. Your Answer',
    secB: 'B. Recommended Solution',
    secC: 'C. Why This Solution?',
    secD: 'D. What This Means in Real Life',
    secE: 'E. Important Things to Know',
    secF: 'F. What Should You Do Next?',
    translating: 'Generating...',
    loadingDesc: 'Generating plain-language explanation with Qwen3...',
    refreshBtn: 'Explain / Refresh with Qwen3',
  },
  hi: {
    panelTitle: 'सरल भाषा में व्याख्या (Hindi)',
    questionHeading: 'आपका प्रश्न / समस्या',
    secA: 'A. आपका उत्तर',
    secB: 'B. सुझाया गया समाधान',
    secC: 'C. यह समाधान क्यों बेहतर है?',
    secD: 'D. वास्तविक जीवन में इसका अर्थ',
    secE: 'E. ध्यान रखने योग्य मुख्य बातें',
    secF: 'F. आगे क्या करें?',
    translating: 'अनुवाद हो रहा है...',
    loadingDesc: 'आपका प्रश्न और उत्तर हिन्दी में अनुवाद हो रहा है...',
    refreshBtn: 'हिन्दी में पुनः समझाएं',
  },
  mr: {
    panelTitle: 'सोप्या भाषेत स्पष्टीकरण (Marathi)',
    questionHeading: 'तुमचा प्रश्न / समस्या',
    secA: 'A. तुमचे उत्तर',
    secB: 'B. सुचवलेले उपाय',
    secC: 'C. हा उपाय का योग्य आहे?',
    secD: 'D. प्रत्यक्ष जीवनातील उपयोग',
    secE: 'E. लक्षात ठेवण्याच्या महत्त्वाच्या गोष्टी',
    secF: 'F. पुढे काय करावे?',
    translating: 'भाषांतर होत आहे...',
    loadingDesc: 'तुमचा प्रश्न आणि उत्तर मराठीत भाषांतरित होत आहे...',
    refreshBtn: 'मराठीत पुन्हा समजावून सांगा',
  },
  hinglish: {
    panelTitle: 'Aasaan Hinglish Mein Samajh',
    questionHeading: 'Aapka Sawal / Problem',
    secA: 'A. Aapka Jawab',
    secB: 'B. Sahi Solution aur Mukhya Metrics',
    secC: 'C. Yeh Solution Kyun Best Hai?',
    secD: 'D. Real Life Mein Iska Matlab',
    secE: 'E. Dhyan Rakhne Wali Baatein',
    secF: 'F. Aage Kya Karein?',
    translating: 'Hinglish ban raha hai...',
    loadingDesc: 'Aapka sawal aur jawab aasaan Hinglish mein tayar ho raha hai...',
    refreshBtn: 'Hinglish Mein Refresh Karein',
  },
};

type SolverUIState =
  | 'Ready'
  | 'Analyzing'
  | 'Clarification required'
  | 'Unsupported problem'
  | 'Ready to solve'
  | 'Executing'
  | 'Solution validated'
  | 'Approximate solution'
  | 'Infeasible solution'
  | 'AI service unavailable'
  | 'Execution error';

interface SamplePrompt {
  label: string;
  tag: string;
  description: string;
  notes: string;
}

const SAMPLE_PROBLEMS: SamplePrompt[] = [
  {
    label: 'Hospital Equipment (Complete)',
    tag: 'Knapsack • Ready',
    description:
      'A hospital has a budget of 50 million USD to buy medical equipment and wants to maximize total patient benefit without exceeding the budget. Candidate equipment: MRI Scanner (cost 20, benefit 100), Ventilator Pack (cost 10, benefit 60), Cryo Sterilizer (cost 30, benefit 120), Surgical Monitor (cost 15, benefit 75), ICU Pump (cost 8, benefit 55).',
    notes: 'Capacity = 50; 5 indivisible equipment units with explicit cost and benefit.',
  },
  {
    label: 'Hospital Equipment (Missing Data)',
    tag: 'Knapsack • Clarification Demo',
    description:
      'A hospital has a limited budget and needs to purchase medical equipment. Each equipment item has a different cost and benefit. Select equipment to maximize total benefit without exceeding the budget.',
    notes: '',
  },
  {
    label: 'Delivery Route (TSP)',
    tag: 'TSP • Coordinates',
    description:
      'A delivery van starts at Warehouse (0, 0) and must visit Customer North (10, 40), Customer East (50, 35), Customer South (45, 5), and Customer West (12, 10) before returning to Warehouse while minimizing total Euclidean distance.',
    notes: 'Start at city index 0 (Warehouse).',
  },
  {
    label: 'Exam Conflict Scheduling',
    tag: 'Graph Coloring',
    description:
      'A college needs to assign minimum exam time slots for subjects Math, Physics, Chemistry, Biology, and Economics so overlapping courses do not clash. Conflicting subject pairs with shared students: Math-Physics, Physics-Chemistry, Math-Biology, Chemistry-Economics, Biology-Economics.',
    notes: '',
  },
  {
    label: 'Warehouse Packing (Bin Packing)',
    tag: 'Bin Packing',
    description:
      'A warehouse needs to pack 6 packages of sizes 45, 35, 55, 20, 40, and 60 into identical shipping containers of fixed capacity 100 while using the minimum number of containers.',
    notes: '',
  },
  {
    label: 'Ambulance Stations (Facility)',
    tag: 'Facility Location',
    description:
      'A city health department needs to decide which ambulance stations to open to serve six emergency areas (Area A through Area F) at minimum total opening and travel cost. Candidate stations: Location 1 at (10, 10) opening cost 50, Location 2 at (50, 50) opening cost 40, Location 3 at (90, 20) opening cost 55. Emergency areas: Area A (45, 52), Area B (52, 48), Area C (48, 55), Area D (54, 46), Area E (49, 51), Area F (51, 49).',
    notes: 'Facilities have opening_cost and (x, y) coordinates; customers have (x, y) coordinates.',
  },
  {
    label: 'Portfolio Quadratic / Continuous LP',
    tag: 'Unsupported Demo',
    description:
      'Find continuous fractional investment weights x1, x2, x3 >= 0 summing to 1.0 that minimize portfolio return variance subject to expected return >= 8.5%.',
    notes: '',
  },
];

export const GeneralSolverView: React.FC = () => {
  const { loadCustomInstanceInLab, showToast } = useApp();

  // AI Service Status
  const [aiStatus, setAiStatus] = useState<AIStatusResponse | null>(null);
  const [checkingAI, setCheckingAI] = useState<boolean>(false);

  // Inputs
  const [problemText, setProblemText] = useState<string>('');
  const [rawNumericalNotes, setRawNumericalNotes] = useState<string>('');
  const [structuredJsonText, setStructuredJsonText] = useState<string>('');
  const [showAdvancedInput, setShowAdvancedInput] = useState<boolean>(false);

  // Workflow state
  const [uiState, setUiState] = useState<SolverUIState>('Ready');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [setupInstructions, setSetupInstructions] = useState<string[]>([]);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [clarificationAnswers, setClarificationAnswers] = useState<Record<string, string>>({});
  const [freeClarificationNote, setFreeClarificationNote] = useState<string>('');

  // Editable validated instance + selection options
  const [editableInstanceJson, setEditableInstanceJson] = useState<string>('');
  const [preferredAlgId, setPreferredAlgId] = useState<string>('');
  const [runComparison, setRunComparison] = useState<boolean>(true);
  const [autoExplain, setAutoExplain] = useState<boolean>(true);

  // Results
  const [solveResult, setSolveResult] = useState<SolveGeneralProblemResponse | null>(null);
  const [solvedInstanceData, setSolvedInstanceData] = useState<any>(null);
  const [previewView3D, setPreviewView3D] = useState<boolean>(true);
  const [selectedLanguage, setSelectedLanguage] = useState<ExplanationLanguage>('en');
  const [explanationsByLang, setExplanationsByLang] = useState<
    Partial<Record<ExplanationLanguage, ExplainGeneralSolutionResponse>>
  >({});
  const [translationError, setTranslationError] = useState<string | null>(null);
  const [isExplaining, setIsExplaining] = useState<boolean>(false);
  const [busySeconds, setBusySeconds] = useState<number>(0);

  const refreshAIStatus = async () => {
    try {
      setCheckingAI(true);
      const status = await fetchAIStatus();
      setAiStatus(status);
      if (status.status_code !== 'ready') {
        setSetupInstructions(status.setup_instructions || []);
      } else {
        setSetupInstructions([]);
      }
    } catch (err: any) {
      setAiStatus({
        ai_provider: 'llama_cpp',
        ai_enabled: true,
        service_available: false,
        model_available: false,
        configured_model: 'qwen3-4b',
        base_url: 'http://127.0.0.1:8080',
        available_models: [],
        status_code: 'service_unavailable',
        message: err?.message || 'Unable to verify local llama.cpp AI status from backend.',
        setup_instructions: [
          'Download llama.cpp Windows CUDA/CPU build from https://github.com/ggml-org/llama.cpp/releases',
          'Start server: llama-server -m ./models/Qwen3-4B-Q4_K_M.gguf --host 127.0.0.1 --port 8080 --alias qwen3-4b -c 2048 -ngl 99 -fa on',
        ],
      });
    } finally {
      setCheckingAI(false);
    }
  };

  useEffect(() => {
    refreshAIStatus();
  }, []);

  const parseStructuredJson = (): Record<string, any> | null => {
    if (!structuredJsonText.trim()) return null;
    try {
      const parsed = JSON.parse(structuredJsonText);
      if (typeof parsed !== 'object' || Array.isArray(parsed) || parsed === null) {
        throw new Error('Structured data must be a JSON object.');
      }
      return parsed;
    } catch (err: any) {
      throw new Error(`Invalid Structured JSON: ${err.message}`);
    }
  };

  const applyAnalysisResponse = (res: AnalyzeResponse) => {
    setAnalysis(res);
    setSolveResult(null);
    setSolvedInstanceData(null);
    setExplanationsByLang({});
    setTranslationError(null);
    setSelectedLanguage('en');
    setClarificationAnswers({});
    setFreeClarificationNote('');

    if (res.formulation?.input_data && Object.keys(res.formulation.input_data).length > 0) {
      setEditableInstanceJson(JSON.stringify(res.formulation.input_data, null, 2));
    } else {
      setEditableInstanceJson('');
    }

    if (res.selection_preview) {
      setPreferredAlgId(res.selection_preview.selected_algorithm_id);
    } else {
      setPreferredAlgId('');
    }

    if (res.analysis_status === 'ready_to_solve') {
      setUiState('Ready to solve');
    } else if (res.analysis_status === 'clarification_required') {
      setUiState('Clarification required');
    } else if (res.analysis_status === 'unsupported_problem') {
      setUiState('Unsupported problem');
    } else if (res.analysis_status === 'ai_unavailable') {
      setUiState('AI service unavailable');
    } else {
      setUiState('Execution error');
      if (res.error_message) {
        setErrorMsg(res.error_message);
      }
    }
  };

  const handleAnalyze = async () => {
    if (!problemText.trim() || problemText.trim().length < 5) {
      setErrorMsg('Please describe your optimization problem in at least 5 characters.');
      return;
    }

    let parsedStruct: Record<string, any> | null = null;
    try {
      parsedStruct = parseStructuredJson();
    } catch (err: any) {
      setErrorMsg(err.message);
      return;
    }

    setErrorMsg(null);
    setSolveResult(null);
    setExplanationsByLang({});
    setTranslationError(null);
    setSelectedLanguage('en');
    setUiState('Analyzing');

    try {
      const res = await analyzeGeneralProblem(problemText, parsedStruct, rawNumericalNotes);
      applyAnalysisResponse(res);
      showToast('AI analysis complete');
    } catch (err: any) {
      if (err instanceof AIServiceUnavailableError) {
        setUiState('AI service unavailable');
        setErrorMsg(err.message);
        setSetupInstructions(err.setupInstructions);
      } else {
        setUiState('Execution error');
        setErrorMsg(err.message || 'Analysis failed.');
      }
      showToast(err.message || 'Analysis failed');
    }
  };

  const handleSubmitClarification = async () => {
    if (!analysis) return;

    const mergedAnswers: Record<string, string> = { ...clarificationAnswers };
    if (freeClarificationNote.trim()) {
      mergedAnswers['additional_details'] = freeClarificationNote.trim();
    }

    const hasAnyAnswer = Object.values(mergedAnswers).some((v) => v.trim().length > 0);
    if (!hasAnyAnswer && !structuredJsonText.trim()) {
      setErrorMsg('Please answer at least one clarification question or provide additional details.');
      return;
    }

    let parsedStruct: Record<string, any> | null = null;
    try {
      parsedStruct = parseStructuredJson();
    } catch (err: any) {
      setErrorMsg(err.message);
      return;
    }

    setErrorMsg(null);
    setUiState('Analyzing');

    try {
      const res = await clarifyGeneralProblem(
        analysis.session_id,
        analysis.formulation || null,
        problemText,
        mergedAnswers,
        parsedStruct
      );
      applyAnalysisResponse(res);
      showToast('Updated structured formulation');
    } catch (err: any) {
      if (err instanceof AIServiceUnavailableError) {
        setUiState('AI service unavailable');
        setErrorMsg(err.message);
        setSetupInstructions(err.setupInstructions);
      } else {
        setUiState('Clarification required');
        setErrorMsg(err.message || 'Clarification failed.');
      }
    }
  };

  const handleSolve = async (overrideAlgorithmId?: string) => {
    if (!analysis?.formulation?.problem_id || !analysis.supported) return;

    const targetAlgorithmId =
      typeof overrideAlgorithmId === 'string' && overrideAlgorithmId.length > 0
        ? overrideAlgorithmId
        : preferredAlgId;
    if (typeof overrideAlgorithmId === 'string' && overrideAlgorithmId.length > 0) {
      setPreferredAlgId(overrideAlgorithmId);
    }

    let instanceObj: Record<string, any>;
    try {
      instanceObj = editableInstanceJson.trim()
        ? JSON.parse(editableInstanceJson)
        : analysis.formulation.input_data;
    } catch (err: any) {
      setErrorMsg(`Invalid instance JSON before solving: ${err.message}`);
      setUiState('Execution error');
      return;
    }

    setErrorMsg(null);
    setSolveResult(null);
    setExplanationsByLang({});
    setTranslationError(null);
    setSelectedLanguage('en');
    setUiState('Executing');

    try {
      const result = await solveGeneralProblem({
        session_id: analysis.session_id,
        problem_id: analysis.formulation.problem_id,
        instance: instanceObj,
        preferred_algorithm_id: targetAlgorithmId || null,
        run_comparison: runComparison,
        // Never block algorithm execution waiting on LLM narrative; fetch AI explanation non-blocking below
        auto_explain: false,
        explanation_language: 'en',
        problem_text: problemText,
        formulation: analysis.formulation,
      });

      setSolveResult(result);
      setSolvedInstanceData(instanceObj);
      if (result.explanation) {
        const expLang: ExplanationLanguage = result.explanation.language || 'en';
        if (result.explanation.explanation_available) {
          setExplanationsByLang({ [expLang]: result.explanation });
          setSelectedLanguage(expLang);
        }
      }

      if (!result.is_feasible || result.execution_status === 'INFEASIBLE') {
        setUiState('Infeasible solution');
      } else if (result.is_optimal_proven) {
        setUiState('Solution validated');
      } else {
        setUiState('Approximate solution');
      }

      showToast(`Executed ${result.selection.selected_algorithm_name}`);

      // Fire background Qwen3 explanation cleanly so results + 3D/2D + math sheet appear in < 1s
      if (autoExplain && aiStatus?.status_code === 'ready' && result.is_feasible) {
        void requestExplanation('en', false, result);
      }
    } catch (err: any) {
      setUiState('Execution error');
      setErrorMsg(err.message || 'Optimization execution error.');
      showToast(`Execution error: ${err.message}`);
    }
  };

  const requestExplanation = async (
    targetLang: ExplanationLanguage,
    forceRefresh: boolean = false,
    overrideSolve?: SolveGeneralProblemResponse
  ) => {
    const activeSolve = overrideSolve || solveResult;
    if (!activeSolve || !activeSolve.experiment_id) return;
    const baseEnglish =
      explanationsByLang.en ||
      (activeSolve.explanation?.explanation_available &&
      (activeSolve.explanation.language || 'en') === 'en'
        ? activeSolve.explanation
        : null);

    // Client cache hit when switching language without forceRefresh -> 0 network/solver calls
    if (!forceRefresh && explanationsByLang[targetLang]?.explanation_available) {
      setTranslationError(null);
      setSelectedLanguage(targetLang);
      return;
    }

    setTranslationError(null);
    setSelectedLanguage(targetLang);
    setIsExplaining(true);
    try {
      const exp = await explainGeneralSolution({
        experiment_id: activeSolve.experiment_id,
        problem_description:
          problemText || analysis?.formulation?.problem_description || activeSolve.problem_name,
        language: targetLang,
        source_explanation: targetLang !== 'en' ? baseEnglish : null,
        force_refresh: forceRefresh,
        problem_id: activeSolve.problem_id,
        selected_algorithm_id: activeSolve.selection.selected_algorithm_id,
        objective_value: activeSolve.objective_value,
        is_feasible: activeSolve.is_feasible,
        is_optimal: activeSolve.is_optimal_proven,
        solution_quality_classification: activeSolve.solution_quality_classification,
      });

      if (exp.explanation_available) {
        setExplanationsByLang((prev) => ({ ...prev, [targetLang]: exp }));
        setSelectedLanguage(targetLang);
      } else if (targetLang !== 'en' && baseEnglish?.explanation_available) {
        const langLabel =
          EXPLANATION_LANGUAGES.find((l) => l.id === targetLang)?.label || targetLang;
        setSelectedLanguage('en');
        setTranslationError(
          `Could not translate into ${langLabel} (${exp.error_message || 'translation failed'}). Retaining the verified English explanation.`
        );
      } else {
        setExplanationsByLang((prev) => ({ ...prev, [targetLang]: exp }));
        setSelectedLanguage(targetLang);
      }
    } catch (err: any) {
      if (targetLang !== 'en' && baseEnglish?.explanation_available) {
        const langLabel =
          EXPLANATION_LANGUAGES.find((l) => l.id === targetLang)?.label || targetLang;
        setSelectedLanguage('en');
        setTranslationError(
          `Could not translate into ${langLabel} (${err.message || 'request failed'}). Retaining the verified English explanation.`
        );
      } else {
        setExplanationsByLang((prev) => ({
          ...prev,
          [targetLang]: {
            experiment_id: activeSolve.experiment_id,
            provenance_verified: false,
            explanation_available: false,
            language: targetLang,
            summary: '',
            decision_breakdown: [],
            complexity_note: '',
            limitations_and_alternatives: [],
            error_message: err.message || 'Could not generate AI explanation.',
          },
        }));
      }
    } finally {
      setIsExplaining(false);
    }
  };

  const handleExplainOnDemand = async () => {
    const alreadyLoaded = Boolean(explanationsByLang[selectedLanguage]?.explanation_available);
    await requestExplanation(selectedLanguage, alreadyLoaded);
  };

  const handleLanguageChange = async (lang: ExplanationLanguage) => {
    if (isExplaining) return;
    await requestExplanation(lang, false);
  };

  const handleOpenInLab = async () => {
    if (!solveResult) return;
    let instanceObj: Record<string, any>;
    try {
      instanceObj = editableInstanceJson.trim()
        ? JSON.parse(editableInstanceJson)
        : analysis?.formulation?.input_data || {};
    } catch {
      instanceObj = analysis?.formulation?.input_data || {};
    }
    await loadCustomInstanceInLab(
      solveResult.problem_id,
      instanceObj,
      solveResult.selection.selected_algorithm_id,
      solveResult.solution
    );
  };

  const handleResetAll = () => {
    setProblemText('');
    setRawNumericalNotes('');
    setStructuredJsonText('');
    setAnalysis(null);
    setSolveResult(null);
    setSolvedInstanceData(null);
    setExplanationsByLang({});
    setTranslationError(null);
    setSelectedLanguage('en');
    setErrorMsg(null);
    setEditableInstanceJson('');
    setClarificationAnswers({});
    setFreeClarificationNote('');
    setUiState('Ready');
  };

  const activeExplanation =
    explanationsByLang[selectedLanguage] ||
    (selectedLanguage === 'en' ? solveResult?.explanation || null : explanationsByLang.en || solveResult?.explanation || null);
  const isBusy = uiState === 'Analyzing' || uiState === 'Executing';

  useEffect(() => {
    if (!isBusy && !isExplaining) {
      setBusySeconds(0);
      return;
    }
    setBusySeconds(0);
    const id = window.setInterval(() => setBusySeconds((s) => s + 1), 1000);
    return () => window.clearInterval(id);
  }, [isBusy, isExplaining]);

  const previewInstanceObj = (() => {
    if (editableInstanceJson.trim()) {
      try {
        return JSON.parse(editableInstanceJson);
      } catch {
        return analysis?.formulation?.input_data || null;
      }
    }
    return analysis?.formulation?.input_data || null;
  })();

  const handleDownloadReport = (format: 'txt' | 'json' | 'pdf') => {
    if (!solveResult) return;
    const expLang = activeExplanation?.language || selectedLanguage || 'en';
    const langMeta = EXPLANATION_LANGUAGES.find((l) => l.id === expLang)?.label || expLang;
    const baseName = `optiforge-${solveResult.problem_id}-${solveResult.experiment_id}-${expLang}-report`;
    const origDesc = problemText || analysis?.formulation?.problem_description || '';

    if (format === 'pdf') {
      exportGeneralSolutionPdf({
        filename: `${baseName}.pdf`,
        solveResult,
        analysis,
        activeExplanation,
        explanationLanguageLabel: langMeta,
        problemText,
        rawNumericalNotes,
        instance: solvedInstanceData || previewInstanceObj,
      });
      showToast(`Downloaded ${baseName}.pdf`);
      return;
    }

    if (format === 'json') {
      const payload = {
        generated_at: new Date().toISOString(),
        experiment_id: solveResult.experiment_id,
        problem_id: solveResult.problem_id,
        problem_name: solveResult.problem_name,
        problem_description: origDesc,
        raw_numerical_notes: rawNumericalNotes || '',
        execution_status: solveResult.execution_status,
        termination_reason: solveResult.termination_reason,
        is_feasible: solveResult.is_feasible,
        validation_error: solveResult.validation_error || null,
        is_optimal_proven: solveResult.is_optimal_proven,
        solution_quality_classification: solveResult.solution_quality_classification,
        approximation_guarantee: solveResult.approximation_guarantee || null,
        objective_type: solveResult.objective_type,
        objective_value: solveResult.objective_value,
        selection: solveResult.selection,
        elapsed_ms: solveResult.elapsed_ms,
        step_count: solveResult.step_count,
        instance: solvedInstanceData || previewInstanceObj || null,
        solution: solveResult.solution,
        validation_details: solveResult.validation_details,
        comparison_results: solveResult.comparison_results || [],
        explanation: activeExplanation || null,
        logs: solveResult.logs || [],
      };
      downloadJsonFile(payload, `${baseName}.json`);
      showToast(`Downloaded ${baseName}.json`);
      return;
    }

    const divider = '========================================================================';
    const subDivider = '------------------------------------------------------------------------';
    const txt: string[] = [
      divider,
      `OPTIFORGE — OPTIMIZATION SOLUTION REPORT (${solveResult.problem_name.toUpperCase()})`,
      divider,
      `Generated At          : ${new Date().toLocaleString()}`,
      `Experiment ID         : ${solveResult.experiment_id}`,
      `Problem Family        : ${solveResult.problem_name} (${solveResult.problem_id})`,
      `Explanation Language  : ${langMeta}`,
      `Objective (${solveResult.objective_type.toUpperCase()}) : ${solveResult.objective_value}`,
      `Execution Status      : ${solveResult.execution_status}`,
      `Feasibility Check     : ${solveResult.is_feasible ? 'Feasible (All Constraints Satisfied)' : `Infeasible (${solveResult.validation_error || 'Constraint Violation'})`}`,
      `Solution Quality      : ${solveResult.solution_quality_classification}${solveResult.approximation_guarantee ? ` (${solveResult.approximation_guarantee})` : ''}`,
      `Selected Solver       : ${solveResult.selection.selected_algorithm_name} [${solveResult.selection.selected_algorithm_id}]`,
      `Measured Runtime      : ${solveResult.elapsed_ms.toFixed(2)} ms (${solveResult.step_count} steps)`,
      `Termination Reason    : ${solveResult.termination_reason}`,
      '',
      '1. ORIGINAL PROBLEM DESCRIPTION',
      subDivider,
      origDesc ? origDesc.trim() : 'No custom description provided.',
    ];

    if (rawNumericalNotes.trim()) {
      txt.push('', `Numerical Notes: ${rawNumericalNotes.trim()}`);
    }
    if (analysis?.formulation?.constraints) {
      const hardC = analysis.formulation.constraints.hard_constraints;
      if (Array.isArray(hardC) && hardC.length > 0) {
        txt.push('', 'Identified Constraints:');
        hardC.forEach((c: any) => txt.push(`  - ${String(c)}`));
      }
    }
    if (analysis?.formulation?.assumptions && analysis.formulation.assumptions.length > 0) {
      txt.push('', 'Noted Assumptions:');
      analysis.formulation.assumptions.forEach((a) => txt.push(`  - ${a}`));
    }

    txt.push('', '2. PLAIN-LANGUAGE INTERPRETATION & PRACTICAL RECOMMENDATION', subDivider);
    if (activeExplanation?.explanation_available) {
      const answer = activeExplanation.your_answer || activeExplanation.summary;
      const recPoints =
        activeExplanation.recommended_solution?.summary_points?.length
          ? activeExplanation.recommended_solution.summary_points
          : activeExplanation.decision_breakdown || [];
      const keyMetrics = activeExplanation.recommended_solution?.key_metrics || [];
      const important =
        activeExplanation.important_things_to_know?.length
          ? activeExplanation.important_things_to_know
          : activeExplanation.limitations_and_alternatives || [];

      txt.push('A. YOUR ANSWER', answer, '');

      txt.push('B. RECOMMENDED SOLUTION');
      if (keyMetrics.length > 0) {
        for (const m of keyMetrics) {
          txt.push(`  * ${m.label}: ${m.value}`);
        }
      }
      if (recPoints.length > 0) {
        for (const pt of recPoints) {
          txt.push(`  - ${pt}`);
        }
      }
      txt.push('');

      if (activeExplanation.why_this_solution) {
        txt.push('C. WHY THIS SOLUTION?', activeExplanation.why_this_solution, '');
      }
      if (activeExplanation.what_this_means) {
        txt.push('D. WHAT THIS MEANS IN REAL LIFE', activeExplanation.what_this_means, '');
      }
      if (important.length > 0) {
        txt.push('E. IMPORTANT THINGS TO KNOW');
        for (const item of important) {
          txt.push(`  - ${item}`);
        }
        txt.push('');
      }
      if (activeExplanation.next_steps && activeExplanation.next_steps.length > 0) {
        txt.push('F. WHAT SHOULD YOU DO NEXT?');
        for (const step of activeExplanation.next_steps) {
          txt.push(`  - ${step}`);
        }
        txt.push('');
      }
    } else {
      txt.push(
        activeExplanation?.error_message
          ? `AI explanation unavailable (${activeExplanation.error_message}). All numerical results below remain verified.`
          : 'AI plain-language explanation was not generated for this run. All solver metrics below are verified.',
        ''
      );
    }

    txt.push('3. ADAPTIVE ALGORITHM SELECTION & ELIGIBILITY AUDIT', subDivider);
    txt.push(
      `Selected Solver        : ${solveResult.selection.selected_algorithm_name} (${solveResult.selection.selected_algorithm_id})`,
      `Algorithm Type         : ${solveResult.selection.selected_algorithm_type}${solveResult.selection.is_exact_algorithm ? ' (Exact)' : ' (Non-Exact)'}`,
      `Theoretical Complexity : Time ${solveResult.selection.time_complexity} | Space ${solveResult.selection.space_complexity}`,
      `Random Forest Choice   : ${solveResult.selection.rf_predicted_algorithm}${solveResult.selection.rf_confidence !== null && solveResult.selection.rf_confidence !== undefined ? ` (confidence ${(solveResult.selection.rf_confidence * 100).toFixed(1)}%)` : ''}`,
      `Deterministic Override : ${solveResult.selection.deterministic_override ? 'Yes' : 'No'}`,
      `Selection Rationale    : ${solveResult.selection.selection_rationale || solveResult.selection.rf_rationale || 'Eligible match'}`,
      '',
      'Algorithm Eligibility Checks:'
    );
    for (const chk of solveResult.selection.eligibility_checks) {
      const isChosen = chk.algorithm_id === solveResult.selection.selected_algorithm_id;
      const badge = isChosen ? '[SELECTED]' : chk.eligible ? '[ELIGIBLE]' : '[REJECTED]';
      txt.push(
        `  ${badge} ${chk.name} (${chk.algorithm_id}) | Type: ${chk.algorithm_type} | Time: ${chk.time_complexity}${chk.rejection_reason ? ` | Reason: ${chk.rejection_reason}` : ''}`
      );
    }
    txt.push('');

    if (solveResult.comparison_results && solveResult.comparison_results.length > 0) {
      txt.push('4. HEAD-TO-HEAD ELIGIBLE SOLVER COMPARISON', subDivider);
      txt.push(
        'Algorithm'.padEnd(36) +
          'Type'.padEnd(15) +
          'Objective'.padStart(12) +
          'Runtime'.padStart(12) +
          'Feasible'.padStart(10) +
          'Opt. Gap'.padStart(10)
      );
      for (const r of solveResult.comparison_results) {
        const gap =
          r.optimality_gap_percent !== null && r.optimality_gap_percent !== undefined
            ? `${r.optimality_gap_percent.toFixed(2)}%`
            : 'N/A';
        txt.push(
          r.algorithm_name.slice(0, 34).padEnd(36) +
            String(r.algorithm_type).padEnd(15) +
            r.best_objective.toFixed(2).padStart(12) +
            `${r.mean_runtime_ms.toFixed(2)} ms`.padStart(12) +
            `${(r.feasibility_rate * 100).toFixed(0)}%`.padStart(10) +
            gap.padStart(10)
        );
      }
      txt.push('');
    }

    txt.push('5. VERIFIED INSTANCE, COMPUTED SOLUTION & VALIDATION DETAILS', subDivider);
    const instanceDataStr = editableInstanceJson.trim()
      ? editableInstanceJson.trim()
      : JSON.stringify(analysis?.formulation?.input_data || {}, null, 2);
    if (instanceDataStr && instanceDataStr !== '{}') {
      txt.push('Problem Input Instance:', instanceDataStr, '');
    }
    txt.push('Computed Solution:');
    txt.push(JSON.stringify(solveResult.solution, null, 2));
    txt.push('', 'Validation Details:');
    txt.push(JSON.stringify(solveResult.validation_details, null, 2), '');

    txt.push('6. TECHNICAL COMPLEXITY & EXECUTION LOG TRACE', subDivider);
    if (activeExplanation?.complexity_note) {
      txt.push(`Complexity Summary: ${activeExplanation.complexity_note}`, '');
    }
    if (solveResult.logs.length > 0) {
      txt.push(`Engine Execution Logs (${solveResult.logs.length} entries):`);
      solveResult.logs.forEach((line, idx) => txt.push(`  ${idx + 1}. ${line}`));
    } else {
      txt.push('No detailed step logs recorded.');
    }
    txt.push('', divider, 'End of OptiForge Report', divider, '');

    const blob = new Blob(['\uFEFF' + txt.join('\r\n')], {
      type: 'text/plain;charset=utf-8;',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${baseName}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast(`Downloaded ${baseName}.txt`);
  };

  const statusBadgeStyle = () => {
    switch (uiState) {
      case 'Solution validated':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';
      case 'Approximate solution':
      case 'Ready to solve':
        return 'bg-blue-50 text-blue border-blue-200';
      case 'Clarification required':
      case 'AI service unavailable':
        return 'bg-amber-50 text-amber-800 border-amber-200';
      case 'Unsupported problem':
      case 'Infeasible solution':
      case 'Execution error':
        return 'bg-rose-50 text-rose-700 border-rose-200';
      default:
        return 'bg-surface-100 text-slate-700 border-surface-200';
    }
  };

  return (
    <div className="space-y-10 animate-in fade-in duration-300">
      {/* 1. Header Banner */}
      <section className="hero-grid-bg rounded-3xl border border-surface-200 p-7 sm:p-10 shadow-clean flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-3 max-w-3xl">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-xs sm:text-sm font-sans font-medium text-blue bg-blue-50 px-4 py-1.5 rounded-full border border-blue-100 inline-flex items-center space-x-2">
              <Sparkles className="w-4 h-4" />
              <span>Hybrid AI + DAA Pipeline</span>
            </span>
            <span className={`text-xs sm:text-sm font-sans font-medium px-4 py-1.5 rounded-full border ${statusBadgeStyle()}`}>
              State: {uiState}
            </span>
            <Cube3DAccent size={28} />
          </div>

          <h1 className="font-serif text-5xl sm:text-6xl font-bold text-black tracking-tight">
            General Problem Solver
          </h1>

          <p className="text-base sm:text-lg text-slate-600 font-sans font-light leading-relaxed">
            Type any optimization problem in plain text — local Qwen3 structures the math, Python solves it step by step in interactive 3D &amp; 2D, and alternate algorithms run in one click.
          </p>
        </div>

        {/* Local llama.cpp AI Status Card */}
        <div className="bg-surface-50 border border-surface-200 rounded-3xl p-6 min-w-[290px] space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
              Local AI Runtime ({aiStatus?.ai_provider === 'llama_cpp' ? 'llama.cpp' : aiStatus?.ai_provider || 'llama.cpp'})
            </span>
            <button
              onClick={refreshAIStatus}
              disabled={checkingAI}
              className="p-2 rounded-full bg-white hover:bg-surface-100 border border-surface-200 text-slate-600 transition-colors"
              title="Refresh llama.cpp connection status"
            >
              <RefreshCw className={`w-4 h-4 text-blue ${checkingAI ? 'animate-spin' : ''}`} />
            </button>
          </div>

          <div className="flex items-center space-x-2.5">
            {aiStatus?.status_code === 'ready' ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
            ) : (
              <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0" />
            )}
            <div className="font-sans text-base font-medium text-black">
              {aiStatus?.status_code === 'ready'
                ? 'Qwen3 4B Connected'
                : aiStatus?.status_code === 'model_missing'
                  ? 'llama.cpp Up — Model Not Loaded'
                  : aiStatus?.status_code === 'error'
                    ? 'AI Connection Error'
                    : aiStatus?.ai_enabled === false
                      ? 'AI Service Disabled'
                      : 'AI Service Unavailable'}
            </div>
          </div>

          <div className="text-xs font-mono text-slate-500">
            {aiStatus?.base_url || 'http://127.0.0.1:8080'} • {aiStatus?.configured_model || 'qwen3-4b'}
          </div>
        </div>
      </section>

      {/* AI Unavailable Setup Notice (Non-blocking; preserves all OptiForge DAA features) */}
      {(aiStatus && aiStatus.status_code !== 'ready') || uiState === 'AI service unavailable' ? (
        <section className="bg-amber-50/70 rounded-3xl border border-amber-200 p-7 sm:p-8 space-y-4">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-6 h-6 text-amber-700 flex-shrink-0 mt-0.5" />
            <div className="space-y-2">
              <h2 className="font-serif text-3xl font-bold text-black">
                {aiStatus?.status_code === 'model_missing'
                  ? 'Local llama.cpp Model Not Loaded'
                  : aiStatus?.status_code === 'error'
                    ? 'Local llama.cpp Connection Error'
                    : 'Local Qwen3 4B (llama.cpp) Service Not Ready'}
              </h2>
              <p className="text-base font-sans text-slate-700">
                {aiStatus?.message ||
                  'Local llama.cpp server could not be reached. Existing OptiForge Lab, History, and Reports continue working normally without AI.'}
              </p>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-amber-200 p-5 space-y-2 text-sm font-sans text-slate-700">
            <div className="font-semibold text-black uppercase tracking-wider text-xs">
              Windows llama.cpp Setup Instructions
            </div>
            {(setupInstructions.length > 0 ? setupInstructions : aiStatus?.setup_instructions || []).map((step, i) => (
              <div key={i} className="font-mono text-xs sm:text-sm text-slate-800">
                {step}
              </div>
            ))}
            <div className="pt-1">
              <a
                href="https://github.com/ggml-org/llama.cpp/releases"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center space-x-1.5 text-blue hover:underline font-medium"
              >
                <span>Download llama.cpp Windows Releases</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        </section>
      ) : null}

      {/* 2. Problem Description & Data Input */}
      <section className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-surface-100 pb-5">
          <div>
            <h2 className="font-serif text-4xl font-bold text-black">
              1. Describe Your Problem
            </h2>
            <p className="text-base font-sans text-slate-500 mt-1">
              Provide constraints, items, locations, costs, or conflicts directly in plain language. Missing data will trigger clarification instead of guessing.
            </p>
          </div>
          <button
            onClick={handleResetAll}
            disabled={isBusy}
            className="px-6 py-2.5 rounded-full bg-surface-100 hover:bg-surface-200 text-slate-700 text-sm font-sans font-medium transition-colors self-start"
          >
            Clear Session
          </button>
        </div>

        {/* Example Sample Pills */}
        <div className="space-y-2">
          <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-400">
            Load Example Prompt
          </div>
          <div className="flex flex-wrap gap-2.5">
            {SAMPLE_PROBLEMS.map((sample, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => {
                  setProblemText(sample.description);
                  setRawNumericalNotes(sample.notes);
                  setErrorMsg(null);
                  setAnalysis(null);
                  setSolveResult(null);
                  setUiState('Ready');
                }}
                className="px-4 py-2 rounded-full bg-surface-50 hover:bg-blue-50 border border-surface-200 hover:border-blue-200 text-sm font-sans text-slate-700 hover:text-blue transition-all flex items-center space-x-2"
              >
                <span className="font-medium">{sample.label}</span>
                <span className="text-xs text-slate-400 font-mono">({sample.tag})</span>
              </button>
            ))}
          </div>
        </div>

        {/* Main Natural-Language Textarea */}
        <div className="space-y-2">
          <label className="block text-sm font-sans font-semibold text-slate-700 uppercase tracking-wider">
            Natural Language Problem Description
          </label>
          <textarea
            rows={5}
            value={problemText}
            onChange={(e) => setProblemText(e.target.value)}
            placeholder="Example: A logistics team has a truck capacity of 50 kg and 4 crates with weights [10, 20, 30, 15] and values [60, 100, 120, 75]. Select crates to maximize total value..."
            className="w-full p-5 rounded-2xl bg-surface-50 border border-surface-200 text-base font-sans text-black placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue/20 focus:bg-white transition-all"
          />
        </div>

        {/* Optional Numerical Notes / Structured JSON Area */}
        <div className="space-y-4">
          <button
            type="button"
            onClick={() => setShowAdvancedInput(!showAdvancedInput)}
            className="text-sm font-sans font-medium text-blue hover:underline flex items-center space-x-1.5"
          >
            <Wrench className="w-4 h-4" />
            <span>
              {showAdvancedInput
                ? 'Hide Optional Numerical / Structured JSON Data'
                : 'Add Optional Numerical Notes or Structured JSON'}
            </span>
          </button>

          {showAdvancedInput && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 p-6 rounded-2xl bg-surface-50 border border-surface-200">
              <div className="space-y-2">
                <label className="block text-xs font-sans font-semibold uppercase tracking-wider text-slate-600">
                  Optional Numerical / Constraint Notes
                </label>
                <textarea
                  rows={4}
                  value={rawNumericalNotes}
                  onChange={(e) => setRawNumericalNotes(e.target.value)}
                  placeholder="Optional numbers, capacities, costs, or pairwise conflict notes..."
                  className="w-full p-4 rounded-xl bg-white border border-surface-200 text-sm font-sans text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                />
              </div>

              <div className="space-y-2">
                <label className="block text-xs font-sans font-semibold uppercase tracking-wider text-slate-600">
                  Optional Raw Structured JSON (Preserved Verbatim)
                </label>
                <textarea
                  rows={4}
                  value={structuredJsonText}
                  onChange={(e) => setStructuredJsonText(e.target.value)}
                  placeholder='{"capacity": 50, "items": [{"id": 0, "weight": 10, "value": 60}]}'
                  className="w-full p-4 rounded-xl bg-white border border-surface-200 text-sm font-mono text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                />
              </div>
            </div>
          )}
        </div>

        {/* Error Display */}
        {errorMsg && (
          <div className="p-5 rounded-2xl bg-rose-50 border border-rose-200 flex items-start space-x-3 text-rose-800 text-base font-sans">
            <XCircle className="w-5 h-5 text-rose-600 flex-shrink-0 mt-0.5" />
            <div>{errorMsg}</div>
          </div>
        )}

        {/* Analyze Button */}
        <div className="flex flex-wrap items-center gap-4 pt-2">
          <button
            onClick={handleAnalyze}
            disabled={isBusy}
            className="px-10 py-4 rounded-full bg-black hover:bg-blue text-white font-sans text-lg font-medium transition-all shadow-clean flex items-center space-x-2.5 disabled:opacity-50"
          >
            {uiState === 'Analyzing' ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Brain className="w-5 h-5" />
            )}
            <span>
              {uiState === 'Analyzing'
                ? `Analyzing with Qwen3 4B... (${busySeconds}s)`
                : 'Analyze Problem'}
            </span>
          </button>
        </div>
      </section>

      {/* 3. Unsupported Problem Panel */}
      {analysis && analysis.analysis_status === 'unsupported_problem' && (
        <section className="bg-white rounded-3xl border border-rose-200 p-8 sm:p-10 shadow-clean space-y-6">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-7 h-7 text-rose-600 flex-shrink-0 mt-1" />
            <div className="space-y-2">
              <span className="text-xs font-sans font-semibold uppercase tracking-wider text-rose-600">
                Unsupported Problem Category
              </span>
              <h2 className="font-serif text-4xl font-bold text-black">
                {analysis.formulation?.problem_title || 'Outside Supported Problem Families'}
              </h2>
            </div>
          </div>

          <div className="p-6 rounded-2xl bg-rose-50/60 border border-rose-100 text-base font-sans text-slate-800 space-y-3">
            <p>
              <strong className="text-black">Why mapping was rejected:</strong>{' '}
              {analysis.unsupported_reason}
            </p>
            {analysis.recommended_adapter_needed && (
              <p>
                <strong className="text-black">Required mathematical solver / adapter:</strong>{' '}
                {analysis.recommended_adapter_needed}
              </p>
            )}
          </div>

          <div className="text-sm font-sans text-slate-600">
            OptiForge guarantees mathematical validity by supporting its 10 verified discrete combinatorial adapters (0/1 Knapsack, TSP, Graph Coloring, Bin Packing, Max Independent Set, Min Vertex Cover, Set Cover, Boolean 3-SAT, Job-Shop Scheduling, Facility Location) rather than forcing incompatible problems into unrelated algorithms.
          </div>
        </section>
      )}

      {/* 4. AI Interpretation & Mapping Panel */}
      {analysis && analysis.formulation && analysis.analysis_status !== 'unsupported_problem' && (
        <section className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-8">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-surface-100 pb-6">
            <div>
              <span className="text-xs font-sans font-semibold uppercase tracking-wider text-blue">
                2. Qwen3 Formulation & Problem Mapping
              </span>
              <h2 className="font-serif text-4xl font-bold text-black mt-1">
                {analysis.formulation.problem_title || analysis.formulation.problem_type}
              </h2>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <span className="px-4 py-1.5 rounded-full bg-surface-100 text-slate-700 text-sm font-sans font-medium">
                Domain: {analysis.formulation.domain}
              </span>
              <span className="px-4 py-1.5 rounded-full bg-blue-50 text-blue border border-blue-200 text-sm font-mono font-semibold">
                Adapter: {analysis.formulation.problem_id}
              </span>
            </div>
          </div>

          {/* Visual Formulation Summary Cards (Trimmed Prose + Collapsible Raw JSON) */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-1.5">
              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-blue">
                Goal ({analysis.formulation.optimization_type})
              </div>
              <p className="text-sm sm:text-base font-sans font-medium text-black leading-snug">
                {analysis.formulation.objective}
              </p>
            </div>

            <div className="p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-1.5">
              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                Mapped Optimization Family
              </div>
              <div className="font-serif text-2xl font-bold text-black">
                {analysis.formulation.problem_type}
              </div>
              <div className="text-xs font-sans text-slate-600">
                {analysis.formulation.candidate_algorithms?.length || 0} candidate solver(s) compatible
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-1.5">
              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                Adapter Schema Validation
              </div>
              <div
                className={`text-lg font-serif font-bold ${
                  analysis.adapter_validation.is_valid ? 'text-emerald-700' : 'text-amber-700'
                }`}
              >
                {analysis.adapter_validation.is_valid
                  ? 'Valid & Complete'
                  : analysis.adapter_validation.error || 'Incomplete input'}
              </div>
              <div className="text-xs font-sans text-slate-500">
                Deterministic constraint check passed
              </div>
            </div>
          </div>

          <details className="text-xs font-sans text-slate-500">
            <summary className="cursor-pointer hover:text-black font-medium inline-flex items-center gap-1.5">
              <Terminal className="w-3.5 h-3.5" />
              <span>View Raw Variables &amp; Constraints JSON</span>
            </summary>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3">
              <pre className="p-4 rounded-2xl bg-surface-50 border border-surface-200 font-mono text-slate-800 whitespace-pre-wrap break-words">
                {JSON.stringify(analysis.formulation.variables, null, 2)}
              </pre>
              <pre className="p-4 rounded-2xl bg-surface-50 border border-surface-200 font-mono text-slate-800 whitespace-pre-wrap break-words">
                {JSON.stringify(analysis.formulation.constraints, null, 2)}
              </pre>
            </div>
          </details>

          {/* Clarification Workflow Section */}
          {analysis.analysis_status === 'clarification_required' && (
            <div className="p-7 rounded-3xl bg-amber-50/70 border border-amber-200 space-y-6">
              <div className="flex items-start space-x-3">
                <HelpCircle className="w-6 h-6 text-amber-700 flex-shrink-0 mt-1" />
                <div>
                  <h3 className="font-serif text-3xl font-bold text-black">
                    Missing Information — Clarification Required
                  </h3>
                  <p className="text-base font-sans text-slate-700 mt-1">
                    Execution is paused because essential numerical or structural details are missing. OptiForge does not fabricate missing values.
                  </p>
                </div>
              </div>

              {analysis.formulation.missing_information.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {analysis.formulation.missing_information.map((m, idx) => (
                    <span
                      key={idx}
                      className="px-3.5 py-1 rounded-full bg-white border border-amber-300 text-sm font-sans text-amber-900"
                    >
                      Missing: {m}
                    </span>
                  ))}
                </div>
              )}

              <div className="space-y-4">
                {analysis.formulation.clarification_questions.map((q) => (
                  <div key={q.field_id} className="bg-white rounded-2xl border border-amber-200 p-5 space-y-2">
                    <label className="block text-base font-sans font-medium text-black">
                      {q.question}
                    </label>
                    <input
                      type="text"
                      value={clarificationAnswers[q.field_id] || ''}
                      onChange={(e) =>
                        setClarificationAnswers((prev) => ({
                          ...prev,
                          [q.field_id]: e.target.value,
                        }))
                      }
                      placeholder={q.expected_format || 'Enter exact values...'}
                      className="w-full px-4 py-3 rounded-xl bg-surface-50 border border-surface-200 text-base font-sans text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                    />
                  </div>
                ))}

                <div className="bg-white rounded-2xl border border-amber-200 p-5 space-y-2">
                  <label className="block text-sm font-sans font-semibold text-slate-600 uppercase tracking-wider">
                    Or Provide Complete Details in One Note
                  </label>
                  <textarea
                    rows={3}
                    value={freeClarificationNote}
                    onChange={(e) => setFreeClarificationNote(e.target.value)}
                    placeholder="Example: Budget is 50. Equipment items: Ventilator cost 10 benefit 60, Scanner cost 20 benefit 100, Monitor cost 15 benefit 75."
                    className="w-full p-4 rounded-xl bg-surface-50 border border-surface-200 text-base font-sans text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                  />
                </div>
              </div>

              <button
                onClick={handleSubmitClarification}
                disabled={isBusy}
                className="px-8 py-3.5 rounded-full bg-blue hover:bg-blue-700 text-white font-sans text-base font-medium transition-all shadow-clean flex items-center space-x-2 disabled:opacity-50"
              >
                {uiState === 'Analyzing' ? <Loader2 className="w-5 h-5 animate-spin" /> : <ArrowRight className="w-5 h-5" />}
                <span>Submit Clarification & Re-Validate</span>
              </button>
            </div>
          )}

          {/* Ready-to-Solve: Instance Editor + Random Forest & Deterministic Selection */}
          {analysis.analysis_status === 'ready_to_solve' && (
            <div className="space-y-8">
              {/* Structured Instance Inspector */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <label className="block text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                    Validated ProblemAdapter Instance JSON
                  </label>
                  <textarea
                    rows={9}
                    value={editableInstanceJson}
                    onChange={(e) => setEditableInstanceJson(e.target.value)}
                    className="w-full p-4 rounded-2xl bg-surface-50 border border-surface-200 text-xs font-mono text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                  />
                </div>

                {/* Hybrid Selection Preview (RF + Deterministic Checks) */}
                {analysis.selection_preview && (
                  <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-sans font-semibold uppercase tracking-wider text-blue flex items-center space-x-1.5">
                        <ShieldCheck className="w-4 h-4" />
                        <span>Random Forest + Eligibility Selection</span>
                      </span>
                      {analysis.selection_preview.deterministic_override && (
                        <span className="text-xs px-3 py-1 rounded-full bg-amber-100 text-amber-900 font-medium">
                          Deterministic Override Applied
                        </span>
                      )}
                    </div>

                    <div className="flex items-baseline justify-between gap-4">
                      <div>
                        <div className="font-serif text-3xl font-bold text-black">
                          {analysis.selection_preview.selected_algorithm_name}
                        </div>
                        <div className="text-xs font-mono text-slate-500 mt-1">
                          Time: {analysis.selection_preview.time_complexity} • Space: {analysis.selection_preview.space_complexity}
                        </div>
                      </div>
                      {analysis.selection_preview.rf_confidence !== null &&
                        analysis.selection_preview.rf_confidence !== undefined && (
                          <div className="text-right">
                            <div className="text-xs text-slate-500 font-sans">RF Confidence</div>
                            <div className="font-serif text-3xl font-bold text-blue">
                              {(analysis.selection_preview.rf_confidence * 100).toFixed(0)}%
                            </div>
                          </div>
                        )}
                    </div>

                    <p className="text-sm font-sans text-slate-700 leading-relaxed">
                      {analysis.selection_preview.selection_rationale}
                    </p>

                    {/* Algorithm Override & Execution Options */}
                    <div className="pt-2 border-t border-surface-200 space-y-3">
                      <div className="flex items-center justify-between gap-3">
                        <span className="text-sm font-sans font-medium text-slate-700">
                          Algorithm Override:
                        </span>
                        <select
                          value={preferredAlgId}
                          onChange={(e) => setPreferredAlgId(e.target.value)}
                          className="px-4 py-2 rounded-full bg-white border border-surface-200 text-sm font-sans text-black"
                        >
                          {analysis.selection_preview.eligibility_checks.map((c) => (
                            <option key={c.algorithm_id} value={c.algorithm_id} disabled={!c.eligible}>
                              {c.name} {c.eligible ? '' : '(Ineligible)'}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="flex flex-wrap gap-5 text-sm font-sans text-slate-700">
                        <label className="inline-flex items-center space-x-2 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={runComparison}
                            onChange={(e) => setRunComparison(e.target.checked)}
                            className="rounded accent-blue"
                          />
                          <span>Compare eligible algorithms</span>
                        </label>
                        <label className="inline-flex items-center space-x-2 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={autoExplain}
                            onChange={(e) => setAutoExplain(e.target.checked)}
                            className="rounded accent-blue"
                          />
                          <span>Auto-explain with Qwen3</span>
                        </label>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Extracted Problem Visual Preview (3D / 2D) */}
              {analysis.formulation?.problem_id && previewInstanceObj && (
                <div
                  data-testid="general-solver-analysis-visualizer"
                  className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-4"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                      Extracted Problem Structure ({analysis.formulation.problem_type || analysis.formulation.problem_id})
                    </div>
                  </div>
                  <ViewModeToggle
                    view3D={previewView3D}
                    onChange={setPreviewView3D}
                    subtitle={PROBLEM_PLAIN_DESCRIPTIONS[analysis.formulation.problem_id] || '2D Blueprint of extracted problem'}
                  />
                  <div className="rounded-2xl overflow-hidden border border-surface-200 bg-white">
                    <ModelSceneCanvas
                      problemId={analysis.formulation.problem_id}
                      mode={previewView3D ? '3d' : '2d'}
                      instance={previewInstanceObj}
                      height={260}
                      compact={false}
                      interactiveDrag={previewView3D}
                    />
                  </div>
                </div>
              )}

              {/* Execute Solution Button */}
              <div className="flex flex-wrap items-center gap-4">
                <button
                  onClick={() => handleSolve()}
                  disabled={isBusy}
                  className="px-10 py-4 rounded-full bg-blue hover:bg-blue-700 text-white font-sans text-lg font-medium transition-all shadow-clean flex items-center space-x-2.5 disabled:opacity-50"
                >
                  {uiState === 'Executing' ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Play className="w-5 h-5 fill-white" />
                  )}
                  <span>{uiState === 'Executing' ? 'Executing DAA Engine...' : 'Execute Solution'}</span>
                </button>
              </div>
            </div>
          )}
        </section>
      )}

      {/* 5. Actual Validated Execution Result, Complexity & Explanation */}
      {solveResult && (
        <section className="space-y-8">
          {/* Core Metrics & Validation Status */}
          <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-8">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-surface-100 pb-6">
              <div>
                <span className="text-xs font-sans font-semibold uppercase tracking-wider text-blue">
                  3. Verified DAA Execution Output
                </span>
                <h2 className="font-serif text-4xl sm:text-5xl font-bold text-black mt-1">
                  {solveResult.problem_name} Result
                </h2>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <span
                  className={`px-4 py-1.5 rounded-full text-sm font-sans font-semibold border ${
                    solveResult.is_feasible
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                      : 'bg-rose-50 text-rose-700 border-rose-200'
                  }`}
                >
                  Validation: {solveResult.is_feasible ? 'Feasible (Constraints Satisfied)' : 'Validation Failed (No Valid Solution)'}
                </span>
                <span
                  className={`px-4 py-1.5 rounded-full text-sm font-sans font-semibold border ${
                    solveResult.solution_quality_classification === 'Proven Optimal'
                      ? 'bg-blue-50 text-blue border-blue-200'
                      : solveResult.solution_quality_classification === 'No Valid Solution'
                        ? 'bg-rose-50 text-rose-700 border-rose-200'
                        : 'bg-surface-100 text-slate-800 border-surface-200'
                  }`}
                >
                  Quality: {solveResult.solution_quality_classification}
                </span>
                <button
                  onClick={handleOpenInLab}
                  className="px-5 py-2 rounded-full bg-black hover:bg-blue text-white text-sm font-sans font-medium transition-colors inline-flex items-center space-x-1.5"
                >
                  <Layers className="w-4 h-4" />
                  <span>Inspect in Lab Visualizer</span>
                </button>
              </div>
            </div>

            {solveResult.approximation_guarantee && (
              <div className="p-4 rounded-2xl bg-blue-50/60 border border-blue-100 text-sm font-sans text-slate-800">
                <strong className="text-blue">Approximation Bound:</strong> {solveResult.approximation_guarantee}
              </div>
            )}

            {/* 4 Key Telemetry Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
              <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                  Validated Objective ({solveResult.objective_type})
                </div>
                <div className="font-serif text-4xl font-bold text-black mt-2">
                  {solveResult.is_feasible && Number.isFinite(solveResult.objective_value)
                    ? solveResult.objective_value.toFixed(2)
                    : 'No Valid Solution'}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                  Measured Runtime (Actual)
                </div>
                <div className="font-serif text-4xl font-bold text-blue mt-2">
                  {solveResult.elapsed_ms.toFixed(2)} ms
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                  Engine Iterations / Steps
                </div>
                <div className="font-serif text-4xl font-bold text-black mt-2">
                  {solveResult.step_count}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                  Selected Method ({solveResult.selection.is_exact_algorithm ? 'Exact Class' : 'Non-Exact Class'})
                </div>
                <div className="font-serif text-2xl font-bold text-black mt-2 leading-tight">
                  {solveResult.selection.selected_algorithm_name}
                </div>
              </div>
            </div>

            {/* Interactive Step-by-Step Solving Playback + 3D & 2D Visualizer */}
            <StepByStepPlayback
              problemId={solveResult.problem_id}
              problemName={solveResult.problem_name}
              objectiveType={solveResult.objective_type}
              instance={solvedInstanceData || previewInstanceObj}
              finalSolution={solveResult.solution}
              finalObjective={solveResult.objective_value}
              isFeasible={solveResult.is_feasible}
              stepTrace={solveResult.step_trace}
              fallbackLogs={solveResult.logs}
            />

            {/* Textbook-Style Step-by-Step Mathematical Derivation Sheet */}
            <WorkedDerivationSheet
              problemId={solveResult.problem_id}
              algorithmId={solveResult.selection.selected_algorithm_id}
              algorithmName={solveResult.selection.selected_algorithm_name}
              instance={solvedInstanceData || previewInstanceObj}
              solution={solveResult.solution}
              objectiveValue={solveResult.objective_value}
              stepTrace={solveResult.step_trace}
              defaultOpen
            />

            {/* Visual Why-Better Reasoning + Interactive Bars + Executable Alternate Methods */}
            <AlgorithmComparisonVisual
              selection={solveResult.selection}
              objectiveType={solveResult.objective_type}
              objectiveValue={solveResult.objective_value}
              elapsedMs={solveResult.elapsed_ms}
              isOptimalProven={solveResult.is_optimal_proven}
              comparisonResults={solveResult.comparison_results}
              isBusy={isBusy}
              onExecuteAlgorithm={(algId) => handleSolve(algId)}
            />

            {/* Collapsible Raw JSON & Technical Termination Details */}
            <details className="pt-2">
              <summary className="cursor-pointer text-sm font-sans font-medium text-slate-500 hover:text-black inline-flex items-center space-x-2">
                <Cpu className="w-4 h-4" />
                <span>Technical Complexity, Termination &amp; Raw Output JSON</span>
              </summary>
              <div className="mt-4 grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-3">
                  <div className="grid grid-cols-2 gap-3 text-xs sm:text-sm font-sans">
                    <div>
                      <span className="text-slate-500">Time:</span>{' '}
                      <span className="font-mono font-semibold text-black">{solveResult.selection.time_complexity}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Space:</span>{' '}
                      <span className="font-mono font-semibold text-black">{solveResult.selection.space_complexity}</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Runtime:</span>{' '}
                      <span className="font-mono font-semibold text-blue">{solveResult.elapsed_ms.toFixed(2)} ms</span>
                    </div>
                    <div>
                      <span className="text-slate-500">Class:</span>{' '}
                      <span className="font-medium text-black capitalize">
                        {solveResult.selection.selected_algorithm_type.replace(/_/g, ' ')}
                      </span>
                    </div>
                  </div>
                  <div className="text-xs font-mono text-slate-500">
                    Execution ID: {solveResult.experiment_id}
                  </div>
                  <div className="text-xs sm:text-sm font-sans text-slate-700 pt-2 border-t border-surface-200">
                    <strong className="text-black">Termination:</strong> {solveResult.termination_reason}
                  </div>
                  {solveResult.validation_error && (
                    <div className="text-xs sm:text-sm font-sans text-rose-700 font-medium">
                      Violation: {solveResult.validation_error}
                    </div>
                  )}
                </div>

                <div className="p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-2">
                  <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                    Computed Solution &amp; Validation JSON
                  </div>
                  <pre className="text-xs font-mono text-black bg-white p-3.5 rounded-xl border border-surface-200 max-h-44 overflow-auto">
                    {JSON.stringify(
                      {
                        solution: solveResult.solution,
                        validation_details: solveResult.validation_details,
                      },
                      null,
                      2
                    )}
                  </pre>
                </div>
              </div>
            </details>
          </div>

          {/* Grounded AI Result Explanation Panel */}
          {(() => {
            const uiLang =
              LOCALIZED_EXPLANATION_LABELS[selectedLanguage] ||
              LOCALIZED_EXPLANATION_LABELS.en;
            const isWaitingOnLang =
              isExplaining &&
              (!explanationsByLang[selectedLanguage] ||
                !explanationsByLang[selectedLanguage]?.explanation_available);

            return (
          <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-6">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-surface-100 pb-5">
              <div>
                <span className="text-xs font-sans font-semibold uppercase tracking-wider text-blue">
                  4. Qwen3 Grounded Explanation
                </span>
                <h3 className="font-serif text-4xl font-bold text-black mt-1">
                  {uiLang.panelTitle}
                </h3>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                {/* Multilingual Display Selector */}
                <div
                  role="radiogroup"
                  aria-label="Explanation Language"
                  className="inline-flex flex-wrap items-center gap-1 p-1 rounded-full bg-surface-50 border border-surface-200"
                >
                  <span className="pl-2.5 pr-1 text-slate-400 inline-flex items-center" title="Explanation Language">
                    <Globe className="w-3.5 h-3.5" />
                  </span>
                  {EXPLANATION_LANGUAGES.map((langOpt) => {
                    const isActive = selectedLanguage === langOpt.id;
                    return (
                      <button
                        key={langOpt.id}
                        type="button"
                        role="radio"
                        aria-checked={isActive}
                        data-lang={langOpt.id}
                        disabled={isExplaining}
                        onClick={() => handleLanguageChange(langOpt.id)}
                        className={`px-3 py-1.5 rounded-full text-xs font-sans font-medium transition-colors ${
                          isActive
                            ? 'bg-blue text-white shadow-sm'
                            : 'text-slate-700 hover:text-black hover:bg-white'
                        } ${isExplaining ? 'opacity-60 cursor-wait' : ''}`}
                      >
                        {langOpt.label}
                      </button>
                    );
                  })}
                </div>

                <button
                  onClick={handleExplainOnDemand}
                  disabled={isExplaining}
                  className="px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 border border-surface-200 text-black text-sm font-sans font-medium flex items-center space-x-2 transition-colors"
                >
                  {isExplaining ? <Loader2 className="w-4 h-4 animate-spin text-blue" /> : <Sparkles className="w-4 h-4 text-blue" />}
                  <span>{isExplaining ? `${uiLang.translating} (${busySeconds}s)` : uiLang.refreshBtn}</span>
                </button>
              </div>
            </div>

            {translationError && (
              <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-sm font-sans text-amber-900 flex items-start space-x-2.5">
                <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                <span>{translationError}</span>
              </div>
            )}

            {isWaitingOnLang ? (
              <div className="p-6 rounded-2xl bg-blue-50/50 border border-blue-100 flex items-center gap-3 text-sm sm:text-base font-sans text-slate-800">
                <Loader2 className="w-5 h-5 animate-spin text-blue shrink-0" />
                <div>
                  <div className="font-semibold text-black">{uiLang.loadingDesc}</div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    Elapsed: {busySeconds}s — cached instantly once loaded so switching back takes 0ms.
                  </div>
                </div>
              </div>
            ) : activeExplanation ? (
              activeExplanation.explanation_available ? (
                (() => {
                  const yourAnswer = activeExplanation.your_answer || activeExplanation.summary;
                  const recPoints =
                    activeExplanation.recommended_solution?.summary_points &&
                    activeExplanation.recommended_solution.summary_points.length > 0
                      ? activeExplanation.recommended_solution.summary_points
                      : activeExplanation.decision_breakdown || [];
                  const keyMetrics = activeExplanation.recommended_solution?.key_metrics || [];
                  const whySolution = activeExplanation.why_this_solution || '';
                  const whatMeans = activeExplanation.what_this_means || '';
                  const importantList =
                    activeExplanation.important_things_to_know &&
                    activeExplanation.important_things_to_know.length > 0
                      ? activeExplanation.important_things_to_know
                      : activeExplanation.limitations_and_alternatives || [];
                  const nextSteps = activeExplanation.next_steps || [];
                  const shownQuestion =
                    activeExplanation.problem_question ||
                    (selectedLanguage === 'en'
                      ? problemText || analysis?.formulation?.problem_description || ''
                      : '');

                  return (
                    <div className="space-y-6">
                      {/* Translated Problem Question Context + A. YOUR ANSWER */}
                      <div className="p-6 rounded-2xl bg-blue-50/40 border border-blue-100 space-y-3">
                        {shownQuestion && (
                          <div className="pb-2.5 border-b border-blue-100/80 text-xs sm:text-sm font-sans text-slate-700">
                            <span className="font-semibold text-blue uppercase tracking-wider text-[11px] mr-2">
                              {uiLang.questionHeading}:
                            </span>
                            <span>{shownQuestion}</span>
                          </div>
                        )}
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-sans font-semibold uppercase tracking-wider text-blue">
                            {uiLang.secA}
                          </span>
                          <span className="text-xs font-sans font-medium px-2.5 py-0.5 rounded-full bg-white border border-blue-100 text-slate-600">
                            {EXPLANATION_LANGUAGES.find((l) => l.id === (activeExplanation.language || 'en'))?.label || 'English'}
                          </span>
                        </div>
                        <p className="text-lg font-sans text-slate-900 leading-relaxed">
                          {yourAnswer}
                        </p>
                      </div>

                      {/* B. RECOMMENDED SOLUTION */}
                      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-4">
                        <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                          {uiLang.secB}
                        </div>
                        {keyMetrics.length > 0 && (
                          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                            {keyMetrics.map((m, idx) => (
                              <div
                                key={idx}
                                className="p-3.5 rounded-xl bg-white border border-surface-200"
                              >
                                <div className="text-xs font-sans text-slate-500">{m.label}</div>
                                <div className="text-base font-sans font-semibold text-black mt-0.5">
                                  {m.value}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                        {recPoints.length > 0 && (
                          <ul className="space-y-2 text-sm font-sans text-slate-700 list-disc pl-5 leading-relaxed">
                            {recPoints.map((d, idx) => (
                              <li key={idx}>{d}</li>
                            ))}
                          </ul>
                        )}
                      </div>

                      {/* C. WHY THIS SOLUTION? & D. WHAT THIS MEANS IN REAL LIFE */}
                      {(whySolution || whatMeans) && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          {whySolution && (
                            <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-2.5">
                              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                                {uiLang.secC}
                              </div>
                              <p className="text-sm font-sans text-slate-700 leading-relaxed">
                                {whySolution}
                              </p>
                            </div>
                          )}

                          {whatMeans && (
                            <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-2.5">
                              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                                {uiLang.secD}
                              </div>
                              <p className="text-sm font-sans text-slate-700 leading-relaxed">
                                {whatMeans}
                              </p>
                            </div>
                          )}
                        </div>
                      )}

                      {/* E. IMPORTANT THINGS TO KNOW & F. WHAT SHOULD YOU DO NEXT? */}
                      {(importantList.length > 0 || nextSteps.length > 0) && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                          {importantList.length > 0 && (
                            <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-3">
                              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                                {uiLang.secE}
                              </div>
                              <ul className="space-y-2 text-sm font-sans text-slate-700 list-disc pl-5 leading-relaxed">
                                {importantList.map((item, idx) => (
                                  <li key={idx}>{item}</li>
                                ))}
                              </ul>
                            </div>
                          )}

                          {nextSteps.length > 0 && (
                            <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-3">
                              <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
                                {uiLang.secF}
                              </div>
                              <ul className="space-y-2 text-sm font-sans text-slate-700 list-disc pl-5 leading-relaxed">
                                {nextSteps.map((step, idx) => (
                                  <li key={idx}>{step}</li>
                                ))}
                              </ul>
                            </div>
                          )}
                        </div>
                      )}

                      {/* Separate Collapsible Technical Details */}
                      <details className="pt-1">
                        <summary className="cursor-pointer text-sm font-sans font-medium text-slate-500 hover:text-black inline-flex items-center space-x-2">
                          <Cpu className="w-4 h-4" />
                          <span>Technical &amp; Algorithmic Details (Solver, Complexity &amp; Provenance)</span>
                        </summary>
                        <div className="mt-3 p-5 rounded-2xl bg-surface-50 border border-surface-200 space-y-3 text-sm font-sans text-slate-700">
                          {activeExplanation.complexity_note && (
                            <p className="leading-relaxed">{activeExplanation.complexity_note}</p>
                          )}
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                            <div className="p-3 rounded-xl bg-white border border-surface-200">
                              <div className="text-slate-400 uppercase">Solver</div>
                              <div className="text-black font-semibold mt-0.5">
                                {solveResult.selection.selected_algorithm_id}
                              </div>
                            </div>
                            <div className="p-3 rounded-xl bg-white border border-surface-200">
                              <div className="text-slate-400 uppercase">Quality</div>
                              <div className="text-black font-semibold mt-0.5">
                                {solveResult.solution_quality_classification}
                              </div>
                            </div>
                            <div className="p-3 rounded-xl bg-white border border-surface-200">
                              <div className="text-slate-400 uppercase">Time Complexity</div>
                              <div className="text-black font-semibold mt-0.5">
                                {solveResult.selection.time_complexity}
                              </div>
                            </div>
                            <div className="p-3 rounded-xl bg-white border border-surface-200">
                              <div className="text-slate-400 uppercase">Runtime</div>
                              <div className="text-black font-semibold mt-0.5">
                                {solveResult.elapsed_ms.toFixed(2)} ms
                              </div>
                            </div>
                          </div>
                        </div>
                      </details>
                    </div>
                  );
                })()
              ) : (
                <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200 text-sm font-sans text-amber-900">
                  AI Explanation unavailable ({activeExplanation.error_message}). Above verified Python optimization output remains 100% accurate.
                </div>
              )
            ) : (
              <div className="text-base font-sans text-slate-500 font-light">
                Click "Explain / Refresh with Qwen3" above to translate this verified optimization output using local llama.cpp.
              </div>
            )}

            {/* Engine Logs Preview */}
            {solveResult.logs.length > 0 && (
              <details className="pt-2">
                <summary className="cursor-pointer text-sm font-sans font-medium text-slate-500 hover:text-black inline-flex items-center space-x-2">
                  <Terminal className="w-4 h-4" />
                  <span>View Execution Engine Trace ({solveResult.logs.length} log entries)</span>
                </summary>
                <div className="mt-3 p-4 rounded-2xl bg-black text-surface-100 font-mono text-xs space-y-1 max-h-48 overflow-auto">
                  {solveResult.logs.map((line, i) => (
                    <div key={i}>{line}</div>
                  ))}
                </div>
              </details>
            )}

            {/* User Report Export Bar */}
            <div className="pt-5 border-t border-surface-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="text-xs font-sans text-slate-500">
                Save the verified answer, step-by-step derivation, comparison, and explanation as PDF, JSON, or TXT.
              </div>
              <div className="flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  onClick={() => handleDownloadReport('pdf')}
                  className="px-4 py-2 rounded-full bg-blue hover:bg-blue-700 text-white text-xs font-sans font-medium inline-flex items-center space-x-1.5 transition-colors shadow-sm"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download PDF (.pdf)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleDownloadReport('json')}
                  className="px-4 py-2 rounded-full bg-black hover:bg-slate-800 text-white text-xs font-sans font-medium inline-flex items-center space-x-1.5 transition-colors shadow-sm"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download JSON (.json)</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleDownloadReport('txt')}
                  className="px-4 py-2 rounded-full bg-surface-100 hover:bg-surface-200 border border-surface-200 text-black text-xs font-sans font-medium inline-flex items-center space-x-1.5 transition-colors"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Report (.txt)</span>
                </button>
              </div>
            </div>
          </div>
            );
          })()}
        </section>
      )}
    </div>
  );
};
