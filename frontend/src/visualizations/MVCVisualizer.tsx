import React, { useRef, useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ShieldAlert, ShieldCheck, Layers } from 'lucide-react';
import { ModelSceneCanvas } from '../components/ModelSceneCanvas';
import { ViewModeToggle } from '../components/ViewModeToggle';

export const MVCVisualizer: React.FC = () => {
  const { currentInstance, currentSolution } = useApp();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [view3D, setView3D] = useState(false);

  const vertices = currentInstance?.vertices || [];
  const edges = currentInstance?.edges || [];
  const cover = new Set<number>(currentSolution || []);

  // Determine uncovered edges
  const uncoveredEdges: [number, number][] = edges.filter(
    ([u, v]: [number, number]) => !cover.has(u) && !cover.has(v)
  );

  const isFeasible = uncoveredEdges.length === 0 && edges.length > 0;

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

      const isUncovered = !cover.has(u) && !cover.has(v);

      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      if (isUncovered) {
        ctx.strokeStyle = '#0A0A0A';
        ctx.setLineDash([4, 4]);
        ctx.lineWidth = 2.5;
      } else {
        ctx.strokeStyle = '#E5E7EB';
        ctx.setLineDash([]);
        ctx.lineWidth = 1.5;
      }
      ctx.stroke();
      ctx.setLineDash([]);
    });

    // Draw vertices
    vertices.forEach((v: any) => {
      const inCover = cover.has(v.id);

      ctx.beginPath();
      ctx.arc(v.x, v.y, 16, 0, Math.PI * 2);
      ctx.fillStyle = inCover ? '#2563EB' : '#FFFFFF';
      ctx.fill();

      ctx.strokeStyle = inCover ? '#2563EB' : '#D1D5DB';
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = inCover ? '#FFFFFF' : '#0A0A0A';
      ctx.font = 'bold 12px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(v.label || `${v.id}`, v.x, v.y);
    });
  }, [vertices, edges, cover, uncoveredEdges, view3D]);

  return (
    <div className="space-y-6">
      <ViewModeToggle
        view3D={view3D}
        onChange={setView3D}
        subtitle={`Vertex Cover Size: ${cover.size} • ${edges.length} Edges`}
      />
      {view3D ? (
        <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner">
          <ModelSceneCanvas
            problemId="min_vertex_cover"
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
          <Layers className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Vertex Cover Size:</span>
          <span className="text-black font-serif font-bold text-lg">{cover.size}</span>
        </div>

        <div>
          {isFeasible ? (
            <span className="flex items-center space-x-2 text-black bg-surface-50 px-3.5 py-1.5 rounded-full border border-surface-200 font-medium">
              <ShieldCheck className="w-4 h-4 text-blue" />
              <span>All {edges.length} Edges Covered</span>
            </span>
          ) : (
            <span className="flex items-center space-x-2 text-black bg-surface-100 px-3.5 py-1.5 rounded-full border border-surface-200 font-medium">
              <ShieldAlert className="w-4 h-4 text-black" />
              <span>{uncoveredEdges.length} Uncovered Edge(s)</span>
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

      <div className="flex justify-between items-center text-sm font-sans text-slate-500 px-2">
        <span className="flex items-center space-x-1.5">
          <span className="w-3 h-3 rounded-full bg-blue inline-block" />
          <span>Cover Nodes</span>
        </span>
        <span className="flex items-center space-x-1.5">
          <span className="w-4 h-0.5 border-t-2 border-dashed border-black inline-block" />
          <span>Uncovered Edges</span>
        </span>
      </div>
        </div>
      )}
    </div>
  );
};
