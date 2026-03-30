import { create } from 'zustand';

interface AppState {
  selectedSampleId: string | null;
  setSelectedSampleId: (id: string | null) => void;
  sidebarCollapsed: boolean;
  toggleSidebar: () => void;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
}

export const useAppStore = create<AppState>((set) => ({
  selectedSampleId: null,
  setSelectedSampleId: (id) => set({ selectedSampleId: id }),
  sidebarCollapsed: false,
  toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  sidebarOpen: false,
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
}));
