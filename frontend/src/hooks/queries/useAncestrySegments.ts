import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function useAncestrySegments(sampleId: string | null, chr?: number, start?: number, end?: number) {
  return useQuery({
    queryKey: ['samples', sampleId, 'segments', { chr, start, end }],
    queryFn: () => api.fetchSegments(sampleId!, chr, start, end),
    enabled: !!sampleId,
    staleTime: Infinity,
  });
}
