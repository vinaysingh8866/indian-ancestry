/**
 * Tests for API transform layer.
 * Verifies that snake_case backend responses are correctly mapped to camelCase frontend types.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { api } from '../lib/api';

// Mock global fetch
const mockFetch = vi.fn();
vi.stubGlobal('fetch', mockFetch);

function jsonResponse(data: unknown) {
  return { ok: true, status: 200, statusText: 'OK', json: () => Promise.resolve(data), text: () => Promise.resolve('') };
}

beforeEach(() => {
  mockFetch.mockReset();
});

describe('api.fetchSegments', () => {
  it('unwraps data.segments and maps snake_case to camelCase', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      sample_id: 'NA20845',
      chromosome: 1,
      segments: [
        { chromosome: 1, start_bp: 0, end_bp: 15000000, ancestry: 'Steppe', confidence: 0.95, snp_count: 3000 },
        { chromosome: 1, start_bp: 15000000, end_bp: 23000000, ancestry: 'AASI', confidence: 0.88, snp_count: 1600 },
      ],
      summary: { n_segments: 2 },
    }));

    const segments = await api.fetchSegments('NA20845', 1);

    expect(segments).toHaveLength(2);
    expect(segments[0]).toEqual({
      chromosome: 1,
      startBp: 0,
      endBp: 15000000,
      ancestry: 'Steppe',
      confidence: 0.95,
      snpCount: 3000,
    });
    // Verify no snake_case keys leak through
    expect(segments[0]).not.toHaveProperty('start_bp');
    expect(segments[0]).not.toHaveProperty('end_bp');
    expect(segments[0]).not.toHaveProperty('snp_count');
  });
});

describe('api.fetchSelectionScan', () => {
  it('unwraps data.results and maps z_score to zScore', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      genome_wide_steppe_proportion: 0.55,
      significance_threshold: 3.0,
      results: [
        { chromosome: 2, position: 136000000, z_score: 4.2, gene: 'LCT' },
      ],
    }));

    const results = await api.fetchSelectionScan();

    expect(results).toHaveLength(1);
    expect(results[0]).toEqual({
      chromosome: 2,
      position: 136000000,
      zScore: 4.2,
      gene: 'LCT',
    });
    expect(results[0]).not.toHaveProperty('z_score');
  });
});

describe('api.fetchGenes', () => {
  it('unwraps data.genes and maps start/end to startBp/endBp', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      region: { chromosome: 2, start: 135000000, end: 137000000 },
      genes: [
        { symbol: 'LCT', chromosome: 2, start: 135787850, end: 135837183, strand: '-', description: 'Lactase' },
      ],
    }));

    const genes = await api.fetchGenes(2, 135000000, 137000000);

    expect(genes).toHaveLength(1);
    expect(genes[0]).toEqual({
      symbol: 'LCT',
      chromosome: 2,
      startBp: 135787850,
      endBp: 135837183,
      strand: '-',
      description: 'Lactase',
    });
    expect(genes[0]).not.toHaveProperty('start');
    expect(genes[0]).not.toHaveProperty('end');
  });
});

describe('api.fetchSample', () => {
  it('maps ancestry.steppe_proportion to globalAncestry.steppe and computes ivc', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      id: 'NA20845',
      population: 'GIH',
      region: 'Gujarat',
      ancestry: { steppe_proportion: 0.62, aasi_proportion: 0.35 },
    }));

    const sample = await api.fetchSample('NA20845');

    expect(sample.id).toBe('NA20845');
    expect(sample.globalAncestry.steppe).toBe(0.62);
    expect(sample.globalAncestry.aasi).toBe(0.35);
    expect(sample.globalAncestry.ivc).toBeCloseTo(0.03, 2);
    expect(sample).not.toHaveProperty('ancestry');
  });

  it('passes through globalAncestry if already present', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      id: 'NA20845',
      population: 'GIH',
      region: 'Gujarat',
      globalAncestry: { steppe: 0.62, aasi: 0.35, ivc: 0.03 },
    }));

    const sample = await api.fetchSample('NA20845');
    expect(sample.globalAncestry).toEqual({ steppe: 0.62, aasi: 0.35, ivc: 0.03 });
  });
});

describe('api.fetchPipelineStatus', () => {
  it('maps stage field names and backend stage names', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({
      state: 'running',
      stages: [
        { stage: 'download', state: 'completed', progress: 100, started_at: '2025-01-01T00:00:00Z', completed_at: '2025-01-01T00:01:00Z', error: null },
        { stage: 'quality_control', state: 'running', progress: 50, started_at: '2025-01-01T00:01:00Z', completed_at: null, error: null },
        { stage: 'phasing', state: 'pending', progress: 0, started_at: null, completed_at: null, error: null },
      ],
    }));

    const status = await api.fetchPipelineStatus();

    expect(status.state).toBe('running');
    expect(status.stages).toHaveLength(3);

    // download stays as download
    expect(status.stages[0].name).toBe('download');
    expect(status.stages[0].label).toBe('Download Data');
    expect(status.stages[0].status).toBe('completed');
    expect(status.stages[0].startedAt).toBe('2025-01-01T00:00:00Z');
    expect(status.stages[0].completedAt).toBe('2025-01-01T00:01:00Z');

    // quality_control -> qc
    expect(status.stages[1].name).toBe('qc');
    expect(status.stages[1].label).toBe('Quality Control');
    expect(status.stages[1].status).toBe('running');
    expect(status.stages[1].progress).toBe(50);

    // phasing -> phase
    expect(status.stages[2].name).toBe('phase');
    expect(status.stages[2].label).toBe('Phasing');

    // Verify no snake_case keys
    expect(status.stages[0]).not.toHaveProperty('started_at');
    expect(status.stages[0]).not.toHaveProperty('completed_at');
  });
});

describe('api.startPipeline', () => {
  it('returns { id } from backend state', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({ message: 'Pipeline started', state: 'running' }));

    const result = await api.startPipeline();
    expect(result).toEqual({ id: 'running' });
  });
});

describe('api.stopPipeline', () => {
  it('returns { stopped: true } when state is idle', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({ message: 'Pipeline stop requested', state: 'idle' }));

    const result = await api.stopPipeline();
    expect(result).toEqual({ stopped: true });
  });

  it('returns { stopped: false } when state is not idle', async () => {
    mockFetch.mockResolvedValueOnce(jsonResponse({ message: 'Pipeline stop requested', state: 'running' }));

    const result = await api.stopPipeline();
    expect(result).toEqual({ stopped: false });
  });
});
