import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function usePopulations() {
  return useQuery({
    queryKey: ['populations'],
    queryFn: api.fetchPopulations,
    staleTime: Infinity,
  });
}
