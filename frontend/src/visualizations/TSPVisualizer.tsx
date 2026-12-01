import React, { useRef, useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { Box, Navigation } from 'lucide-react';
import * as THREE from 'three';

export const TSPVisualizer: React.FC = () => {
  const { currentInstance, setCurrentInstance, currentSolution } = useApp();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const threeMountRef = useRef<HTMLDivElement>(null);
  const [view3D, setView3D] = useState<boolean>(false);

  const cities = currentInstance?.cities || [];
  const startCity = currentInstance?.start_city || 0;
  const tour = currentSolution || (cities.length > 0 ? Array.from({ length: cities.length }, (_, i) => i) : []);

  // 2D Canvas rendering
  useEffect(() => {
    if (view3D) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Subtle grid lines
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

    // Draw tour edges in single unified blue
    if (tour.length > 1 && cities.length > 1) {
      ctx.beginPath();
      ctx.strokeStyle = '#2563EB';
      ctx.lineWidth = 2.5;

      const firstCity = cities[tour[0]];
      if (firstCity) {
        ctx.moveTo(firstCity.x, firstCity.y);
        for (let i = 1; i < tour.length; i++) {
          const c = cities[tour[i]];
          if (c) ctx.lineTo(c.x, c.y);
        }
        if (tour.length === cities.length) {
          ctx.lineTo(firstCity.x, firstCity.y);
        }
      }
      ctx.stroke();
    }

    // Draw cities
    cities.forEach((c: any, idx: number) => {
      const isStart = idx === startCity;
      ctx.beginPath();
      ctx.arc(c.x, c.y, isStart ? 8 : 6, 0, Math.PI * 2);
      ctx.fillStyle = isStart ? '#2563EB' : '#0A0A0A';
      ctx.fill();

      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 2;
      ctx.stroke();

      // City Label
      ctx.fillStyle = '#0A0A0A';
      ctx.font = '500 12px "Avenir Light", Avenir, sans-serif';
      ctx.fillText(c.name || `City ${c.id ?? idx}`, c.x + 10, c.y + 4);
    });
  }, [cities, tour, startCity, view3D]);

  // Click on canvas to add city
  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);

    const newCity = {
      id: cities.length,
      name: `City ${cities.length + 1}`,
      x,
      y
    };

    setCurrentInstance({
      ...currentInstance,
      cities: [...cities, newCity]
    });
  };

  // 3D Three.js Renderer (Clean Light Background)
  useEffect(() => {
    if (!view3D || !threeMountRef.current) return;
    const mount = threeMountRef.current;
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

    const ambientLight = new THREE.AmbientLight(0xffffff, 0.9);
    scene.add(ambientLight);

    const dirLight = new THREE.DirectionalLight(0xffffff, 0.5);
    dirLight.position.set(50, 50, 100);
    scene.add(dirLight);

    const group = new THREE.Group();
    const cx = 250;
    const cy = 175;

    cities.forEach((c: any, idx: number) => {
      const isStart = idx === startCity;
      const geo = new THREE.CylinderGeometry(isStart ? 6 : 4, isStart ? 6 : 4, 12, 16);
      const mat = new THREE.MeshBasicMaterial({ color: isStart ? 0x2563eb : 0x0a0a0a });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(c.x - cx, -(c.y - cy), 6);
      mesh.rotation.x = Math.PI / 2;
      group.add(mesh);
    });

    if (tour.length > 1) {
      const points = [];
      for (let i = 0; i < tour.length; i++) {
        const c = cities[tour[i]];
        if (c) points.push(new THREE.Vector3(c.x - cx, -(c.y - cy), 12));
      }
      if (tour.length === cities.length && cities[tour[0]]) {
        const first = cities[tour[0]];
        points.push(new THREE.Vector3(first.x - cx, -(first.y - cy), 12));
      }

      const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
      const lineMat = new THREE.LineBasicMaterial({ color: 0x2563eb, linewidth: 3 });
      const line = new THREE.Line(lineGeo, lineMat);
      group.add(line);
    }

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
  }, [view3D, cities, tour, startCity]);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center text-base font-sans">
        <span className="text-slate-500 flex items-center space-x-2">
          <Navigation className="w-5 h-5 text-blue" />
          <span>Click canvas to add cities</span>
        </span>
        <button
          onClick={() => setView3D(!view3D)}
          className="flex items-center space-x-2 px-5 py-2 rounded-full bg-surface-100 hover:bg-surface-200 text-black text-base font-sans font-medium border border-surface-200 transition-all"
        >
          <Box className="w-4 h-4 text-blue" />
          <span>{view3D ? '2D View' : '3D View'}</span>
        </button>
      </div>

      <div className="rounded-3xl border border-surface-200 bg-[#FFFFFF] overflow-hidden shadow-inner flex justify-center p-2">
        {view3D ? (
          <div ref={threeMountRef} className="w-full h-[360px]" />
        ) : (
          <canvas
            ref={canvasRef}
            width={540}
            height={360}
            onClick={handleCanvasClick}
            className="cursor-crosshair w-full max-w-[540px] h-[360px]"
          />
        )}
      </div>

      <div className="flex items-center justify-between text-base font-sans text-slate-600 px-2">
        <div className="flex items-center space-x-6">
          <span className="flex items-center space-x-2">
            <span className="w-3 h-3 rounded-full bg-blue inline-block" />
            <span>Start City</span>
          </span>
          <span className="flex items-center space-x-2">
            <span className="w-3 h-3 rounded-full bg-black inline-block" />
            <span>Waypoints ({cities.length})</span>
          </span>
        </div>
        <span>Tour: {tour.length} / {cities.length} Cities</span>
      </div>
    </div>
  );
};
