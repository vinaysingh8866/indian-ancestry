import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function useSelectionScan() {
  return useQuery({
    queryKey: ['selection-scan'],
    queryFn: api.fetchSelectionScan,
    staleTime: Infinity,
  });
}
