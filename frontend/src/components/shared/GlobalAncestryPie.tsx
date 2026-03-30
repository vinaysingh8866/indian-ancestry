interface Props {
  steppe: number;
  aasi: number;
  ivc?: number;
  size?: number;
}

function arcPath(cx: number, cy: number, r: number, startAngle: number, endAngle: number): string {
  if (endAngle - startAngle >= 360) {
    // Full circle — use two half-arcs to avoid degenerate SVG path
    const mid = startAngle + 180;
    return arcPath(cx, cy, r, startAngle, mid) + ' ' + arcPath(cx, cy, r, mid, endAngle);
  }
  const toRad = (deg: number) => ((deg - 90) * Math.PI) / 180;
  const x1 = cx + r * Math.cos(toRad(startAngle));
  const y1 = cy + r * Math.sin(toRad(startAngle));
  const x2 = cx + r * Math.cos(toRad(endAngle));
  const y2 = cy + r * Math.sin(toRad(endAngle));
  const largeArc = endAngle - startAngle > 180 ? 1 : 0;
  return `M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2} Z`;
}

export function GlobalAncestryPie({ steppe, aasi, ivc, size = 80 }: Props) {
  const r = size / 2;
  const outerR = r * 0.85;
  const ivcVal = ivc ?? Math.max(0, 1 - steppe - aasi);

  // Slices: Steppe (blue), IVC (emerald), AASI (red)
  const slices = [
    { value: steppe, color: '#3b82f6', label: 'Steppe' },
    { value: ivcVal, color: '#10b981', label: 'IVC' },
    { value: aasi, color: '#ef4444', label: 'AASI' },
  ].filter((s) => s.value > 0.001);

  let angle = 0;
  const paths = slices.map((s) => {
    const start = angle;
    const sweep = s.value * 360;
    angle += sweep;
    return { ...s, d: arcPath(r, r, outerR, start, start + sweep) };
  });

  // Find largest component for center label
  const largest = slices.reduce((a, b) => (a.value > b.value ? a : b), slices[0]);

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <title>
        Steppe: {(steppe * 100).toFixed(0)}% / IVC: {(ivcVal * 100).toFixed(0)}% / AASI: {(aasi * 100).toFixed(0)}%
      </title>
      {paths.map((p) => (
        <path key={p.label} d={p.d} fill={p.color} />
      ))}
      {/* Center label */}
      <circle cx={r} cy={r} r={r * 0.45} fill="white" />
      <text x={r} y={r - 4} textAnchor="middle" fontSize="10" fontWeight="bold" fill="#334155">
        {(largest.value * 100).toFixed(0)}%
      </text>
      <text x={r} y={r + 8} textAnchor="middle" fontSize="8" fill="#94a3b8">
        {largest.label}
      </text>
    </svg>
  );
}
