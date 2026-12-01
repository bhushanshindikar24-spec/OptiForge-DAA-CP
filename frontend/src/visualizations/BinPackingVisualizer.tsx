import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { Archive, AlertTriangle, Layers } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const BinPackingVisualizer: React.FC = () => {
  const { currentInstance, currentSolution, stateData } = useApp();
  const [view3D, setView3D] = useState(false);

  const items = currentInstance?.items || [];
  const capacity = currentInstance?.bin_capacity || 100;
  const bins: number[][] = currentSolution || stateData?.bins || [];

  const totalSize = items.reduce((sum: number, it: any) => sum + (it.size || 0), 0);
  const lowerBoundL1 = Math.ceil(totalSize / Math.max(1, capacity));

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Active Bins: ${bins.length} • Lower Bound L₁: ${lowerBoundL1}`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="bin_packing"
            mode="3d"
            instance={currentInstance}
            solution={bins}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-8">
      {/* Lower Bound & Stats Header */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-wrap items-center justify-between gap-4 font-sans text-sm">
        <div className="flex items-center space-x-2.5">
          <Archive className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Total Item Volume:</span>
          <span className="text-black font-bold font-mono">{totalSize} units</span>
        </div>
        <div>
          <span className="text-slate-600 font-medium">Bin Capacity:</span>{' '}
          <span className="text-black font-bold font-mono">{capacity}</span>
        </div>
        <div className="p-2 px-3.5 rounded-full bg-blue-50 text-blue border border-blue-100 font-medium">
          Theoretical Lower Bound L₁: {lowerBoundL1} Bins
        </div>
        <div className="text-black font-bold font-serif text-base">
          Active Bins Used: {bins.length}
        </div>
      </div>

      {/* Visual Bins Rack */}
      <div className="space-y-4">
        <div className="text-sm font-sans font-bold uppercase text-black tracking-wider flex items-center space-x-2">
          <Layers className="w-5 h-5 text-blue" />
          <span>Opened Bins ({bins.length})</span>
        </div>

        {bins.length === 0 ? (
          <div className="p-12 rounded-2xl bg-surface-50 border border-surface-200 text-center text-slate-400 italic text-base font-light">
            No bins opened yet. Start an algorithm to stack items into bins.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-5 max-h-[400px] overflow-y-auto pr-1">
            {bins.map((binItemIndices, bIdx) => {
              const binWeight = binItemIndices.reduce((acc, itIdx) => acc + (items[itIdx]?.size || 0), 0);
              const isOverflow = binWeight > capacity;
              const fillPct = Math.min(100, (binWeight / capacity) * 100);

              return (
                <div
                  key={bIdx}
                  className={`p-5 rounded-2xl border flex flex-col justify-between transition-all bg-white ${
                    isOverflow
                      ? 'border-black shadow-clean'
                      : 'border-surface-200'
                  }`}
                >
                  <div className="flex justify-between items-center text-sm font-sans mb-3">
                    <span className="font-serif text-lg font-bold text-black">Bin #{bIdx + 1}</span>
                    <span className="font-mono text-sm font-bold text-black">
                      {binWeight} / {capacity} ({fillPct.toFixed(0)}%)
                    </span>
                  </div>

                  {/* Vertical Packing Container */}
                  <div className="h-32 w-full rounded-xl bg-surface-50 border border-surface-200 p-1.5 flex flex-col-reverse gap-1.5 overflow-hidden relative">
                    {binItemIndices.map((itIdx, iIdx) => {
                      const it = items[itIdx];
                      const heightPct = Math.max(12, ((it?.size || 10) / capacity) * 100);
                      return (
                        <div
                          key={iIdx}
                          style={{ height: `${heightPct}%` }}
                          className="w-full rounded-lg bg-white border border-surface-200 flex items-center justify-between px-3 text-xs font-mono text-black font-semibold shadow-sm"
                          title={`Item #${itIdx}: size ${it?.size}`}
                        >
                          <span className="truncate">{it?.name || `Item ${itIdx}`}</span>
                          <span className="text-blue font-bold">{it?.size}</span>
                        </div>
                      );
                    })}
                  </div>

                  {isOverflow && (
                    <div className="mt-3 flex items-center space-x-1.5 text-xs text-black font-sans font-medium">
                      <AlertTriangle className="w-4 h-4 text-black" />
                      <span>Exceeded capacity by {binWeight - capacity} units</span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
        </div>
      )}
    </div>
  );
};
