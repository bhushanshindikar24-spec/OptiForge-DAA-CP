import React from 'react';
import { useApp, ViewType } from '../context/AppContext';

export const TopBar: React.FC = () => {
  const {
    activeView,
    setActiveView,
  } = useApp();

  const navLinks: { id: ViewType; label: string }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'general_solver', label: 'General Solver' },
    { id: 'laboratory', label: 'Lab' },
    { id: 'history', label: 'History' },
    { id: 'reports', label: 'Reports' },
  ];

  return (
    <header className="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-surface-200">
      <div className="max-w-7xl mx-auto px-6 lg:px-8 h-22 flex items-center justify-between gap-6 py-4">
        {/* Brand Logo in Times New Roman / Clean Minimal */}
        <div
          className="flex items-center space-x-3.5 cursor-pointer select-none"
          onClick={() => setActiveView('overview')}
        >
          <div className="w-11 h-11 rounded-full bg-black flex items-center justify-center text-white font-serif text-2xl font-bold">
            O
          </div>
          <div className="flex items-center space-x-2">
            <span className="font-serif text-3xl font-bold tracking-tight text-black">
              OptiForge
            </span>
            <span className="w-2.5 h-2.5 rounded-full bg-blue inline-block" />
          </div>
        </div>

        {/* Clean Horizontal Navigation in Avenir Light */}
        <nav className="hidden md:flex items-center space-x-1 bg-surface-100 p-1.5 rounded-full border border-surface-200 overflow-x-auto">
          {navLinks.map((link) => {
            const isActive = activeView === link.id;
            return (
              <button
                key={link.id}
                onClick={() => setActiveView(link.id)}
                className={`px-4 py-2 rounded-full text-sm lg:text-base font-sans whitespace-nowrap transition-all ${
                  isActive
                    ? 'bg-white text-black font-medium shadow-clean'
                    : 'text-slate-600 hover:text-black hover:bg-white/50'
                }`}
              >
                {link.label}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Mobile Navigation */}
      <div className="md:hidden flex items-center space-x-1.5 overflow-x-auto px-4 py-2.5 border-t border-surface-200 bg-surface-50">
        {navLinks.map((link) => {
          const isActive = activeView === link.id;
          return (
            <button
              key={link.id}
              onClick={() => setActiveView(link.id)}
              className={`px-4 py-1.5 rounded-full whitespace-nowrap text-sm font-sans ${
                isActive ? 'bg-black text-white font-medium' : 'text-slate-600'
              }`}
            >
              {link.label}
            </button>
          );
        })}
      </div>
    </header>
  );
};
