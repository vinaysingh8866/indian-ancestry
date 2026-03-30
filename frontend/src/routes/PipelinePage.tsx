import { StageCard } from '../components/pipeline/StageCard';
import { LogViewer } from '../components/pipeline/LogViewer';
import { usePipelineStore } from '../stores/usePipelineStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { api } from '../lib/api';

const isLocal = typeof window !== 'undefined' && window.location.hostname === 'localhost';

export default function PipelinePage() {
  const { status, logs, addLog } = usePipelineStore();
  useWebSocket(`ws://${window.location.hostname}:3001/api/pipeline/ws`);

  const handleStart = async () => {
    try {
      addLog('[Starting pipeline...]');
      await api.startPipeline();
    } catch (e) {
      addLog(`[Error: ${e instanceof Error ? e.message : 'Unknown error'}]`);
    }
  };

  const handleStop = async () => {
    try {
      addLog('[Stopping pipeline...]');
      await api.stopPipeline();
    } catch (e) {
      addLog(`[Error: ${e instanceof Error ? e.message : 'Unknown error'}]`);
    }
  };

  return (
    <div className="max-w-5xl mx-auto">
      {!isLocal && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 mb-6 text-sm text-amber-800">
          <strong>Cloud deployment</strong> — The pipeline requires bioinformatics tools (plink, bcftools, eagle, RFMix)
          that are only available in the local Docker setup. Use <code className="bg-amber-100 px-1 rounded">docker compose up</code> to run the pipeline locally.
        </div>
      )}

      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between mb-6">
        <div>
          <h1 className="text-xl md:text-2xl font-bold text-slate-900">Pipeline</h1>
          <p className="text-slate-500 text-sm mt-1">
            Run the Steppe-IVC-AASI ancestry inference pipeline
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleStart}
            disabled={status.state === 'running' || !isLocal}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Start Pipeline
          </button>
          <button
            onClick={handleStop}
            disabled={status.state !== 'running' || !isLocal}
            className="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Stop
          </button>
        </div>
      </div>

      {/* Stage Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-6">
        {status.stages.map((stage) => (
          <StageCard key={stage.name} stage={stage} />
        ))}
      </div>

      {/* Logs */}
      <h2 className="text-sm font-semibold text-slate-700 mb-2">Logs</h2>
      <LogViewer logs={logs} />
    </div>
  );
}
