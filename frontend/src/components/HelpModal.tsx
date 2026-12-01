import React from 'react';
import { X, Command, BookOpen, CheckCircle } from 'lucide-react';

interface HelpModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const HelpModal: React.FC<HelpModalProps> = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm p-4 animate-in fade-in">
      <div className="w-full max-w-2xl rounded-3xl bg-white border border-surface-200 shadow-2xl p-8 text-black relative">
        <button
          onClick={onClose}
          className="absolute top-6 right-6 p-2 rounded-full hover:bg-surface-100 text-slate-500 hover:text-black transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center space-x-4 mb-8">
          <div className="p-3.5 rounded-2xl bg-blue-50 text-blue border border-blue-100">
            <BookOpen className="w-7 h-7" />
          </div>
          <div>
            <h2 className="font-serif text-4xl font-bold text-black">OptiForge Guide</h2>
            <p className="text-lg text-slate-500 font-sans font-light">Architecture & Verification</p>
          </div>
        </div>

        <div className="space-y-8 max-h-[70vh] overflow-y-auto pr-2">
          {/* Key Principles */}
          <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 space-y-2">
            <div className="flex items-center space-x-2.5 text-black font-semibold text-base tracking-wider uppercase font-sans">
              <CheckCircle className="w-5 h-5 text-blue" />
              <span>Experimental Integrity</span>
            </div>
            <p className="text-base text-slate-600 font-sans font-light leading-relaxed">
              Every value, tour length, chromatic number, and runtime is computed directly by Python optimization algorithms. OptiForge strictly distinguishes proven global optimal solutions from heuristic approximations.
            </p>
          </div>

          {/* DAA Invariants & Definitions */}
          <div className="space-y-4">
            <h3 className="font-serif text-3xl font-bold text-black">
              Classification & Guarantees
            </h3>
            <ul className="space-y-3 text-base font-sans text-slate-600">
              <li className="flex items-start space-x-3">
                <span className="w-2 h-2 rounded-full bg-blue flex-shrink-0 mt-2.5" />
                <span><strong className="text-black font-semibold">Exact Algorithms:</strong> Dynamic Programming, Branch & Bound, Held-Karp, and DPLL prove global optimality.</span>
              </li>
              <li className="flex items-start space-x-3">
                <span className="w-2 h-2 rounded-full bg-slate-400 flex-shrink-0 mt-2.5" />
                <span><strong className="text-black font-semibold">Approximation Algorithms:</strong> Proven worst-case ratio alpha (FFD for Bin Packing, Maximal Matching for MVC).</span>
              </li>
              <li className="flex items-start space-x-3">
                <span className="w-2 h-2 rounded-full bg-slate-400 flex-shrink-0 mt-2.5" />
                <span><strong className="text-black font-semibold">Local Search & Heuristics:</strong> 2-Opt, Min-Conflicts, WalkSAT monotonically escape local extrema.</span>
              </li>
            </ul>
          </div>

          {/* Controls */}
          <div className="space-y-4">
            <h3 className="font-serif text-3xl font-bold text-black flex items-center space-x-2.5">
              <Command className="w-6 h-6 text-blue" />
              <span>Controls</span>
            </h3>
            <div className="grid grid-cols-2 gap-4 text-base font-sans">
              <div className="p-4 rounded-xl bg-surface-50 border border-surface-200 flex justify-between items-center">
                <span className="text-slate-700">Run / Pause</span>
                <kbd className="px-3 py-1.5 rounded-lg bg-white border border-surface-200 text-black font-mono text-sm">Run</kbd>
              </div>
              <div className="p-4 rounded-xl bg-surface-50 border border-surface-200 flex justify-between items-center">
                <span className="text-slate-700">Step Forward</span>
                <kbd className="px-3 py-1.5 rounded-lg bg-white border border-surface-200 text-black font-mono text-sm">Step</kbd>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t border-surface-200 flex justify-end">
          <button
            onClick={onClose}
            className="px-8 py-3 rounded-full bg-black hover:bg-slate-800 text-white font-sans font-medium text-base transition-colors"
          >
            Close Guide
          </button>
        </div>
      </div>
    </div>
  );
};
