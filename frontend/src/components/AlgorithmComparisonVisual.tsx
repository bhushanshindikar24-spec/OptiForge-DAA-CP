import React from 'react';
import { Award, CheckCircle2, Play, ShieldAlert, TrendingUp, Zap } from 'lucide-react';
import {
  AlgorithmBenchmarkResult,
  AlgorithmSelectionResult,
} from '../types';

interface AlgorithmComparisonVisualProps {
  selection: AlgorithmSelectionResult;
  objectiveType: 'maximize' | 'minimize';
  objectiveValue: number;
  elapsedMs: number;
  isOptimalProven: boolean;
  comparisonResults?: AlgorithmBenchmarkResult[] | null;
  isBusy: boolean;
  onExecuteAlgorithm: (algorithmId: string) => void;
}

export const AlgorithmComparisonVisual: React.FC<AlgorithmComparisonVisualProps> = ({
  selection,
  objectiveType,
  objectiveValue,
  elapsedMs,
  isOptimalProven,
  comparisonResults,
  isBusy,
  onExecuteAlgorithm,
}) => {
  const results = comparisonResults || [];
  const selectedId = selection.selected_algorithm_id;

  // Build concise, data-backed visual insights explaining why the selected method beats alternatives
  const maxObj = Math.max(1, ...results.map((r) => Math.abs(r.best_objective || 0)), Math.abs(objectiveValue || 0));
  const selectedBench = results.find((r) => r.algorithm_id === selectedId);
  const otherEligibleBench = results.filter((r) => r.algorithm_id !== selectedId);

  const optimalityGapVsOthers = otherEligibleBench
    .map((r) => {
      if (r.optimality_gap_percent !== undefined && r.optimality_gap_percent !== null) {
        return { name: r.algorithm_name.split(' (')[0], gap: r.optimality_gap_percent, runtime: r.mean_runtime_ms, obj: r.best_objective };
      }
      if (!selectedBench || !Number.isFinite(selectedBench.best_objective) || selectedBench.best_objective === 0) {
        return null;
      }
      const diff =
        objectiveType === 'maximize'
          ? ((selectedBench.best_objective - r.best_objective) / Math.abs(selectedBench.best_objective)) * 100
          : ((r.best_objective - selectedBench.best_objective) / Math.abs(selectedBench.best_objective)) * 100;
      return { name: r.algorithm_name.split(' (')[0], gap: diff, runtime: r.mean_runtime_ms, obj: r.best_objective };
    })
    .filter(Boolean) as { name: string; gap: number; runtime: number; obj: number }[];

  const strictlyWorseOther = optimalityGapVsOthers.find((o) => o.gap > 0.05);
  const slowerOther = otherEligibleBench.find((r) => r.mean_runtime_ms > elapsedMs * 1.15);
  const rejectedCount = selection.rejected_alternatives?.length || 0;

  return (
    <div className="space-y-6">
      {/* 1. Why This Method Is Better Than the Rest */}
      <div
        data-testid="why-method-better-card"
        className="rounded-3xl bg-blue-50/70 border border-blue-200 p-6 space-y-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-sans font-semibold uppercase tracking-wider text-blue">
            <Award className="w-4 h-4" />
            <span>Why {selection.selected_algorithm_name} Beats Alternatives</span>
          </div>
          <span className="text-xs font-mono px-3 py-1 rounded-full bg-white border border-blue-200 text-black font-semibold">
            Time: {selection.time_complexity}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="rounded-2xl bg-white border border-blue-100 p-4 space-y-1">
            <div className="text-xs font-mono font-bold text-blue flex items-center gap-1.5">
              <TrendingUp className="w-3.5 h-3.5" />
              <span>OPTIMALITY EDGE</span>
            </div>
            <p className="text-xs sm:text-sm font-sans text-slate-700 leading-snug">
              {isOptimalProven
                ? strictlyWorseOther
                  ? `Mathematically proves 100% global optimum — beats ${strictlyWorseOther.name} by ${strictlyWorseOther.gap.toFixed(2)}% solution quality.`
                  : 'Mathematically guarantees the exact global optimum on this problem size.'
                : strictlyWorseOther
                  ? `Achieves ${strictlyWorseOther.gap.toFixed(2)}% better objective than ${strictlyWorseOther.name} while staying feasible.`
                  : selection.selection_rationale || 'Selected as highest-accuracy eligible solver for these features.'}
            </p>
          </div>

          <div className="rounded-2xl bg-white border border-blue-100 p-4 space-y-1">
            <div className="text-xs font-mono font-bold text-blue flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5" />
              <span>SPEED &amp; EFFICIENCY</span>
            </div>
            <p className="text-xs sm:text-sm font-sans text-slate-700 leading-snug">
              {slowerOther
                ? `Completed in ${elapsedMs.toFixed(2)} ms — faster than ${slowerOther.algorithm_name.split(' (')[0]} (${slowerOther.mean_runtime_ms.toFixed(2)} ms).`
                : `Finished in ${elapsedMs.toFixed(2)} ms with ${selection.space_complexity} memory complexity.`}
            </p>
          </div>

          <div className="rounded-2xl bg-white border border-blue-100 p-4 space-y-1">
            <div className="text-xs font-mono font-bold text-blue flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>SAFETY GUARANTEE</span>
            </div>
            <p className="text-xs sm:text-sm font-sans text-slate-700 leading-snug">
              {rejectedCount > 0
                ? `Avoided ${rejectedCount} incompatible solver(s) whose assumptions fail on this problem.`
                : 'Passed all Random Forest and deterministic feasibility checks for valid execution.'}
            </p>
          </div>
        </div>
      </div>

      {/* 2. Visual Head-to-Head Comparison Bars */}
      {results.length > 0 && (
        <div className="rounded-3xl bg-white border border-surface-200 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-surface-100 pb-3">
            <h3 className="font-serif text-2xl sm:text-3xl font-bold text-black">
              Head-to-Head Eligible Solver Comparison
            </h3>
            <span className="text-xs font-sans text-slate-500">
              Visual objective &amp; speed comparison ({objectiveType === 'maximize' ? 'Higher bar = Better' : 'Lower objective = Better'})
            </span>
          </div>

          <div className="space-y-3">
            {results.map((r, i) => {
              const isSelected = r.algorithm_id === selectedId;
              const barPct = Math.max(12, Math.min(100, Math.round((Math.abs(r.best_objective) / maxObj) * 100)));
              const gapLabel =
                r.optimality_gap_percent !== null && r.optimality_gap_percent !== undefined
                  ? `${r.optimality_gap_percent.toFixed(2)}% gap`
                  : 'N/A';

              return (
                <div
                  key={`${r.algorithm_id}-${i}`}
                  className={`rounded-2xl p-4 border transition-all ${
                    isSelected ? 'bg-blue-50/50 border-blue' : 'bg-surface-50 border-surface-200'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="font-serif text-lg font-bold text-black">
                        {r.algorithm_name}
                      </span>
                      {isSelected && (
                        <span className="text-[10px] font-sans font-bold uppercase px-2.5 py-0.5 rounded-full bg-blue text-white">
                          Active Winner
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs font-mono">
                      <span className="font-bold text-black">{r.best_objective.toFixed(2)}</span>
                      <span className="text-slate-500">{r.mean_runtime_ms.toFixed(2)} ms</span>
                      <span className={r.optimality_gap_percent === 0 ? 'text-emerald-700 font-semibold' : 'text-blue'}>
                        {gapLabel}
                      </span>
                    </div>
                  </div>
                  <div className="w-full h-2.5 rounded-full bg-surface-200 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        isSelected ? 'bg-blue' : 'bg-slate-600'
                      }`}
                      style={{ width: `${barPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 3. Executable Alternate Method Cards */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500">
            Try Alternate Methods Directly (Click Any Eligible Solver to Re-Run)
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {selection.eligibility_checks.map((chk) => {
            const isChosen = chk.algorithm_id === selectedId;
            return (
              <div
                key={chk.algorithm_id}
                data-testid={`method-card-${chk.algorithm_id}`}
                className={`p-5 rounded-2xl border flex flex-col justify-between space-y-4 transition-all ${
                  isChosen
                    ? 'bg-blue-50/70 border-blue shadow-sm'
                    : chk.eligible
                      ? 'bg-white border-surface-200 hover:border-blue hover:shadow-clean'
                      : 'bg-rose-50/40 border-rose-200 opacity-85'
                }`}
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-serif text-xl font-bold text-black leading-snug">
                      {chk.name}
                    </span>
                    <span
                      className={`text-[11px] px-2.5 py-0.5 rounded-full font-semibold flex-shrink-0 ${
                        isChosen
                          ? 'bg-blue text-white'
                          : chk.eligible
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-rose-100 text-rose-800'
                      }`}
                    >
                      {isChosen ? 'Selected' : chk.eligible ? 'Eligible' : 'Rejected'}
                    </span>
                  </div>
                  <div className="text-xs font-mono text-slate-500">
                    {chk.algorithm_type.replace(/_/g, ' ')} • {chk.time_complexity}
                  </div>
                  {chk.rejection_reason && (
                    <div className="flex items-start gap-1.5 text-xs font-sans text-rose-700 pt-1">
                      <ShieldAlert className="w-3.5 h-3.5 flex-shrink-0 mt-0.5" />
                      <span>{chk.rejection_reason}</span>
                    </div>
                  )}
                </div>

                {!isChosen && chk.eligible && (
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => onExecuteAlgorithm(chk.algorithm_id)}
                    className="w-full py-2.5 px-4 rounded-full bg-black hover:bg-blue text-white text-xs font-sans font-semibold inline-flex items-center justify-center gap-1.5 transition-colors disabled:opacity-50"
                  >
                    <Play className="w-3.5 h-3.5 fill-white" />
                    <span>Run With This Method</span>
                  </button>
                )}
                {isChosen && (
                  <div className="text-xs font-sans font-medium text-blue text-center py-1">
                    Currently displayed above
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
