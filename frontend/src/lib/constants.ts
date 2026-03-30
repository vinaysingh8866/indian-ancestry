export const CHROMOSOME_LENGTHS: Record<number, number> = {
  1: 248956422, 2: 242193529, 3: 198295559, 4: 190214555,
  5: 181538259, 6: 170805979, 7: 159345973, 8: 145138636,
  9: 138394717, 10: 133797422, 11: 135086622, 12: 133275309,
  13: 114364328, 14: 107043718, 15: 101991189, 16: 90338345,
  17: 83257441, 18: 80373285, 19: 58617616, 20: 64444167,
  21: 46709983, 22: 50818468,
};

export const POPULATION_COLORS: Record<string, string> = {
  PJL: '#8b5cf6',
  GIH: '#3b82f6',
  STU: '#f59e0b',
  ITU: '#ef4444',
  BEB: '#10b981',
  Balochi: '#0ea5e9',
  Brahui: '#d946ef',
  Kalash: '#14b8a6',
  Pathan: '#f97316',
  Sindhi: '#ec4899',
  Makrani: '#a855f7',
  CEU: '#6b7280',
  CHB: '#9ca3af',
};

export const POPULATION_NAMES: Record<string, string> = {
  PJL: 'Punjabi',
  GIH: 'Gujarati',
  STU: 'Tamil',
  ITU: 'Telugu',
  BEB: 'Bengali',
  Balochi: 'Balochi',
  Brahui: 'Brahui',
  Kalash: 'Kalash',
  Pathan: 'Pathan',
  Sindhi: 'Sindhi',
  Makrani: 'Makrani',
  CEU: 'European (ref)',
  CHB: 'Han Chinese (ref)',
};

export const POPULATION_REGIONS: Record<string, string> = {
  PJL: 'Punjab',
  GIH: 'Gujarat, Western India',
  STU: 'Tamil Nadu / Sri Lanka',
  ITU: 'Andhra Pradesh / Telangana',
  BEB: 'Bengal / Bangladesh',
  Balochi: 'Balochistan',
  Brahui: 'Balochistan',
  Kalash: 'Chitral, Pakistan',
  Pathan: 'Khyber Pakhtunkhwa',
  Sindhi: 'Sindh, Pakistan',
  Makrani: 'Makran Coast',
  CEU: 'Northern Europe',
  CHB: 'Beijing, China',
};

export const ANCESTRY_COLORS: Record<string, string> = {
  Steppe: '#3b82f6',
  AASI: '#ef4444',
  IVC: '#10b981',
  UNKNOWN: '#9ca3af',
};

export const STAGE_ORDER: Array<{ name: string; label: string }> = [
  { name: 'download', label: 'Download Data' },
  { name: 'qc', label: 'Quality Control' },
  { name: 'phase', label: 'Phasing' },
  { name: 'global_ancestry', label: 'Global Ancestry' },
  { name: 'local_ancestry', label: 'Local Ancestry' },
  { name: 'analysis', label: 'Analysis' },
];

export const MOCK_SAMPLES = [
  { id: 'NA20845', population: 'GIH', region: 'Gujarat', globalAncestry: { steppe: 0.62, aasi: 0.35, ivc: 0.03 } },
  { id: 'NA20846', population: 'GIH', region: 'Gujarat', globalAncestry: { steppe: 0.58, aasi: 0.39, ivc: 0.03 } },
  { id: 'NA20847', population: 'GIH', region: 'Gujarat', globalAncestry: { steppe: 0.65, aasi: 0.32, ivc: 0.03 } },
  { id: 'HG03006', population: 'BEB', region: 'Bangladesh', globalAncestry: { steppe: 0.52, aasi: 0.41, ivc: 0.07 } },
  { id: 'HG03007', population: 'BEB', region: 'Bangladesh', globalAncestry: { steppe: 0.49, aasi: 0.43, ivc: 0.08 } },
  { id: 'HG03642', population: 'STU', region: 'Sri Lanka', globalAncestry: { steppe: 0.31, aasi: 0.66, ivc: 0.03 } },
  { id: 'HG03643', population: 'STU', region: 'Sri Lanka', globalAncestry: { steppe: 0.28, aasi: 0.69, ivc: 0.03 } },
  { id: 'HG03644', population: 'STU', region: 'Sri Lanka', globalAncestry: { steppe: 0.33, aasi: 0.64, ivc: 0.03 } },
  { id: 'HG03787', population: 'ITU', region: 'Telangana', globalAncestry: { steppe: 0.39, aasi: 0.58, ivc: 0.03 } },
  { id: 'HG03788', population: 'ITU', region: 'Telangana', globalAncestry: { steppe: 0.42, aasi: 0.55, ivc: 0.03 } },
  { id: 'HG03789', population: 'ITU', region: 'Telangana', globalAncestry: { steppe: 0.37, aasi: 0.60, ivc: 0.03 } },
  { id: 'HG02571', population: 'PJL', region: 'Punjab', globalAncestry: { steppe: 0.71, aasi: 0.25, ivc: 0.04 } },
  { id: 'HG02572', population: 'PJL', region: 'Punjab', globalAncestry: { steppe: 0.68, aasi: 0.28, ivc: 0.04 } },
  { id: 'HG02573', population: 'PJL', region: 'Punjab', globalAncestry: { steppe: 0.73, aasi: 0.23, ivc: 0.04 } },
  { id: 'HG02574', population: 'PJL', region: 'Punjab', globalAncestry: { steppe: 0.69, aasi: 0.27, ivc: 0.04 } },
];
