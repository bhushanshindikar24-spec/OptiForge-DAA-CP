import React, { useState, useEffect } from 'react';
import { useApp } from '../context/AppContext';
import { fetchBenchmarks, fetchBenchmark } from '../services/api';
import { Download, Copy, Check, ChevronRight, RefreshCw, BarChart3, FileSpreadsheet } from 'lucide-react';
import { downloadJsonFile, exportBenchmarkPdf } from '../utils/reportExporter';

export const ReportsView: React.FC = () => {
  const { setActiveView, showToast } = useApp();
  const [benchmarks, setBenchmarks] = useState<any[]>([]);
  const [selectedBenchmarkId, setSelectedBenchmarkId] = useState<string | null>(null);
  const [selectedBenchmark, setSelectedBenchmark] = useState<any | null>(null);
  const [loadingList, setLoadingList] = useState<boolean>(false);
  const [loadingDetails, setLoadingDetails] = useState<boolean>(false);
  const [copied, setCopied] = useState<boolean>(false);

  const loadBenchmarkList = async () => {
    setLoadingList(true);
    try {
      const list = await fetchBenchmarks();
      setBenchmarks(list);
      if (list.length > 0 && !selectedBenchmarkId) {
        setSelectedBenchmarkId(list[0].id);
      }
    } catch (e: any) {
      console.error(e);
      showToast('Failed to load benchmarks');
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadBenchmarkList();
  }, []);

  useEffect(() => {
    if (!selectedBenchmarkId) {
      setSelectedBenchmark(null);
      return;
    }
    const loadDetails = async () => {
      setLoadingDetails(true);
      try {
        const data = await fetchBenchmark(selectedBenchmarkId);
        setSelectedBenchmark(data);
      } catch (e: any) {
        console.error(e);
        showToast('Failed to load details');
      } finally {
        setLoadingDetails(false);
      }
    };
    loadDetails();
  }, [selectedBenchmarkId]);

  const copyMarkdown = () => {
    if (!selectedBenchmark) return;
    const md = generateMarkdown(selectedBenchmark);
    navigator.clipboard.writeText(md);
    setCopied(true);
    showToast('Markdown copied to clipboard');
    setTimeout(() => setCopied(false), 2500);
  };

  const generateMarkdown = (bench: any): string => {
    const pid = bench.problem_id || 'Unknown';
    const bid = bench.id || 'N/A';
    const lines = [
      `# OptiForge Report: ${pid.toUpperCase()}`,
      `**Benchmark ID**: \`${bid}\` | **Date**: ${bench.created_at || 'Recent'}`,
      '',
      '| Algorithm | Type | Best Obj | Mean Obj | Mean Runtime | Feasibility | Optimality Gap |',
      '| :--- | :--- | :---: | :---: | :---: | :---: | :---: |'
    ];

    for (const r of bench.results || []) {
      const gap = r.optimality_gap_percent !== undefined && r.optimality_gap_percent !== null
        ? `${r.optimality_gap_percent.toFixed(2)}%`
        : 'N/A';
      const feas = `${((r.feasibility_rate ?? 1.0) * 100).toFixed(0)}%`;
      lines.push(
        `| **${r.algorithm_name}** | \`${r.algorithm_type}\` | ${r.best_objective} | ${r.mean_objective?.toFixed(1)} | ${r.mean_runtime_ms?.toFixed(1)} ms | ${feas} | ${gap} |`
      );
    }

    return lines.join('\n');
  };

  return (
    <div className="space-y-12 animate-in fade-in duration-300">
      {/* 1. Header */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-12 shadow-clean flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-4">
          <span className="text-sm font-sans font-medium text-blue bg-blue-50 px-4 py-1.5 rounded-full border border-blue-100">
            Publishing & Exports
          </span>
          <h1 className="font-serif text-6xl sm:text-7xl font-bold text-black tracking-tight">
            Research Reports
          </h1>
        </div>

        <div className="flex items-center space-x-3.5">
          <button
            onClick={loadBenchmarkList}
            disabled={loadingList}
            className="p-3.5 rounded-full bg-surface-50 hover:bg-surface-100 text-slate-600 border border-surface-200 transition-all"
            title="Refresh"
          >
            <RefreshCw className={`w-5 h-5 text-blue ${loadingList ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={() => setActiveView('general_solver')}
            className="px-10 py-4 rounded-full bg-blue hover:bg-blue-700 text-white font-sans text-lg font-medium transition-all shadow-clean flex items-center space-x-2.5"
          >
            <BarChart3 className="w-5 h-5 text-white" />
            <span>Open General Solver</span>
          </button>
        </div>
      </div>

      {/* 2. Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Left Column: Benchmark Archive */}
        <div className="lg:col-span-4 space-y-4">
          <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean space-y-5">
            <div className="flex items-center justify-between border-b border-surface-100 pb-4">
              <span className="font-serif text-2xl font-bold text-black">
                Archive
              </span>
              <span className="text-sm font-sans font-medium text-blue bg-blue-50 px-3.5 py-1 rounded-full border border-blue-100">
                {benchmarks.length} runs
              </span>
            </div>

            {benchmarks.length === 0 ? (
              <div className="py-12 text-center text-lg font-sans text-slate-400 font-light">
                No archived benchmarks.
              </div>
            ) : (
              <div className="space-y-3 max-h-[520px] overflow-y-auto pr-1">
                {benchmarks.map((b) => {
                  const isSelected = b.id === selectedBenchmarkId;
                  return (
                    <button
                      key={b.id}
                      onClick={() => setSelectedBenchmarkId(b.id)}
                      className={`w-full text-left p-5 rounded-2xl border transition-all ${
                        isSelected
                          ? 'bg-blue-50 border-blue text-black shadow-clean'
                          : 'bg-surface-50 hover:bg-surface-100 border-surface-200 text-slate-700'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-serif text-xl font-bold text-black capitalize">
                          {b.problem_id?.replace('_', ' ')}
                        </span>
                        <ChevronRight className={`w-5 h-5 ${isSelected ? 'text-blue' : 'text-slate-400'}`} />
                      </div>
                      <div className="text-xs font-mono text-slate-400 mt-1.5">
                        ID: {b.id.slice(0, 8)}...
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Active Report Preview */}
        <div className="lg:col-span-8 space-y-6">
          {!selectedBenchmark ? (
            <div className="bg-white rounded-3xl border border-surface-200 p-16 text-center space-y-4 shadow-clean">
              <FileSpreadsheet className="w-14 h-14 mx-auto text-slate-300" />
              <p className="font-serif text-3xl font-bold text-black">
                Select a benchmark from the archive
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Actions Header */}
              <div className="bg-white rounded-3xl border border-surface-200 p-8 shadow-clean flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="font-serif text-4xl font-bold text-black capitalize">
                    {selectedBenchmark.problem_id?.replace('_', ' ')} Report
                  </h2>
                  <span className="text-xs font-mono text-slate-400">
                    ID: {selectedBenchmark.id}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <button
                    type="button"
                    onClick={() => {
                      const fname = `optiforge-${selectedBenchmark.problem_id}-${selectedBenchmark.id}-report.pdf`;
                      exportBenchmarkPdf(selectedBenchmark, fname);
                      showToast(`Downloaded ${fname}`);
                    }}
                    className="px-6 py-3 rounded-full bg-blue hover:bg-blue-700 text-white text-sm sm:text-base font-sans font-medium transition-colors flex items-center space-x-2 shadow-sm"
                  >
                    <Download className="w-4 h-4 text-white" />
                    <span>PDF</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      const fname = `optiforge-${selectedBenchmark.problem_id}-${selectedBenchmark.id}-report.json`;
                      downloadJsonFile(selectedBenchmark, fname);
                      showToast(`Downloaded ${fname}`);
                    }}
                    className="px-6 py-3 rounded-full bg-black hover:bg-slate-800 text-white text-sm sm:text-base font-sans font-medium transition-colors flex items-center space-x-2 shadow-sm"
                  >
                    <Download className="w-4 h-4 text-white" />
                    <span>JSON</span>
                  </button>

                  <a
                    href={`/api/benchmarks/${selectedBenchmark.id}/export/csv`}
                    download
                    className="px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-sm sm:text-base font-sans font-medium border border-surface-200 transition-colors flex items-center space-x-2"
                  >
                    <Download className="w-4 h-4 text-black" />
                    <span>CSV</span>
                  </a>

                  <a
                    href={`/api/benchmarks/${selectedBenchmark.id}/export/markdown`}
                    download
                    className="px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-sm sm:text-base font-sans font-medium border border-surface-200 transition-colors flex items-center space-x-2"
                  >
                    <Download className="w-4 h-4 text-blue" />
                    <span>Markdown</span>
                  </a>

                  <button
                    onClick={copyMarkdown}
                    className="px-6 py-3 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-sm sm:text-base font-sans font-medium border border-surface-200 transition-all flex items-center space-x-2"
                  >
                    {copied ? <Check className="w-4 h-4 text-blue" /> : <Copy className="w-4 h-4" />}
                    <span>{copied ? 'Copied' : 'Copy'}</span>
                  </button>
                </div>
              </div>

              {/* Table Preview */}
              <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-4">
                <div className="overflow-x-auto">
                  <table className="w-full text-left font-sans text-base border-collapse">
                    <thead>
                      <tr className="border-b border-surface-200 text-slate-500 font-medium">
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider">Algorithm</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider">Type</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Best Obj</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Mean Obj</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Wall Time</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Feasibility</th>
                        <th className="py-4 px-6 text-sm font-sans font-semibold uppercase tracking-wider text-right">Optimality Gap</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-100">
                      {(selectedBenchmark.results || []).map((r: any, idx: number) => {
                        const gap = r.optimality_gap_percent !== undefined && r.optimality_gap_percent !== null
                          ? `${r.optimality_gap_percent.toFixed(2)}%`
                          : '—';
                        return (
                          <tr key={idx} className="hover:bg-surface-50 transition-colors">
                            <td className="py-5 px-6 font-serif text-xl font-bold text-black">
                              {r.algorithm_name}
                            </td>
                            <td className="py-5 px-6">
                              <span className="text-sm px-4 py-1.5 rounded-full bg-surface-100 text-slate-700 font-sans font-medium">
                                {r.algorithm_type}
                              </span>
                            </td>
                            <td className="py-5 px-6 text-right font-serif text-xl font-bold text-black">
                              {r.best_objective.toFixed(1)}
                            </td>
                            <td className="py-5 px-6 text-right text-lg text-slate-700">
                              {r.mean_objective?.toFixed(1)}
                            </td>
                            <td className="py-5 px-6 text-right font-mono text-base text-slate-800">
                              {r.mean_runtime_ms?.toFixed(1)} ms
                            </td>
                            <td className="py-5 px-6 text-right text-lg text-black font-medium">
                              {((r.feasibility_rate ?? 1.0) * 100).toFixed(0)}%
                            </td>
                            <td className="py-5 px-6 text-right font-serif text-xl font-bold text-blue">
                              {gap}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Markdown Preview */}
              <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-10 shadow-clean space-y-4">
                <span className="font-serif text-2xl font-bold text-black">
                  Markdown Publication
                </span>
                <pre className="p-6 rounded-2xl bg-surface-50 border border-surface-200 font-mono text-sm text-slate-800 whitespace-pre-wrap leading-relaxed overflow-x-auto max-h-[300px]">
                  {generateMarkdown(selectedBenchmark)}
                </pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
