import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { Check, X, ShieldAlert, ShieldCheck, Binary } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const SATVisualizer: React.FC = () => {
  const { currentInstance, currentSolution, setCurrentSolution } = useApp();
  const [view3D, setView3D] = useState(false);

  const variables: number[] = currentInstance?.variables || [1, 2, 3, 4, 5];
  const clauses: number[][] = currentInstance?.clauses || [];
  const assignment: Record<string, boolean> = currentSolution || {};

  // Check each clause
  let satisfiedCount = 0;
  const clauseStatuses = clauses.map((clause) => {
    let isSat = false;
    for (const lit of clause) {
      const varId = Math.abs(lit);
      const val = assignment[String(varId)];
      if (val !== undefined) {
        const litVal = lit > 0 ? val : !val;
        if (litVal === true) {
          isSat = true;
          break;
        }
      }
    }
    if (isSat) satisfiedCount++;
    return isSat;
  });

  const totalClauses = clauses.length;
  const isAllSat = satisfiedCount === totalClauses && totalClauses > 0;

  // Toggle variable truth value manually
  const toggleVariable = (varId: number) => {
    const cur = assignment[String(varId)] ?? false;
    setCurrentSolution({
      ...assignment,
      [String(varId)]: !cur
    });
  };

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Satisfied Clauses: ${satisfiedCount} / ${totalClauses}`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="sat_3sat"
            mode="3d"
            instance={currentInstance}
            solution={currentSolution}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-8">
      {/* Satisfiability Status Banner */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-wrap items-center justify-between gap-4 font-sans text-sm">
        <div className="flex items-center space-x-2.5">
          <Binary className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Clauses Satisfied:</span>
          <span className="text-black font-serif font-bold text-lg">
            {satisfiedCount} / {totalClauses} ({totalClauses > 0 ? ((satisfiedCount / totalClauses) * 100).toFixed(1) : 0}%)
          </span>
        </div>

        <div>
          {isAllSat ? (
            <span className="flex items-center space-x-2 text-black bg-white px-4 py-1.5 rounded-full border border-surface-200 font-medium shadow-sm">
              <ShieldCheck className="w-4 h-4 text-blue" />
              <span>Formula Satisfied</span>
            </span>
          ) : (
            <span className="flex items-center space-x-2 text-black bg-white px-4 py-1.5 rounded-full border border-surface-200 font-medium">
              <ShieldAlert className="w-4 h-4 text-slate-500" />
              <span>{totalClauses - satisfiedCount} Clause(s) Unsatisfied</span>
            </span>
          )}
        </div>
      </div>

      {/* Variable Truth Values (Interactive Pointers) */}
      <div>
        <h4 className="text-sm font-sans font-bold uppercase text-black tracking-wider mb-3">
          Variable Truth Assignment (Click to toggle)
        </h4>
        <div className="flex flex-wrap gap-2.5">
          {variables.map((v) => {
            const val = assignment[String(v)] ?? false;
            return (
              <button
                key={v}
                onClick={() => toggleVariable(v)}
                className={`px-4 py-2 rounded-xl text-sm font-mono font-bold border transition-all ${
                  val
                    ? 'bg-blue-50 border-blue text-blue shadow-sm'
                    : 'bg-white border-surface-200 text-slate-700 hover:border-slate-300'
                }`}
              >
                x{v} = {val ? 'TRUE (1)' : 'FALSE (0)'}
              </button>
            );
          })}
        </div>
      </div>

      {/* CNF Clauses Board */}
      <div>
        <h4 className="text-sm font-sans font-bold uppercase text-black tracking-wider mb-3">
          Conjunctive Normal Form (CNF) Clauses
        </h4>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 max-h-80 overflow-y-auto pr-1">
          {clauses.map((clause, idx) => {
            const isSat = clauseStatuses[idx];
            return (
              <div
                key={idx}
                className={`p-4 rounded-2xl border flex items-center justify-between text-sm font-mono transition-all bg-white ${
                  isSat
                    ? 'border-surface-200 text-black'
                    : 'border-black text-black shadow-sm'
                }`}
              >
                <div className="space-y-1">
                  <div className="text-xs text-slate-400 font-sans uppercase">Clause #{idx + 1}</div>
                  <div className="font-bold flex items-center space-x-1">
                    <span>(</span>
                    {clause.map((lit, lIdx) => (
                      <span key={lIdx} className="space-x-1">
                        <span className={lit > 0 ? 'text-black' : 'text-blue'}>
                          {lit > 0 ? `x${lit}` : `¬x${Math.abs(lit)}`}
                        </span>
                        {lIdx < clause.length - 1 && <span className="text-slate-400">∨</span>}
                      </span>
                    ))}
                    <span>)</span>
                  </div>
                </div>

                <div
                  className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs ${
                    isSat ? 'bg-blue text-white' : 'bg-surface-100 text-slate-400'
                  }`}
                >
                  {isSat ? <Check className="w-4 h-4" /> : <X className="w-4 h-4" />}
                </div>
              </div>
            );
          })}
        </div>
      </div>
        </div>
      )}
    </div>
  );
};
