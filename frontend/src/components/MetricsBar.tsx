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

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-6">
      {/* 1. Best Objective */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex items-center space-x-4 min-w-0">
        <div className="w-14 h-14 rounded-2xl bg-blue-50 text-blue flex items-center justify-center flex-shrink-0 p-3">
          <Target className="w-7 h-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium truncate">
            Best {isMin ? 'Min' : 'Max'}
          </div>
          <div className="font-serif text-4xl lg:text-5xl font-bold text-black mt-1 truncate">
            {bestObjective.toFixed(1)}
          </div>
        </div>
      </div>

      {/* 2. Current Objective */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex items-center space-x-4 min-w-0">
        <div className="w-14 h-14 rounded-2xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0 p-3">
          <Activity className="w-7 h-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium truncate">
            Current
          </div>
          <div className="font-serif text-4xl lg:text-5xl font-bold text-slate-700 mt-1 truncate">
            {currentObjective.toFixed(1)}
          </div>
        </div>
      </div>

      {/* 3. Steps Count */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex items-center space-x-4 min-w-0">
        <div className="w-14 h-14 rounded-2xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0 p-3">
          <Footprints className="w-7 h-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium truncate">
            Iterations
          </div>
          <div className="font-serif text-4xl lg:text-5xl font-bold text-black mt-1 truncate">
            {stepCount}
          </div>
        </div>
      </div>

      {/* 4. CPU Wall Time */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex items-center space-x-4 min-w-0">
        <div className="w-14 h-14 rounded-2xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0 p-3">
          <Clock className="w-7 h-7" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium truncate">
            Wall Time
          </div>
          <div className="font-serif text-4xl lg:text-5xl font-bold text-black mt-1 truncate">
            {elapsedMs > 1000 ? `${(elapsedMs / 1000).toFixed(2)}s` : `${elapsedMs.toFixed(1)}ms`}
          </div>
        </div>
      </div>

      {/* 5. Constraints Feasibility (Clean black/white with single blue hint) */}
      <div className="col-span-2 sm:col-span-1 bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex items-center space-x-4 min-w-0">
        <div className="w-14 h-14 rounded-2xl bg-surface-100 text-slate-700 flex items-center justify-center flex-shrink-0 p-3">
          {feasibility ? <CheckCircle2 className="w-7 h-7 text-blue" /> : <AlertCircle className="w-7 h-7 text-black" />}
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium truncate">
            Verification
          </div>
          <div className="font-serif text-4xl lg:text-5xl font-bold text-black mt-1 truncate">
            {feasibility ? 'Valid' : 'Infeasible'}
          </div>
        </div>
      </div>
    </div>
  );
};
