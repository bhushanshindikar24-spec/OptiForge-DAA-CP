import React, { createContext, useContext, useState, useEffect } from 'react';
import { ProblemMeta, ExperimentEvent } from '../types';
import {
  fetchProblems,
  fetchProblemMetadata,
  checkHealth,
  createExperiment,
  startExperiment,
  pauseExperiment,
  resumeExperiment,
  stepExperiment,
  cancelExperiment,
  connectExperimentWebSocket,
} from '../services/api';

export type ViewType = 'overview' | 'general_solver' | 'laboratory' | 'history' | 'reports';
export type LabViewMode = 'gallery' | 'workspace';

interface AppContextType {
  theme: 'dark' | 'light';
  toggleTheme: () => void;
  activeView: ViewType;
  setActiveView: (view: ViewType) => void;
  labViewMode: LabViewMode;
  setLabViewMode: (mode: LabViewMode) => void;
  problems: ProblemMeta[];
  currentProblemId: string;
  setCurrentProblemId: (id: string) => void;
  currentProblem: ProblemMeta | null;
  currentInstance: any;
  setCurrentInstance: (inst: any) => void;
  currentSolution: any;
  setCurrentSolution: (sol: any) => void;
  activeAlgorithmId: string;
  setActiveAlgorithmId: (id: string) => void;
  experimentStatus: string;
  activeExperimentId: string | null;
  stepCount: number;
  currentObjective: number;
  bestObjective: number;
  feasibility: boolean;
  isOptimal: boolean;
  elapsedMs: number;
  experimentMetrics: Record<string, any>;
  stateData: Record<string, any>;
  experimentLogs: string[];
  stepDelayMs: number;
  setStepDelayMs: (ms: number) => void;
  isBackendConnected: boolean;
  runExperiment: () => Promise<void>;
  pauseRun: () => Promise<void>;
  resumeRun: () => Promise<void>;
  stepRun: () => Promise<void>;
  cancelRun: () => Promise<void>;
  resetExperiment: () => void;
  resetToDefaultInstance: () => Promise<void>;
  loadCustomInstanceInLab: (problemId: string, instance: any, algorithmId?: string, solution?: any) => Promise<void>;
  toastMessage: string | null;
  showToast: (msgOrType: string, maybeMsg?: string) => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [theme, setTheme] = useState<'dark' | 'light'>('light');
  const [activeView, setActiveView] = useState<ViewType>('overview');
  const [labViewMode, setLabViewMode] = useState<LabViewMode>('gallery');
  const [problems, setProblems] = useState<ProblemMeta[]>([]);
  const [currentProblemId, setCurrentProblemId] = useState<string>('knapsack');
  const [currentProblem, setCurrentProblem] = useState<ProblemMeta | null>(null);
  const [currentInstance, setCurrentInstance] = useState<any>(null);
  const [currentSolution, setCurrentSolution] = useState<any>(null);
  const [activeAlgorithmId, setActiveAlgorithmId] = useState<string>('knapsack_dp');

  // Execution state
  const [experimentStatus, setExperimentStatus] = useState<string>('IDLE');
  const [activeExperimentId, setActiveExperimentId] = useState<string | null>(null);
  const [stepCount, setStepCount] = useState<number>(0);
  const [currentObjective, setCurrentObjective] = useState<number>(0);
  const [bestObjective, setBestObjective] = useState<number>(0);
  const [feasibility, setFeasibility] = useState<boolean>(true);
  const [isOptimal, setIsOptimal] = useState<boolean>(false);
  const [elapsedMs, setElapsedMs] = useState<number>(0);
  const [experimentMetrics, setExperimentMetrics] = useState<Record<string, any>>({});
  const [stateData, setStateData] = useState<Record<string, any>>({});
  const [experimentLogs, setExperimentLogs] = useState<string[]>([]);
  const [stepDelayMs, setStepDelayMs] = useState<number>(40);
  const [isBackendConnected, setIsBackendConnected] = useState<boolean>(true);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const showToast = (msgOrType: string, maybeMsg?: string) => {
    const text = maybeMsg ? `${msgOrType}: ${maybeMsg}` : msgOrType;
    setToastMessage(text);
    setTimeout(() => setToastMessage(null), 3500);
  };

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
  };

  // Load problems on mount
  useEffect(() => {
    checkHealth().then((ok) => setIsBackendConnected(ok));
    fetchProblems()
      .then((data) => {
        setProblems(data);
        if (data.length > 0) {
          const first = data.find((p) => p.problem_id === 'knapsack') || data[0];
          setCurrentProblemId(first.problem_id);
          setCurrentProblem(first);
          if (first.compatible_algorithms.length > 0) {
            setActiveAlgorithmId(first.compatible_algorithms[0].algorithm_id);
          }
        }
      })
      .catch((err) => {
        console.error('Failed to load initial problems:', err);
        setIsBackendConnected(false);
      });
  }, []);

  const skipNextDefaultLoadRef = React.useRef<boolean>(false);

  // Update current problem & default instance when problem selection changes
  useEffect(() => {
    if (!currentProblemId) return;
    if (skipNextDefaultLoadRef.current) {
      skipNextDefaultLoadRef.current = false;
      return;
    }
    fetchProblemMetadata(currentProblemId)
      .then((meta) => {
        setCurrentProblem(meta);
        setCurrentInstance(meta.default_instance);
        setCurrentSolution(null);
        if (meta.compatible_algorithms && meta.compatible_algorithms.length > 0) {
          setActiveAlgorithmId(meta.compatible_algorithms[0].algorithm_id);
        }
        resetExperiment();
      })
      .catch((err) => console.error(`Error loading problem ${currentProblemId}:`, err));
  }, [currentProblemId]);

  const loadCustomInstanceInLab = async (
    problemId: string,
    instance: any,
    algorithmId?: string,
    solution?: any
  ) => {
    const meta = await fetchProblemMetadata(problemId);
    if (problemId !== currentProblemId) {
      skipNextDefaultLoadRef.current = true;
      setCurrentProblemId(problemId);
    }
    setCurrentProblem(meta);
    setCurrentInstance(instance);
    if (algorithmId) {
      setActiveAlgorithmId(algorithmId);
    } else if (meta.compatible_algorithms && meta.compatible_algorithms.length > 0) {
      setActiveAlgorithmId(meta.compatible_algorithms[0].algorithm_id);
    }
    resetExperiment();
    if (solution !== undefined && solution !== null) {
      setCurrentSolution(solution);
    }
    setLabViewMode('workspace');
    setActiveView('laboratory');
    showToast(`Loaded '${meta.name}' instance in Lab`);
  };

  const resetToDefaultInstance = async () => {
    if (!currentProblemId) return;
    const meta = await fetchProblemMetadata(currentProblemId);
    setCurrentInstance(meta.default_instance);
    setCurrentSolution(null);
    resetExperiment();
    showToast('Loaded default benchmark instance');
  };

  const resetExperiment = () => {
    setExperimentStatus('IDLE');
    setActiveExperimentId(null);
    setStepCount(0);
    setCurrentObjective(0);
    setBestObjective(0);
    setFeasibility(true);
    setIsOptimal(false);
    setElapsedMs(0);
    setExperimentMetrics({});
    setStateData({});
    setExperimentLogs([]);
  };

  const runExperiment = async () => {
    if (!currentProblemId || !activeAlgorithmId || !currentInstance) return;
    try {
      resetExperiment();
      setExperimentStatus('PREPARING');

      const exp = await createExperiment(
        currentProblemId,
        activeAlgorithmId,
        currentInstance,
        1000,
        10,
        42,
        stepDelayMs
      );

      setActiveExperimentId(exp.experiment_id);
      setExperimentStatus('RUNNING');

      // Connect WebSocket
      const ws = connectExperimentWebSocket(
        exp.experiment_id,
        (event: ExperimentEvent) => {
          if (event.step !== undefined) setStepCount(event.step);
          if (event.current_objective !== undefined && event.current_objective !== null)
            setCurrentObjective(event.current_objective);
          if (event.best_objective !== undefined && event.best_objective !== null)
            setBestObjective(event.best_objective);
          if (event.current_solution) setCurrentSolution(event.best_solution || event.current_solution);
          if (event.feasibility !== undefined) setFeasibility(event.feasibility);
          if (event.is_optimal !== undefined) setIsOptimal(event.is_optimal);
          if (event.elapsed_ms !== undefined) setElapsedMs(event.elapsed_ms);
          if (event.metrics) setExperimentMetrics(event.metrics);
          if (event.state_data) setStateData(event.state_data);
          if (event.log) setExperimentLogs((prev) => [...prev.slice(-49), event.log]);
          if (event.status) setExperimentStatus(event.status);
        },
        (err) => console.error('WS Error:', err),
        () => console.log('WS Closed')
      );

      await startExperiment(exp.experiment_id);
    } catch (err: any) {
      setExperimentStatus('FAILED');
      showToast(`Run failed: ${err.message}`);
    }
  };

  const pauseRun = async () => {
    if (!activeExperimentId) return;
    await pauseExperiment(activeExperimentId);
    setExperimentStatus('PAUSED');
  };

  const resumeRun = async () => {
    if (!activeExperimentId) return;
    await resumeExperiment(activeExperimentId);
    setExperimentStatus('RUNNING');
  };

  const stepRun = async () => {
    if (!activeExperimentId) return;
    await stepExperiment(activeExperimentId);
  };

  const cancelRun = async () => {
    if (!activeExperimentId) return;
    await cancelExperiment(activeExperimentId);
    setExperimentStatus('CANCELLED');
    showToast('Execution cancelled by user');
  };

  return (
    <AppContext.Provider
      value={{
        theme,
        toggleTheme,
        activeView,
        setActiveView,
        labViewMode,
        setLabViewMode,
        problems,
        currentProblemId,
        setCurrentProblemId,
        currentProblem,
        currentInstance,
        setCurrentInstance,
        currentSolution,
        setCurrentSolution,
        activeAlgorithmId,
        setActiveAlgorithmId,
        experimentStatus,
        activeExperimentId,
        stepCount,
        currentObjective,
        bestObjective,
        feasibility,
        isOptimal,
        elapsedMs,
        experimentMetrics,
        stateData,
        experimentLogs,
        stepDelayMs,
        setStepDelayMs,
        isBackendConnected,
        runExperiment,
        pauseRun,
        resumeRun,
        stepRun,
        cancelRun,
        resetExperiment,
        resetToDefaultInstance,
        loadCustomInstanceInLab,
        toastMessage,
        showToast,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error('useApp must be used within an AppProvider');
  return context;
};
