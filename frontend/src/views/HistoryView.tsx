import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { fetchHistory, rerunExperiment } from '../services/api';
import { RefreshCw, RotateCcw } from 'lucide-react';

export const HistoryView: React.FC = () => {
  const { problems, showToast } = useApp();

  const [historyList, setHistoryList] = useState<any[]>([]);
  const [filterProblemId, setFilterProblemId] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [reproducingId, setReproducingId] = useState<string | null>(null);

  const loadHistory = async () => {
    try {
      setIsLoading(true);
      const data = await fetchHistory(filterProblemId || undefined);
      setHistoryList(data);
    } catch (err: any) {
      showToast(`History load error: ${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [filterProblemId]);

  const handleRerun = async (expId: string) => {
    try {
      setReproducingId(expId);
      const res = await rerunExperiment(expId);
      if (res.is_deterministic_match) {
        showToast(`Reproduced: Objective = ${res.reproduced_objective} (Match)`);
      } else {
        showToast(`Reproduced: Objective = ${res.reproduced_objective}`);
      }
    } catch (err: any) {
      showToast(`Reproduction failed: ${err.message}`);
    } finally {
      setReproducingId(null);
    }
  };

  return (
    <div className="space-y-12 animate-in fade-in duration-300">
      {/* 1. Header Banner */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-12 shadow-clean flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-4">
          <span className="text-sm font-sans font-medium text-blue bg-blue-50 px-4 py-1.5 rounded-full border border-blue-100">
            Archival & Reproducibility
          </span>
          <h1 className="font-serif text-6xl sm:text-7xl font-bold text-black tracking-tight">
            Experiment History
          </h1>
        </div>

        {/* Filter and Refresh */}
        <div className="flex items-center space-x-3.5">
          <select
            value={filterProblemId}
            onChange={(e) => setFilterProblemId(e.target.value)}
            className="px-6 py-3 rounded-full bg-surface-50 border border-surface-200 text-black text-lg font-sans font-medium focus:outline-none"
          >
            <option value="">All 10 Problems</option>
            {problems.map((p) => (
              <option key={p.problem_id} value={p.problem_id}>
                {p.name}
              </option>
            ))}
          </select>

          <button
            onClick={loadHistory}
            disabled={isLoading}
            className="p-3.5 rounded-full bg-surface-50 hover:bg-surface-100 text-slate-600 border border-surface-200 transition-all"
            title="Refresh History"
          >
            <RefreshCw className={`w-5 h-5 text-blue ${isLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* 2. History Table */}
      <div className="bg-white rounded-3xl border border-surface-200 shadow-clean overflow-hidden">
        {historyList.length === 0 ? (
          <div className="p-16 text-center text-xl font-sans text-slate-400 font-light">
            No experiments saved yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left font-sans text-base border-collapse">
              <thead>
                <tr className="border-b border-surface-200 bg-surface-50 text-slate-500 font-medium">
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider">ID</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider">Problem</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider">Algorithm</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Best Objective</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Wall Time</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-center">Status</th>
                  <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-100">
                {historyList.map((item) => (
                  <tr key={item.id} className="hover:bg-surface-50 transition-colors">
                    <td className="py-5 px-6 font-mono text-base text-slate-400">
                      {item.id.slice(0, 8)}
                    </td>
                    <td className="py-5 px-6 font-serif text-xl font-bold text-black capitalize">
                      {item.problem_id?.replace('_', ' ')}
                    </td>
                    <td className="py-5 px-6 font-sans text-lg text-slate-700">
                      {item.algorithm_id}
                    </td>
                    <td className="py-5 px-6 text-right font-serif text-xl font-bold text-black">
                      {item.best_objective?.toFixed(1) ?? '—'}
                    </td>
                    <td className="py-5 px-6 text-right font-mono text-base text-slate-700">
                      {item.elapsed_ms?.toFixed(1)} ms
                    </td>
                    <td className="py-5 px-6 text-center">
                      <span className="text-sm px-4 py-1.5 rounded-full bg-surface-100 text-slate-800 border border-surface-200 font-medium font-sans">
                        {item.status}
                      </span>
                    </td>
                    <td className="py-5 px-6 text-center">
                      <button
                        onClick={() => handleRerun(item.id)}
                        disabled={reproducingId === item.id}
                        className="px-6 py-2 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-base font-sans font-medium border border-surface-200 transition-colors inline-flex items-center space-x-2"
                      >
                        <RotateCcw className={`w-4 h-4 ${reproducingId === item.id ? 'animate-spin' : ''}`} />
                        <span>Rerun</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
