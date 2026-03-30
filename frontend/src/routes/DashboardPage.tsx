import { Link } from 'react-router-dom';
import { usePopulations } from '../hooks/queries/usePopulations';

const quickLinks = [
  { to: '/pipeline', label: 'Run Pipeline', desc: 'Download data and run ancestry inference', color: 'bg-blue-600' },
  { to: '/samples', label: 'Browse Samples', desc: 'Explore Indian population samples', color: 'bg-emerald-600' },
  { to: '/admixture', label: 'ADMIXTURE Plot', desc: 'View global ancestry proportions', color: 'bg-purple-600' },
  { to: '/pca', label: 'PCA Analysis', desc: 'Population structure visualization', color: 'bg-amber-600' },
];

export default function DashboardPage() {
  const { data: populations } = usePopulations();

  const totalSamples = populations?.reduce((a, p) => a + p.sampleCount, 0) ?? 489;

  const stats = [
    { label: 'Populations', value: String(populations?.length ?? 13), desc: '1000 Genomes + HGDP' },
    { label: 'Total Samples', value: String(totalSamples), desc: '1000 Genomes + HGDP' },
    { label: 'Ancestry Components', value: '3', desc: 'Steppe + IVC + AASI' },
    { label: 'Chromosomes', value: '22', desc: 'Autosomal chromosomes' },
  ];

  return (
    <div className="max-w-6xl mx-auto">
      {/* Hero */}
      <div className="mb-8">
        <h1 className="text-2xl md:text-3xl font-bold text-slate-900 mb-2">
          Indian Ancestry Deconvolution
        </h1>
        <p className="text-slate-500 text-lg max-w-2xl">
          Local ancestry inference for Indian genomes. Deconvolving Steppe pastoralist,
          Indus Valley (IVC), and Ancient Ancestral South Indian (AASI) components across the genome.
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {stats.map((s) => (
          <div key={s.label} className="bg-white rounded-xl p-5 border border-slate-200">
            <div className="text-3xl font-bold text-slate-900">{s.value}</div>
            <div className="text-sm font-medium text-slate-700 mt-1">{s.label}</div>
            <div className="text-xs text-slate-400 mt-0.5">{s.desc}</div>
          </div>
        ))}
      </div>

      {/* Quick Links */}
      <h2 className="text-lg font-semibold text-slate-800 mb-3">Quick Start</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {quickLinks.map((link) => (
          <Link
            key={link.to}
            to={link.to}
            className={`${link.color} rounded-xl p-5 text-white transition-transform hover:scale-[1.02]`}
          >
            <div className="font-semibold">{link.label}</div>
            <div className="text-sm opacity-80 mt-1">{link.desc}</div>
          </Link>
        ))}
      </div>

      {/* Populations */}
      <h2 className="text-lg font-semibold text-slate-800 mb-3">Indian Populations</h2>
      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm min-w-[600px]">
          <thead className="bg-slate-50">
            <tr>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Code</th>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Population</th>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Avg Steppe</th>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Avg IVC</th>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Avg AASI</th>
              <th className="text-left py-3 px-4 font-medium text-slate-600">Samples</th>
            </tr>
          </thead>
          <tbody>
            {(populations ?? []).map((pop) => (
              <tr key={pop.id} className="border-t border-slate-100">
                <td className="py-3 px-4 font-mono font-medium text-slate-800">{pop.id}</td>
                <td className="py-3 px-4 text-slate-600">{pop.name}</td>
                <td className="py-3 px-4">
                  <span className="text-blue-600 font-medium">{(pop.avgSteppe * 100).toFixed(1)}%</span>
                </td>
                <td className="py-3 px-4">
                  <span className="text-emerald-600 font-medium">{(pop.avgIvc * 100).toFixed(1)}%</span>
                </td>
                <td className="py-3 px-4">
                  <span className="text-red-500 font-medium">{(pop.avgAasi * 100).toFixed(1)}%</span>
                </td>
                <td className="py-3 px-4 text-slate-500">{pop.sampleCount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
