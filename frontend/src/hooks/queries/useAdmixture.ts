import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function useAdmixture(k: number) {
  return useQuery({
    queryKey: ['admixture', k],
    queryFn: () => api.fetchAdmixture(k),
    staleTime: Infinity,
  });
}
