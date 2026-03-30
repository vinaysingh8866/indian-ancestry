import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function usePipelineStatus() {
  return useQuery({
    queryKey: ['pipeline', 'status'],
    queryFn: api.fetchPipelineStatus,
    refetchInterval: 5000,
  });
}
