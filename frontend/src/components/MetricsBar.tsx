import React from 'react';
import { useApp } from '../context/AppContext';
import { Target, Activity, Footprints, Clock, CheckCircle2, AlertCircle } from 'lucide-react';

export const MetricsBar: React.FC = () => {
  const {
    currentProblem,
    stepCount,
    currentObjective,
    bestObjective,
    feasibility,
    elapsedMs,
  } = useApp();

  const isMin = currentProblem?.objective_type === 'minimize';
  const timeText =
    elapsedMs > 1000 ? `${(elapsedMs / 1000).toFixed(2)}s` : `${elapsedMs.toFixed(1)}ms`;

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
      {/* 1. Best Objective */}
      <div className="bg-white rounded-2xl border border-surface-200 p-4 sm:p-5 shadow-clean flex flex-col justify-between gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-sans text-slate-600 uppercase tracking-wider font-semibold">
            Best {isMin ? 'Min' : 'Max'}
          </span>
          <div className="w-8 h-8 rounded-xl bg-blue-50 text-blue flex items-center justify-center flex-shrink-0">
            <Target className="w-4 h-4" />
          </div>
        </div>
        <div className="font-serif text-3xl font-bold text-black leading-tight tabular-nums">
          {bestObjective.toFixed(1)}
        </div>
        <div className="text-xs font-sans text-slate-500">
          {isMin ? 'Lowest cost found so far' : 'Highest score found so far'}
        </div>
      </div>

      {/* 2. Current Objective */}
      <div className="bg-white rounded-2xl border border-surface-200 p-4 sm:p-5 shadow-clean flex flex-col justify-between gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-sans text-slate-600 uppercase tracking-wider font-semibold">
            Current
          </span>
          <div className="w-8 h-8 rounded-xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0">
            <Activity className="w-4 h-4" />
          </div>
        </div>
        <div className="font-serif text-3xl font-bold text-slate-800 leading-tight tabular-nums">
          {currentObjective.toFixed(1)}
        </div>
        <div className="text-xs font-sans text-slate-500">
          Score at active step
        </div>
      </div>

      {/* 3. Steps Count */}
      <div className="bg-white rounded-2xl border border-surface-200 p-4 sm:p-5 shadow-clean flex flex-col justify-between gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-sans text-slate-600 uppercase tracking-wider font-semibold">
            Iterations
          </span>
          <div className="w-8 h-8 rounded-xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0">
            <Footprints className="w-4 h-4" />
          </div>
        </div>
        <div className="font-serif text-3xl font-bold text-black leading-tight tabular-nums">
          {stepCount}
        </div>
        <div className="text-xs font-sans text-slate-500">
          Solver steps checked
        </div>
      </div>

      {/* 4. CPU Wall Time */}
      <div className="bg-white rounded-2xl border border-surface-200 p-4 sm:p-5 shadow-clean flex flex-col justify-between gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-sans text-slate-600 uppercase tracking-wider font-semibold">
            Wall Time
          </span>
          <div className="w-8 h-8 rounded-xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0">
            <Clock className="w-4 h-4" />
          </div>
        </div>
        <div className="font-serif text-3xl font-bold text-black leading-tight tabular-nums">
          {timeText}
        </div>
        <div className="text-xs font-sans text-slate-500">
          How fast solver finished
        </div>
      </div>

      {/* 5. Constraints Feasibility */}
      <div className="sm:col-span-2 lg:col-span-1 bg-white rounded-2xl border border-surface-200 p-4 sm:p-5 shadow-clean flex flex-col justify-between gap-2 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-sans text-slate-600 uppercase tracking-wider font-semibold">
            Verification
          </span>
          <div
            className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 ${
              feasibility ? 'bg-blue-50 text-blue' : 'bg-red-50 text-red-600'
            }`}
          >
            {feasibility ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          </div>
        </div>
        <div
          className={`font-serif text-3xl font-bold leading-tight ${
            feasibility ? 'text-blue' : 'text-red-700'
          }`}
        >
          {feasibility ? 'Valid' : 'Invalid'}
        </div>
        <div className="text-xs font-sans text-slate-500">
          {feasibility ? 'All rules & limits satisfied' : 'Exceeds a problem limit'}
        </div>
      </div>
    </div>
  );
};
