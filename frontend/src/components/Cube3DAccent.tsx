import React from 'react';

interface Cube3DAccentProps {
  size?: number;
  label?: string;
}

/**
 * Lightweight pure-CSS 3D wireframe polyhedron accent used across cards and headers
 * to add spatial 3D depth without consuming browser WebGL contexts.
 */
export const Cube3DAccent: React.FC<Cube3DAccentProps> = ({ size = 44, label }) => {
  const half = size / 2;
  const faceStyle: React.CSSProperties = {
    position: 'absolute',
    width: `${size}px`,
    height: `${size}px`,
    border: '1.5px solid rgba(37, 99, 235, 0.45)',
    background: 'linear-gradient(135deg, rgba(239, 246, 255, 0.72), rgba(219, 234, 254, 0.25))',
    borderRadius: '8px',
    backfaceVisibility: 'visible',
  };

  return (
    <div className="inline-flex items-center gap-3 select-none" aria-hidden="true">
      <div
        className="cube-3d-scene flex items-center justify-center"
        style={{ width: size + 16, height: size + 16 }}
      >
        <div
          className="cube-3d-spinner relative"
          style={{ width: size, height: size }}
        >
          <div style={{ ...faceStyle, transform: `rotateY(0deg) translateZ(${half}px)` }} />
          <div style={{ ...faceStyle, transform: `rotateY(180deg) translateZ(${half}px)` }} />
          <div style={{ ...faceStyle, transform: `rotateY(90deg) translateZ(${half}px)` }} />
          <div style={{ ...faceStyle, transform: `rotateY(-90deg) translateZ(${half}px)` }} />
          <div style={{ ...faceStyle, transform: `rotateX(90deg) translateZ(${half}px)` }} />
          <div style={{ ...faceStyle, transform: `rotateX(-90deg) translateZ(${half}px)` }} />
        </div>
      </div>
      {label && (
        <span className="text-[11px] font-mono font-semibold uppercase tracking-wider text-blue">
          {label}
        </span>
      )}
    </div>
  );
};
