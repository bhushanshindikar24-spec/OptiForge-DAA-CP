import React, { useRef, useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ShieldCheck, AlertCircle, Sparkles } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const MISVisualizer: React.FC = () => {
  const { currentInstance, currentSolution } = useApp();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [view3D, setView3D] = useState(false);

  const vertices = currentInstance?.vertices || [];
  const edges = currentInstance?.edges || [];
  const selected = new Set<number>(currentSolution || []);

  // Detect forbidden edges between selected vertices
  const forbiddenEdges: [number, number][] = [];
  edges.forEach(([u, v]: [number, number]) => {
    if (selected.has(u) && selected.has(v)) {
      forbiddenEdges.push([u, v]);
    }
  });

  const isFeasible = forbiddenEdges.length === 0;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const vMap: Record<number, any> = {};
    vertices.forEach((v: any) => { vMap[v.id] = v; });

    // Draw edges
    edges.forEach(([u, v]: [number, number]) => {
      const p1 = vMap[u];
      const p2 = vMap[v];
      if (!p1 || !p2) return;

      const isForbidden = forbiddenEdges.some(([fu, fv]) => (fu === u && fv === v) || (fu === v && fv === u));

      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      if (isForbidden) {
        ctx.strokeStyle = '#0A0A0A';
        ctx.lineWidth = 3;
        ctx.setLineDash([4, 4]);
      } else {
        ctx.strokeStyle = '#E5E7EB';
        ctx.lineWidth = 1.5;
        ctx.setLineDash([]);
      }
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // Draw vertices
    vertices.forEach((v: any) => {
      const inSet = selected.has(v.id);

      ctx.beginPath();
      ctx.arc(v.x, v.y, 16, 0, Math.PI * 2);
      ctx.fillStyle = inSet ? '#2563EB' : '#FFFFFF';
      ctx.fill();

      ctx.strokeStyle = inSet ? '#2563EB' : '#D1D5DB';
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = inSet ? '#FFFFFF' : '#0A0A0A';
      ctx.font = 'bold 12px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(v.label || `${v.id}`, v.x, v.y);
    });
  }, [vertices, edges, selected, forbiddenEdges, view3D]);

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Independent Set Size: ${selected.size} • ${vertices.length} Vertices`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="max_independent_set"
            mode="3d"
            instance={currentInstance}
            solution={currentSolution}
            height={380}
            compact={false}
          />
        </div>
      ) : (
        <div className="space-y-6">
      <div className="flex justify-between items-center text-sm font-sans">
        <div className="flex items-center space-x-2">
          <Sparkles className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Independent Set Size:</span>
          <span className="text-black font-serif font-bold text-lg">{selected.size}</span>
        </div>

        <div>
          {isFeasible ? (
            <span className="flex items-center space-x-2 text-black bg-surface-50 px-3.5 py-1.5 rounded-full border border-surface-200 font-medium">
              <ShieldCheck className="w-4 h-4 text-blue" />
              <span>Valid Independent Set</span>
            </span>
          ) : (
            <span className="flex items-center space-x-2 text-black bg-surface-100 px-3.5 py-1.5 rounded-full border border-surface-200 font-medium">
              <AlertCircle className="w-4 h-4 text-black" />
              <span>{forbiddenEdges.length} Adjacent Pair(s) In Conflict</span>
            </span>
          )}
        </div>
      </div>

      <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner flex justify-center p-2">
        <canvas
          ref={canvasRef}
          width={540}
          height={360}
          className="w-full max-w-[540px] h-[360px]"
        />
      </div>

      <div className="text-sm font-sans text-slate-500 bg-surface-50 p-4 rounded-2xl border border-surface-200 flex justify-between items-center">
        <span>Dual Theorem: Vertex subset S is an Independent Set ⟺ (V \ S) is a Vertex Cover.</span>
        <span className="text-black font-serif font-bold">Dual MVC Size = {vertices.length - selected.size}</span>
      </div>
        </div>
      )}
    </div>
  );
};
