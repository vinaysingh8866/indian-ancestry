export function formatBp(bp: number): string {
  if (bp >= 1_000_000_000) return `${(bp / 1_000_000_000).toFixed(2)} Gb`;
  if (bp >= 1_000_000) return `${(bp / 1_000_000).toFixed(2)} Mb`;
  if (bp >= 1_000) return `${(bp / 1_000).toFixed(1)} kb`;
  return `${bp} bp`;
}

export function formatPercentage(value: number, decimals = 1): string {
  return `${(value * 100).toFixed(decimals)}%`;
}

export function bpToPixel(bp: number, chrLength: number, pixelWidth: number): number {
  return (bp / chrLength) * pixelWidth;
}

export function pixelToBp(pixel: number, chrLength: number, pixelWidth: number): number {
  return Math.round((pixel / pixelWidth) * chrLength);
}
