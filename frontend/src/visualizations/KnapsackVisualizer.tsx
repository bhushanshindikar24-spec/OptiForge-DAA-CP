import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { Package, Check, X, AlertCircle, Database } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const KnapsackVisualizer: React.FC = () => {
  const { currentInstance, currentSolution, stateData } = useApp();
  const [view3D, setView3D] = useState(false);

  if (!currentInstance || !currentInstance.items) {
    return <div className="text-slate-400 p-8 text-center italic text-base">No knapsack items configured.</div>;
  }

  const items = currentInstance.items;
  const capacity = currentInstance.capacity || 50;
  const solution = currentSolution || [];

  // Compute current weight and value from solution
  let totalWeight = 0;
  let totalValue = 0;
  const pickedFlags: boolean[] = items.map((_: any, idx: number) => {
    const isPicked = Boolean(solution[idx]);
    if (isPicked && items[idx]) {
      totalWeight += items[idx].weight;
      totalValue += items[idx].value;
    }
    return isPicked;
  });

  const utilizationPercent = Math.min(100, (totalWeight / Math.max(1, capacity)) * 100);
  const isOverflow = totalWeight > capacity;
  const dpSample = stateData?.table_sample;

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Capacity ${totalWeight} / ${capacity} kg • Total Value ${totalValue}`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="knapsack"
            mode="3d"
            instance={currentInstance}
            solution={currentSolution}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-8">
      {/* Capacity Utilization Gauge */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-3">
        <div className="flex justify-between items-center text-sm font-sans">
          <span className="font-medium text-slate-700">Capacity Utilization</span>
          <span className="font-mono text-base font-bold text-black">
            {totalWeight} / {capacity} kg ({utilizationPercent.toFixed(1)}%)
          </span>
        </div>
        <div className="w-full h-3 rounded-full bg-surface-200 overflow-hidden">
          <div
            className="h-full transition-all duration-300 rounded-full bg-blue"
            style={{ width: `${utilizationPercent}%` }}
          />
        </div>
        {isOverflow && (
          <div className="flex items-center space-x-2 text-sm text-black pt-1">
            <AlertCircle className="w-4 h-4 text-black flex-shrink-0" />
            <span>Capacity exceeded by {totalWeight - capacity} kg! Infeasible knapsack state.</span>
          </div>
        )}
      </div>

      {/* Item Rack Display */}
      <div>
        <div className="flex justify-between items-center mb-4">
          <h4 className="text-sm font-bold uppercase tracking-wider text-black flex items-center space-x-2 font-sans">
            <Package className="w-5 h-5 text-blue" />
            <span>Candidate Items ({items.length})</span>
          </h4>
          <span className="text-sm font-medium text-blue bg-blue-50 px-3 py-1 rounded-full border border-blue-100 font-sans">
            Selected: {pickedFlags.filter(Boolean).length} / {items.length}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4 max-h-80 overflow-y-auto pr-1">
          {items.map((it: any, idx: number) => {
            const isPicked = pickedFlags[idx];
            const ratio = (it.value / Math.max(1e-5, it.weight)).toFixed(2);
            return (
              <div
                key={it.id ?? idx}
                className={`p-4 rounded-2xl border transition-all duration-200 relative ${
                  isPicked
                    ? 'bg-blue-50/60 border-blue shadow-clean'
                    : 'bg-white border-surface-200 hover:border-slate-300'
                }`}
              >
                <div className="flex justify-between items-start">
                  <span className={`font-serif text-base font-bold truncate pr-2 ${isPicked ? 'text-blue' : 'text-black'}`}>
                    {it.name || `Item #${idx + 1}`}
                  </span>
                  <div
                    className={`w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-bold ${
                      isPicked ? 'bg-blue text-white' : 'bg-surface-100 text-slate-400'
                    }`}
                  >
                    {isPicked ? <Check className="w-3.5 h-3.5" /> : <X className="w-3.5 h-3.5" />}
                  </div>
                </div>

                <div className="mt-3 text-sm font-sans grid grid-cols-2 gap-1 text-slate-600">
                  <div>Wt: <strong className="text-black font-mono">{it.weight}</strong></div>
                  <div>Val: <strong className="text-black font-mono">${it.value}</strong></div>
                </div>
                <div className="mt-2 text-xs font-mono font-medium text-slate-500">
                  ${ratio}/kg
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Dynamic Programming Matrix Slice */}
      {dpSample && dpSample.length > 0 && (
        <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-3">
          <div className="flex items-center space-x-2 text-sm font-semibold text-black font-sans">
            <Database className="w-4 h-4 text-blue" />
            <span>DP Recurrence Matrix (Subproblem Cache)</span>
          </div>
          <div className="overflow-x-auto">
            <table className="text-sm font-mono text-left w-full border-collapse">
              <thead>
                <tr className="border-b border-surface-200 text-slate-500">
                  <th className="p-2">Item \ Cap</th>
                  {dpSample[0].map((_: any, c: number) => (
                    <th key={c} className="p-2 text-center">W={c * 5}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {dpSample.map((row: number[], rIdx: number) => (
                  <tr key={rIdx} className="border-b border-surface-100 hover:bg-white">
                    <td className="p-2 font-bold text-black">i={rIdx}</td>
                    {row.map((val: number, cIdx: number) => (
                      <td key={cIdx} className="p-2 text-center font-bold text-blue">
                        {val}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
        </div>
      )}
    </div>
  );
};
