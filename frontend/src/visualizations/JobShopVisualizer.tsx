import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { Clock, Cpu } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const JobShopVisualizer: React.FC = () => {
  const { currentInstance, currentSolution } = useApp();
  const [view3D, setView3D] = useState(false);

  const numMachines = currentInstance?.num_machines || 3;
  const jobs = currentInstance?.jobs || [];
  const scheduledOps: any[] = currentSolution || [];

  const makespan = Math.max(0, ...scheduledOps.map((op) => op.end_time || 0));

  // Group operations by machine
  const machineTracks: Record<number, any[]> = {};
  for (let m = 0; m < numMachines; m++) {
    machineTracks[m] = [];
  }
  scheduledOps.forEach((op) => {
    if (machineTracks[op.machine]) {
      machineTracks[op.machine].push(op);
    }
  });

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Makespan ${makespan.toFixed(1)} units across ${numMachines} machines`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="job_shop"
            mode="3d"
            instance={currentInstance}
            solution={currentSolution}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-8">
      {/* Makespan & Summary Header */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-wrap items-center justify-between gap-4 font-sans text-sm">
        <div className="flex items-center space-x-2.5">
          <Clock className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Makespan (C_max):</span>
          <span className="text-black font-serif font-bold text-xl">{makespan.toFixed(1)} time units</span>
        </div>
        <div className="flex items-center space-x-3 text-slate-600">
          <span>Jobs: <strong className="text-black font-mono">{jobs.length}</strong></span>
          <span>•</span>
          <span>Machines: <strong className="text-black font-mono">{numMachines}</strong></span>
          <span>•</span>
          <span>Scheduled Ops: <strong className="text-black font-mono">{scheduledOps.length}</strong></span>
        </div>
      </div>

      {/* Gantt Chart Multi-Lane Timeline */}
      <div className="p-6 rounded-3xl bg-white border border-surface-200 space-y-5 shadow-clean">
        <h4 className="text-sm font-sans font-bold uppercase text-black tracking-wider flex items-center space-x-2">
          <Cpu className="w-5 h-5 text-blue" />
          <span>Machine Allocation Gantt Chart</span>
        </h4>

        <div className="space-y-4">
          {Array.from({ length: numMachines }).map((_, mIdx) => {
            const ops = machineTracks[mIdx] || [];
            return (
              <div key={mIdx} className="flex items-center space-x-4">
                <span className="w-24 font-sans text-sm font-semibold text-black flex-shrink-0">
                  Machine {mIdx}
                </span>

                <div className="flex-1 h-11 rounded-xl bg-surface-50 border border-surface-200 relative overflow-hidden">
                  {ops.map((op, oIdx) => {
                    const leftPct = makespan > 0 ? (op.start_time / makespan) * 100 : 0;
                    const widthPct = makespan > 0 ? (op.duration / makespan) * 100 : 0;

                    return (
                      <div
                        key={oIdx}
                        style={{
                          left: `${leftPct}%`,
                          width: `${widthPct}%`,
                        }}
                        className="absolute top-1 bottom-1 rounded-lg bg-blue-50 border border-blue text-blue flex items-center justify-center px-2 text-xs font-mono font-bold shadow-sm truncate"
                        title={`Job ${op.job_id} Op ${op.op_index}: t=${op.start_time}-${op.end_time} (dur=${op.duration})`}
                      >
                        J{op.job_id}.{op.op_index}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>

        {/* Timeline Axis */}
        <div className="flex justify-between text-xs font-mono text-slate-400 pl-28 pr-2 pt-2 border-t border-surface-100">
          <span>0</span>
          <span>{(makespan * 0.25).toFixed(0)}</span>
          <span>{(makespan * 0.5).toFixed(0)}</span>
          <span>{(makespan * 0.75).toFixed(0)}</span>
          <span>{makespan.toFixed(0)}</span>
        </div>
      </div>

      {/* Job Legend */}
      <div className="flex flex-wrap gap-2 text-sm font-sans">
        <span className="text-slate-500 py-1 font-medium">Jobs:</span>
        {jobs.map((j: any) => (
          <div key={j.id} className="flex items-center space-x-1.5 px-3 py-1 rounded-full bg-surface-50 border border-surface-200">
            <span className="w-2 h-2 rounded-full bg-blue" />
            <span className="text-black font-medium">{j.name || `Job ${j.id}`}</span>
          </div>
        ))}
      </div>
        </div>
      )}
    </div>
  );
};
