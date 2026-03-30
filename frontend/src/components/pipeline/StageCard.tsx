import type { PipelineStage } from '../../lib/types';

const statusConfig: Record<string, { color: string; bg: string; icon: string }> = {
  pending: { color: 'text-slate-400', bg: 'bg-slate-100', icon: '\u25CB' },
  running: { color: 'text-blue-600', bg: 'bg-blue-50', icon: '\u25C9' },
  completed: { color: 'text-green-600', bg: 'bg-green-50', icon: '\u2713' },
  failed: { color: 'text-red-600', bg: 'bg-red-50', icon: '\u2715' },
};

export function StageCard({ stage }: { stage: PipelineStage }) {
  const config = statusConfig[stage.status];

  return (
    <div className={`rounded-xl p-4 border ${config.bg} border-slate-200`}>
      <div className="flex items-center justify-between mb-2">
        <span className="font-medium text-sm text-slate-800">{stage.label}</span>
        <span className={`text-lg ${config.color}`}>{config.icon}</span>
      </div>
      {stage.status === 'running' && (
        <div className="w-full bg-slate-200 rounded-full h-2 mt-2">
          <div
            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${stage.progress}%` }}
          />
        </div>
      )}
      {stage.status === 'running' && (
        <span className="text-xs text-slate-500 mt-1 block">{stage.progress}%</span>
      )}
      {stage.status === 'completed' && stage.completedAt && (
        <span className="text-xs text-green-600 mt-1 block">Done</span>
      )}
      {stage.status === 'failed' && stage.error && (
        <span className="text-xs text-red-600 mt-1 block">{stage.error}</span>
      )}
    </div>
  );
}
