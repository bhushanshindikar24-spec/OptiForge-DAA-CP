import React, { useRef, useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { AlertCircle, CheckCircle2, Box } from 'lucide-react';
import * as THREE from 'three';

const PALETTE = [
  "#2563EB", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899",
  "#06B6D4", "#E11D48", "#84CC16", "#64748B", "#F97316"
];

export const GraphColoringVisualizer: React.FC = () => {
  const { currentInstance, currentSolution, stateData } = useApp();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const threeRef = useRef<HTMLDivElement>(null);
  const [view3D, setView3D] = useState(false);

  const vertices = currentInstance?.vertices || [];
  const edges = currentInstance?.edges || [];
  const colors = currentSolution || stateData?.colors || {};

  // Check conflicts
  const conflicts: [number, number][] = [];
  edges.forEach(([u, v]: [number, number]) => {
    if (colors[u] !== undefined && colors[v] !== undefined && colors[u] === colors[v] && colors[u] !== -1) {
      conflicts.push([u, v]);
    }
  });

  const uniqueColors = Array.from(new Set(Object.values(colors).filter((c: any) => c !== -1 && c !== undefined)));
  const isProperColoring = conflicts.length === 0 && Object.keys(colors).length === vertices.length && vertices.length > 0;

  // 2D Canvas
  useEffect(() => {
    if (view3D) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Map vertex id -> object
    const vMap: Record<number, any> = {};
    vertices.forEach((v: any) => { vMap[v.id] = v; });

    // Draw edges
    edges.forEach(([u, v]: [number, number]) => {
      const p1 = vMap[u];
      const p2 = vMap[v];
      if (!p1 || !p2) return;

      const isConflicted = conflicts.some(([cu, cv]) => (cu === u && cv === v) || (cu === v && cv === u));

      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      if (isConflicted) {
        ctx.strokeStyle = '#EF4444';
        ctx.lineWidth = 3;
      } else {
        ctx.strokeStyle = '#E5E7EB';
        ctx.lineWidth = 1.5;
      }
      ctx.stroke();
    });

    // Draw vertices
    vertices.forEach((v: any) => {
      const colorIdx = colors[v.id];
      const hasColor = colorIdx !== undefined && colorIdx !== -1;
      const fill = hasColor ? PALETTE[colorIdx % PALETTE.length] : '#FFFFFF';

      ctx.beginPath();
      ctx.arc(v.x, v.y, 14, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();

      ctx.strokeStyle = hasColor ? '#FFFFFF' : '#D1D5DB';
      ctx.lineWidth = 2.5;
      ctx.stroke();

      // Vertex label
      ctx.fillStyle = hasColor ? '#FFFFFF' : '#0A0A0A';
      ctx.font = 'bold 11px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(v.id), v.x, v.y);
    });
  }, [vertices, edges, colors, conflicts, view3D]);

  // 3D Three.js
  useEffect(() => {
    if (!view3D || !threeRef.current) return;
    const mount = threeRef.current;
    const width = mount.clientWidth || 540;
    const height = 360;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf9fafb);

    const camera = new THREE.PerspectiveCamera(45, width / height, 1, 1000);
    camera.position.set(0, 0, 360);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    const group = new THREE.Group();
    const cx = 250;
    const cy = 175;

    const vMap: Record<number, any> = {};
    vertices.forEach((v: any) => { vMap[v.id] = v; });

    // 3D edges
    edges.forEach(([u, v]: [number, number]) => {
      const p1 = vMap[u];
      const p2 = vMap[v];
      if (!p1 || !p2) return;
      const pts = [
        new THREE.Vector3(p1.x - cx, -(p1.y - cy), 0),
        new THREE.Vector3(p2.x - cx, -(p2.y - cy), 0)
      ];
      const geo = new THREE.BufferGeometry().setFromPoints(pts);
      const isConflicted = conflicts.some(([cu, cv]) => (cu === u && cv === v) || (cu === v && cv === u));
      const mat = new THREE.LineBasicMaterial({ color: isConflicted ? 0xef4444 : 0xd1d5db, linewidth: 2 });
      group.add(new THREE.Line(geo, mat));
    });

    // 3D vertices
    vertices.forEach((v: any) => {
      const colorIdx = colors[v.id];
      const hasColor = colorIdx !== undefined && colorIdx !== -1;
      const hex = hasColor ? parseInt(PALETTE[colorIdx % PALETTE.length].slice(1), 16) : 0xffffff;
      const geo = new THREE.SphereGeometry(10, 16, 16);
      const mat = new THREE.MeshBasicMaterial({ color: hex });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(v.x - cx, -(v.y - cy), 0);
      group.add(mesh);
    });

    scene.add(group);

    let frameId: number;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      group.rotation.y += 0.005;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      renderer.dispose();
      if (mount) mount.innerHTML = '';
    };
  }, [view3D, vertices, edges, colors, conflicts]);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center text-base font-sans">
        <div className="flex items-center space-x-4">
          <span className="text-black font-medium">
            Colors Used: <strong className="text-blue font-bold text-lg">{uniqueColors.length}</strong>
          </span>
          {conflicts.length > 0 ? (
            <span className="flex items-center space-x-2 text-black bg-surface-100 px-4 py-1.5 rounded-full border border-surface-200 text-sm font-medium">
              <AlertCircle className="w-4 h-4 text-black" />
              <span>{conflicts.length} Conflict Edge(s)</span>
            </span>
          ) : isProperColoring ? (
            <span className="flex items-center space-x-2 text-black bg-surface-50 px-4 py-1.5 rounded-full border border-surface-200 text-sm font-medium">
              <CheckCircle2 className="w-4 h-4 text-blue" />
              <span>Valid Coloring</span>
            </span>
          ) : null}
        </div>

        <button
          onClick={() => setView3D(!view3D)}
          className="flex items-center space-x-2 px-5 py-2 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-base font-sans font-medium border border-surface-200 transition-all"
        >
          <Box className="w-4 h-4 text-blue" />
          <span>{view3D ? '2D View' : '3D View'}</span>
        </button>
      </div>

      <div className="rounded-3xl border border-surface-200 bg-white overflow-hidden shadow-inner flex justify-center p-2">
        {view3D ? (
          <div ref={threeRef} className="w-full h-[360px]" />
        ) : (
          <canvas
            ref={canvasRef}
            width={540}
            height={360}
            className="w-full max-w-[540px] h-[360px]"
          />
        )}
      </div>

      <div className="flex items-center space-x-2 overflow-x-auto py-1">
        <span className="text-xs font-sans text-slate-500">Color Palette:</span>
        {PALETTE.map((hex, i) => (
          <div
            key={i}
            className="w-5 h-5 rounded-full border border-white shadow-sm flex items-center justify-center text-[10px] text-white font-bold"
            style={{ backgroundColor: hex }}
          >
            {i}
          </div>
        ))}
      </div>
    </div>
  );
};
