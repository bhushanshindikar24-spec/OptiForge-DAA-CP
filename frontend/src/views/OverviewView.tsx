import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  ArrowRight,
  Box,
  CheckCircle2,
  Compass,
  Cpu,
  Globe2,
  Layers,
  Sparkles,
  Terminal,
  Zap,
} from 'lucide-react';
import {
  ModelSceneCanvas,
  PROBLEM_PLAIN_DESCRIPTIONS,
  RenderMode,
} from '../components/ModelSceneCanvas';
import { Cube3DAccent } from '../components/Cube3DAccent';

interface HeroShowcaseItem {
  id: string;
  label: string;
  algorithm: string;
  badge: string;
}

const HERO_SHOWCASE_ITEMS: HeroShowcaseItem[] = [
  { id: 'tsp', label: 'TSP Route', algorithm: '2-Opt / Held-Karp DP', badge: 'Shortest Loop' },
  { id: 'knapsack', label: '0/1 Knapsack', algorithm: 'Dynamic Programming', badge: 'Max Value' },
  { id: 'graph_coloring', label: 'Graph Coloring', algorithm: 'Welsh-Powell / Backtrack', badge: 'Zero Conflicts' },
  { id: 'job_shop', label: 'Job-Shop', algorithm: 'Critical Operation Swap', badge: 'Min Makespan' },
];

interface PromptPreviewItem {
  title: string;
  prompt: string;
  family: string;
  solver: string;
}

const SAMPLE_AI_PROMPTS: PromptPreviewItem[] = [
  {
    title: 'Hospital Budget',
    prompt: '"Pick diagnostic devices within a 50L budget to maximize patient impact."',
    family: '0/1 Knapsack',
    solver: 'Dynamic Programming (Exact)',
  },
  {
    title: 'Delivery Van',
    prompt: '"Visit 6 warehouses across the city and return using shortest total road distance."',
    family: 'TSP Routing',
    solver: 'Held-Karp / 2-Opt',
  },
  {
    title: 'Exam Timetable',
    prompt: '"Schedule 8 exams with student clashes using the fewest time slots possible."',
    family: 'Graph Coloring',
    solver: 'Backtracking + Forward Check',
  },
];

export const OverviewView: React.FC = () => {
  const { setActiveView, setLabViewMode } = useApp();
  const [heroProblemId, setHeroProblemId] = useState<string>('tsp');
  const [heroRenderMode, setHeroRenderMode] = useState<RenderMode>('3d');
  const [selectedPromptIdx, setSelectedPromptIdx] = useState<number>(0);

  const activeShowcase =
    HERO_SHOWCASE_ITEMS.find((item) => item.id === heroProblemId) || HERO_SHOWCASE_ITEMS[0];
  const activeSample = SAMPLE_AI_PROMPTS[selectedPromptIdx];

  const handleLaunchLab = () => {
    setLabViewMode('gallery');
    setActiveView('laboratory');
  };

  return (
    <div className="space-y-12 animate-in fade-in duration-300">
      {/* 1. Interactive Split Hero (Intro + Live 3D Optimization Showcase) */}
      <section className="relative overflow-hidden hero-grid-bg rounded-3xl border border-surface-200 p-7 sm:p-10 lg:p-12 shadow-clean">
        {/* Soft Ambient Gradient Halo */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-blue/10 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-1/3 w-80 h-80 rounded-full bg-blue-100/70 blur-3xl"
        />

        <div className="relative z-10 grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
          {/* Left Column: Project Introduction & Workflow */}
          <div className="lg:col-span-7 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="inline-flex items-center space-x-2.5 px-4 py-1.5 rounded-full bg-blue-50/90 backdrop-blur-sm border border-blue-100 shadow-sm text-xs sm:text-sm font-sans text-blue font-medium">
                <span className="w-2 h-2 rounded-full bg-blue animate-pulse" />
                <span>OptiForge • Visual DAA Optimization Workbench</span>
              </div>
              <Cube3DAccent size={30} label="3D Visual Engine" />
            </div>

            <h1 className="font-serif text-5xl sm:text-6xl lg:text-7xl font-bold tracking-tight leading-[1.02] text-black">
              Algorithmic{' '}
              <span className="gradient-accent-text">Optimization</span>
              <span className="text-blue">.</span>
            </h1>

            <p className="text-base sm:text-lg text-slate-600 font-sans font-light leading-relaxed max-w-2xl">
              OptiForge turns complex NP-Hard scheduling, routing, packing, and graph problems into interactive visual solutions. Describe scenarios in plain language with local <strong className="font-medium text-black">Qwen3 AI</strong> or experiment step-by-step across <strong className="font-medium text-black">10 classic optimization models</strong> in 3D &amp; 2D.
            </p>

            {/* Compact Interactive 3-Step Pipeline Pills */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
              <div className="rounded-2xl bg-white/85 backdrop-blur-sm border border-surface-200 p-3.5 shadow-sm hover:border-blue/40 transition-colors">
                <div className="flex items-center gap-1.5 text-[11px] font-mono font-bold text-blue uppercase tracking-wider">
                  <Terminal className="w-3.5 h-3.5" />
                  <span>01 · Input</span>
                </div>
                <div className="text-xs font-sans text-slate-700 mt-1 leading-snug">
                  Plain text prompt or pick from 10 DAA models
                </div>
              </div>

              <div className="rounded-2xl bg-white/85 backdrop-blur-sm border border-surface-200 p-3.5 shadow-sm hover:border-blue/40 transition-colors">
                <div className="flex items-center gap-1.5 text-[11px] font-mono font-bold text-blue uppercase tracking-wider">
                  <Zap className="w-3.5 h-3.5" />
                  <span>02 · Select &amp; Solve</span>
                </div>
                <div className="text-xs font-sans text-slate-700 mt-1 leading-snug">
                  Random Forest + verified Python algorithms
                </div>
              </div>

              <div className="rounded-2xl bg-white/85 backdrop-blur-sm border border-surface-200 p-3.5 shadow-sm hover:border-blue/40 transition-colors">
                <div className="flex items-center gap-1.5 text-[11px] font-mono font-bold text-blue uppercase tracking-wider">
                  <Globe2 className="w-3.5 h-3.5" />
                  <span>03 · Explain</span>
                </div>
                <div className="text-xs font-sans text-slate-700 mt-1 leading-snug">
                  Interactive 3D/2D views + 4 languages &amp; report
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Live Interactive 3D Showcase Window */}
          <div className="lg:col-span-5">
            <div className="bg-white/95 backdrop-blur-md rounded-3xl border border-surface-200 p-4 sm:p-5 shadow-clean-hover space-y-3.5">
              {/* Showcase Window Header & 3D/2D Toggle */}
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 min-w-0">
                  <div className="flex items-center gap-1">
                    <span className="w-2.5 h-2.5 rounded-full bg-surface-300" />
                    <span className="w-2.5 h-2.5 rounded-full bg-surface-300" />
                    <span className="w-2.5 h-2.5 rounded-full bg-blue" />
                  </div>
                  <span className="text-xs font-mono font-semibold text-slate-700 truncate">
                    Live Model Preview
                  </span>
                </div>

                <div className="inline-flex items-center rounded-full bg-surface-100 p-0.5 border border-surface-200">
                  <button
                    type="button"
                    onClick={() => setHeroRenderMode('3d')}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-sans font-semibold transition-all flex items-center gap-1 ${
                      heroRenderMode === '3d'
                        ? 'bg-black text-white shadow-sm'
                        : 'text-slate-600 hover:text-black'
                    }`}
                  >
                    <Box className="w-3 h-3" />
                    <span>3D</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setHeroRenderMode('2d')}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-sans font-semibold transition-all flex items-center gap-1 ${
                      heroRenderMode === '2d'
                        ? 'bg-blue text-white shadow-sm'
                        : 'text-slate-600 hover:text-black'
                    }`}
                  >
                    <Layers className="w-3 h-3" />
                    <span>2D</span>
                  </button>
                </div>
              </div>

              {/* Switchable Problem Model Chips */}
              <div className="flex flex-wrap gap-1.5">
                {HERO_SHOWCASE_ITEMS.map((item) => {
                  const active = item.id === heroProblemId;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => setHeroProblemId(item.id)}
                      className={`px-3 py-1 rounded-full text-xs font-sans font-medium transition-all ${
                        active
                          ? 'bg-blue text-white shadow-sm'
                          : 'bg-surface-100 text-slate-600 hover:bg-surface-200 hover:text-black'
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>

              {/* Interactive Canvas Stage */}
              <div className="relative rounded-2xl overflow-hidden border border-surface-200 bg-surface-50/80">
                <ModelSceneCanvas
                  problemId={heroProblemId}
                  mode={heroRenderMode}
                  height={220}
                  compact
                  interactiveDrag={heroRenderMode === '3d'}
                />
                <div className="pointer-events-none absolute top-2.5 left-2.5 rounded-full bg-white/90 backdrop-blur-sm border border-surface-200 px-2.5 py-0.5 text-[10px] font-mono font-semibold text-blue shadow-sm">
                  {activeShowcase.badge}
                </div>
                <div className="pointer-events-none absolute bottom-2.5 right-2.5 rounded-full bg-white/90 backdrop-blur-sm border border-surface-200 px-2.5 py-0.5 text-[10px] font-sans font-medium text-slate-600 shadow-sm">
                  {heroRenderMode === '3d' ? 'Drag to rotate 3D' : '2D Diagram'}
                </div>
              </div>

              {/* Live Model Intuition Footer */}
              <div className="rounded-2xl bg-surface-50 border border-surface-200 px-3.5 py-2.5 space-y-0.5">
                <div className="flex items-center justify-between text-[11px] font-mono text-slate-500">
                  <span>Solver: <strong className="text-black">{activeShowcase.algorithm}</strong></span>
                  <span className="text-blue font-semibold">Verified</span>
                </div>
                <p className="text-xs font-sans text-slate-600 leading-snug">
                  {PROBLEM_PLAIN_DESCRIPTIONS[heroProblemId]}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Choose Workspace: Interactive Bento Split Cards */}
      <section className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
          <div>
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-blue">
              Select Your Mode
            </span>
            <h2 className="font-serif text-3xl sm:text-4xl font-bold text-black mt-0.5">
              Choose How You Want to Start
            </h2>
            <p className="text-sm sm:text-base font-sans text-slate-500 font-light mt-1">
              Use natural-language AI solving for real-world scenarios or open all 10 visual DAA models in the Laboratory.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Option A: General Problem Solver */}
          <div
            data-testid="workspace-card-general-solver"
            className="group relative bg-white rounded-3xl border-2 border-blue/25 hover:border-blue p-7 sm:p-8 shadow-clean hover:shadow-clean-blue transition-all flex flex-col justify-between space-y-6"
          >
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-3">
                <div className="w-11 h-11 rounded-2xl bg-blue text-white flex items-center justify-center shadow-clean-blue">
                  <Sparkles className="w-5 h-5" />
                </div>
                <span className="text-xs font-sans font-semibold text-blue bg-blue-50 px-3.5 py-1.5 rounded-full border border-blue-100">
                  Plain Text + Local Qwen3 AI
                </span>
              </div>

              <div>
                <h3 className="font-serif text-3xl font-bold text-black group-hover:text-blue transition-colors">
                  General Problem Solver
                </h3>
                <p className="text-sm sm:text-base font-sans text-slate-600 leading-relaxed mt-2">
                  Describe any real-world budget, routing, scheduling, or packing scenario in plain English. Qwen3 structures the math, picks the best solver, and explains decisions clearly.
                </p>
              </div>

              {/* Interactive Sample Prompt Peek */}
              <div className="rounded-2xl bg-surface-50 border border-surface-200 p-4 space-y-2.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-mono uppercase tracking-wider text-slate-400 mr-1">
                    Examples:
                  </span>
                  {SAMPLE_AI_PROMPTS.map((sample, idx) => (
                    <button
                      key={sample.title}
                      type="button"
                      onClick={() => setSelectedPromptIdx(idx)}
                      className={`px-2.5 py-1 rounded-full text-[11px] font-sans font-medium transition-all ${
                        idx === selectedPromptIdx
                          ? 'bg-blue text-white shadow-sm'
                          : 'bg-white border border-surface-200 text-slate-600 hover:text-black'
                      }`}
                    >
                      {sample.title}
                    </button>
                  ))}
                </div>
                <p className="text-xs font-sans italic text-slate-700 leading-relaxed">
                  {activeSample.prompt}
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono pt-1 border-t border-surface-200 text-slate-500">
                  <span>Model: <strong className="text-black">{activeSample.family}</strong></span>
                  <span className="text-blue font-semibold">{activeSample.solver}</span>
                </div>
              </div>

              <ul className="space-y-2 text-sm font-sans text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-blue flex-shrink-0" />
                  <span>Plain answers in English, Hindi, Marathi &amp; Hinglish</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-blue flex-shrink-0" />
                  <span>Full downloadable report (.txt / .json)</span>
                </li>
              </ul>
            </div>

            <div className="pt-4 border-t border-surface-100">
              <button
                type="button"
                onClick={() => setActiveView('general_solver')}
                className="w-full justify-center px-8 py-4 rounded-full bg-blue hover:bg-blue-700 text-white font-sans text-base font-semibold transition-all shadow-clean flex items-center space-x-2.5"
              >
                <Sparkles className="w-5 h-5 text-white" />
                <span>Open General Problem Solver</span>
                <ArrowRight className="w-4 h-4 text-white" />
              </button>
            </div>
          </div>

          {/* Option B: Optimization Laboratory */}
          <div
            data-testid="workspace-card-laboratory"
            className="group relative bg-white rounded-3xl border border-surface-200 hover:border-black p-7 sm:p-8 shadow-clean hover:shadow-clean-hover transition-all flex flex-col justify-between space-y-6"
          >
            <div className="space-y-4">
              <div className="flex items-center justify-between gap-3">
                <div className="w-11 h-11 rounded-2xl bg-black text-white flex items-center justify-center shadow-sm">
                  <Cpu className="w-5 h-5" />
                </div>
                <span className="text-xs font-sans font-semibold text-slate-700 bg-surface-100 px-3.5 py-1.5 rounded-full border border-surface-200">
                  Interactive 2D &amp; 3D Lab
                </span>
              </div>

              <div>
                <h3 className="font-serif text-3xl font-bold text-black">
                  Optimization Laboratory
                </h3>
                <p className="text-sm sm:text-base font-sans text-slate-600 leading-relaxed mt-2">
                  Browse all 10 classic algorithmic families in interactive 3D &amp; 2D, generate custom seeded instances, step through solver execution live, and inspect constraints.
                </p>
              </div>

              {/* Clean Model Pills Peek Inside Lab Card */}
              <div className="rounded-2xl bg-black text-white p-4 space-y-2.5">
                <div className="flex items-center justify-between text-[11px] font-mono text-slate-300">
                  <span className="flex items-center gap-1.5">
                    <Compass className="w-3.5 h-3.5 text-blue-100" />
                    <span>Inside Laboratory Directory</span>
                  </span>
                  <span className="text-blue-100 font-semibold">10 Interactive Models</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {[
                    '0/1 Knapsack',
                    'TSP',
                    'Graph Coloring',
                    'Bin Packing',
                    'Max Independent Set',
                    'Vertex Cover',
                    'Set Cover',
                    '3-SAT',
                    'Job-Shop',
                    'Facility Location',
                  ].map((label) => (
                    <span
                      key={label}
                      className="px-2.5 py-0.5 rounded-full text-[11px] font-sans bg-white/10 text-white border border-white/15"
                    >
                      {label}
                    </span>
                  ))}
                </div>
              </div>

              <ul className="space-y-2 text-sm font-sans text-slate-700">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-black flex-shrink-0" />
                  <span>Direct algorithm picker + live Run, Step &amp; Reset controls</span>
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-black flex-shrink-0" />
                  <span>Interactive 3D perspectives &amp; 2D blueprints per model</span>
                </li>
              </ul>
            </div>

            <div className="pt-4 border-t border-surface-100">
              <button
                type="button"
                onClick={handleLaunchLab}
                className="w-full justify-center px-8 py-4 rounded-full bg-black hover:bg-slate-800 text-white font-sans text-base font-semibold transition-all shadow-clean flex items-center space-x-2.5"
              >
                <span>Launch Laboratory</span>
                <ArrowRight className="w-4 h-4 text-white" />
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Architecture Highlight Strip */}
      <section className="rounded-3xl bg-white border border-surface-200 px-6 py-4 shadow-clean flex flex-wrap items-center justify-center gap-3 text-xs font-sans text-slate-600">
        {[
          'Exact DP & Branch-and-Bound',
          'Random Forest Algorithm Selector',
          'Local Qwen3-4B (llama.cpp)',
          '2D + Interactive 3D Visuals',
          'English · Hindi · Marathi · Hinglish',
        ].map((tag) => (
          <span
            key={tag}
            className="px-3.5 py-1.5 rounded-full bg-surface-50 border border-surface-200 font-medium text-slate-700"
          >
            {tag}
          </span>
        ))}
      </section>
    </div>
  );
};
