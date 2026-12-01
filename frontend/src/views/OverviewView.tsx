import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { ArrowRight, Box, Layers, Sparkles } from 'lucide-react';
import {
  ModelSceneCanvas,
  PROBLEM_PLAIN_DESCRIPTIONS,
  RenderMode,
} from '../components/ModelSceneCanvas';

export const OverviewView: React.FC = () => {
  const { problems, setCurrentProblemId, setActiveView } = useApp();
  const [globalMode, setGlobalMode] = useState<RenderMode>('3d');
  const [cardModes, setCardModes] = useState<Record<string, RenderMode>>({});

  const handleLaunchProblem = (pid: string) => {
    setCurrentProblemId(pid);
    setActiveView('laboratory');
  };

  const getCardMode = (pid: string): RenderMode => cardModes[pid] ?? globalMode;

  const handleGlobalMode = (mode: RenderMode) => {
    setGlobalMode(mode);
    setCardModes({});
  };

  const handleCardMode = (pid: string, mode: RenderMode) => {
    setCardModes((prev) => ({ ...prev, [pid]: mode }));
  };

  return (
    <div className="space-y-16 animate-in fade-in duration-300">
      {/* 1. Hero Section (Clean, Spacious Editorial Style in Times New Roman & Avenir Light) */}
      <section className="bg-white rounded-3xl border border-surface-200 p-10 sm:p-14 lg:p-20 shadow-clean">
        <div className="max-w-4xl space-y-8">
          <div className="inline-flex items-center space-x-2.5 px-4 py-1.5 rounded-full bg-blue-50 border border-blue-100 text-sm font-sans text-blue font-medium">
            <span className="w-2 h-2 rounded-full bg-blue" />
            <span>Algorithm Research & Optimization</span>
          </div>

          <h1 className="font-serif text-7xl sm:text-8xl lg:text-9xl font-bold text-black tracking-tight leading-[0.98]">
            Algorithmic Optimization<span className="text-blue">.</span>
          </h1>

          <p className="text-2xl sm:text-3xl text-slate-600 font-sans font-light leading-relaxed max-w-3xl">
            Adaptive optimization and algorithm benchmarking platform.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-4">
            <button
              onClick={() => setActiveView('general_solver')}
              className="px-10 py-4 rounded-full bg-blue hover:bg-blue-700 text-white font-sans text-lg font-medium transition-all shadow-clean flex items-center space-x-2.5"
            >
              <Sparkles className="w-5 h-5 text-white" />
              <span>General Problem Solver</span>
            </button>

            <button
              onClick={() => setActiveView('laboratory')}
              className="px-10 py-4 rounded-full bg-black hover:bg-slate-800 text-white font-sans text-lg font-medium transition-all shadow-clean flex items-center space-x-2.5"
            >
              <span>Launch Laboratory</span>
              <ArrowRight className="w-5 h-5 text-white" />
            </button>
          </div>
        </div>
      </section>

      {/* 2. 10 Problem Cards (Interactive 3D & 2D Previews + Large Typography) */}
      <section className="space-y-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-surface-200 pb-6">
          <div>
            <h2 className="font-serif text-5xl sm:text-6xl font-bold text-black">
              Problem Models
            </h2>
            <p className="text-base font-sans text-slate-500 font-light mt-2">
              Interactive 3D models &amp; 2D blueprints for all 10 optimization families — drag 3D scenes to inspect before opening the Lab.
            </p>
          </div>
          <div className="flex items-center gap-3 self-start md:self-auto">
            <div className="inline-flex items-center rounded-full bg-surface-100 p-1 border border-surface-200">
              <button
                type="button"
                onClick={() => handleGlobalMode('3d')}
                className={`px-3.5 py-1.5 rounded-full text-xs font-sans font-semibold transition-all flex items-center gap-1.5 ${
                  globalMode === '3d' && Object.keys(cardModes).length === 0
                    ? 'bg-black text-white shadow-sm'
                    : 'text-slate-600 hover:text-black'
                }`}
              >
                <Box className="w-3.5 h-3.5" />
                <span>All 3D</span>
              </button>
              <button
                type="button"
                onClick={() => handleGlobalMode('2d')}
                className={`px-3.5 py-1.5 rounded-full text-xs font-sans font-semibold transition-all flex items-center gap-1.5 ${
                  globalMode === '2d' && Object.keys(cardModes).length === 0
                    ? 'bg-blue text-white shadow-sm'
                    : 'text-slate-600 hover:text-black'
                }`}
              >
                <Layers className="w-3.5 h-3.5" />
                <span>All 2D</span>
              </button>
            </div>
            <span className="text-sm font-sans font-medium text-blue bg-blue-50 px-4 py-1.5 rounded-full border border-blue-100 whitespace-nowrap">
              10 Models
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {problems.map((p) => {
            const mode = getCardMode(p.problem_id);
            return (
              <div
                key={p.problem_id}
                data-testid={`model-card-${p.problem_id}`}
                className="bg-white rounded-3xl border border-surface-200 p-7 shadow-clean hover:shadow-clean-hover transition-all flex flex-col justify-between space-y-5 group"
              >
                <div className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-sans font-medium text-blue bg-blue-50 px-3 py-1 rounded-full border border-blue-100">
                        {p.category.split(' ')[0]}
                      </span>
                      <span className="text-xs font-sans text-slate-400 font-mono">
                        {p.complexity_class.split(' ')[0]}
                      </span>
                    </div>

                    <div className="inline-flex items-center rounded-full bg-surface-100 p-0.5 border border-surface-200">
                      <button
                        type="button"
                        onClick={() => handleCardMode(p.problem_id, '3d')}
                        aria-label={`${p.name} 3D View`}
                        className={`px-2.5 py-1 rounded-full text-[11px] font-sans font-semibold transition-all flex items-center gap-1 ${
                          mode === '3d'
                            ? 'bg-black text-white shadow-sm'
                            : 'text-slate-500 hover:text-black'
                        }`}
                      >
                        <Box className="w-3 h-3" />
                        <span>3D</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleCardMode(p.problem_id, '2d')}
                        aria-label={`${p.name} 2D View`}
                        className={`px-2.5 py-1 rounded-full text-[11px] font-sans font-semibold transition-all flex items-center gap-1 ${
                          mode === '2d'
                            ? 'bg-blue text-white shadow-sm'
                            : 'text-slate-500 hover:text-black'
                        }`}
                      >
                        <Layers className="w-3 h-3" />
                        <span>2D</span>
                      </button>
                    </div>
                  </div>

                  <div>
                    <h3 className="font-serif text-3xl font-bold text-black group-hover:text-blue transition-colors">
                      {p.name}
                    </h3>
                    <div className="text-sm font-sans text-slate-500 font-light mt-1.5">
                      {p.compatible_algorithms.length} Algorithms • {p.objective_type === 'maximize' ? 'Maximize' : 'Minimize'}
                    </div>
                    {PROBLEM_PLAIN_DESCRIPTIONS[p.problem_id] && (
                      <p className="text-xs font-sans text-slate-600 leading-relaxed mt-2">
                        {PROBLEM_PLAIN_DESCRIPTIONS[p.problem_id]}
                      </p>
                    )}
                  </div>

                  <div className="relative rounded-2xl overflow-hidden border border-surface-200 bg-surface-50/70">
                    <ModelSceneCanvas
                      problemId={p.problem_id}
                      mode={mode}
                      height={185}
                      compact
                      interactiveDrag={mode === '3d'}
                    />
                    <div className="pointer-events-none absolute bottom-2 right-2.5 flex items-center gap-1 rounded-full bg-white/90 backdrop-blur-sm border border-surface-200 px-2.5 py-0.5 text-[10px] font-sans font-medium text-slate-600 shadow-sm">
                      {mode === '3d' ? (
                        <>
                          <Box className="w-3 h-3 text-blue" />
                          <span>Interactive 3D</span>
                        </>
                      ) : (
                        <>
                          <Layers className="w-3 h-3 text-blue" />
                          <span>2D Diagram</span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-2 pt-1">
                    {p.compatible_algorithms.slice(0, 3).map((a) => (
                      <span
                        key={a.algorithm_id}
                        className="text-xs font-sans text-slate-700 bg-surface-100 px-3 py-1 rounded-full"
                      >
                        {a.name.split(' (')[0]}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="pt-4 border-t border-surface-100 flex items-center justify-end">
                  <button
                    onClick={() => handleLaunchProblem(p.problem_id)}
                    className="px-7 py-3 rounded-full bg-black hover:bg-blue text-white font-sans text-base font-medium transition-colors flex items-center space-x-2"
                  >
                    <span>Open Model</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
};
