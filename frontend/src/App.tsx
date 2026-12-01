import React, { useEffect } from 'react';
import { AppProvider, useApp } from './context/AppContext';
import { TopBar } from './components/TopBar';
import { OverviewView } from './views/OverviewView';
import { GeneralSolverView } from './views/GeneralSolverView';
import { LaboratoryView } from './views/LaboratoryView';
import { HistoryView } from './views/HistoryView';
import { ReportsView } from './views/ReportsView';
import { CheckCircle2 } from 'lucide-react';

const MainLayout: React.FC = () => {
  const {
    activeView,
    setActiveView,
    toastMessage,
    experimentStatus,
    runExperiment,
    pauseRun,
    resumeRun,
    stepRun,
    resetExperiment,
  } = useApp();

  // Global Keyboard Shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable)) {
        return;
      }

      switch (e.key) {
        case '0':
        case 'g':
        case 'G':
          setActiveView('general_solver');
          break;
        case '1':
          setActiveView('overview');
          break;
        case '2':
          setActiveView('laboratory');
          break;
        case '3':
          setActiveView('history');
          break;
        case '4':
          setActiveView('reports');
          break;
        case ' ':
          e.preventDefault();
          if (experimentStatus === 'RUNNING') {
            pauseRun();
          } else if (experimentStatus === 'PAUSED') {
            resumeRun();
          } else if (experimentStatus === 'IDLE' || experimentStatus === 'COMPLETED' || experimentStatus === 'CANCELLED') {
            runExperiment();
          }
          break;
        case 's':
        case 'S':
          if (experimentStatus === 'PAUSED' || experimentStatus === 'IDLE') {
            stepRun();
          }
          break;
        case 'r':
        case 'R':
          if (experimentStatus !== 'RUNNING') {
            resetExperiment();
          }
          break;
        default:
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [activeView, experimentStatus, runExperiment, pauseRun, resumeRun, stepRun, resetExperiment, setActiveView]);

  return (
    <div className="min-h-screen flex flex-col bg-[#F9FAFB] text-black font-sans selection:bg-blue selection:text-white">
      {/* Top Navigation Bar */}
      <TopBar />

      {/* Main Spacious Workspace Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 lg:px-8 py-10 sm:py-14">
        {activeView === 'overview' && <OverviewView />}
        {activeView === 'general_solver' && <GeneralSolverView />}
        {activeView === 'laboratory' && <LaboratoryView />}
        {activeView === 'history' && <HistoryView />}
        {activeView === 'reports' && <ReportsView />}

        {/* Floating Toast Notification */}
        {toastMessage && (
          <div className="fixed bottom-8 right-8 z-50 animate-in fade-in slide-in-from-bottom-2 duration-200">
            <div className="flex items-center space-x-3 px-6 py-4 rounded-2xl bg-white border border-surface-200 shadow-xl text-black text-base font-sans font-medium max-w-md">
              <CheckCircle2 className="w-6 h-6 text-blue flex-shrink-0" />
              <span className="flex-1 leading-snug">{toastMessage}</span>
            </div>
          </div>
        )}
      </main>

      {/* Clean Editorial Footer */}
      <footer className="border-t border-surface-200 bg-white py-10 mt-20">
        <div className="max-w-7xl mx-auto px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between text-base text-slate-500 gap-4">
          <div className="flex items-center space-x-2.5">
            <span className="font-serif font-bold text-black text-xl">OptiForge</span>
            <span className="w-1.5 h-1.5 rounded-full bg-blue inline-block" />
            <span className="font-sans font-light">Adaptive Optimization Platform</span>
          </div>
          <div className="text-sm font-sans text-slate-400">
            Design & Analysis of Algorithms Research
          </div>
        </div>
      </footer>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AppProvider>
      <MainLayout />
    </AppProvider>
  );
};

export default App;
