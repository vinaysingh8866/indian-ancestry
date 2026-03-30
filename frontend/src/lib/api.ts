import type {
  Sample,
  AncestrySegment,
  AdmixtureResult,
  PCAPoint,
  SelectionScanPoint,
  GeneAnnotation,
  PipelineStatus,
  PipelineStage,
  Population,
  UploadResult,
  StageName,
} from './types';
import { STAGE_ORDER } from './constants';

const BASE_URL = '/api';

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${url}`);
  if (!res.ok) throw new Error(`API error: ${res.status} ${res.statusText}`);
  return res.json();
}

async function postJson<T>(url: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${url}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(`API error: ${res.status} ${res.statusText}`);
  return res.json();
}

// --- Backend stage name → frontend stage name mapping ---
const STAGE_NAME_MAP: Record<string, StageName> = {
  download: 'download',
  quality_control: 'qc',
  phasing: 'phase',
  phase: 'phase',
  qc: 'qc',
  global_ancestry: 'global_ancestry',
  local_ancestry: 'local_ancestry',
  analysis: 'analysis',
};

function mapStageName(raw: string): StageName {
  return STAGE_NAME_MAP[raw] ?? (raw as StageName);
}

function stageLabel(name: StageName): string {
  return STAGE_ORDER.find((s) => s.name === name)?.label ?? name;
}

export const api = {
  fetchSamples: async (): Promise<Sample[]> => {
    const data = await fetchJson<{ samples: Sample[]; total: number }>('/samples');
    return data.samples;
  },

  fetchSample: async (id: string): Promise<Sample> => {
    const data = await fetchJson<{
      id: string;
      population: string;
      region: string;
      ancestry?: { steppe_proportion?: number; aasi_proportion?: number };
      globalAncestry?: { steppe: number; aasi: number; ivc: number };
    }>(`/samples/${id}`);

    // Backend may return ancestry as { steppe_proportion, aasi_proportion } — normalize
    if (data.globalAncestry) {
      return data as Sample;
    }
    const steppe = data.ancestry?.steppe_proportion ?? 0;
    const aasi = data.ancestry?.aasi_proportion ?? 0;
    const ivc = Math.max(0, 1 - steppe - aasi);
    return {
      id: data.id,
      population: data.population,
      region: data.region,
      globalAncestry: { steppe, aasi, ivc },
    };
  },

  fetchSegments: async (
    id: string,
    chr?: number,
    start?: number,
    end?: number,
  ): Promise<AncestrySegment[]> => {
    const params = new URLSearchParams();
    if (chr !== undefined) params.set('chr', String(chr));
    if (start !== undefined) params.set('start', String(start));
    if (end !== undefined) params.set('end', String(end));
    const qs = params.toString();
    const data = await fetchJson<{
      segments: Array<{
        chromosome: number;
        start_bp: number;
        end_bp: number;
        ancestry: string;
        confidence: number;
        snp_count: number;
      }>;
    }>(`/samples/${id}/segments${qs ? `?${qs}` : ''}`);

    return data.segments.map((s) => ({
      chromosome: s.chromosome,
      startBp: s.start_bp,
      endBp: s.end_bp,
      ancestry: s.ancestry as AncestrySegment['ancestry'],
      confidence: s.confidence,
      snpCount: s.snp_count,
    }));
  },

  fetchAdmixture: async (k: number): Promise<{ samples: AdmixtureResult[]; available_k: number[] }> => {
    const data = await fetchJson<{
      k: number;
      samples: Array<{
        id: string;
        population: string;
        proportions?: Record<string, number>;
        components?: number[];
      }>;
      total: number;
      available_k: number[];
    }>(`/admixture?k=${k}`);

    const samples: AdmixtureResult[] = data.samples.map((s) => ({
      sampleId: s.id,
      population: s.population,
      components: s.components ?? Object.values(s.proportions ?? {}),
    }));

    return { samples, available_k: data.available_k ?? [] };
  },

  fetchPCA: async (pcX = 1, pcY = 2): Promise<PCAPoint[]> => {
    const data = await fetchJson<{
      samples: PCAPoint[];
      total: number;
      variance_explained: number[];
      var_x: number;
      var_y: number;
    }>(`/pca?components=${pcX},${pcY}`);
    return data.samples;
  },

  fetchPCAMeta: async (pcX = 1, pcY = 2) => {
    return fetchJson<{
      samples: PCAPoint[];
      total: number;
      variance_explained: number[];
      var_x: number;
      var_y: number;
      pc_x: number;
      pc_y: number;
    }>(`/pca?components=${pcX},${pcY}`);
  },

  fetchSelectionScan: async (): Promise<SelectionScanPoint[]> => {
    const data = await fetchJson<{
      results: Array<{
        chromosome: number;
        position: number;
        z_score: number;
        gene?: string;
      }>;
    }>('/selection-scan');

    return data.results.map((r) => ({
      chromosome: r.chromosome,
      position: r.position,
      zScore: r.z_score,
      gene: r.gene,
    }));
  },

  fetchGenes: async (
    chr: number,
    start: number,
    end: number,
  ): Promise<GeneAnnotation[]> => {
    const data = await fetchJson<{
      genes: Array<{
        symbol: string;
        chromosome: number;
        start: number;
        end: number;
        strand: '+' | '-';
        description: string;
      }>;
    }>(`/genes?chr=${chr}&start=${start}&end=${end}`);

    return data.genes.map((g) => ({
      symbol: g.symbol,
      chromosome: g.chromosome,
      startBp: g.start,
      endBp: g.end,
      strand: g.strand,
      description: g.description,
    }));
  },

  fetchPopulations: async (): Promise<Population[]> => {
    const data = await fetchJson<{
      populations: Array<{
        code: string;
        name: string;
        region: string;
        n_samples: number;
        mean_steppe: number;
        mean_ivc: number;
        mean_aasi: number;
        std_steppe: number;
      }>;
    }>('/populations');
    return data.populations.map((p) => ({
      id: p.code,
      name: p.name,
      region: p.region,
      sampleCount: p.n_samples,
      avgSteppe: p.mean_steppe,
      avgIvc: p.mean_ivc ?? 0,
      avgAasi: p.mean_aasi,
    }));
  },

  fetchPipelineStatus: async (): Promise<PipelineStatus> => {
    const data = await fetchJson<{
      state: string;
      stages: Array<{
        stage: string;
        state: string;
        progress: number;
        started_at?: string;
        completed_at?: string;
        error?: string;
      }>;
    }>('/pipeline/status');

    return {
      state: data.state as PipelineStatus['state'],
      stages: data.stages.map((s): PipelineStage => {
        const name = mapStageName(s.stage);
        return {
          name,
          label: stageLabel(name),
          status: s.state as PipelineStage['status'],
          progress: s.progress,
          startedAt: s.started_at,
          completedAt: s.completed_at,
          error: s.error,
        };
      }),
    };
  },

  startPipeline: async (): Promise<{ id: string }> => {
    const data = await postJson<{ message: string; state: string }>('/pipeline/start');
    return { id: data.state };
  },

  stopPipeline: async (): Promise<{ stopped: boolean }> => {
    const data = await postJson<{ message: string; state: string }>('/pipeline/stop');
    return { stopped: data.state === 'idle' };
  },

  // Consumer upload — goes through /api on Vercel, proxied in local dev
  uploadGenotype: async (file: File): Promise<UploadResult> => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await fetch(`${BASE_URL}/consumer/analyze`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`Upload failed: ${res.status} ${text}`);
    }
    return res.json();
  },

  fetchReferencePopulations: async () => {
    const res = await fetch(`${BASE_URL}/consumer/reference-populations`);
    if (!res.ok) throw new Error('Failed to fetch reference populations');
    return res.json();
  },
};
