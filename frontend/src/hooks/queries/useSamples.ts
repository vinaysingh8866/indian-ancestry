import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function useSamples() {
  return useQuery({
    queryKey: ['samples'],
    queryFn: api.fetchSamples,
    staleTime: Infinity,
  });
}
