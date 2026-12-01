import React from 'react';
import { Box, Layers } from 'lucide-react';

interface ViewModeToggleProps {
  view3D: boolean;
  onChange: (next3D: boolean) => void;
  subtitle?: string;
}

/**
 * Shared 2D / 3D switcher bar used across Lab visualizers so every problem
 * family offers both schematic 2D inspection and interactive 3D modeling.
 */
export const ViewModeToggle: React.FC<ViewModeToggleProps> = ({
  view3D,
  onChange,
  subtitle,
}) => (
  <div className="flex flex-wrap items-center justify-between gap-3">
    <div className="text-xs font-sans text-slate-500">
      {view3D
        ? 'Interactive 3D View — drag canvas to rotate perspective'
        : subtitle || '2D Blueprint View — switch to 3D for spatial model'}
    </div>
    <div className="inline-flex items-center rounded-full bg-surface-100 p-1 border border-surface-200">
      <button
        type="button"
        onClick={() => onChange(false)}
        className={`px-3.5 py-1.5 rounded-full text-xs font-sans font-semibold transition-all flex items-center gap-1.5 ${
          !view3D
            ? 'bg-blue text-white shadow-sm'
            : 'text-slate-600 hover:text-black'
        }`}
      >
        <Layers className="w-3.5 h-3.5" />
        <span>2D View</span>
      </button>
      <button
        type="button"
        onClick={() => onChange(true)}
        className={`px-3.5 py-1.5 rounded-full text-xs font-sans font-semibold transition-all flex items-center gap-1.5 ${
          view3D
            ? 'bg-black text-white shadow-sm'
            : 'text-slate-600 hover:text-black'
        }`}
      >
        <Box className="w-3.5 h-3.5" />
        <span>3D View</span>
      </button>
    </div>
  </div>
);
