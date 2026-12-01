import React, { useRef, useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { Building2, DollarSign, Box } from 'lucide-react';
import * as THREE from 'three';

export const FacilityLocationVisualizer: React.FC = () => {
  const { currentInstance, currentSolution, setCurrentSolution } = useApp();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const threeRef = useRef<HTMLDivElement>(null);
  const [view3D, setView3D] = useState(false);

  const facilities = currentInstance?.facilities || [];
  const customers = currentInstance?.customers || [];
  const openFacilities = new Set<number>(currentSolution || [0]);

  // Compute cost breakdown and customer connections
  let openingCost = 0;
  let serviceCost = 0;
  const assignments: Record<number, number> = {};

  openFacilities.forEach((fIdx) => {
    if (facilities[fIdx]) {
      openingCost += Number(facilities[fIdx].opening_cost || 0);
    }
  });

  customers.forEach((c: any) => {
    let bestDist = Infinity;
    let bestFac = -1;
    openFacilities.forEach((fIdx) => {
      const f = facilities[fIdx];
      if (f) {
        const d = Math.hypot(c.x - f.x, c.y - f.y);
        if (d < bestDist) {
          bestDist = d;
          bestFac = fIdx;
        }
      }
    });
    if (bestFac !== -1) {
      serviceCost += bestDist;
      assignments[c.id] = bestFac;
    }
  });

  const totalCost = openingCost + serviceCost;

  // Toggle facility manually
  const toggleFacility = (fIdx: number) => {
    const next = new Set(openFacilities);
    if (next.has(fIdx)) {
      if (next.size > 1) next.delete(fIdx);
    } else {
      next.add(fIdx);
    }
    setCurrentSolution(Array.from(next));
  };

  // 2D Canvas
  useEffect(() => {
    if (view3D) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Subtle grid
    ctx.strokeStyle = '#F3F4F6';
    ctx.lineWidth = 1;
    for (let x = 0; x < canvas.width; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, canvas.height);
      ctx.stroke();
    }
    for (let y = 0; y < canvas.height; y += 40) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(canvas.width, y);
      ctx.stroke();
    }

    // Draw connection lines from customers to open facilities
    customers.forEach((c: any) => {
      const assignedFacIdx = assignments[c.id];
      if (assignedFacIdx !== undefined) {
        const f = facilities[assignedFacIdx];
        if (f) {
          ctx.beginPath();
          ctx.moveTo(c.x, c.y);
          ctx.lineTo(f.x, f.y);
          ctx.strokeStyle = '#DBEAFE';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        }
      }
    });

    // Draw customers
    customers.forEach((c: any) => {
      ctx.beginPath();
      ctx.arc(c.x, c.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = '#0A0A0A';
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 1.5;
      ctx.stroke();
    });

    // Draw facilities (squares)
    facilities.forEach((f: any, idx: number) => {
      const isOpen = openFacilities.has(idx);

      ctx.beginPath();
      ctx.rect(f.x - 10, f.y - 10, 20, 20);
      ctx.fillStyle = isOpen ? '#2563EB' : '#FFFFFF';
      ctx.fill();

      ctx.strokeStyle = isOpen ? '#2563EB' : '#D1D5DB';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Facility Label
      ctx.fillStyle = '#0A0A0A';
      ctx.font = '500 11px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`${f.name || `F${idx}`} ($${f.opening_cost})`, f.x, f.y + 20);
    });
  }, [facilities, customers, openFacilities, assignments, view3D]);

  // 3D Three.js
  useEffect(() => {
    if (!view3D || !threeRef.current) return;
    const mount = threeRef.current;
    const width = mount.clientWidth || 540;
    const height = 360;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf9fafb);

    const camera = new THREE.PerspectiveCamera(45, width / height, 1, 1000);
    camera.position.set(0, -180, 220);
    camera.lookAt(0, 0, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);

    const group = new THREE.Group();
    const cx = 250, cy = 175;

    // Facility 3D towers
    facilities.forEach((f: any, idx: number) => {
      const isOpen = openFacilities.has(idx);
      const geo = new THREE.CylinderGeometry(8, 8, isOpen ? 35 : 10, 6);
      const mat = new THREE.MeshBasicMaterial({ color: isOpen ? 0x2563eb : 0xd1d5db });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(f.x - cx, -(f.y - cy), (isOpen ? 35 : 10) / 2);
      mesh.rotation.x = Math.PI / 2;
      group.add(mesh);
    });

    // Customer dots
    customers.forEach((c: any) => {
      const geo = new THREE.SphereGeometry(4, 8, 8);
      const mat = new THREE.MeshBasicMaterial({ color: 0x0a0a0a });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(c.x - cx, -(c.y - cy), 4);
      group.add(mesh);

      const assignedIdx = assignments[c.id];
      if (assignedIdx !== undefined && facilities[assignedIdx]) {
        const f = facilities[assignedIdx];
        const lineGeo = new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(c.x - cx, -(c.y - cy), 4),
          new THREE.Vector3(f.x - cx, -(f.y - cy), 15)
        ]);
        const lineMat = new THREE.LineBasicMaterial({ color: 0x2563eb, transparent: true, opacity: 0.4 });
        group.add(new THREE.Line(lineGeo, lineMat));
      }
    });

    scene.add(group);

    let frameId: number;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      group.rotation.z += 0.003;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      renderer.dispose();
      if (mount) mount.innerHTML = '';
    };
  }, [view3D, facilities, customers, openFacilities, assignments]);

  return (
    <div className="space-y-6">
      {/* Cost Breakdown Meter */}
      <div className="p-6 rounded-2xl bg-surface-50 border border-surface-200 grid grid-cols-1 sm:grid-cols-3 gap-4 font-sans text-sm">
        <div className="flex items-center space-x-2.5">
          <DollarSign className="w-5 h-5 text-blue" />
          <span className="text-slate-600 font-medium">Total Cost:</span>
          <span className="text-black font-serif font-bold text-xl">${totalCost.toFixed(1)}</span>
        </div>
        <div>
          <span className="text-slate-600 font-medium">Opening Cost:</span>{' '}
          <span className="text-black font-mono font-bold">${openingCost.toFixed(1)}</span>
        </div>
        <div>
          <span className="text-slate-600 font-medium">Service Cost:</span>{' '}
          <span className="text-black font-mono font-bold">${serviceCost.toFixed(1)}</span>
        </div>
      </div>

      <div className="flex justify-between items-center text-sm font-sans">
        <span className="text-slate-500">Toggle facility buttons below to open/close facilities</span>
        <button
          onClick={() => setView3D(!view3D)}
          className="flex items-center space-x-2 px-4 py-1.5 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-xs font-sans font-medium border border-surface-200 transition-all"
        >
          <Box className="w-4 h-4 text-blue" />
          <span>{view3D ? '2D Map' : '3D Terrain'}</span>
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

      {/* Facility Toggles */}
      <div className="flex flex-wrap gap-2.5 text-sm font-sans">
        {facilities.map((f: any, idx: number) => {
          const isOpen = openFacilities.has(idx);
          return (
            <button
              key={f.id ?? idx}
              onClick={() => toggleFacility(idx)}
              className={`px-4 py-2 rounded-xl border flex items-center space-x-2.5 transition-all ${
                isOpen
                  ? 'bg-blue-50 border-blue text-blue font-semibold shadow-sm'
                  : 'bg-white border-surface-200 text-slate-700 hover:border-slate-300'
              }`}
            >
              <Building2 className="w-4 h-4" />
              <span>{f.name || `Facility ${idx}`} (${f.opening_cost})</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-surface-100 text-black font-mono">
                {isOpen ? 'OPEN' : 'CLOSED'}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
