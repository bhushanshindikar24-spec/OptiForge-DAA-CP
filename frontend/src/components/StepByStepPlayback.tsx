import React, { useEffect, useMemo, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  Sparkles,
} from 'lucide-react';
import { ExecutionStepSnapshot } from '../types';
import { ModelSceneCanvas, PROBLEM_PLAIN_DESCRIPTIONS } from './ModelSceneCanvas';
import { ViewModeToggle } from './ViewModeToggle';

interface StepByStepPlaybackProps {
  problemId: string;
  problemName: string;
  objectiveType: 'maximize' | 'minimize';
  instance: any;
  finalSolution: any;
  finalObjective: number;
  isFeasible: boolean;
  stepTrace?: ExecutionStepSnapshot[];
  fallbackLogs?: string[];
}

export const StepByStepPlayback: React.FC<StepByStepPlaybackProps> = ({
  problemId,
  problemName,
  objectiveType,
  instance,
  finalSolution,
  finalObjective,
  isFeasible,
  stepTrace,
  fallbackLogs,
}) => {
  const steps = useMemo<ExecutionStepSnapshot[]>(() => {
    if (stepTrace && stepTrace.length > 0) {
      return stepTrace;
    }
    if (fallbackLogs && fallbackLogs.length > 0) {
      return fallbackLogs.map((msg, idx) => ({
        step: idx + 1,
        action: msg,
        current_objective: finalObjective,
        best_objective: finalObjective,
        is_feasible: isFeasible,
        is_improvement: idx === fallbackLogs.length - 1 && isFeasible,
        is_optimal: idx === fallbackLogs.length - 1 && isFeasible,
        solution_snapshot: idx === fallbackLogs.length - 1 ? finalSolution : undefined,
      }));
    }
    return [
      {
        step: 1,
        action: 'Verified optimization result computed',
        current_objective: finalObjective,
        best_objective: finalObjective,
        is_feasible: isFeasible,
        is_improvement: isFeasible,
        is_optimal: isFeasible,
        solution_snapshot: finalSolution,
      },
    ];
  }, [stepTrace, fallbackLogs, finalObjective, finalSolution, isFeasible]);

  const [activeIdx, setActiveIdx] = useState<number>(Math.max(0, steps.length - 1));
  const [view3D, setView3D] = useState<boolean>(true);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  // Jump to final solved step whenever a brand new run completes
  useEffect(() => {
    setActiveIdx(Math.max(0, steps.length - 1));
    setIsPlaying(false);
  }, [steps]);

  useEffect(() => {
    if (!isPlaying) return;
    const timer = window.setInterval(() => {
      setActiveIdx((prev) => {
        if (prev >= steps.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 650);
    return () => window.clearInterval(timer);
  }, [isPlaying, steps.length]);

  const currentStep = steps[Math.min(activeIdx, steps.length - 1)];
  const activeSolution =
    currentStep?.solution_snapshot !== undefined && currentStep?.solution_snapshot !== null
      ? currentStep.solution_snapshot
      : finalSolution;

  const objValues = steps.map((s) => Number(s.best_objective ?? s.current_objective ?? 0));
  const maxObj = Math.max(1, ...objValues.map((v) => Math.abs(v)));

  const handleTogglePlay = () => {
    if (isPlaying) {
      setIsPlaying(false);
      return;
    }
    if (activeIdx >= steps.length - 1) {
      setActiveIdx(0);
    }
    setIsPlaying(true);
  };

  return (
    <div
      data-testid="general-solver-result-visualizer"
      className="p-6 sm:p-7 rounded-3xl bg-surface-50 border border-surface-200 space-y-5"
    >
      {/* Title + Step Counter + Replay Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="text-xs font-sans font-semibold uppercase tracking-wider text-blue flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Step-by-Step Visual Replay (3D / 2D)</span>
          </div>
          <h3 className="font-serif text-2xl sm:text-3xl font-bold text-black mt-0.5">
            {problemName} — How It Solved Step by Step
          </h3>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleTogglePlay}
            className="px-4 py-2 rounded-full bg-blue hover:bg-blue-700 text-white text-xs font-sans font-semibold inline-flex items-center gap-1.5 shadow-sm transition-colors"
          >
            {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5 fill-white" />}
            <span>{isPlaying ? 'Pause Replay' : 'Play Step-by-Step'}</span>
          </button>

          <div className="inline-flex items-center rounded-full bg-white border border-surface-200 p-0.5 shadow-sm">
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setActiveIdx(0);
              }}
              aria-label="First step"
              title="First step"
              className="p-1.5 rounded-full hover:bg-surface-100 text-slate-600 disabled:opacity-40"
              disabled={activeIdx === 0}
            >
              <SkipBack className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setActiveIdx((i) => Math.max(0, i - 1));
              }}
              aria-label="Previous step"
              title="Previous step"
              className="p-1.5 rounded-full hover:bg-surface-100 text-slate-600 disabled:opacity-40"
              disabled={activeIdx === 0}
            >
              <ChevronLeft className="w-3.5 h-3.5" />
            </button>
            <span className="px-2.5 text-xs font-mono font-semibold text-black">
              Step {activeIdx + 1}/{steps.length}
            </span>
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setActiveIdx((i) => Math.min(steps.length - 1, i + 1));
              }}
              aria-label="Next step"
              title="Next step"
              className="p-1.5 rounded-full hover:bg-surface-100 text-slate-600 disabled:opacity-40"
              disabled={activeIdx >= steps.length - 1}
            >
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => {
                setIsPlaying(false);
                setActiveIdx(steps.length - 1);
              }}
              aria-label="Final step"
              title="Final step"
              className="p-1.5 rounded-full hover:bg-surface-100 text-slate-600 disabled:opacity-40"
              disabled={activeIdx >= steps.length - 1}
            >
              <SkipForward className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* 3D / 2D Switch */}
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={PROBLEM_PLAIN_DESCRIPTIONS[problemId] || '2D Blueprint View'}
      />

      {/* Live 3D/2D Scene Canvas Reflecting Active Step Snapshot */}
      <div className="rounded-2xl overflow-hidden border border-surface-200 bg-white shadow-inner">
        <ModelSceneCanvas
          problemId={problemId}
          mode={view3D ? '3d' : '2d'}
          instance={instance}
          solution={activeSolution}
          height={340}
          compact={false}
          interactiveDrag={view3D}
        />
      </div>

      {/* Active Step Visual Progression Bar & Action Callout */}
      <div className="bg-white rounded-2xl border border-surface-200 p-4 space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className={`px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold flex-shrink-0 ${
                currentStep.is_improvement || currentStep.is_optimal
                  ? 'bg-blue text-white'
                  : 'bg-surface-100 text-slate-700'
              }`}
            >
              Step {currentStep.step}
            </span>
            <p className="text-sm font-sans font-medium text-black truncate">
              {currentStep.action}
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-mono flex-shrink-0">
            <span className="px-2.5 py-1 rounded-full bg-surface-50 border border-surface-200 text-slate-700">
              {objectiveType === 'maximize' ? 'Best' : 'Best'}:{' '}
              <strong className="text-blue">
                {Number.isFinite(currentStep.best_objective)
                  ? currentStep.best_objective.toFixed(2)
                  : 'N/A'}
              </strong>
            </span>
            {activeIdx < steps.length - 1 && (
              <button
                type="button"
                onClick={() => {
                  setIsPlaying(false);
                  setActiveIdx(steps.length - 1);
                }}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-surface-100 hover:bg-surface-200 text-slate-700 font-sans font-medium"
              >
                <RotateCcw className="w-3 h-3" />
                <span>Jump to Final</span>
              </button>
            )}
          </div>
        </div>

        {/* Clickable Objective Sparkline Bars */}
        <div
          data-testid="step-playback-timeline"
          className="flex items-end gap-1 h-11 pt-1 overflow-x-auto"
        >
          {steps.map((s, idx) => {
            const val = Math.abs(Number(s.best_objective ?? s.current_objective ?? 0));
            const hPct = Math.max(20, Math.min(100, Math.round((val / maxObj) * 100)));
            const isActive = idx === activeIdx;
            return (
              <button
                key={`${s.step}-${idx}`}
                type="button"
                onClick={() => {
                  setIsPlaying(false);
                  setActiveIdx(idx);
                }}
                title={`Step ${s.step}: ${s.action}`}
                className={`flex-1 min-w-[14px] max-w-[38px] rounded-t-md transition-all ${
                  isActive
                    ? 'bg-blue ring-2 ring-blue/30'
                    : s.is_improvement || s.is_optimal
                      ? 'bg-emerald-400 hover:bg-emerald-500'
                      : 'bg-surface-200 hover:bg-slate-400'
                }`}
                style={{ height: `${hPct}%` }}
              />
            );
          })}
        </div>

        {/* Scrollable Step Chips */}
        <div className="flex gap-2 overflow-x-auto pb-1">
          {steps.map((s, idx) => {
            const isActive = idx === activeIdx;
            return (
              <button
                key={`pill-${s.step}-${idx}`}
                type="button"
                data-testid={`trace-step-${idx}`}
                onClick={() => {
                  setIsPlaying(false);
                  setActiveIdx(idx);
                }}
                className={`flex-shrink-0 text-left px-3 py-2 rounded-xl border text-xs transition-all max-w-[230px] ${
                  isActive
                    ? 'bg-blue-50 border-blue text-black shadow-sm'
                    : 'bg-surface-50 border-surface-200 text-slate-600 hover:bg-white hover:text-black'
                }`}
              >
                <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                  <span className={isActive ? 'text-blue font-bold' : 'text-slate-500'}>
                    #{s.step}
                  </span>
                  <span className="font-semibold text-black">
                    {Number.isFinite(s.best_objective) ? s.best_objective.toFixed(1) : '—'}
                  </span>
                </div>
                <div className="truncate font-sans text-[11px] mt-0.5">{s.action}</div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};
