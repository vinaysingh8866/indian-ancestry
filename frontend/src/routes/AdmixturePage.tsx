import { useState, useRef, useEffect } from 'react';
import { useAdmixture } from '../hooks/queries/useAdmixture';
import { POPULATION_COLORS } from '../lib/constants';

const COMPONENT_COLORS = [
  '#3b82f6', // blue
  '#ef4444', // red
  '#10b981', // emerald
  '#f59e0b', // amber
  '#8b5cf6', // purple
  '#ec4899', // pink
  '#14b8a6', // teal
  '#f97316', // orange
];

export default function AdmixturePage() {
  const [k, setK] = useState(3);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const { data, isLoading } = useAdmixture(k);
  const samples = data?.samples;
  const availableK = data?.available_k ?? [2, 3, 4, 5, 6, 7, 8];

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !samples || samples.length === 0) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    const pad = { top: 10, right: 10, bottom: 50, left: 10 };
    const plotW = w - pad.left - pad.right;
    const plotH = h - pad.top - pad.bottom;

    // Sort by population, then by first component
    const sorted = [...samples].sort((a, b) => {
      if (a.population !== b.population) return a.population.localeCompare(b.population);
      return (b.components[0] ?? 0) - (a.components[0] ?? 0);
    });

    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, w, h);

    const barW = plotW / sorted.length;

    // Draw bars
    for (let i = 0; i < sorted.length; i++) {
      const s = sorted[i];
      const x = pad.left + i * barW;
      let yOffset = 0;

      for (let c = 0; c < s.components.length; c++) {
        const proportion = s.components[c];
        const barH = proportion * plotH;
        ctx.fillStyle = COMPONENT_COLORS[c % COMPONENT_COLORS.length];
        ctx.fillRect(x, pad.top + yOffset, Math.max(barW - 0.3, 0.5), barH);
        yOffset += barH;
      }
    }

    // Draw population labels
    ctx.fillStyle = '#64748b';
    ctx.font = '11px system-ui';
    ctx.textAlign = 'center';

    let lastPop = '';
    let popStart = 0;
    for (let i = 0; i <= sorted.length; i++) {
      const pop = i < sorted.length ? sorted[i].population : '';
      if (pop !== lastPop && lastPop !== '') {
        const midX = pad.left + (popStart + i) / 2 * barW;
        ctx.fillText(lastPop, midX, pad.top + plotH + 16);

        // Separator line
        if (i < sorted.length) {
          ctx.strokeStyle = '#e2e8f0';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(pad.left + i * barW, pad.top);
          ctx.lineTo(pad.left + i * barW, pad.top + plotH);
          ctx.stroke();
        }
        popStart = i;
      }
      lastPop = pop;
    }

    // Population color indicators
    let labelStart = 0;
    let prevPop = sorted[0]?.population ?? '';
    for (let i = 0; i <= sorted.length; i++) {
      const pop = i < sorted.length ? sorted[i].population : '';
      if (pop !== prevPop) {
        const x1 = pad.left + labelStart * barW;
        const x2 = pad.left + i * barW;
        ctx.fillStyle = POPULATION_COLORS[prevPop] ?? '#94a3b8';
        ctx.fillRect(x1, pad.top + plotH + 22, x2 - x1, 3);
        labelStart = i;
      }
      prevPop = pop;
    }
  }, [samples, k]);

  return (
    <div className="max-w-6xl mx-auto">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between mb-6">
        <div>
          <h1 className="text-xl md:text-2xl font-bold text-slate-900">ADMIXTURE Analysis</h1>
          <p className="text-slate-500 text-sm mt-1">
            Global ancestry proportions — {samples?.length ?? 0} samples, K={k}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">K =</label>
          <select
            value={k}
            onChange={(e) => setK(Number(e.target.value))}
            className="px-3 py-1.5 border border-slate-300 rounded-lg text-sm"
          >
            {availableK.map((n) => (
              <option key={n} value={n}>{n}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-2 md:gap-4 mb-4">
        {Array.from({ length: k }, (_, i) => (
          <div key={i} className="flex items-center gap-1.5 text-xs">
            <div className="w-3 h-3 rounded" style={{ backgroundColor: COMPONENT_COLORS[i] }} />
            <span className="text-slate-600">Component {i + 1}</span>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-2">
        {isLoading ? (
          <div className="h-[280px] md:h-[400px] flex items-center justify-center text-slate-400">Loading ADMIXTURE data...</div>
        ) : (
          <canvas
            ref={canvasRef}
            className="w-full h-[280px] md:h-[400px]"
          />
        )}
      </div>
    </div>
  );
}
