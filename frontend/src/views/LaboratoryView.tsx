import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { LiveControls } from '../components/LiveControls';
import { MetricsBar } from '../components/MetricsBar';
import { ExecutionLogger } from '../components/ExecutionLogger';
import { ProblemModelsGallery } from '../components/ProblemModelsGallery';
import { ProblemVisualizer } from '../visualizations/ProblemVisualizer';
import { generateInstance } from '../services/api';
import {
  ArrowLeft,
  Dices,
  Sliders,
  Terminal
} from 'lucide-react';

export const LaboratoryView: React.FC = () => {
  const {
    problems,
    currentProblem,
    currentProblemId,
    setCurrentProblemId,
    labViewMode,
    setLabViewMode,
    setCurrentInstance,
    resetExperiment,
    showToast
  } = useApp();

  // Generator parameters
  const [scaleN, setScaleN] = useState<number>(10);
  const [densityParam, setDensityParam] = useState<number>(0.35);
  const [randomSeed, setRandomSeed] = useState<number>(42);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<'generator' | 'logs'>('generator');

  const handleGenerate = async () => {
    try {
      setIsGenerating(true);
      const res = await generateInstance(
        currentProblemId,
        {
          num_items: scaleN,
          num_cities: scaleN,
          num_vertices: scaleN,
          universe_size: scaleN,
          num_variables: scaleN,
          num_jobs: Math.max(3, Math.floor(scaleN / 2)),
          num_facilities: Math.max(3, Math.floor(scaleN / 2)),
          num_customers: scaleN,
          density: densityParam
        },
        randomSeed
      );
      setCurrentInstance(res.instance);
      resetExperiment();
      showToast(`Generated instance (Seed ${randomSeed})`);
    } catch (err: any) {
      showToast(`Generation error: ${err.message}`);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSelectProblemFromGallery = (pid: string) => {
    setCurrentProblemId(pid);
    setLabViewMode('workspace');
  };

  if (labViewMode === 'gallery') {
    return <ProblemModelsGallery onSelectModel={handleSelectProblemFromGallery} />;
  }

  return (
    <div className="space-y-12 animate-in fade-in duration-300">
      {/* 1. Problem Header (Clean, Minimal, Grand Times New Roman Heading) */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-12 shadow-clean flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-4 max-w-3xl">
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={() => setLabViewMode('gallery')}
              className="text-sm font-sans font-medium text-black bg-surface-100 hover:bg-surface-200 px-4 py-1.5 rounded-full border border-surface-200 transition-colors flex items-center gap-1.5"
            >
              <ArrowLeft className="w-4 h-4" />
              <span>All Problem Models</span>
            </button>
            <label className="sr-only" htmlFor="lab-problem-select">Switch Problem Model</label>
            <select
              id="lab-problem-select"
              aria-label="Switch Problem Model"
              value={currentProblemId}
              onChange={(e) => setCurrentProblemId(e.target.value)}
              className="text-sm font-sans font-medium text-black bg-surface-100 hover:bg-surface-200 px-4 py-1.5 rounded-full border border-surface-200 cursor-pointer outline-none focus:ring-2 focus:ring-blue/30"
            >
              {problems.map((p) => (
                <option key={p.problem_id} value={p.problem_id}>
                  {p.name}
                </option>
              ))}
            </select>
            <span className="text-sm font-sans font-medium text-blue bg-blue-50 px-4 py-1.5 rounded-full border border-blue-100">
              {currentProblem?.category}
            </span>
            <span className="text-sm font-sans text-slate-500 bg-surface-100 px-4 py-1.5 rounded-full font-mono">
              {currentProblem?.complexity_class}
            </span>
          </div>

          <h1 className="font-serif text-6xl sm:text-7xl font-bold text-black tracking-tight">
            {currentProblem?.name}
          </h1>

          <p className="text-xl text-slate-600 font-sans font-light leading-relaxed">
            {currentProblem?.description}
          </p>
        </div>

        {/* Objective Goal Box */}
        <div className="bg-surface-50 border border-surface-200 rounded-3xl p-8 text-right flex-shrink-0 space-y-1">
          <div className="text-sm font-sans text-slate-500 uppercase tracking-wider font-medium">
            Objective
          </div>
          <div className="font-serif text-4xl font-bold text-black">
            {currentProblem?.objective_type === 'maximize' ? 'Maximize' : 'Minimize'}
          </div>
        </div>
      </div>

      {/* 2. Controls Toolbar */}
      <LiveControls />

      {/* 3. Real-Time Telemetry Metrics */}
      <MetricsBar />

      {/* 4. Primary Stage: Visualizer (Spacious, Clean) */}
      <div className="bg-white rounded-3xl border border-surface-200 p-8 sm:p-12 shadow-clean space-y-6">
        <div className="border-b border-surface-100 pb-5">
          <h2 className="font-serif text-4xl font-bold text-black">
            State Visualization
          </h2>
        </div>

        {/* Visualizer Container */}
        <div className="min-h-[460px]">
          <ProblemVisualizer />
        </div>
      </div>

      {/* 5. Lower Inspector Tabs (Clean, Zero Text Walls) */}
      <div className="bg-white rounded-3xl border border-surface-200 shadow-clean overflow-hidden">
        {/* Tab Headers in Avenir Light */}
        <div className="flex items-center space-x-6 border-b border-surface-200 px-8 pt-6 bg-surface-50/50">
          <button
            onClick={() => setActiveTab('generator')}
            className={`pb-4 px-4 text-lg font-sans font-medium flex items-center space-x-2.5 border-b-2 transition-all ${
              activeTab === 'generator'
                ? 'border-blue text-blue font-semibold'
                : 'border-transparent text-slate-500 hover:text-black'
            }`}
          >
            <Sliders className="w-5 h-5" />
            <span>Instance Generator</span>
          </button>

          <button
            onClick={() => setActiveTab('logs')}
            className={`pb-4 px-4 text-lg font-sans font-medium flex items-center space-x-2.5 border-b-2 transition-all ${
              activeTab === 'logs'
                ? 'border-blue text-blue font-semibold'
                : 'border-transparent text-slate-500 hover:text-black'
            }`}
          >
            <Terminal className="w-5 h-5" />
            <span>Execution Log</span>
          </button>
        </div>

        {/* Tab 1: Instance Generator */}
        {activeTab === 'generator' && (
          <div className="p-8 sm:p-12 space-y-8">
            <h3 className="font-serif text-4xl font-bold text-black">
              Configure Instance
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-3 p-6 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="flex justify-between text-lg font-sans">
                  <span className="font-medium text-black">Scale (N):</span>
                  <span className="font-bold text-blue font-mono text-xl">{scaleN}</span>
                </div>
                <input
                  type="range"
                  min={4}
                  max={50}
                  value={scaleN}
                  onChange={(e) => setScaleN(Number(e.target.value))}
                  className="w-full h-2.5 bg-surface-200 rounded-lg appearance-none cursor-pointer accent-blue"
                />
              </div>

              <div className="space-y-4 p-7 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="flex justify-between text-lg font-sans">
                  <span className="font-medium text-black">Density / Ratio:</span>
                  <span className="font-bold text-blue font-mono text-xl">{densityParam.toFixed(2)}</span>
                </div>
                <input
                  type="range"
                  min={0.1}
                  max={0.9}
                  step={0.05}
                  value={densityParam}
                  onChange={(e) => setDensityParam(Number(e.target.value))}
                  className="w-full h-2.5 bg-surface-200 rounded-lg appearance-none cursor-pointer accent-blue"
                />
              </div>

              <div className="space-y-4 p-7 rounded-2xl bg-surface-50 border border-surface-200">
                <div className="text-lg font-sans font-medium text-black">Random Seed:</div>
                <input
                  type="number"
                  value={randomSeed}
                  onChange={(e) => setRandomSeed(Number(e.target.value))}
                  className="w-full px-5 py-3 rounded-xl bg-white border border-surface-200 text-lg font-mono text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                />
              </div>
            </div>

            <div className="pt-2">
              <button
                onClick={handleGenerate}
                disabled={isGenerating}
                className="px-10 py-4 rounded-full bg-black hover:bg-slate-800 text-white font-sans text-lg font-medium transition-all flex items-center space-x-2.5 shadow-clean"
              >
                <Dices className="w-5 h-5 text-white" />
                <span>{isGenerating ? 'Generating...' : 'Generate Instance'}</span>
              </button>
            </div>
          </div>
        )}

        {/* Tab 2: Execution Log */}
        {activeTab === 'logs' && (
          <div className="p-8 sm:p-12">
            <ExecutionLogger />
          </div>
        )}
      </div>
    </div>
  );
};
