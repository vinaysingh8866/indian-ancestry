import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSamples } from '../hooks/queries/useSamples';
import { POPULATION_NAMES, POPULATION_COLORS } from '../lib/constants';

export default function SamplesPage() {
  const [search, setSearch] = useState('');
  const [popFilter, setPopFilter] = useState<string>('all');
  const navigate = useNavigate();
  const { data: samples, isLoading, error } = useSamples();

  const filtered = (samples ?? []).filter((s) => {
    if (popFilter !== 'all' && s.population !== popFilter) return false;
    if (search && !s.id.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="max-w-5xl mx-auto">
      <h1 className="text-2xl font-bold text-slate-900 mb-1">Samples</h1>
      <p className="text-slate-500 text-sm mb-6">Browse {samples?.length ?? 0} Indian population genomic samples</p>

      <div className="flex gap-3 mb-4">
        <input
          type="text"
          placeholder="Search by sample ID..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm flex-1 max-w-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <select
          value={popFilter}
          onChange={(e) => setPopFilter(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="all">All Populations</option>
          {Object.entries(POPULATION_NAMES).map(([code, name]) => (
            <option key={code} value={code}>{code} - {name}</option>
          ))}
        </select>
      </div>

      {isLoading && (
        <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-slate-400">
          Loading samples...
        </div>
      )}

      {error && (
        <div className="bg-red-50 rounded-xl border border-red-200 p-4 text-sm text-red-600">
          Failed to load samples. Make sure the backend is running.
        </div>
      )}

      {!isLoading && !error && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
          <table className="w-full text-sm min-w-[500px]">
            <thead className="bg-slate-50">
              <tr>
                <th className="text-left py-3 px-4 font-medium text-slate-600">Sample ID</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600">Population</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600 hidden md:table-cell">Region</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600">Steppe %</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600 hidden md:table-cell">IVC %</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600 hidden md:table-cell">AASI %</th>
                <th className="text-left py-3 px-4 font-medium text-slate-600">Ancestry</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 100).map((sample) => (
                <tr
                  key={sample.id}
                  onClick={() => navigate(`/samples/${sample.id}`)}
                  className="border-t border-slate-100 hover:bg-slate-50 cursor-pointer"
                >
                  <td className="py-3 px-4 font-mono font-medium text-slate-800">{sample.id}</td>
                  <td className="py-3 px-4">
                    <span
                      className="inline-block px-2 py-0.5 rounded text-xs font-medium text-white"
                      style={{ backgroundColor: POPULATION_COLORS[sample.population] }}
                    >
                      {sample.population}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-600 hidden md:table-cell">{sample.region}</td>
                  <td className="py-3 px-4 text-blue-600 font-medium">
                    {(sample.globalAncestry.steppe * 100).toFixed(1)}%
                  </td>
                  <td className="py-3 px-4 text-emerald-600 font-medium hidden md:table-cell">
                    {((sample.globalAncestry.ivc ?? 0) * 100).toFixed(1)}%
                  </td>
                  <td className="py-3 px-4 text-red-500 font-medium hidden md:table-cell">
                    {(sample.globalAncestry.aasi * 100).toFixed(1)}%
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex h-3 w-16 md:w-24 rounded-full overflow-hidden">
                      <div
                        className="bg-blue-500"
                        style={{ width: `${sample.globalAncestry.steppe * 100}%` }}
                      />
                      <div
                        className="bg-emerald-500"
                        style={{ width: `${(sample.globalAncestry.ivc ?? 0) * 100}%` }}
                      />
                      <div
                        className="bg-red-500"
                        style={{ width: `${sample.globalAncestry.aasi * 100}%` }}
                      />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-slate-400 mt-2">
        {filtered.length > 100
          ? `Showing 100 of ${filtered.length} samples (use search/filter to narrow)`
          : `${filtered.length} samples shown`
        }
      </p>
    </div>
  );
}
