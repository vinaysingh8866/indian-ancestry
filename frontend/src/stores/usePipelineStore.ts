import { create } from 'zustand';
import type { PipelineStatus, PipelineStage } from '../lib/types';

interface PipelineState {
  status: PipelineStatus;
  logs: string[];
  setStatus: (status: PipelineStatus) => void;
  updateStage: (stage: PipelineStage) => void;
  addLog: (line: string) => void;
  clearLogs: () => void;
}

const defaultStatus: PipelineStatus = {
  state: 'idle',
  stages: [
    { name: 'download', label: 'Download Data', status: 'pending', progress: 0 },
    { name: 'qc', label: 'Quality Control', status: 'pending', progress: 0 },
    { name: 'phase', label: 'Phasing', status: 'pending', progress: 0 },
    { name: 'global_ancestry', label: 'Global Ancestry', status: 'pending', progress: 0 },
    { name: 'local_ancestry', label: 'Local Ancestry', status: 'pending', progress: 0 },
    { name: 'analysis', label: 'Analysis', status: 'pending', progress: 0 },
  ],
};

export const usePipelineStore = create<PipelineState>((set) => ({
  status: defaultStatus,
  logs: [],
  setStatus: (status) => set({ status }),
  updateStage: (stage) =>
    set((s) => ({
      status: {
        ...s.status,
        stages: s.status.stages.map((st) => (st.name === stage.name ? stage : st)),
      },
    })),
  addLog: (line) => set((s) => ({ logs: [...s.logs, line] })),
  clearLogs: () => set({ logs: [] }),
}));
