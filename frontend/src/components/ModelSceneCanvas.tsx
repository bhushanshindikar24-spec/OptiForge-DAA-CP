import React, { useEffect, useRef, useState } from 'react';

export type RenderMode = '2d' | '3d';

interface ModelSceneCanvasProps {
  problemId: string;
  mode: RenderMode;
  instance?: any;
  solution?: any;
  height?: number;
  compact?: boolean;
  interactiveDrag?: boolean;
}

export const PROBLEM_PLAIN_DESCRIPTIONS: Record<string, string> = {
  knapsack: 'Pick highest-value items that fit inside one capacity limit.',
  tsp: 'Visit every location once and return on the shortest loop.',
  graph_coloring: 'Assign fewest colors or time slots with zero neighbor clashes.',
  bin_packing: 'Pack all sized items into the fewest fixed-capacity containers.',
  max_independent_set: 'Choose the largest set of non-conflicting items together.',
  min_vertex_cover: 'Place fewest guards so every network edge is monitored.',
  set_cover: 'Select lowest-cost groups that cover every required element.',
  sat_3sat: 'Find True/False switches that satisfy every logic clause at once.',
  job_shop: 'Order operations across machines for earliest total finish time.',
  facility_location: 'Pick which hubs to open to minimize opening plus travel cost.',
};

interface Point3D {
  x: number;
  y: number;
  z: number;
}

interface ProjectedPoint {
  x: number;
  y: number;
  depth: number;
  scale: number;
}

interface RenderPrimitive {
  depth: number;
  draw: (ctx: CanvasRenderingContext2D) => void;
}

const PALETTE = ['#2563EB', '#059669', '#D97706', '#7C3AED', '#DC2626', '#0891B2'];

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function projectPoint(
  p: Point3D,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number
): ProjectedPoint {
  const cosY = Math.cos(rotY);
  const sinY = Math.sin(rotY);
  const cosX = Math.cos(rotX);
  const sinX = Math.sin(rotX);

  const x1 = p.x * cosY - p.z * sinY;
  const z1 = p.x * sinY + p.z * cosY;
  const y2 = p.y * cosX - z1 * sinX;
  const z2 = p.y * sinX + z1 * cosX;

  const dist = Math.max(40, camDist - z2);
  const scale = fov / dist;
  return {
    x: cx + x1 * scale,
    y: cy - y2 * scale,
    depth: z2,
    scale,
  };
}

function shadeHex(hex: string, factor: number): string {
  const clean = hex.replace('#', '');
  const r = clamp(Math.round(parseInt(clean.slice(0, 2), 16) * factor), 0, 255);
  const g = clamp(Math.round(parseInt(clean.slice(2, 4), 16) * factor), 0, 255);
  const b = clamp(Math.round(parseInt(clean.slice(4, 6), 16) * factor), 0, 255);
  return `rgb(${r}, ${g}, ${b})`;
}

function pushBox3D(
  prims: RenderPrimitive[],
  center: Point3D,
  size: { w: number; h: number; d: number },
  color: string,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number,
  options?: { alpha?: number; label?: string; wireframeOnly?: boolean; borderColor?: string }
) {
  const hw = size.w / 2;
  const hh = size.h / 2;
  const hd = size.d / 2;
  const corners3D: Point3D[] = [
    { x: center.x - hw, y: center.y - hh, z: center.z - hd },
    { x: center.x + hw, y: center.y - hh, z: center.z - hd },
    { x: center.x + hw, y: center.y + hh, z: center.z - hd },
    { x: center.x - hw, y: center.y + hh, z: center.z - hd },
    { x: center.x - hw, y: center.y - hh, z: center.z + hd },
    { x: center.x + hw, y: center.y - hh, z: center.z + hd },
    { x: center.x + hw, y: center.y + hh, z: center.z + hd },
    { x: center.x - hw, y: center.y + hh, z: center.z + hd },
  ];
  const proj = corners3D.map((c) => projectPoint(c, rotX, rotY, cx, cy, fov, camDist));
  const faces: { idx: number[]; shade: number }[] = [
    { idx: [0, 1, 2, 3], shade: 0.84 },
    { idx: [4, 5, 6, 7], shade: 0.96 },
    { idx: [0, 1, 5, 4], shade: 0.72 },
    { idx: [3, 2, 6, 7], shade: 1.12 }, // top face brightest
    { idx: [0, 3, 7, 4], shade: 0.78 },
    { idx: [1, 2, 6, 5], shade: 0.9 },
  ];

  const alpha = options?.alpha ?? 1;
  const wireframeOnly = Boolean(options?.wireframeOnly);

  faces.forEach((f, fIndex) => {
    const avgDepth = f.idx.reduce((acc, i) => acc + proj[i].depth, 0) / 4;
    prims.push({
      depth: avgDepth,
      draw: (ctx) => {
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.beginPath();
        ctx.moveTo(proj[f.idx[0]].x, proj[f.idx[0]].y);
        for (let k = 1; k < f.idx.length; k++) {
          ctx.lineTo(proj[f.idx[k]].x, proj[f.idx[k]].y);
        }
        ctx.closePath();
        if (!wireframeOnly) {
          ctx.fillStyle = shadeHex(color, f.shade);
          ctx.fill();
        }
        ctx.strokeStyle = options?.borderColor || 'rgba(15, 23, 42, 0.22)';
        ctx.lineWidth = wireframeOnly ? 1.4 : 0.9;
        ctx.stroke();

        // Optional label on top face center
        if (options?.label && fIndex === 3) {
          const lx = f.idx.reduce((acc, i) => acc + proj[i].x, 0) / 4;
          const ly = f.idx.reduce((acc, i) => acc + proj[i].y, 0) / 4;
          ctx.globalAlpha = 1;
          ctx.fillStyle = '#FFFFFF';
          ctx.font = 'bold 10px sans-serif';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'middle';
          ctx.fillText(options.label, lx, ly);
        }
        ctx.restore();
      },
    });
  });
}

function pushLine3D(
  prims: RenderPrimitive[],
  a: Point3D,
  b: Point3D,
  color: string,
  width: number,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number,
  dashed = false
) {
  const pa = projectPoint(a, rotX, rotY, cx, cy, fov, camDist);
  const pb = projectPoint(b, rotX, rotY, cx, cy, fov, camDist);
  prims.push({
    depth: (pa.depth + pb.depth) / 2 - 0.5,
    draw: (ctx) => {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      if (dashed) ctx.setLineDash([4, 4]);
      ctx.stroke();
      ctx.restore();
    },
  });
}

function pushSphere3D(
  prims: RenderPrimitive[],
  center: Point3D,
  radius: number,
  color: string,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number,
  label?: string,
  ringColor?: string
) {
  const p = projectPoint(center, rotX, rotY, cx, cy, fov, camDist);
  const pr = Math.max(4, radius * p.scale);
  prims.push({
    depth: p.depth + 0.2,
    draw: (ctx) => {
      ctx.save();
      const grad = ctx.createRadialGradient(
        p.x - pr * 0.3,
        p.y - pr * 0.3,
        pr * 0.15,
        p.x,
        p.y,
        pr
      );
      grad.addColorStop(0, shadeHex(color, 1.35));
      grad.addColorStop(0.65, color);
      grad.addColorStop(1, shadeHex(color, 0.55));
      ctx.beginPath();
      ctx.arc(p.x, p.y, pr, 0, Math.PI * 2);
      ctx.fillStyle = grad;
      ctx.fill();
      if (ringColor) {
        ctx.strokeStyle = ringColor;
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      if (label) {
        ctx.fillStyle = color === '#E2E8F0' || color === '#F1F5F9' ? '#0F172A' : '#FFFFFF';
        ctx.font = 'bold 10px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, p.x, p.y);
      }
      ctx.restore();
    },
  });
}

function drawGroundGrid3D(
  ctx: CanvasRenderingContext2D,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number,
  halfSpan = 105,
  yLevel = -36
) {
  const steps = 4;
  ctx.save();
  ctx.strokeStyle = '#E2E8F0';
  ctx.lineWidth = 1;
  for (let i = -steps; i <= steps; i++) {
    const offset = (i / steps) * halfSpan;
    const p1 = projectPoint({ x: -halfSpan, y: yLevel, z: offset }, rotX, rotY, cx, cy, fov, camDist);
    const p2 = projectPoint({ x: halfSpan, y: yLevel, z: offset }, rotX, rotY, cx, cy, fov, camDist);
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();

    const p3 = projectPoint({ x: offset, y: yLevel, z: -halfSpan }, rotX, rotY, cx, cy, fov, camDist);
    const p4 = projectPoint({ x: offset, y: yLevel, z: halfSpan }, rotX, rotY, cx, cy, fov, camDist);
    ctx.beginPath();
    ctx.moveTo(p3.x, p3.y);
    ctx.lineTo(p4.x, p4.y);
    ctx.stroke();
  }
  ctx.restore();
}

function normalizeVertices(rawVerts: any[], maxCount: number) {
  return rawVerts.slice(0, maxCount).map((v: any, idx: number) => {
    if (v && typeof v === 'object') {
      return {
        id: v.id ?? idx,
        label: v.label || v.name || `V${v.id ?? idx}`,
        x: typeof v.x === 'number' ? v.x : undefined,
        y: typeof v.y === 'number' ? v.y : undefined,
      };
    }
    return { id: idx, label: String(v ?? `V${idx}`) };
  });
}

function getDemoData(problemId: string, liveInstance?: any, liveSolution?: any, compact = true) {
  const hasLiveInst = Boolean(liveInstance && typeof liveInstance === 'object');
  const hasLiveSol = liveSolution !== undefined && liveSolution !== null;

  switch (problemId) {
    case 'knapsack': {
      const items = liveInstance?.items?.length
        ? liveInstance.items.slice(0, compact ? 6 : 16)
        : [
            { id: 0, name: 'MRI', weight: 20, value: 100 },
            { id: 1, name: 'Pump', weight: 8, value: 55 },
            { id: 2, name: 'Cryo', weight: 30, value: 120 },
            { id: 3, name: 'Vent', weight: 10, value: 60 },
          ];
      let picks: boolean[];
      if (Array.isArray(liveSolution)) {
        picks = items.map((_: any, i: number) => Boolean(liveSolution[i]));
      } else if (hasLiveSol && Array.isArray(liveSolution.selected_items)) {
        const pickedSet = new Set<number>(liveSolution.selected_items);
        picks = items.map((it: any, i: number) => pickedSet.has(it.id ?? i) || pickedSet.has(i));
      } else if (hasLiveInst) {
        picks = items.map(() => false);
      } else {
        picks = [true, false, true, false];
      }
      const cap = liveInstance?.capacity || 50;
      return { items, picks, cap };
    }
    case 'tsp': {
      const rawCities = liveInstance?.cities?.length
        ? liveInstance.cities.slice(0, compact ? 8 : 20).map((c: any, idx: number) => ({
            ...c,
            id: c.id ?? idx,
          }))
        : [
            { id: 0, name: 'A', x: 60, y: 120 },
            { id: 1, name: 'B', x: 160, y: 40 },
            { id: 2, name: 'C', x: 310, y: 55 },
            { id: 3, name: 'D', x: 360, y: 185 },
            { id: 4, name: 'E', x: 195, y: 220 },
          ];
      const tour = Array.isArray(liveSolution)
        ? liveSolution
        : hasLiveInst
          ? []
          : rawCities.map((c: any) => c.id);
      return { cities: rawCities, tour };
    }
    case 'graph_coloring': {
      const verts = liveInstance?.vertices?.length
        ? normalizeVertices(liveInstance.vertices, compact ? 8 : 20)
        : [
            { id: 0, label: 'M', x: 120, y: 60 },
            { id: 1, label: 'P', x: 260, y: 60 },
            { id: 2, label: 'C', x: 320, y: 160 },
            { id: 3, label: 'B', x: 190, y: 225 },
            { id: 4, label: 'E', x: 75, y: 160 },
          ];
      const edges = liveInstance?.edges || [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0], [0, 2]];
      const colors: Record<string, number> =
        hasLiveSol && typeof liveSolution === 'object'
          ? liveSolution
          : hasLiveInst
            ? {}
            : { 0: 0, 1: 1, 2: 2, 3: 0, 4: 1 };
      return { verts, edges, colors };
    }
    case 'bin_packing': {
      const items = liveInstance?.items?.length
        ? liveInstance.items.map((it: any) => (typeof it === 'number' ? { size: it } : it))
        : [{ size: 45 }, { size: 55 }, { size: 35 }, { size: 60 }, { size: 20 }, { size: 40 }];
      let bins: number[][] = [];
      if (Array.isArray(liveSolution)) {
        bins = liveSolution.slice(0, compact ? 4 : 10);
      } else if (hasLiveSol && Array.isArray(liveSolution.bins)) {
        bins = liveSolution.bins.slice(0, compact ? 4 : 10);
      } else if (hasLiveInst) {
        bins = items.slice(0, compact ? 4 : 8).map((_: any, i: number) => [i]);
      } else {
        bins = [[0, 1], [3, 2], [5, 4]];
      }
      const cap = liveInstance?.bin_capacity || 100;
      return { items, bins, cap };
    }
    case 'max_independent_set':
    case 'min_vertex_cover': {
      const verts = liveInstance?.vertices?.length
        ? normalizeVertices(liveInstance.vertices, compact ? 8 : 20)
        : [
            { id: 0, label: 'V0', x: 110, y: 70 },
            { id: 1, label: 'V1', x: 250, y: 65 },
            { id: 2, label: 'V2', x: 320, y: 155 },
            { id: 3, label: 'V3', x: 215, y: 225 },
            { id: 4, label: 'V4', x: 85, y: 170 },
          ];
      const edges = liveInstance?.edges || [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]];
      const selected = new Set<number>(
        Array.isArray(liveSolution)
          ? liveSolution
          : hasLiveInst
            ? []
            : problemId === 'max_independent_set'
              ? [0, 2]
              : [1, 3, 4]
      );
      return { verts, edges, selected };
    }
    case 'set_cover': {
      const universe: string[] = liveInstance?.universe?.length
        ? liveInstance.universe.slice(0, compact ? 6 : 14).map(String)
        : ['E1', 'E2', 'E3', 'E4', 'E5'];
      const sets = liveInstance?.sets?.length
        ? liveInstance.sets.slice(0, compact ? 4 : 10)
        : [
            { id: 0, name: 'S1', cost: 4, elements: ['E1', 'E2', 'E3'] },
            { id: 1, name: 'S2', cost: 5, elements: ['E2', 'E4'] },
            { id: 2, name: 'S3', cost: 3, elements: ['E3', 'E4', 'E5'] },
          ];
      const picked = new Set<number>(
        Array.isArray(liveSolution)
          ? liveSolution
          : hasLiveInst
            ? []
            : [0, 2]
      );
      return { universe, sets, picked };
    }
    case 'sat_3sat': {
      const vars: number[] = liveInstance?.variables?.length
        ? liveInstance.variables.slice(0, compact ? 5 : 10)
        : [1, 2, 3, 4];
      const clauses: number[][] = liveInstance?.clauses?.length
        ? liveInstance.clauses.slice(0, compact ? 4 : 10)
        : [[1, -2, 3], [-1, 2, 4], [2, 3, -4]];
      const assign: Record<string, boolean> =
        hasLiveSol && typeof liveSolution === 'object'
          ? liveSolution
          : hasLiveInst
            ? {}
            : { '1': true, '2': false, '3': true, '4': true };
      return { vars, clauses, assign };
    }
    case 'job_shop': {
      const numMachines = Math.min(compact ? 4 : 8, liveInstance?.num_machines || 3);
      let ops: any[] = [];
      if (Array.isArray(liveSolution) && liveSolution.length) {
        ops = liveSolution;
      } else if (hasLiveInst && Array.isArray(liveInstance.jobs)) {
        liveInstance.jobs.slice(0, 6).forEach((job: any, jIdx: number) => {
          let t = 0;
          (job.operations || []).forEach((op: any, oIdx: number) => {
            const dur = Number(op.duration || 2);
            ops.push({
              job_id: job.id ?? jIdx,
              op_index: oIdx,
              machine: Number(op.machine ?? oIdx % numMachines),
              start_time: t,
              end_time: t + dur,
              duration: dur,
            });
            t += dur;
          });
        });
      } else {
        ops = [
          { job_id: 0, op_index: 0, machine: 0, start_time: 0, end_time: 3, duration: 3 },
          { job_id: 1, op_index: 0, machine: 1, start_time: 0, end_time: 4, duration: 4 },
          { job_id: 0, op_index: 1, machine: 1, start_time: 4, end_time: 6, duration: 2 },
          { job_id: 2, op_index: 0, machine: 0, start_time: 3, end_time: 5, duration: 2 },
          { job_id: 1, op_index: 1, machine: 2, start_time: 4, end_time: 7, duration: 3 },
          { job_id: 2, op_index: 1, machine: 2, start_time: 7, end_time: 9, duration: 2 },
        ];
      }
      const makespan = Math.max(1, ...ops.map((o) => o.end_time || 0));
      return { numMachines, ops, makespan };
    }
    case 'facility_location': {
      const facilities = liveInstance?.facilities?.length
        ? liveInstance.facilities.slice(0, compact ? 5 : 12)
        : [
            { id: 0, name: 'Hub 1', x: 75, y: 70 },
            { id: 1, name: 'Hub 2', x: 210, y: 120 },
            { id: 2, name: 'Hub 3', x: 340, y: 180 },
          ];
      const customers = liveInstance?.customers?.length
        ? liveInstance.customers.slice(0, compact ? 8 : 20)
        : [
            { id: 0, x: 165, y: 95 },
            { id: 1, x: 245, y: 85 },
            { id: 2, x: 190, y: 155 },
            { id: 3, x: 255, y: 145 },
            { id: 4, x: 225, y: 110 },
          ];
      const openSet = new Set<number>(
        Array.isArray(liveSolution)
          ? liveSolution
          : hasLiveInst
            ? []
            : [1]
      );
      return { facilities, customers, openSet };
    }
    default:
      return {};
  }
}

function normalizeToPlan(items: { x?: number; y?: number }[], spanX: number, spanY: number) {
  const xs = items.map((i) => i.x ?? 0);
  const ys = items.map((i) => i.y ?? 0);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const dx = Math.max(1, maxX - minX);
  const dy = Math.max(1, maxY - minY);
  return items.map((item) => ({
    nx: (((item.x ?? 0) - minX) / dx - 0.5) * spanX,
    ny: (((item.y ?? 0) - minY) / dy - 0.5) * spanY,
  }));
}

export const ModelSceneCanvas: React.FC<ModelSceneCanvasProps> = ({
  problemId,
  mode,
  instance,
  solution,
  height = 190,
  compact = true,
  interactiveDrag = true,
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [rot, setRot] = useState<{ x: number; y: number }>({ x: 0.48, y: -0.55 });
  const dragRef = useRef<{ active: boolean; x: number; y: number }>({ active: false, x: 0, y: 0 });
  const hoveredRef = useRef<boolean>(false);

  // Subtle idle motion on 3D view when hovering or gently breathing (zero jank)
  useEffect(() => {
    if (mode !== '3d') return;
    let raf = 0;
    const tick = () => {
      if (!dragRef.current.active && hoveredRef.current) {
        setRot((r) => ({ ...r, y: r.y + 0.012 }));
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [mode]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth || 320;
    const h = height;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    // Subtle crisp editorial backdrop
    const bgGrad = ctx.createLinearGradient(0, 0, 0, h);
    bgGrad.addColorStop(0, '#F8FAFC');
    bgGrad.addColorStop(1, '#F1F5F9');
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    const data = getDemoData(problemId, instance, solution, compact);

    if (mode === '2d') {
      draw2DScene(ctx, problemId, data, w, h, compact);
      return;
    }

    // 3D Projected Scene
    const cx = w / 2;
    const cy = h * 0.56;
    const fov = Math.min(w, h) * 1.45;
    const camDist = 310;
    drawGroundGrid3D(ctx, rot.x, rot.y, cx, cy, fov, camDist);

    const prims: RenderPrimitive[] = [];
    build3DPrimitives(prims, problemId, data, rot.x, rot.y, cx, cy, fov, camDist);
    prims.sort((a, b) => a.depth - b.depth);
    for (const pr of prims) {
      pr.draw(ctx);
    }

    // Subtle hint chip in bottom-right of 3D view
    ctx.save();
    ctx.fillStyle = 'rgba(255,255,255,0.86)';
    ctx.strokeStyle = '#E2E8F0';
    ctx.beginPath();
    ctx.roundRect(w - 92, h - 24, 84, 18, 9);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.font = '10px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('Drag to rotate 3D', w - 50, h - 15);
    ctx.restore();
  }, [problemId, mode, instance, solution, rot, height, compact]);

  return (
    <div
      className="relative w-full overflow-hidden rounded-2xl border border-surface-200 bg-surface-50 select-none"
      style={{ height }}
      onMouseEnter={() => { hoveredRef.current = true; }}
      onMouseLeave={() => {
        hoveredRef.current = false;
        dragRef.current.active = false;
      }}
      onPointerDown={(e) => {
        if (!interactiveDrag || mode !== '3d') return;
        dragRef.current = { active: true, x: e.clientX, y: e.clientY };
      }}
      onPointerMove={(e) => {
        if (!dragRef.current.active || mode !== '3d') return;
        const dx = e.clientX - dragRef.current.x;
        const dy = e.clientY - dragRef.current.y;
        dragRef.current = { active: true, x: e.clientX, y: e.clientY };
        setRot((r) => ({
          x: clamp(r.x + dy * 0.01, 0.12, 1.25),
          y: r.y + dx * 0.012,
        }));
      }}
      onPointerUp={() => { dragRef.current.active = false; }}
    >
      <canvas
        ref={canvasRef}
        className={`w-full h-full block ${mode === '3d' && interactiveDrag ? 'cursor-grab active:cursor-grabbing' : ''}`}
      />
    </div>
  );
};

function draw2DScene(
  ctx: CanvasRenderingContext2D,
  problemId: string,
  data: any,
  w: number,
  h: number,
  compact: boolean
) {
  ctx.save();
  // Subtle blueprint grid
  ctx.strokeStyle = '#E2E8F0';
  ctx.lineWidth = 0.7;
  for (let gx = 24; gx < w; gx += 28) {
    ctx.beginPath();
    ctx.moveTo(gx, 0);
    ctx.lineTo(gx, h);
    ctx.stroke();
  }
  for (let gy = 24; gy < h; gy += 28) {
    ctx.beginPath();
    ctx.moveTo(0, gy);
    ctx.lineTo(w, gy);
    ctx.stroke();
  }

  const pad = 22;

  if (problemId === 'knapsack') {
    const items = data.items || [];
    const picks: boolean[] = data.picks || [];
    const maxVal = Math.max(1, ...items.map((it: any) => it.value || 10));
    const slotW = (w - pad * 2) / Math.max(1, items.length);
    // Capacity bar at top
    const pickedWt = items.reduce((s: number, it: any, i: number) => s + (picks[i] ? it.weight || 0 : 0), 0);
    const ratio = clamp(pickedWt / Math.max(1, data.cap), 0, 1);
    ctx.fillStyle = '#E2E8F0';
    ctx.fillRect(pad, 14, w - pad * 2, 10);
    ctx.fillStyle = '#2563EB';
    ctx.fillRect(pad, 14, (w - pad * 2) * ratio, 10);
    ctx.fillStyle = '#0F172A';
    ctx.font = 'bold 10px sans-serif';
    ctx.fillText(`Budget/Cap: ${pickedWt}/${data.cap}`, pad, 36);

    items.forEach((it: any, idx: number) => {
      const picked = picks[idx];
      const bh = clamp(((it.value || 20) / maxVal) * (h - 74), 22, h - 74);
      const bx = pad + idx * slotW + 6;
      const bw = Math.max(18, slotW - 12);
      const by = h - 22 - bh;
      ctx.fillStyle = picked ? '#2563EB' : '#CBD5E1';
      ctx.beginPath();
      ctx.roundRect(bx, by, bw, bh, 6);
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 10px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`${it.value}`, bx + bw / 2, by + bh / 2);
      ctx.fillStyle = picked ? '#1E3A8A' : '#64748B';
      ctx.font = '10px sans-serif';
      ctx.fillText((it.name || `#${idx + 1}`).slice(0, 6), bx + bw / 2, h - 10);
    });
  } else if (problemId === 'tsp') {
    const cities = data.cities || [];
    const tour: number[] = data.tour || [];
    const pts = normalizeToPlan(cities, w - pad * 3, h - pad * 2.4);
    const coordMap: Record<number, { px: number; py: number; label: string }> = {};
    cities.forEach((c: any, idx: number) => {
      const entry = {
        px: w / 2 + pts[idx].nx,
        py: h / 2 + pts[idx].ny,
        label: c.name || `C${c.id}`,
      };
      coordMap[c.id] = entry;
      if (coordMap[idx] === undefined) coordMap[idx] = entry;
    });
    if (tour.length > 1) {
      ctx.strokeStyle = '#2563EB';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      tour.forEach((id, i) => {
        const pt = coordMap[id];
        if (!pt) return;
        if (i === 0) ctx.moveTo(pt.px, pt.py);
        else ctx.lineTo(pt.px, pt.py);
      });
      const firstPt = coordMap[tour[0]];
      if (firstPt) ctx.lineTo(firstPt.px, firstPt.py);
      ctx.stroke();
    }
    cities.forEach((c: any, idx: number) => {
      const pt = coordMap[c.id];
      const isStart = idx === 0;
      ctx.beginPath();
      ctx.arc(pt.px, pt.py, isStart ? 11 : 8, 0, Math.PI * 2);
      ctx.fillStyle = isStart ? '#2563EB' : '#0F172A';
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 9px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(pt.label.slice(0, 2), pt.px, pt.py);
    });
  } else if (
    problemId === 'graph_coloring' ||
    problemId === 'max_independent_set' ||
    problemId === 'min_vertex_cover'
  ) {
    const verts = data.verts || [];
    const edges = data.edges || [];
    const hasCoords = verts.every((v: any) => typeof v.x === 'number' && typeof v.y === 'number');
    const normPts = hasCoords
      ? normalizeToPlan(verts, w - pad * 3, h - pad * 2.5)
      : verts.map((_: any, i: number) => {
          const ang = (i / Math.max(1, verts.length)) * Math.PI * 2 - Math.PI / 2;
          return { nx: Math.cos(ang) * (w * 0.28), ny: Math.sin(ang) * (h * 0.3) };
        });
    const pos: Record<number, { px: number; py: number }> = {};
    verts.forEach((v: any, idx: number) => {
      pos[v.id] = { px: w / 2 + normPts[idx].nx, py: h / 2 + normPts[idx].ny };
    });

    edges.forEach(([u, v]: [number, number]) => {
      const pu = pos[u];
      const pv = pos[v];
      if (!pu || !pv) return;
      ctx.beginPath();
      ctx.moveTo(pu.px, pu.py);
      ctx.lineTo(pv.px, pv.py);
      if (problemId === 'min_vertex_cover') {
        const cov = data.selected?.has(u) || data.selected?.has(v);
        ctx.strokeStyle = cov ? '#2563EB' : '#EF4444';
        ctx.lineWidth = cov ? 2.4 : 1.8;
      } else if (problemId === 'graph_coloring') {
        const cu = data.colors?.[u] ?? data.colors?.[String(u)];
        const cv = data.colors?.[v] ?? data.colors?.[String(v)];
        const clash = cu !== undefined && cu >= 0 && cu === cv;
        ctx.strokeStyle = clash ? '#DC2626' : '#94A3B8';
        ctx.lineWidth = clash ? 2.8 : 1.6;
      } else {
        const clash = data.selected?.has(u) && data.selected?.has(v);
        ctx.strokeStyle = clash ? '#DC2626' : '#94A3B8';
        ctx.lineWidth = clash ? 2.8 : 1.6;
      }
      ctx.stroke();
    });

    verts.forEach((v: any) => {
      const p = pos[v.id];
      let fill = '#E2E8F0';
      if (problemId === 'graph_coloring') {
        const cid = data.colors?.[v.id] ?? data.colors?.[String(v.id)];
        fill = cid !== undefined && cid >= 0 ? PALETTE[Math.abs(cid) % PALETTE.length] : '#E2E8F0';
      } else {
        fill = data.selected?.has(v.id) ? '#059669' : '#FFFFFF';
      }
      ctx.beginPath();
      ctx.arc(p.px, p.py, compact ? 11 : 14, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.strokeStyle = fill === '#FFFFFF' ? '#64748B' : '#0F172A';
      ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.fillStyle = fill === '#FFFFFF' || fill === '#E2E8F0' ? '#0F172A' : '#FFFFFF';
      ctx.font = 'bold 9px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText((v.label || String(v.id)).slice(0, 3), p.px, p.py);
    });
  } else if (problemId === 'bin_packing') {
    const bins: number[][] = data.bins || [];
    const items = data.items || [];
    const cap = Math.max(1, data.cap || 100);
    const binW = Math.min(58, (w - pad * 2) / Math.max(1, bins.length) - 10);
    const gap = (w - bins.length * binW) / (bins.length + 1);
    bins.forEach((bin, bIdx) => {
      const bx = gap + bIdx * (binW + gap);
      const binH = h - 42;
      const by = 18;
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 2;
      ctx.strokeRect(bx, by, binW, binH);
      let accY = by + binH;
      bin.forEach((itIdx, sIdx) => {
        const sz = items[itIdx]?.size || 20;
        const sh = Math.max(12, (sz / cap) * binH);
        accY -= sh;
        ctx.fillStyle = PALETTE[(itIdx + sIdx) % PALETTE.length];
        ctx.fillRect(bx + 2, accY + 1, binW - 4, sh - 2);
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 9px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(String(sz), bx + binW / 2, accY + sh / 2 + 2);
      });
      ctx.fillStyle = '#475569';
      ctx.font = 'bold 10px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`Bin ${bIdx + 1}`, bx + binW / 2, h - 8);
    });
  } else if (problemId === 'set_cover') {
    const universe: string[] = data.universe || [];
    const sets = data.sets || [];
    const picked: Set<number> = data.picked || new Set();
    const uStep = (w - pad * 2) / Math.max(1, universe.length);
    const uy = h - 28;
    const syStep = (uy - 34) / Math.max(1, sets.length);

    sets.forEach((s: any, sIdx: number) => {
      const isPick = picked.has(sIdx);
      const sy = 16 + sIdx * syStep;
      ctx.fillStyle = isPick ? '#DBEAFE' : '#FFFFFF';
      ctx.strokeStyle = isPick ? '#2563EB' : '#CBD5E1';
      ctx.lineWidth = isPick ? 2 : 1;
      ctx.beginPath();
      ctx.roundRect(pad, sy, 56, 22, 6);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = isPick ? '#1D4ED8' : '#475569';
      ctx.font = 'bold 10px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(`${s.name || `S${sIdx}`}`, pad + 28, sy + 14);

      (s.elements || []).forEach((el: string) => {
        const uIdx = universe.indexOf(el);
        if (uIdx < 0) return;
        const ux = pad + uStep * uIdx + uStep / 2;
        if (isPick) {
          ctx.beginPath();
          ctx.moveTo(pad + 56, sy + 11);
          ctx.lineTo(ux, uy - 10);
          ctx.strokeStyle = 'rgba(37, 99, 235, 0.55)';
          ctx.lineWidth = 1.6;
          ctx.stroke();
        }
      });
    });

    universe.forEach((el, idx) => {
      const ux = pad + uStep * idx + uStep / 2;
      ctx.beginPath();
      ctx.arc(ux, uy, 11, 0, Math.PI * 2);
      ctx.fillStyle = '#059669';
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 9px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(el.slice(0, 3), ux, uy);
    });
  } else if (problemId === 'sat_3sat') {
    const vars: number[] = data.vars || [];
    const clauses: number[][] = data.clauses || [];
    const assign: Record<string, boolean> = data.assign || {};
    const vStep = (w - pad * 2) / Math.max(1, vars.length);
    const cStep = (w - pad * 2) / Math.max(1, clauses.length);

    clauses.forEach((cl, cIdx) => {
      const cx = pad + cIdx * cStep + cStep / 2;
      const bw = Math.min(72, cStep - 8);
      const sat = cl.some((lit) => {
        const v = assign[String(Math.abs(lit))] ?? false;
        return lit > 0 ? v : !v;
      });
      ctx.fillStyle = sat ? '#ECFDF5' : '#FEF2F2';
      ctx.strokeStyle = sat ? '#059669' : '#DC2626';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.roundRect(cx - bw / 2, 16, bw, 36, 8);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = '#0F172A';
      ctx.font = 'bold 9px monospace';
      ctx.textAlign = 'center';
      const txt = cl.slice(0, 3).map((l) => (l > 0 ? `x${l}` : `!x${Math.abs(l)}`)).join('|');
      ctx.fillText(txt, cx, 38);
    });

    vars.forEach((v, idx) => {
      const vx = pad + idx * vStep + vStep / 2;
      const val = assign[String(v)] ?? false;
      ctx.fillStyle = val ? '#2563EB' : '#64748B';
      ctx.beginPath();
      ctx.roundRect(vx - 19, h - 42, 38, 24, 12);
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 10px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`x${v}=${val ? 'T' : 'F'}`, vx, h - 26);
    });
  } else if (problemId === 'job_shop') {
    const ops: any[] = data.ops || [];
    const numM = Math.max(1, data.numMachines || 3);
    const ms = Math.max(1, data.makespan || 10);
    const laneH = (h - 40) / numM;
    const trackW = w - 64;
    for (let m = 0; m < numM; m++) {
      const ly = 16 + m * laneH;
      ctx.fillStyle = '#475569';
      ctx.font = 'bold 10px sans-serif';
      ctx.fillText(`M${m}`, 12, ly + laneH / 2 + 2);
      ctx.fillStyle = '#FFFFFF';
      ctx.strokeStyle = '#CBD5E1';
      ctx.fillRect(42, ly + 4, trackW, laneH - 8);
      ctx.strokeRect(42, ly + 4, trackW, laneH - 8);
    }
    ops.forEach((op) => {
      const x = 42 + ((op.start_time || 0) / ms) * trackW;
      const bw = Math.max(10, ((op.duration || 1) / ms) * trackW);
      const y = 16 + (op.machine || 0) * laneH + 6;
      ctx.fillStyle = PALETTE[(op.job_id || 0) % PALETTE.length];
      ctx.beginPath();
      ctx.roundRect(x, y, bw, laneH - 12, 4);
      ctx.fill();
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 9px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`J${op.job_id}`, x + bw / 2, y + (laneH - 12) / 2 + 3);
    });
  } else if (problemId === 'facility_location') {
    const facs = data.facilities || [];
    const custs = data.customers || [];
    const openSet: Set<number> = data.openSet || new Set([0]);
    const all = [...facs, ...custs];
    const normAll = normalizeToPlan(all, w - pad * 3.4, h - pad * 2.8);
    const fPts = normAll.slice(0, facs.length).map((p) => ({ px: w / 2 + p.nx, py: h / 2 + p.ny }));
    const rawCPts = normAll.slice(facs.length).map((p) => ({ px: w / 2 + p.nx, py: h / 2 + p.ny }));
    // Fan out customer markers that sit right on top of a facility pillar so service links stay clearly visible
    const cPts = rawCPts.map((cp, idx) => {
      const nearFac = fPts.find((fp) => Math.hypot(cp.px - fp.px, cp.py - fp.py) < 20);
      if (!nearFac) return cp;
      const ang = (idx / Math.max(1, rawCPts.length)) * Math.PI * 2;
      return {
        px: clamp(nearFac.px + Math.cos(ang) * 28, pad, w - pad),
        py: clamp(nearFac.py + Math.sin(ang) * 24, pad, h - pad),
      };
    });

    cPts.forEach((cp, idx) => {
      let bestF = fPts[0];
      let bestD = Infinity;
      fPts.forEach((fp, fIdx) => {
        const facId = facs[fIdx]?.id;
        if (!openSet.has(fIdx) && !(facId !== undefined && openSet.has(facId))) return;
        const d = Math.hypot(cp.px - fp.px, cp.py - fp.py);
        if (d < bestD) {
          bestD = d;
          bestF = fp;
        }
      });
      if (bestF && bestD < Infinity) {
        ctx.beginPath();
        ctx.moveTo(cp.px, cp.py);
        ctx.lineTo(bestF.px, bestF.py);
        ctx.strokeStyle = 'rgba(37, 99, 235, 0.7)';
        ctx.setLineDash([4, 3]);
        ctx.lineWidth = 1.8;
        ctx.stroke();
        ctx.setLineDash([]);
      }
      ctx.beginPath();
      ctx.arc(cp.px, cp.py, 5.5, 0, Math.PI * 2);
      ctx.fillStyle = '#059669';
      ctx.fill();
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 1.2;
      ctx.stroke();
      if (!compact) {
        ctx.fillStyle = '#0F172A';
        ctx.font = 'bold 8px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(custs[idx]?.name?.slice(0, 6) || `C${idx + 1}`, cp.px, cp.py - 8);
      }
    });

    fPts.forEach((fp, fIdx) => {
      const facId = facs[fIdx]?.id;
      const isOpen = openSet.has(fIdx) || (facId !== undefined && openSet.has(facId));
      ctx.fillStyle = isOpen ? '#2563EB' : '#CBD5E1';
      ctx.fillRect(fp.px - 9, fp.py - 9, 18, 18);
      ctx.strokeStyle = '#FFFFFF';
      ctx.lineWidth = 1.5;
      ctx.strokeRect(fp.px - 9, fp.py - 9, 18, 18);
      if (isOpen) {
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 9px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(`H${fIdx + 1}`, fp.px, fp.py + 3);
      }
    });
  }

  ctx.restore();
}

function build3DPrimitives(
  prims: RenderPrimitive[],
  problemId: string,
  data: any,
  rotX: number,
  rotY: number,
  cx: number,
  cy: number,
  fov: number,
  camDist: number
) {
  if (problemId === 'knapsack') {
    const items = data.items || [];
    const picks: boolean[] = data.picks || [];
    const maxVal = Math.max(1, ...items.map((it: any) => it.value || 10));
    const spacing = 135 / Math.max(1, items.length);
    // Translucent 3D knapsack container zone on left-center
    pushBox3D(prims, { x: 0, y: 0, z: 0 }, { w: 165, h: 72, d: 68 }, '#93C5FD', rotX, rotY, cx, cy, fov, camDist, {
      wireframeOnly: true,
      borderColor: 'rgba(37, 99, 235, 0.35)',
    });
    items.forEach((it: any, i: number) => {
      const picked = picks[i];
      const bh = clamp(((it.value || 25) / maxVal) * 62, 18, 62);
      const x = -60 + i * spacing + spacing * 0.35;
      const z = picked ? -6 : 42;
      pushBox3D(
        prims,
        { x, y: -36 + bh / 2, z },
        { w: clamp(it.weight || 16, 14, 28), h: bh, d: 22 },
        picked ? '#2563EB' : '#94A3B8',
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: String(it.value), alpha: picked ? 0.96 : 0.68 }
      );
    });
  } else if (problemId === 'tsp') {
    const cities = data.cities || [];
    const tour: number[] = data.tour || [];
    const pts = normalizeToPlan(cities, 140, 120);
    const p3d: Record<number, Point3D> = {};
    cities.forEach((c: any, idx: number) => {
      const entry = { x: pts[idx].nx, y: -6, z: pts[idx].ny };
      p3d[c.id] = entry;
      if (p3d[idx] === undefined) p3d[idx] = entry;
      const isStart = idx === 0;
      pushBox3D(
        prims,
        { x: pts[idx].nx, y: isStart ? -14 : -22, z: pts[idx].ny },
        { w: isStart ? 16 : 12, h: isStart ? 44 : 28, d: isStart ? 16 : 12 },
        isStart ? '#2563EB' : '#1E293B',
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: (c.name || String(c.id)).slice(0, 2) }
      );
    });
    for (let i = 0; i < tour.length; i++) {
      const a = p3d[tour[i]];
      const b = p3d[tour[(i + 1) % tour.length]];
      if (a && b) {
        pushLine3D(
          prims,
          { x: a.x, y: 12, z: a.z },
          { x: b.x, y: 12, z: b.z },
          '#2563EB',
          2.6,
          rotX,
          rotY,
          cx,
          cy,
          fov,
          camDist
        );
      }
    }
  } else if (
    problemId === 'graph_coloring' ||
    problemId === 'max_independent_set' ||
    problemId === 'min_vertex_cover'
  ) {
    const verts = data.verts || [];
    const edges = data.edges || [];
    const pos: Record<number, Point3D> = {};
    verts.forEach((v: any, i: number) => {
      const ang = (i / Math.max(1, verts.length)) * Math.PI * 2;
      const rawCid = data.colors?.[v.id] ?? data.colors?.[String(v.id)];
      const hasColor = rawCid !== undefined && rawCid >= 0;
      const isActive =
        problemId === 'graph_coloring' ? hasColor : Boolean(data.selected?.has(v.id));
      const yElev =
        problemId === 'graph_coloring'
          ? (hasColor ? rawCid * 18 - 10 : -18)
          : isActive
            ? 24
            : -18;
      pos[v.id] = {
        x: Math.cos(ang) * 68,
        y: yElev,
        z: Math.sin(ang) * 68,
      };
      const col =
        problemId === 'graph_coloring'
          ? hasColor
            ? PALETTE[Math.abs(rawCid) % PALETTE.length]
            : '#CBD5E1'
          : isActive
            ? '#059669'
            : '#CBD5E1';
      pushSphere3D(
        prims,
        pos[v.id],
        isActive ? 13 : 9,
        col,
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        (v.label || String(v.id)).slice(0, 2)
      );
    });
    edges.forEach(([u, v]: [number, number]) => {
      if (pos[u] && pos[v]) {
        let edgeCol = '#94A3B8';
        let edgeWidth = 2.0;
        if (problemId === 'min_vertex_cover') {
          const covered = data.selected?.has(u) || data.selected?.has(v);
          edgeCol = covered ? '#2563EB' : '#EF4444';
          edgeWidth = covered ? 2.6 : 2.0;
        } else if (problemId === 'graph_coloring') {
          const cu = data.colors?.[u] ?? data.colors?.[String(u)];
          const cv = data.colors?.[v] ?? data.colors?.[String(v)];
          if (cu !== undefined && cu >= 0 && cu === cv) {
            edgeCol = '#DC2626';
            edgeWidth = 3.0;
          }
        } else if (data.selected?.has(u) && data.selected?.has(v)) {
          edgeCol = '#DC2626';
          edgeWidth = 3.0;
        }
        pushLine3D(prims, pos[u], pos[v], edgeCol, edgeWidth, rotX, rotY, cx, cy, fov, camDist);
      }
    });
  } else if (problemId === 'bin_packing') {
    const bins: number[][] = data.bins || [];
    const items = data.items || [];
    const cap = Math.max(1, data.cap || 100);
    const binH = 74;
    const span = 140 / Math.max(1, bins.length);
    bins.forEach((bin, bIdx) => {
      const bx = -70 + bIdx * span + span / 2;
      pushBox3D(prims, { x: bx, y: -36 + binH / 2, z: 0 }, { w: 34, h: binH, d: 34 }, '#94A3B8', rotX, rotY, cx, cy, fov, camDist, {
        wireframeOnly: true,
        borderColor: 'rgba(15, 23, 42, 0.4)',
      });
      let accY = -36;
      bin.forEach((itIdx, sIdx) => {
        const sz = items[itIdx]?.size || 20;
        const sh = clamp((sz / cap) * binH, 10, binH);
        pushBox3D(
          prims,
          { x: bx, y: accY + sh / 2, z: 0 },
          { w: 28, h: sh - 1, d: 28 },
          PALETTE[(itIdx + sIdx) % PALETTE.length],
          rotX,
          rotY,
          cx,
          cy,
          fov,
          camDist,
          { label: String(sz), alpha: 0.94 }
        );
        accY += sh;
      });
    });
  } else if (problemId === 'set_cover') {
    const universe: string[] = data.universe || [];
    const sets = data.sets || [];
    const picked: Set<number> = data.picked || new Set();
    const uCoords: Record<string, Point3D> = {};
    universe.forEach((el, idx) => {
      const x = -72 + (idx / Math.max(1, universe.length - 1)) * 144;
      uCoords[el] = { x, y: -24, z: 32 };
      pushSphere3D(prims, uCoords[el], 10, '#059669', rotX, rotY, cx, cy, fov, camDist, el.slice(0, 2));
    });
    sets.forEach((s: any, sIdx: number) => {
      const isPick = picked.has(sIdx);
      const sx = -55 + sIdx * (110 / Math.max(1, sets.length - 1));
      const sp: Point3D = { x: sx, y: 24, z: -28 };
      pushBox3D(
        prims,
        sp,
        { w: 36, h: 16, d: 26 },
        isPick ? '#2563EB' : '#CBD5E1',
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: s.name || `S${sIdx}` }
      );
      if (isPick) {
        (s.elements || []).forEach((el: string) => {
          if (uCoords[el]) {
            pushLine3D(prims, sp, uCoords[el], '#2563EB', 1.8, rotX, rotY, cx, cy, fov, camDist);
          }
        });
      }
    });
  } else if (problemId === 'sat_3sat') {
    const vars: number[] = data.vars || [];
    const clauses: number[][] = data.clauses || [];
    const assign: Record<string, boolean> = data.assign || {};
    const vPos: Record<number, Point3D> = {};
    vars.forEach((v, idx) => {
      const x = -68 + (idx / Math.max(1, vars.length - 1)) * 136;
      const val = assign[String(v)] ?? false;
      vPos[v] = { x, y: -20, z: 34 };
      pushBox3D(
        prims,
        vPos[v],
        { w: 22, h: 22, d: 22 },
        val ? '#2563EB' : '#64748B',
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: `x${v}:${val ? 'T' : 'F'}` }
      );
    });
    clauses.forEach((cl, cIdx) => {
      const cxp = -54 + (cIdx / Math.max(1, clauses.length - 1)) * 108;
      const sat = cl.some((l) => {
        const v = assign[String(Math.abs(l))] ?? false;
        return l > 0 ? v : !v;
      });
      const cp: Point3D = { x: cxp, y: 24, z: -30 };
      pushSphere3D(prims, cp, 12, sat ? '#059669' : '#DC2626', rotX, rotY, cx, cy, fov, camDist, `C${cIdx + 1}`);
      cl.forEach((lit) => {
        const vp = vPos[Math.abs(lit)];
        if (vp) {
          pushLine3D(prims, cp, vp, sat ? 'rgba(5,150,105,0.6)' : '#DC2626', 1.5, rotX, rotY, cx, cy, fov, camDist);
        }
      });
    });
  } else if (problemId === 'job_shop') {
    const ops: any[] = data.ops || [];
    const numM = Math.max(1, data.numMachines || 3);
    const ms = Math.max(1, data.makespan || 10);
    ops.forEach((op) => {
      const wSpan = ((op.duration || 1) / ms) * 145;
      const xCenter = -72 + (((op.start_time || 0) + (op.duration || 1) / 2) / ms) * 145;
      const zCenter = -42 + ((op.machine || 0) / Math.max(1, numM - 1)) * 84;
      const hBlock = 16 + ((op.job_id || 0) % 3) * 10;
      pushBox3D(
        prims,
        { x: xCenter, y: -36 + hBlock / 2, z: zCenter },
        { w: Math.max(14, wSpan - 2), h: hBlock, d: 22 },
        PALETTE[(op.job_id || 0) % PALETTE.length],
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: `J${op.job_id}` }
      );
    });
  } else if (problemId === 'facility_location') {
    const facs = data.facilities || [];
    const custs = data.customers || [];
    const openSet: Set<number> = data.openSet || new Set([0]);
    const all = [...facs, ...custs];
    const normAll = normalizeToPlan(all, 145, 115);
    const f3d: Point3D[] = [];
    normAll.slice(0, facs.length).forEach((p, fIdx) => {
      const facId = facs[fIdx]?.id;
      const isOpen = openSet.has(fIdx) || (facId !== undefined && openSet.has(facId));
      const pos = { x: p.nx, y: -36 + (isOpen ? 24 : 8), z: p.ny };
      f3d.push({ x: p.nx, y: 10, z: p.ny });
      pushBox3D(
        prims,
        pos,
        { w: isOpen ? 13 : 11, h: isOpen ? 48 : 16, d: isOpen ? 13 : 11 },
        isOpen ? '#2563EB' : '#CBD5E1',
        rotX,
        rotY,
        cx,
        cy,
        fov,
        camDist,
        { label: isOpen ? `H${fIdx + 1}` : undefined }
      );
    });
    const rawCust3d = normAll.slice(facs.length);
    rawCust3d.forEach((p, idx) => {
      const nearHub = f3d.find((fp) => Math.hypot(p.nx - fp.x, p.ny - fp.z) < 20);
      let cxp = p.nx;
      let czp = p.ny;
      if (nearHub) {
        const ang = (idx / Math.max(1, rawCust3d.length)) * Math.PI * 2;
        cxp = nearHub.x + Math.cos(ang) * 28;
        czp = nearHub.z + Math.sin(ang) * 24;
      }
      const cPos = { x: cxp, y: -26, z: czp };
      let bestF = f3d[0];
      let bestD = Infinity;
      f3d.forEach((fp, fIdx) => {
        const facId = facs[fIdx]?.id;
        if (!openSet.has(fIdx) && !(facId !== undefined && openSet.has(facId))) return;
        const d = Math.hypot(cPos.x - fp.x, cPos.z - fp.z);
        if (d < bestD) {
          bestD = d;
          bestF = fp;
        }
      });
      if (bestF && bestD < Infinity) {
        pushLine3D(prims, cPos, bestF, '#2563EB', 2.0, rotX, rotY, cx, cy, fov, camDist);
      }
      pushSphere3D(prims, cPos, 6.5, '#059669', rotX, rotY, cx, cy, fov, camDist, `C${idx + 1}`, '#FFFFFF');
    });
  }
}
