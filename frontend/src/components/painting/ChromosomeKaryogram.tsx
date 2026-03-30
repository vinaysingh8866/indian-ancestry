import { useCanvasResize } from '../../hooks/useCanvasResize';
import { CHROMOSOME_LENGTHS, ANCESTRY_COLORS } from '../../lib/constants';

interface Props {
  sampleId: string;
}

export function ChromosomeKaryogram({ sampleId }: Props) {
  const { containerRef, dimensions } = useCanvasResize();
  const chromosomes = Object.keys(CHROMOSOME_LENGTHS).map(Number);
  const maxLength = Math.max(...Object.values(CHROMOSOME_LENGTHS));
  const barHeight = 18;
  const gap = 6;
  const labelWidth = 40;
  const barWidth = dimensions.width - labelWidth - 20;

  return (
    <div ref={containerRef} className="w-full min-h-[400px] md:min-h-[600px]">
      <svg width={dimensions.width} height={chromosomes.length * (barHeight + gap) + 40}>
        {chromosomes.map((chr, i) => {
          const chrLen = CHROMOSOME_LENGTHS[chr];
          const width = (chrLen / maxLength) * barWidth;
          const y = i * (barHeight + gap) + 20;

          return (
            <g key={chr}>
              <text x={0} y={y + barHeight / 2 + 4} fontSize="11" fill="#64748b" fontFamily="monospace">
                {chr}
              </text>
              <rect
                x={labelWidth}
                y={y}
                width={width}
                height={barHeight}
                rx={4}
                fill="#e2e8f0"
                stroke="#cbd5e1"
                strokeWidth={0.5}
              />
              <text
                x={labelWidth + width + 6}
                y={y + barHeight / 2 + 4}
                fontSize="9"
                fill="#94a3b8"
              >
                {(chrLen / 1_000_000).toFixed(0)} Mb
              </text>
            </g>
          );
        })}
        {/* Legend */}
        <g transform={`translate(${labelWidth}, ${chromosomes.length * (barHeight + gap) + 20})`}>
          <rect width={12} height={12} fill={ANCESTRY_COLORS.Steppe} rx={2} />
          <text x={16} y={10} fontSize="10" fill="#64748b">Steppe</text>
          <rect x={65} width={12} height={12} fill={ANCESTRY_COLORS.AASI} rx={2} />
          <text x={81} y={10} fontSize="10" fill="#64748b">AASI</text>
          <rect x={120} width={12} height={12} fill={ANCESTRY_COLORS.IVC} rx={2} />
          <text x={136} y={10} fontSize="10" fill="#64748b">IVC</text>
        </g>
      </svg>
      <p className="text-xs text-slate-400 mt-2 text-center">
        Ancestry segments will render after running the local ancestry pipeline for {sampleId}
      </p>
    </div>
  );
}
