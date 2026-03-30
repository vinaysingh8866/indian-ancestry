import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function usePCA(pcX = 1, pcY = 2) {
  return useQuery({
    queryKey: ['pca', pcX, pcY],
    queryFn: () => api.fetchPCA(pcX, pcY),
    staleTime: Infinity,
  });
}
