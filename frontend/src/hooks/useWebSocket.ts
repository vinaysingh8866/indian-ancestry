import { useEffect, useRef, useCallback } from 'react';
import { usePipelineStore } from '../stores/usePipelineStore';
import type { StageName } from '../lib/types';
import { STAGE_ORDER } from '../lib/constants';

// Backend stage name → frontend stage name mapping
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

export function useWebSocket(url: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeout = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const reconnectDelay = useRef(1000);
  const { updateStage, addLog, setStatus } = usePipelineStore();

  // Skip WebSocket in production (no WS on Vercel serverless)
  const isLocal = typeof window !== 'undefined' && window.location.hostname === 'localhost';

  const connect = useCallback(() => {
    if (!isLocal) return;
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      reconnectDelay.current = 1000;
      addLog('[Connected to pipeline server]');
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);

        // Handle typed messages if backend sends them
        if (msg.type === 'stage_update') {
          updateStage(msg.stage);
        } else if (msg.type === 'log_line') {
          addLog(msg.message);
        } else if (msg.type === 'pipeline_complete') {
          setStatus({ ...usePipelineStore.getState().status, state: 'completed' });
        } else if (msg.stage !== undefined) {
          // Backend sends { stage, progress, message, level } without a type field
          const name = STAGE_NAME_MAP[msg.stage] ?? (msg.stage as StageName);
          const label = STAGE_ORDER.find((s) => s.name === name)?.label ?? msg.stage;
          const progress: number = msg.progress ?? 0;
          const level: string = msg.level ?? 'info';

          // Derive status from progress and level
          let status: 'pending' | 'running' | 'completed' | 'failed' = 'running';
          if (level === 'error') status = 'failed';
          else if (progress >= 100) status = 'completed';

          updateStage({ name, label, status, progress });

          if (msg.message) {
            addLog(`[${msg.stage}] ${msg.message}`);
          }

          // If a stage failed, update pipeline state
          if (status === 'failed') {
            setStatus({ ...usePipelineStore.getState().status, state: 'failed' });
          }
        } else if (msg.message) {
          addLog(msg.message);
        }
      } catch {
        addLog(event.data);
      }
    };

    ws.onclose = () => {
      reconnectTimeout.current = setTimeout(() => {
        reconnectDelay.current = Math.min(reconnectDelay.current * 2, 30000);
        connect();
      }, reconnectDelay.current);
    };

    ws.onerror = () => ws.close();
  }, [url, updateStage, addLog, setStatus]);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimeout.current);
      wsRef.current?.close();
    };
  }, [connect]);

  return wsRef;
}
