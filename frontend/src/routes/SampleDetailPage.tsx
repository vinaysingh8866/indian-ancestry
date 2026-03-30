import { useParams, Link } from 'react-router-dom';
import { POPULATION_NAMES, POPULATION_COLORS } from '../lib/constants';
import { GlobalAncestryPie } from '../components/shared/GlobalAncestryPie';
import { ChromosomeKaryogram } from '../components/painting/ChromosomeKaryogram';
import { useSampleDetail } from '../hooks/queries/useSampleDetail';

export default function SampleDetailPage() {
  const { sampleId } = useParams<{ sampleId: string }>();
  const { data: sample, isLoading, error } = useSampleDetail(sampleId ?? null);

  if (isLoading) {
    return (
      <div className="max-w-5xl mx-auto flex items-center justify-center h-64">
        <div className="text-slate-400 text-sm">Loading sample...</div>
      </div>
    );
  }

  if (error || !sample) {
    return (
      <div className="max-w-5xl mx-auto">
        <p className="text-slate-500">Sample not found. <Link to="/samples" className="text-blue-600">Back to samples</Link></p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto">
      <Link to="/samples" className="text-sm text-blue-600 hover:underline mb-4 block">
        &larr; Back to Samples
      </Link>

      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-6 mb-6 flex flex-col items-start md:flex-row md:items-center gap-4 md:gap-6">
        <GlobalAncestryPie
          steppe={sample.globalAncestry.steppe}
          aasi={sample.globalAncestry.aasi}
          ivc={sample.globalAncestry.ivc}
          size={100}
        />
        <div>
          <h1 className="text-2xl font-bold text-slate-900 font-mono">{sample.id}</h1>
          <div className="flex items-center gap-3 mt-2">
            <span
              className="px-2 py-0.5 rounded text-xs font-medium text-white"
              style={{ backgroundColor: POPULATION_COLORS[sample.population] }}
            >
              {sample.population}
            </span>
            <span className="text-slate-500 text-sm">{POPULATION_NAMES[sample.population]}</span>
            <span className="text-slate-400 text-sm">({sample.region})</span>
          </div>
          <div className="flex flex-wrap gap-3 md:gap-6 mt-3 text-sm">
            <div>
              <span className="text-slate-500">Steppe: </span>
              <span className="text-blue-600 font-semibold">{(sample.globalAncestry.steppe * 100).toFixed(1)}%</span>
            </div>
            <div>
              <span className="text-slate-500">IVC: </span>
              <span className="text-emerald-600 font-semibold">{(sample.globalAncestry.ivc * 100).toFixed(1)}%</span>
            </div>
            <div>
              <span className="text-slate-500">AASI: </span>
              <span className="text-red-500 font-semibold">{(sample.globalAncestry.aasi * 100).toFixed(1)}%</span>
            </div>
          </div>
        </div>
      </div>

      {/* Chromosome Painting */}
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <h2 className="text-lg font-semibold text-slate-800 mb-4">Chromosome Painting</h2>
        <ChromosomeKaryogram sampleId={sample.id} />
      </div>
    </div>
  );
}
