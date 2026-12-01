import React, { useEffect, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { Terminal } from 'lucide-react';

export const ExecutionLogger: React.FC = () => {
  const { experimentLogs } = useApp();
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [experimentLogs]);

  return (
    <div className="rounded-2xl bg-surface-50 border border-surface-200 overflow-hidden flex flex-col h-56 shadow-sm">
      <div className="px-5 py-3 border-b border-surface-200 bg-white flex items-center justify-between">
        <div className="flex items-center space-x-2 text-sm font-sans font-medium text-black">
          <Terminal className="w-4 h-4 text-blue" />
          <span>Execution Log Stream</span>
        </div>
        <span className="text-xs font-mono text-slate-400">{experimentLogs.length} events</span>
      </div>

      <div className="p-4 overflow-y-auto flex-1 font-mono text-sm space-y-1.5 select-text bg-white">
        {experimentLogs.length === 0 ? (
          <div className="text-slate-400 italic py-6 text-center font-sans font-light text-base">
            Ready to execute. Start an algorithm to stream step events and decision traces.
          </div>
        ) : (
          experimentLogs.map((log, idx) => {
            const isImp = log.includes('IMPROVED') || log.includes('Optimal') || log.includes('SATISFYING');
            return (
              <div
                key={idx}
                className={`leading-relaxed ${
                  isImp ? 'text-blue font-semibold' : 'text-slate-800'
                }`}
              >
                <span className="text-slate-400 select-none mr-3">[{idx + 1}]</span>
                <span>{log}</span>
              </div>
            );
          })
        )}
        <div ref={logEndRef} />
      </div>
    </div>
  );
};
