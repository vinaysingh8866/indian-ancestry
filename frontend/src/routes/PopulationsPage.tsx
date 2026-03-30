import { usePopulations } from '../hooks/queries/usePopulations';
import { POPULATION_COLORS } from '../lib/constants';

export default function PopulationsPage() {
  const { data: populations, isLoading } = usePopulations();

  return (
    <div className="max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold text-slate-900 mb-1">Population Comparison</h1>
      <p className="text-slate-500 text-sm mb-6">Compare ancestry distributions across Indian populations</p>

      {isLoading && (
        <div className="text-center text-slate-400 py-8">Loading population data...</div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {(populations ?? []).map((pop) => (
          <div key={pop.id} className="bg-white rounded-xl border border-slate-200 p-4">
            <div className="flex items-center gap-2 mb-3">
              <div
                className="w-3 h-3 rounded-full"
                style={{ backgroundColor: POPULATION_COLORS[pop.id] }}
              />
              <span className="font-semibold text-sm text-slate-800">{pop.id}</span>
            </div>
            <p className="text-xs text-slate-500 mb-3">{pop.name}</p>
            <div className="space-y-2">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-blue-600">Steppe</span>
                  <span className="text-blue-600 font-medium">{(pop.avgSteppe * 100).toFixed(1)}%</span>
                </div>
                <div className="h-2 bg-slate-100 rounded-full">
                  <div className="h-2 bg-blue-500 rounded-full" style={{ width: `${pop.avgSteppe * 100}%` }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-emerald-600">IVC</span>
                  <span className="text-emerald-600 font-medium">{(pop.avgIvc * 100).toFixed(1)}%</span>
                </div>
                <div className="h-2 bg-slate-100 rounded-full">
                  <div className="h-2 bg-emerald-500 rounded-full" style={{ width: `${pop.avgIvc * 100}%` }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-red-500">AASI</span>
                  <span className="text-red-500 font-medium">{(pop.avgAasi * 100).toFixed(1)}%</span>
                </div>
                <div className="h-2 bg-slate-100 rounded-full">
                  <div className="h-2 bg-red-500 rounded-full" style={{ width: `${pop.avgAasi * 100}%` }} />
                </div>
              </div>
            </div>
            <p className="text-xs text-slate-400 mt-3">{pop.sampleCount} samples</p>
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-6 min-h-[200px] md:min-h-[300px] flex items-center justify-center">
        <div className="text-center text-slate-400">
          <p className="text-lg mb-2">Ancestry Distribution</p>
          <p className="text-sm">Run the local pipeline to generate detailed population ancestry distributions.</p>
        </div>
      </div>
    </div>
  );
}
