import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { LiveControls } from '../components/LiveControls';
import { MetricsBar } from '../components/MetricsBar';
import { ExecutionLogger } from '../components/ExecutionLogger';
import { ProblemModelsGallery } from '../components/ProblemModelsGallery';
import { ProblemVisualizer } from '../visualizations/ProblemVisualizer';
import { WorkedDerivationSheet } from '../components/WorkedDerivationSheet';
import { generateInstance } from '../services/api';
import {
  ArrowLeft,
  Dices,
  Sliders,
  Terminal,
  Sparkles
} from 'lucide-react';

interface ProblemParamGuide {
  scaleLabel: string;
  scaleUnit: string;
  scaleHelp: string;
  densityLabel: string;
  densityHelp: string;
}

const PROBLEM_GENERATOR_GUIDES: Record<string, ProblemParamGuide> = {
  knapsack: {
    scaleLabel: 'Number of Items (N)',
    scaleUnit: 'items',
    scaleHelp: 'How many candidate items to consider for packing into the bag.',
    densityLabel: 'Bag Roominess Ratio',
    densityHelp: 'Controls capacity vs. total weight (low = very tight budget, high = roomy bag).',
  },
  tsp: {
    scaleLabel: 'Number of Cities (N)',
    scaleUnit: 'cities',
    scaleHelp: 'How many stops the round-trip tour must visit.',
    densityLabel: 'Map Spread / Clustering',
    densityHelp: 'Controls how tightly grouped vs. scattered the city coordinates are.',
  },
  graph_coloring: {
    scaleLabel: 'Number of Nodes (N)',
    scaleUnit: 'nodes',
    scaleHelp: 'Vertices (exams, tasks, or towers) that need conflict-free colors.',
    densityLabel: 'Conflict Connection Density',
    densityHelp: 'Chance of a clash link between any two nodes (higher = more colors needed).',
  },
  bin_packing: {
    scaleLabel: 'Number of Packages (N)',
    scaleUnit: 'packages',
    scaleHelp: 'How many weighted items must be packed into fixed-size bins.',
    densityLabel: 'Item Size Ratio',
    densityHelp: 'Typical item weight relative to bin capacity (higher = bulkier items).',
  },
  max_independent_set: {
    scaleLabel: 'Number of Nodes (N)',
    scaleUnit: 'nodes',
    scaleHelp: 'Vertices in the graph to choose from without picking connected neighbors.',
    densityLabel: 'Conflict Link Density',
    densityHelp: 'How densely nodes are connected (higher = smaller independent sets).',
  },
  min_vertex_cover: {
    scaleLabel: 'Number of Nodes (N)',
    scaleUnit: 'nodes',
    scaleHelp: 'Graph vertices available to act as guards monitoring every edge.',
    densityLabel: 'Network Edge Density',
    densityHelp: 'Probability of edges between nodes (more edges require more guards).',
  },
  set_cover: {
    scaleLabel: 'Items to Cover (N)',
    scaleUnit: 'elements',
    scaleHelp: 'Size of the universe of items/tasks that must all be covered.',
    densityLabel: 'Subset Coverage Density',
    densityHelp: 'How many items each available group covers on average.',
  },
  sat_3sat: {
    scaleLabel: 'Boolean Variables (N)',
    scaleUnit: 'variables',
    scaleHelp: 'Number of True/False switches to assign across 3-literal rules.',
    densityLabel: 'Constraint Tightness',
    densityHelp: 'Higher ratio increases the number of rules each assignment must satisfy.',
  },
  job_shop: {
    scaleLabel: 'Workload Scale (N)',
    scaleUnit: 'scale units',
    scaleHelp: 'Controls how many parallel jobs are created across the machines.',
    densityLabel: 'Duration Variation',
    densityHelp: 'Controls spread in task lengths and machine contention.',
  },
  facility_location: {
    scaleLabel: 'Customer Areas Scale (N)',
    scaleUnit: 'areas',
    scaleHelp: 'Controls how many candidate stations and demand locations appear on the grid.',
    densityLabel: 'Cost vs. Distance Balance',
    densityHelp: 'Adjusts facility opening cost vs. customer travel distance trade-off.',
  },
};

const DEFAULT_PARAM_GUIDE: ProblemParamGuide = {
  scaleLabel: 'Problem Size (N)',
  scaleUnit: 'elements',
  scaleHelp: 'Controls how many items, nodes, or steps the generated puzzle contains.',
  densityLabel: 'Difficulty / Density',
  densityHelp: 'Controls how tightly constrained or interconnected the puzzle is.',
};

export const LaboratoryView: React.FC = () => {
  const {
    problems,
    currentProblem,
    currentProblemId,
    setCurrentProblemId,
    labViewMode,
    setLabViewMode,
    currentInstance,
    currentSolution,
    activeAlgorithmId,
    bestObjective,
    setCurrentInstance,
    resetExperiment,
    showToast
  } = useApp();

  const activeAlgName =
    currentProblem?.compatible_algorithms.find(
      (a) => a.algorithm_id === activeAlgorithmId
    )?.name || activeAlgorithmId;

  // Generator parameters
  const [scaleN, setScaleN] = useState<number>(10);
  const [densityParam, setDensityParam] = useState<number>(0.35);
  const [randomSeed, setRandomSeed] = useState<number>(42);
  const [isGenerating, setIsGenerating] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<'generator' | 'logs'>('generator');

  const paramGuide =
    PROBLEM_GENERATOR_GUIDES[currentProblemId] || DEFAULT_PARAM_GUIDE;

  const generateWithParams = async (
    nVal: number,
    densityVal: number,
    seedVal: number,
    label?: string
  ) => {
    try {
      setIsGenerating(true);
      const res = await generateInstance(
        currentProblemId,
        {
          num_items: nVal,
          num_cities: nVal,
          num_vertices: nVal,
          universe_size: nVal,
          num_variables: nVal,
          num_jobs: Math.max(3, Math.floor(nVal / 2)),
          num_facilities: Math.max(3, Math.floor(nVal / 2)),
          num_customers: nVal,
          density: densityVal
        },
        seedVal
      );
      setCurrentInstance(res.instance);
      resetExperiment();
      showToast(
        label
          ? `Loaded "${label}" puzzle (N=${nVal}, Seed ${seedVal})`
          : `Created new practice puzzle (N=${nVal}, Seed ${seedVal})`
      );
    } catch (err: any) {
      showToast(`Generation error: ${err.message}`);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleGenerate = () => generateWithParams(scaleN, densityParam, randomSeed);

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
        <div className="bg-surface-50 border border-surface-200 rounded-3xl p-6 sm:p-8 text-right flex-shrink-0 space-y-1 max-w-xs">
          <div className="text-xs font-sans text-slate-500 uppercase tracking-wider font-semibold">
            Optimization Goal
          </div>
          <div className="font-serif text-4xl font-bold text-black">
            {currentProblem?.objective_type === 'maximize' ? 'Maximize' : 'Minimize'}
          </div>
          <div className="text-xs font-sans text-slate-500">
            {currentProblem?.objective_type === 'maximize'
              ? 'Aim for the highest possible score'
              : 'Aim for the lowest cost, distance, or count'}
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

      {/* Worked Step-by-Step Mathematical Derivation Sheet */}
      {currentProblem &&
        currentInstance &&
        currentSolution !== null &&
        currentSolution !== undefined && (
          <WorkedDerivationSheet
            problemId={currentProblemId}
            algorithmId={activeAlgorithmId}
            algorithmName={activeAlgName}
            instance={currentInstance}
            solution={currentSolution}
            objectiveValue={bestObjective}
            defaultOpen={false}
          />
        )}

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

        {/* Tab 1: Beginner-Friendly Puzzle Builder (Instance Generator) */}
        {activeTab === 'generator' && (
          <div className="p-8 sm:p-10 space-y-7">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
              <div className="space-y-1.5">
                <h3 className="font-serif text-3xl sm:text-4xl font-bold text-black">
                  Build Your Own Practice Puzzle
                </h3>
                <p className="text-sm sm:text-base font-sans text-slate-600">
                  Not sure where to start? Pick a 1-click preset size below, or customize how large and challenging the puzzle should be.
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 text-xs font-sans font-semibold text-blue bg-blue-50 px-3.5 py-1.5 rounded-full border border-blue-100 self-start md:self-auto">
                <Sparkles className="w-3.5 h-3.5" />
                <span>Customized for {currentProblem?.name || 'Active Problem'}</span>
              </span>
            </div>

            {/* 1-Click Beginner Presets */}
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="text-xs font-sans font-semibold uppercase tracking-wider text-slate-500 mr-1">
                Quick Presets:
              </span>
              <button
                type="button"
                disabled={isGenerating}
                onClick={() => {
                  setScaleN(5);
                  setDensityParam(0.45);
                  setRandomSeed(11);
                  generateWithParams(5, 0.45, 11, 'Easy Starter');
                }}
                className="px-4 py-2 rounded-full bg-blue-50 hover:bg-blue-100 border border-blue-200 text-xs sm:text-sm font-sans font-semibold text-blue transition-colors"
              >
                Easy Starter (N=5 — Great for Learning)
              </button>
              <button
                type="button"
                disabled={isGenerating}
                onClick={() => {
                  setScaleN(10);
                  setDensityParam(0.35);
                  setRandomSeed(42);
                  generateWithParams(10, 0.35, 42, 'Medium Practice');
                }}
                className="px-4 py-2 rounded-full bg-surface-100 hover:bg-surface-200 border border-surface-200 text-xs sm:text-sm font-sans font-medium text-black transition-colors"
              >
                Medium Practice (N=10)
              </button>
              <button
                type="button"
                disabled={isGenerating}
                onClick={() => {
                  setScaleN(18);
                  setDensityParam(0.6);
                  setRandomSeed(99);
                  generateWithParams(18, 0.6, 99, 'Speed Challenge');
                }}
                className="px-4 py-2 rounded-full bg-surface-100 hover:bg-surface-200 border border-surface-200 text-xs sm:text-sm font-sans font-medium text-black transition-colors"
              >
                Challenge Test (N=18)
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-3 p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex justify-between items-baseline gap-2 text-base font-sans">
                    <span className="font-semibold text-black">{paramGuide.scaleLabel}:</span>
                    <span className="font-bold text-blue font-mono text-lg">
                      {scaleN} {paramGuide.scaleUnit}
                    </span>
                  </div>
                  <p className="text-xs font-sans text-slate-600 leading-relaxed">
                    {paramGuide.scaleHelp}
                  </p>
                </div>
                <div className="space-y-1 pt-2">
                  <input
                    type="range"
                    min={4}
                    max={50}
                    value={scaleN}
                    onChange={(e) => setScaleN(Number(e.target.value))}
                    className="w-full h-2.5 bg-surface-200 rounded-lg appearance-none cursor-pointer accent-blue"
                  />
                  <div className="flex justify-between text-[11px] font-sans text-slate-400">
                    <span>4 (Simple)</span>
                    <span>50 (Large)</span>
                  </div>
                </div>
              </div>

              <div className="space-y-3 p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex justify-between items-baseline gap-2 text-base font-sans">
                    <span className="font-semibold text-black">{paramGuide.densityLabel}:</span>
                    <span className="font-bold text-blue font-mono text-lg">
                      {Math.round(densityParam * 100)}%
                    </span>
                  </div>
                  <p className="text-xs font-sans text-slate-600 leading-relaxed">
                    {paramGuide.densityHelp}
                  </p>
                </div>
                <div className="space-y-1 pt-2">
                  <input
                    type="range"
                    min={0.1}
                    max={0.9}
                    step={0.05}
                    value={densityParam}
                    onChange={(e) => setDensityParam(Number(e.target.value))}
                    className="w-full h-2.5 bg-surface-200 rounded-lg appearance-none cursor-pointer accent-blue"
                  />
                  <div className="flex justify-between text-[11px] font-sans text-slate-400">
                    <span>10% (Light)</span>
                    <span>90% (Dense)</span>
                  </div>
                </div>
              </div>

              <div className="space-y-3 p-6 rounded-2xl bg-surface-50 border border-surface-200 flex flex-col justify-between">
                <div className="space-y-2">
                  <div className="flex justify-between items-center gap-2">
                    <span className="text-base font-sans font-semibold text-black">
                      Pattern Code (Seed):
                    </span>
                    <button
                      type="button"
                      onClick={() => setRandomSeed(Math.floor(Math.random() * 900) + 1)}
                      className="text-xs font-sans font-semibold text-blue hover:underline"
                    >
                      Pick Random #
                    </button>
                  </div>
                  <p className="text-xs font-sans text-slate-600 leading-relaxed">
                    Using the same number builds the exact same puzzle layout every time — great for comparing two algorithms fairly.
                  </p>
                </div>
                <input
                  type="number"
                  value={randomSeed}
                  onChange={(e) => setRandomSeed(Number(e.target.value))}
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-surface-200 text-base font-mono text-black focus:outline-none focus:ring-2 focus:ring-blue/20"
                />
              </div>
            </div>

            <div className="pt-1 flex flex-wrap items-center gap-4">
              <button
                onClick={handleGenerate}
                disabled={isGenerating}
                className="px-8 py-3.5 rounded-full bg-black hover:bg-slate-800 text-white font-sans text-base font-medium transition-all flex items-center space-x-2.5 shadow-clean"
              >
                <Dices className="w-5 h-5 text-white" />
                <span>{isGenerating ? 'Creating Puzzle...' : 'Create New Practice Puzzle'}</span>
              </button>
              <span className="text-xs sm:text-sm font-sans text-slate-500">
                Updates the 3D/2D visualization above — then click <strong>Run</strong> to watch the algorithm solve it.
              </span>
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
