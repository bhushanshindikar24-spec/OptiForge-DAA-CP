import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { Check, X, DollarSign, Layers } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const SetCoverVisualizer: React.FC = () => {
  const { currentInstance, currentSolution } = useApp();
  const [view3D, setView3D] = useState(false);

  const universe: string[] = currentInstance?.universe || [];
  const sets: any[] = currentInstance?.sets || [];
  const selectedSetIndices = new Set<number>(currentSolution || []);

  // Compute covered elements
  const covered = new Set<string>();
  let totalCost = 0;

  selectedSetIndices.forEach((sIdx) => {
    if (sets[sIdx]) {
      totalCost += Number(sets[sIdx].cost || 1);
      (sets[sIdx].elements || []).forEach((e: string) => covered.add(e));
    }
  });

  const uncovered = universe.filter((e) => !covered.has(e));
  const coveragePercent = universe.length > 0 ? (covered.size / universe.length) * 100 : 0;
  const isFullyCovered = uncovered.length === 0 && universe.length > 0;

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Covered ${covered.size}/${universe.length} elements • Total Cost $${totalCost.toFixed(1)}`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="set_cover"
            mode="3d"
            instance={currentInstance}
            solution={currentSolution}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-8">
      {/* Coverage Progress Bar */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-3 font-sans text-sm">
        <div className="flex justify-between items-center">
          <div className="flex items-center space-x-2.5">
            <span className="text-slate-600 font-medium">Universe Coverage:</span>
            <span className="font-mono text-base font-bold text-black">
              {covered.size} / {universe.length} elements ({coveragePercent.toFixed(1)}%)
            </span>
          </div>
          <div className="flex items-center space-x-1.5 text-black">
            <DollarSign className="w-5 h-5 text-blue" />
            <span className="text-base">Total Cost: <strong className="font-mono font-bold">${totalCost.toFixed(1)}</strong></span>
          </div>
        </div>

        <div className="w-full h-3 rounded-full bg-surface-200 overflow-hidden">
          <div
            className="h-full transition-all duration-300 rounded-full bg-blue"
            style={{ width: `${coveragePercent}%` }}
          />
        </div>
      </div>

      {/* Universe Elements Checklist */}
      <div>
        <h4 className="text-sm font-sans font-bold uppercase text-black tracking-wider mb-3">
          Universe Elements ({universe.length} total)
        </h4>
        <div className="flex flex-wrap gap-2.5">
          {universe.map((elem) => {
            const isCov = covered.has(elem);
            return (
              <span
                key={elem}
                className={`px-3 py-1.5 rounded-xl text-sm font-mono font-medium border flex items-center space-x-2 transition-all ${
                  isCov
                    ? 'bg-blue-50 border-blue text-blue font-bold shadow-sm'
                    : 'bg-white border-surface-200 text-slate-700'
                }`}
              >
                {isCov ? <Check className="w-3.5 h-3.5" /> : <X className="w-3.5 h-3.5 text-slate-400" />}
                <span>{elem}</span>
              </span>
            );
          })}
        </div>
      </div>

      {/* Sets Collection Table / Matrix */}
      <div>
        <h4 className="text-sm font-sans font-bold uppercase text-black tracking-wider mb-3 flex items-center space-x-2">
          <Layers className="w-5 h-5 text-blue" />
          <span>Candidate Subsets ({sets.length})</span>
        </h4>

        <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
          {sets.map((s, idx) => {
            const isSelected = selectedSetIndices.has(idx);
            return (
              <div
                key={s.id ?? idx}
                className={`p-4 rounded-2xl border flex items-center justify-between transition-all bg-white ${
                  isSelected
                    ? 'border-blue shadow-clean bg-blue-50/40'
                    : 'border-surface-200'
                }`}
              >
                <div className="flex items-center space-x-4">
                  <div
                    className={`w-6 h-6 rounded-full flex items-center justify-center font-bold text-xs ${
                      isSelected ? 'bg-blue text-white' : 'bg-surface-100 text-slate-400'
                    }`}
                  >
                    {isSelected ? '✓' : ''}
                  </div>
                  <div>
                    <div className="font-serif text-base font-bold text-black">{s.name}</div>
                    <div className="text-xs font-mono text-slate-500 flex flex-wrap gap-1.5 mt-1">
                      {s.elements.map((el: string) => (
                        <span key={el} className="px-2 py-0.5 rounded-md bg-surface-100 text-black">
                          {el}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="text-right font-sans text-sm">
                  <div className="text-black font-mono font-bold">${s.cost ?? 1}</div>
                  <div className="text-xs text-slate-400">{s.elements.length} elements</div>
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
