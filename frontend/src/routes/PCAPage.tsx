import { useState, useRef, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../lib/api';
import { POPULATION_COLORS, POPULATION_NAMES } from '../lib/constants';

export default function PCAPage() {
  const [pcX, setPcX] = useState(1);
  const [pcY, setPcY] = useState(2);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [hoveredSample, setHoveredSample] = useState<string | null>(null);
  const [tooltip, setTooltip] = useState<{ x: number; y: number; text: string } | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['pca-meta', pcX, pcY],
    queryFn: () => api.fetchPCAMeta(pcX, pcY),
    staleTime: Infinity,
  });

  const samples = data?.samples ?? [];
  const varX = data?.var_x ?? 0;
  const varY = data?.var_y ?? 0;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || samples.length === 0) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    const pad = { top: 20, right: 20, bottom: 40, left: 50 };
    const plotW = w - pad.left - pad.right;
    const plotH = h - pad.top - pad.bottom;

    // Compute data bounds
    const xs = samples.map((s) => s.x ?? 0);
    const ys = samples.map((s) => s.y ?? 0);
    const xMin = Math.min(...xs);
    const xMax = Math.max(...xs);
    const yMin = Math.min(...ys);
    const yMax = Math.max(...ys);
    const xRange = xMax - xMin || 1;
    const yRange = yMax - yMin || 1;
    const xPad = xRange * 0.05;
    const yPad = yRange * 0.05;

    const toCanvasX = (v: number) => pad.left + ((v - xMin + xPad) / (xRange + 2 * xPad)) * plotW;
    const toCanvasY = (v: number) => pad.top + plotH - ((v - yMin + yPad) / (yRange + 2 * yPad)) * plotH;

    // Clear
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);

    // Grid
    ctx.strokeStyle = '#f1f5f9';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const x = pad.left + (plotW / 4) * i;
      const y = pad.top + (plotH / 4) * i;
      ctx.beginPath(); ctx.moveTo(x, pad.top); ctx.lineTo(x, pad.top + plotH); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(pad.left + plotW, y); ctx.stroke();
    }

    // Points
    for (const s of samples) {
      const cx = toCanvasX(s.x ?? 0);
      const cy = toCanvasY(s.y ?? 0);
      const pop = s.population ?? '';
      const sid = s.id ?? s.sampleId;
      const color = POPULATION_COLORS[pop] ?? '#94a3b8';

      ctx.beginPath();
      ctx.arc(cx, cy, sid === hoveredSample ? 6 : 4, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.globalAlpha = sid === hoveredSample ? 1.0 : 0.7;
      ctx.fill();
      ctx.globalAlpha = 1.0;
    }

    // Axis labels
    ctx.fillStyle = '#64748b';
    ctx.font = '12px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText(`PC${pcX} (${varX.toFixed(1)}%)`, pad.left + plotW / 2, h - 8);
    ctx.save();
    ctx.translate(14, pad.top + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(`PC${pcY} (${varY.toFixed(1)}%)`, 0, 0);
    ctx.restore();

    // Store mapping for hover detection
    (canvas as unknown as Record<string, unknown>)._pcaData = { samples, toCanvasX, toCanvasY };
  }, [samples, pcX, pcY, varX, varY, hoveredSample]);

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const pData = (canvas as unknown as Record<string, unknown>)._pcaData as {
      samples: Array<{ x?: number; y?: number; id?: string; sampleId: string; population?: string }>;
      toCanvasX: (v: number) => number;
      toCanvasY: (v: number) => number;
    } | undefined;
    if (!pData) return;

    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;

    let found: string | null = null;
    for (const s of pData.samples) {
      const cx = pData.toCanvasX(s.x ?? 0);
      const cy = pData.toCanvasY(s.y ?? 0);
      const sid = s.id ?? s.sampleId;
      if (Math.hypot(mx - cx, my - cy) < 8) {
        found = sid;
        setTooltip({ x: e.clientX, y: e.clientY, text: `${sid} (${s.population})` });
        break;
      }
    }
    if (!found) setTooltip(null);
    setHoveredSample(found);
  };

  return (
    <div className="max-w-6xl mx-auto">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between mb-6">
        <div>
          <h1 className="text-xl md:text-2xl font-bold text-slate-900">PCA Analysis</h1>
          <p className="text-slate-500 text-sm mt-1">
            {samples.length} samples from 5 Indian populations
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="text-sm text-slate-600">X:</label>
          <select value={pcX} onChange={(e) => setPcX(Number(e.target.value))} className="px-2 py-1.5 border border-slate-300 rounded-lg text-sm">
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>PC{n}</option>)}
          </select>
          <label className="text-sm text-slate-600">Y:</label>
          <select value={pcY} onChange={(e) => setPcY(Number(e.target.value))} className="px-2 py-1.5 border border-slate-300 rounded-lg text-sm">
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>PC{n}</option>)}
          </select>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-2 md:gap-4 mb-4">
        {Object.entries(POPULATION_NAMES).map(([code, name]) => (
          <div key={code} className="flex items-center gap-1.5 text-xs">
            <div className="w-3 h-3 rounded-full" style={{ backgroundColor: POPULATION_COLORS[code] }} />
            <span className="text-slate-600">{code} - {name}</span>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-2 relative">
        {isLoading ? (
          <div className="h-[320px] md:h-[500px] flex items-center justify-center text-slate-400">Loading PCA data...</div>
        ) : (
          <canvas
            ref={canvasRef}
            className="w-full h-[320px] md:h-[500px]"
            onMouseMove={handleMouseMove}
            onMouseLeave={() => { setHoveredSample(null); setTooltip(null); }}
          />
        )}
        {tooltip && (
          <div
            className="fixed bg-slate-800 text-white text-xs px-2 py-1 rounded pointer-events-none z-50"
            style={{ left: tooltip.x + 12, top: tooltip.y - 8 }}
          >
            {tooltip.text}
          </div>
        )}
      </div>
    </div>
  );
}
