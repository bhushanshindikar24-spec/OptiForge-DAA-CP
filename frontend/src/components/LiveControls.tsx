import React from 'react';
import { useApp } from '../context/AppContext';
import {
  Play,
  Pause,
  StepForward,
  RotateCcw,
  Square,
  Gauge,
  HelpCircle
} from 'lucide-react';

const ALG_TYPE_PLAIN_GUIDE: Record<string, string> = {
  exact: 'Exact Method: Checks structured combinations carefully to guarantee the true best answer.',
  dp: 'Dynamic Programming: Solves small sub-problems in a table and reuses them for exact results.',
  branch_and_bound: 'Branch & Bound: Explores choices while skipping dead-end branches that cannot beat the best score.',
  greedy: 'Greedy Method: Always picks the best immediate move — super fast, though sometimes slightly below optimal.',
  local_search: 'Local Search: Starts from an initial answer and keeps swapping choices step by step to improve it.',
  heuristic: 'Smart Heuristic: Quickly finds a strong practical solution without testing every possible combination.',
};

export const LiveControls: React.FC = () => {
  const {
    currentProblem,
    activeAlgorithmId,
    setActiveAlgorithmId,
    experimentStatus,
    runExperiment,
    pauseRun,
    resumeRun,
    stepRun,
    cancelRun,
    resetExperiment,
    stepDelayMs,
    setStepDelayMs,
    resetToDefaultInstance
  } = useApp();

  const isRunning = experimentStatus === 'RUNNING';
  const isPaused = experimentStatus === 'PAUSED';
  const canStart = !isRunning && !isPaused;

  const selectedAlg = currentProblem?.compatible_algorithms.find(
    (a) => a.algorithm_id === activeAlgorithmId
  );
  const algTypeKey = (selectedAlg?.type || '').toLowerCase();
  const methodExplanation =
    ALG_TYPE_PLAIN_GUIDE[algTypeKey] ||
    (activeAlgorithmId.includes('dp')
      ? ALG_TYPE_PLAIN_GUIDE.dp
      : activeAlgorithmId.includes('bb')
      ? ALG_TYPE_PLAIN_GUIDE.branch_and_bound
      : ALG_TYPE_PLAIN_GUIDE.heuristic);

  return (
    <div className="bg-white rounded-3xl border border-surface-200 p-5 sm:p-6 shadow-clean space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        {/* Algorithm Selector (no duplicate "(Exact) (exact)") */}
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm font-sans text-slate-600 font-semibold">
            Solving Method:
          </span>
          <select
            value={activeAlgorithmId}
            onChange={(e) => setActiveAlgorithmId(e.target.value)}
            disabled={isRunning || isPaused}
            className="px-4 py-2 rounded-full bg-surface-50 hover:bg-surface-100 border border-surface-200 text-black text-sm sm:text-base font-sans font-medium focus:outline-none focus:ring-2 focus:ring-blue/20 disabled:opacity-50 transition-colors"
          >
            {currentProblem?.compatible_algorithms.map((alg) => {
              const dupType = alg.name.toLowerCase().includes(alg.type.toLowerCase());
              return (
                <option key={alg.algorithm_id} value={alg.algorithm_id}>
                  {dupType ? alg.name : `${alg.name} (${alg.type})`}
                </option>
              );
            })}
          </select>
        </div>

        {/* Control Buttons */}
        <div className="flex flex-wrap items-center gap-2.5">
          {canStart && (
            <button
              onClick={runExperiment}
              className="flex items-center space-x-2 px-6 py-2.5 rounded-full bg-blue hover:bg-blue-700 text-white font-sans font-medium text-sm sm:text-base transition-all shadow-clean active:scale-95"
              title="Run the selected method step-by-step and animate the result"
            >
              <Play className="w-4 h-4 fill-white" />
              <span>Run</span>
            </button>
          )}

          {isRunning && (
            <button
              onClick={pauseRun}
              className="flex items-center space-x-2 px-6 py-2.5 rounded-full bg-black hover:bg-slate-800 text-white font-sans font-medium text-sm sm:text-base transition-all"
            >
              <Pause className="w-4 h-4" />
              <span>Pause</span>
            </button>
          )}

          {isPaused && (
            <>
              <button
                onClick={resumeRun}
                className="flex items-center space-x-2 px-6 py-2.5 rounded-full bg-blue hover:bg-blue-700 text-white font-sans font-medium text-sm sm:text-base transition-all shadow-clean"
              >
                <Play className="w-4 h-4 fill-white" />
                <span>Resume</span>
              </button>
              <button
                onClick={stepRun}
                className="flex items-center space-x-2 px-5 py-2.5 rounded-full bg-surface-100 hover:bg-surface-200 text-black border border-surface-200 text-sm sm:text-base font-sans font-medium transition-all"
                title="Advance by exactly 1 solver step"
              >
                <StepForward className="w-4 h-4 text-blue" />
                <span>Step</span>
              </button>
            </>
          )}

          {(isRunning || isPaused) && (
            <button
              onClick={cancelRun}
              className="flex items-center space-x-2 px-5 py-2.5 rounded-full bg-surface-100 hover:bg-surface-200 text-black border border-surface-200 text-sm sm:text-base font-sans font-medium transition-all"
            >
              <Square className="w-4 h-4 text-slate-600" />
              <span>Stop</span>
            </button>
          )}

          <button
            onClick={resetExperiment}
            disabled={isRunning}
            className="flex items-center space-x-2 px-5 py-2.5 rounded-full bg-surface-100 hover:bg-surface-200 text-slate-700 text-sm sm:text-base font-sans font-medium transition-colors disabled:opacity-40"
            title="Clear current solver progress and reset numbers to 0"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Reset</span>
          </button>
        </div>

        {/* Speed Selector & Default Puzzle */}
        <div className="flex flex-wrap items-center gap-3 text-sm font-sans text-slate-600">
          <div className="flex items-center gap-2">
            <Gauge className="w-4 h-4 text-slate-400" />
            <span className="font-medium">Animation Speed:</span>
            <select
              value={stepDelayMs}
              onChange={(e) => setStepDelayMs(Number(e.target.value))}
              className="px-3.5 py-2 rounded-full bg-surface-50 border border-surface-200 text-black text-sm font-sans focus:outline-none"
              title="Choose how fast steps animate in 3D/2D"
            >
              <option value={150}>0.25x (Slow — watch steps)</option>
              <option value={80}>0.5x (Moderate)</option>
              <option value={30}>1.0x (Normal)</option>
              <option value={10}>2.0x (Fast)</option>
              <option value={0}>Max (Instant)</option>
            </select>
          </div>

          <button
            onClick={resetToDefaultInstance}
            disabled={isRunning}
            className="px-4 py-2 rounded-full bg-surface-50 hover:bg-surface-100 border border-surface-200 text-xs sm:text-sm font-sans font-medium text-slate-700 transition-colors disabled:opacity-40"
            title="Restore the built-in starter puzzle for this problem"
          >
            Default Puzzle
          </button>
        </div>
      </div>

      {/* Plain-English Guide Bar for First-Time Users */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-3 border-t border-surface-100 text-xs text-slate-600 bg-surface-50/70 -mx-5 sm:-mx-6 px-5 sm:px-6 -mb-5 sm:-mb-6 py-3 rounded-b-3xl">
        <div className="flex items-center gap-2">
          <HelpCircle className="w-3.5 h-3.5 text-blue flex-shrink-0" />
          <span>{methodExplanation}</span>
        </div>
        <span className="text-slate-500 font-medium flex-shrink-0">
          Tip: Click <strong>Run</strong> to watch live, <strong>Reset</strong> to clear progress, or <strong>Default Puzzle</strong> to reload the starter data.
        </span>
      </div>
    </div>
  );
};
