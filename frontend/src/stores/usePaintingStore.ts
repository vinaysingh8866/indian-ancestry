import { create } from 'zustand';

interface PaintingState {
  zoomedChromosome: number | null;
  zoomRange: { start: number; end: number } | null;
  setZoom: (chr: number | null, range?: { start: number; end: number }) => void;
  resetZoom: () => void;
}

export const usePaintingStore = create<PaintingState>((set) => ({
  zoomedChromosome: null,
  zoomRange: null,
  setZoom: (chr, range) => set({ zoomedChromosome: chr, zoomRange: range ?? null }),
  resetZoom: () => set({ zoomedChromosome: null, zoomRange: null }),
}));
