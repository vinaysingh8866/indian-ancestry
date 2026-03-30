import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function useSampleDetail(sampleId: string | null) {
  return useQuery({
    queryKey: ['samples', sampleId],
    queryFn: () => api.fetchSample(sampleId!),
    enabled: !!sampleId,
    staleTime: Infinity,
  });
}
