import React from 'react';
import { useApp } from '../context/AppContext';
import {
  Play,
  Pause,
  StepForward,
  RotateCcw,
  Square,
  Gauge
} from 'lucide-react';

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

  return (
    <div className="bg-white rounded-3xl border border-surface-200 p-6 shadow-clean flex flex-wrap items-center justify-between gap-6">
      {/* Algorithm Selector */}
      <div className="flex items-center space-x-3.5">
        <span className="text-base font-sans text-slate-500 font-medium">
          Algorithm:
        </span>
        <select
          value={activeAlgorithmId}
          onChange={(e) => setActiveAlgorithmId(e.target.value)}
          disabled={isRunning || isPaused}
          className="px-5 py-2.5 rounded-full bg-surface-50 hover:bg-surface-100 border border-surface-200 text-black text-base font-sans font-medium focus:outline-none focus:ring-2 focus:ring-blue/20 disabled:opacity-50 transition-colors"
        >
          {currentProblem?.compatible_algorithms.map((alg) => (
            <option key={alg.algorithm_id} value={alg.algorithm_id}>
              {alg.name} ({alg.type})
            </option>
          ))}
        </select>
      </div>

      {/* Control Buttons in Avenir Light / Clean Pills */}
      <div className="flex items-center space-x-3">
        {canStart && (
          <button
            onClick={runExperiment}
            className="flex items-center space-x-2.5 px-8 py-3 rounded-full bg-blue hover:bg-blue-700 text-white font-sans font-medium text-base transition-all shadow-clean active:scale-95"
          >
            <Play className="w-5 h-5 fill-white" />
            <span>Run</span>
          </button>
        )}

        {isRunning && (
          <button
            onClick={pauseRun}
            className="flex items-center space-x-2.5 px-8 py-3 rounded-full bg-black hover:bg-slate-800 text-white font-sans font-medium text-base transition-all"
          >
            <Pause className="w-5 h-5" />
            <span>Pause</span>
          </button>
        )}

        {isPaused && (
          <>
            <button
              onClick={resumeRun}
              className="flex items-center space-x-2.5 px-8 py-3 rounded-full bg-blue hover:bg-blue-700 text-white font-sans font-medium text-base transition-all shadow-clean"
            >
              <Play className="w-5 h-5 fill-white" />
              <span>Resume</span>
            </button>
            <button
              onClick={stepRun}
              className="flex items-center space-x-2.5 px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-black border border-surface-200 text-base font-sans font-medium transition-all"
              title="Execute exactly 1 iteration"
            >
              <StepForward className="w-5 h-5 text-blue" />
              <span>Step</span>
            </button>
          </>
        )}

        {(isRunning || isPaused) && (
          <button
            onClick={cancelRun}
            className="flex items-center space-x-2.5 px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-black border border-surface-200 text-base font-sans font-medium transition-all"
          >
            <Square className="w-5 h-5 text-slate-600" />
            <span>Stop</span>
          </button>
        )}

        <button
          onClick={resetExperiment}
          disabled={isRunning}
          className="flex items-center space-x-2.5 px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-slate-700 text-base font-sans font-medium transition-colors disabled:opacity-40"
        >
          <RotateCcw className="w-5 h-5" />
          <span>Reset</span>
        </button>
      </div>

      {/* Speed Selector */}
      <div className="flex items-center space-x-3.5 text-base font-sans text-slate-500">
        <Gauge className="w-5 h-5 text-slate-400" />
        <span>Speed:</span>
        <select
          value={stepDelayMs}
          onChange={(e) => setStepDelayMs(Number(e.target.value))}
          className="px-4 py-2 rounded-full bg-surface-50 border border-surface-200 text-black text-base font-sans focus:outline-none"
        >
          <option value={150}>0.25x</option>
          <option value={80}>0.5x</option>
          <option value={30}>1.0x</option>
          <option value={10}>2.0x</option>
          <option value={0}>Max (0ms)</option>
        </select>

        <button
          onClick={resetToDefaultInstance}
          disabled={isRunning}
          className="px-4 py-2 rounded-full bg-surface-50 hover:bg-surface-100 border border-surface-200 text-sm font-sans font-medium text-slate-700 transition-colors disabled:opacity-40"
        >
          Reset Instance
        </button>
      </div>
    </div>
  );
};
