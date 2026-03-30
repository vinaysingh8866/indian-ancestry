export interface Sample {
  id: string;
  population: string;
  region: string;
  globalAncestry: { steppe: number; aasi: number; ivc: number };
}

export interface AncestrySegment {
  chromosome: number;
  startBp: number;
  endBp: number;
  ancestry: 'Steppe' | 'AASI' | 'IVC' | 'UNKNOWN';
  confidence: number;
  snpCount: number;
}

export interface AdmixtureResult {
  sampleId: string;
  population: string;
  components: number[];
}

export interface PCAPoint {
  sampleId: string;
  id?: string;
  population: string;
  coordinates: number[];
  x?: number;
  y?: number;
}

export interface SelectionScanPoint {
  chromosome: number;
  position: number;
  zScore: number;
  gene?: string;
}

export interface GeneAnnotation {
  symbol: string;
  chromosome: number;
  startBp: number;
  endBp: number;
  strand: '+' | '-';
  description: string;
}

export type StageStatus = 'pending' | 'running' | 'completed' | 'failed';
export type StageName = 'download' | 'qc' | 'phase' | 'global_ancestry' | 'local_ancestry' | 'analysis';

export interface PipelineStage {
  name: StageName;
  label: string;
  status: StageStatus;
  progress: number;
  startedAt?: string;
  completedAt?: string;
  error?: string;
}

export interface PipelineStatus {
  state: 'idle' | 'running' | 'completed' | 'failed';
  stages: PipelineStage[];
  currentStage?: string;
}

export interface Population {
  id: string;
  name: string;
  region: string;
  sampleCount: number;
  avgSteppe: number;
  avgIvc: number;
  avgAasi: number;
}

// === Consumer Upload Types ===

export interface AncestryResult {
  ivc: number;
  steppe: number;
  aasi: number;
  std_errors: { ivc: number; steppe: number; aasi: number };
  n_snps_used: number;
  n_snps_matched: number;
  closest_population: string;
  log_likelihood: number;
}

export interface PCAResult {
  coordinates: number[];
  n_snps_used: number;
  reference_centroids: Record<string, number[]>;
}

export interface HealthVariantResult {
  rsid: string;
  gene: string;
  category: string;
  condition: string;
  risk_allele: string;
  effect_size_or: number | null;
  significance: string;
  description: string;
  user_genotype: string | null;
  source: 'direct' | 'ancestry_estimated';
  risk_level: string;
  interpretation: string;
  risk_allele_count?: number;
  estimated_risk_freq?: number;
}

export interface HealthCategory {
  id: string;
  name: string;
  description: string;
  variant_count: number;
  risk_summary: 'low' | 'moderate' | 'elevated';
}

export interface HealthResult {
  disclaimer: string;
  categories: HealthCategory[];
  variants: HealthVariantResult[];
}

export interface UploadResult {
  session_id: string;
  ancestry: AncestryResult;
  pca: PCAResult;
  health: HealthResult;
  metadata: {
    format: string;
    n_in_file: number;
    n_matched: number;
    n_ambiguous_skipped: number;
    file_size_bytes?: number;
    filename?: string;
  };
  processing_time_ms: number;
}
