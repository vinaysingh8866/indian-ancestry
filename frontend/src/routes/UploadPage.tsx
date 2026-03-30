import { useState, useCallback } from 'react';
import { api } from '../lib/api';
import type { UploadResult } from '../lib/types';

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<'idle' | 'uploading' | 'processing' | 'done' | 'error'>('idle');
  const [progress, setProgress] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<UploadResult | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFile = useCallback((f: File) => {
    setFile(f);
    setError('');
    setStatus('idle');
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [handleFile]);

  const handleUpload = async () => {
    if (!file) return;
    setStatus('uploading');
    setProgress('Uploading file...');
    setError('');

    try {
      setStatus('processing');
      setProgress('Parsing genotypes & computing ancestry...');
      const res = await api.uploadGenotype(file);
      setResult(res);
      setStatus('done');
      setProgress('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
      setStatus('error');
    }
  };

  return (
    <div className="max-w-3xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold text-slate-900 mb-2">Analyze Your Ancestry</h1>
      <p className="text-slate-500 text-sm mb-6">
        Upload a raw genotype file from 23andMe or AncestryDNA to discover your
        Steppe pastoralist, Indus Valley (IVC), and AASI ancestry proportions.
      </p>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6">
        <p className="text-amber-800 text-xs">
          For research and educational purposes only — not medical advice.
          Your file is processed on the server and not stored after analysis.
        </p>
      </div>

      {/* Drop zone */}
      {!result && (
        <div
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          className={`border-2 border-dashed rounded-xl p-12 text-center transition-colors ${
            dragOver
              ? 'border-blue-500 bg-blue-50'
              : file
              ? 'border-green-500 bg-green-50'
              : 'border-slate-300 hover:border-slate-400'
          }`}
        >
          {file ? (
            <div>
              <div className="text-4xl mb-3">&#x2705;</div>
              <p className="text-slate-800 font-medium">{file.name}</p>
              <p className="text-slate-500 text-sm mt-1">
                {(file.size / (1024 * 1024)).toFixed(1)} MB
              </p>
              <button
                onClick={() => { setFile(null); setResult(null); setStatus('idle'); }}
                className="mt-3 text-sm text-slate-500 hover:text-slate-700 underline"
              >
                Choose a different file
              </button>
            </div>
          ) : (
            <div>
              <div className="text-4xl mb-3">&#x1F9EC;</div>
              <p className="text-slate-700 mb-2">Drag & drop your raw data file here</p>
              <p className="text-slate-400 text-sm mb-4">or</p>
              <label className="cursor-pointer bg-blue-600 hover:bg-blue-700 text-white px-6 py-2.5 rounded-lg text-sm font-medium transition-colors">
                Choose File
                <input
                  type="file"
                  accept=".txt,.csv,.tsv"
                  className="hidden"
                  onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
                />
              </label>
              <p className="text-slate-400 text-xs mt-4">
                Accepts 23andMe (.txt) and AncestryDNA (.txt) raw data files
              </p>
            </div>
          )}
        </div>
      )}

      {/* Upload button */}
      {file && !result && status !== 'processing' && (
        <button
          onClick={handleUpload}
          disabled={status === 'uploading'}
          className="mt-6 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white py-3 rounded-lg font-medium transition-colors"
        >
          Analyze My DNA
        </button>
      )}

      {/* Processing indicator */}
      {(status === 'uploading' || status === 'processing') && (
        <div className="mt-6 text-center">
          <div className="inline-block animate-spin text-2xl mb-3">&#x23F3;</div>
          <p className="text-slate-700">{progress}</p>
          <p className="text-slate-400 text-xs mt-2">
            This typically takes 5-15 seconds
          </p>
        </div>
      )}

      {/* Error */}
      {status === 'error' && (
        <div className="mt-6 bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-700 text-sm">{error}</p>
          <button
            onClick={() => setStatus('idle')}
            className="mt-2 text-red-600 hover:text-red-800 text-sm underline"
          >
            Try again
          </button>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="mt-6 space-y-6">
          {/* Ancestry breakdown */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Your Ancestry</h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <AncestryCard label="Steppe" value={result.ancestry.steppe} color="#3b82f6" se={result.ancestry.std_errors.steppe} />
              <AncestryCard label="Indus Valley (IVC)" value={result.ancestry.ivc} color="#10b981" se={result.ancestry.std_errors.ivc} />
              <AncestryCard label="AASI" value={result.ancestry.aasi} color="#ef4444" se={result.ancestry.std_errors.aasi} />
            </div>

            <p className="text-slate-500 text-sm">
              Most similar to: <span className="text-slate-800 font-medium">{result.ancestry.closest_population}</span>
              {' | '}
              Based on {result.ancestry.n_snps_used.toLocaleString()} SNPs
              {' | '}
              Processed in {(result.processing_time_ms / 1000).toFixed(1)}s
            </p>

            {/* Ancestry bar */}
            <div className="mt-4 h-6 rounded-full overflow-hidden flex">
              <div style={{ width: `${result.ancestry.steppe * 100}%`, background: '#3b82f6' }} />
              <div style={{ width: `${result.ancestry.ivc * 100}%`, background: '#10b981' }} />
              <div style={{ width: `${result.ancestry.aasi * 100}%`, background: '#ef4444' }} />
            </div>
          </div>

          {/* Reference populations comparison */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Population Comparison</h2>
            <ReferenceComparison userAncestry={result.ancestry} />
          </div>

          {/* Health report */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-lg font-bold text-slate-900 mb-4">Health Risk Report</h2>
            <p className="text-amber-700 text-xs mb-4 bg-amber-50 rounded p-2">{result.health.disclaimer}</p>

            {result.health.categories.map((cat) => (
              <HealthCategorySection
                key={cat.id}
                category={cat}
                variants={result.health.variants.filter(v => v.category === cat.id)}
              />
            ))}
          </div>

          {/* Metadata */}
          <div className="text-slate-400 text-xs space-y-1">
            <p>File: {result.metadata.filename} ({result.metadata.format})</p>
            <p>SNPs in file: {result.metadata.n_in_file?.toLocaleString()} | Matched: {result.metadata.n_matched?.toLocaleString()} | Ambiguous skipped: {result.metadata.n_ambiguous_skipped?.toLocaleString()}</p>
          </div>
        </div>
      )}
    </div>
  );
}

function AncestryCard({ label, value, color, se }: { label: string; value: number; color: string; se: number }) {
  return (
    <div className="text-center">
      <div className="text-3xl font-bold mb-1" style={{ color }}>
        {(value * 100).toFixed(1)}%
      </div>
      <div className="text-slate-500 text-xs">{label}</div>
      {se > 0 && <div className="text-slate-400 text-xs mt-0.5">&plusmn;{(se * 100).toFixed(2)}%</div>}
    </div>
  );
}

const REF_POPULATIONS: Record<string, { ivc: number; steppe: number; aasi: number; label: string }> = {
  PJL: { ivc: 0.387, steppe: 0.310, aasi: 0.303, label: 'Punjabi' },
  GIH: { ivc: 0.397, steppe: 0.274, aasi: 0.329, label: 'Gujarati' },
  STU: { ivc: 0.400, steppe: 0.166, aasi: 0.434, label: 'Tamil' },
  ITU: { ivc: 0.420, steppe: 0.176, aasi: 0.404, label: 'Telugu' },
  BEB: { ivc: 0.215, steppe: 0.206, aasi: 0.579, label: 'Bengali' },
  Balochi: { ivc: 0.609, steppe: 0.379, aasi: 0.012, label: 'Balochi' },
  Kalash: { ivc: 0.438, steppe: 0.459, aasi: 0.103, label: 'Kalash' },
  Pathan: { ivc: 0.424, steppe: 0.448, aasi: 0.128, label: 'Pathan' },
  Sindhi: { ivc: 0.472, steppe: 0.364, aasi: 0.163, label: 'Sindhi' },
  Brahui: { ivc: 0.640, steppe: 0.367, aasi: 0.000, label: 'Brahui' },
};

function ReferenceComparison({ userAncestry }: { userAncestry: { ivc: number; steppe: number; aasi: number; closest_population: string } }) {
  const sorted = Object.entries(REF_POPULATIONS).sort((a, b) => b[1].steppe - a[1].steppe);

  return (
    <div className="space-y-2">
      {/* User */}
      <div className="flex items-center gap-3">
        <div className="w-14 md:w-20 text-xs font-bold text-blue-600 text-right">You</div>
        <div className="flex-1 h-5 rounded flex overflow-hidden">
          <div style={{ width: `${userAncestry.steppe * 100}%`, background: '#3b82f6' }} />
          <div style={{ width: `${userAncestry.ivc * 100}%`, background: '#10b981' }} />
          <div style={{ width: `${userAncestry.aasi * 100}%`, background: '#ef4444' }} />
        </div>
        <div className="w-24 md:w-32 text-xs text-slate-500">
          {(userAncestry.steppe*100).toFixed(0)}/{(userAncestry.ivc*100).toFixed(0)}/{(userAncestry.aasi*100).toFixed(0)}
        </div>
      </div>
      <div className="border-b border-slate-200 my-2" />
      {/* Reference populations */}
      {sorted.map(([code, pop]) => (
        <div key={code} className={`flex items-center gap-3 ${code === userAncestry.closest_population ? 'opacity-100' : 'opacity-50'}`}>
          <div className="w-14 md:w-20 text-xs text-slate-600 text-right">
            {pop.label}
            {code === userAncestry.closest_population && <span className="text-blue-600 ml-1">*</span>}
          </div>
          <div className="flex-1 h-4 rounded flex overflow-hidden bg-slate-100">
            <div style={{ width: `${pop.steppe * 100}%`, background: '#3b82f6' }} />
            <div style={{ width: `${pop.ivc * 100}%`, background: '#10b981' }} />
            <div style={{ width: `${pop.aasi * 100}%`, background: '#ef4444' }} />
          </div>
          <div className="w-24 md:w-32 text-xs text-slate-400">
            {(pop.steppe*100).toFixed(0)}/{(pop.ivc*100).toFixed(0)}/{(pop.aasi*100).toFixed(0)}
          </div>
        </div>
      ))}
      <div className="flex gap-4 mt-3 text-xs text-slate-500">
        <span><span className="inline-block w-3 h-3 rounded" style={{background:'#3b82f6'}} /> Steppe</span>
        <span><span className="inline-block w-3 h-3 rounded" style={{background:'#10b981'}} /> IVC</span>
        <span><span className="inline-block w-3 h-3 rounded" style={{background:'#ef4444'}} /> AASI</span>
      </div>
    </div>
  );
}

const RISK_COLORS: Record<string, string> = {
  typical: 'text-green-600',
  low: 'text-green-600',
  moderate: 'text-yellow-600',
  elevated: 'text-red-600',
  informative: 'text-blue-600',
  carrier: 'text-orange-600',
  unknown: 'text-slate-500',
};

const RISK_BG: Record<string, string> = {
  typical: 'bg-green-50 border-green-200',
  low: 'bg-green-50 border-green-200',
  moderate: 'bg-yellow-50 border-yellow-200',
  elevated: 'bg-red-50 border-red-200',
  informative: 'bg-blue-50 border-blue-200',
  carrier: 'bg-orange-50 border-orange-200',
  unknown: 'bg-slate-50 border-slate-200',
};

function HealthCategorySection({ category, variants }: { category: { id: string; name: string; risk_summary: string }; variants: Array<{ rsid: string; gene: string; condition: string; user_genotype: string | null; risk_level: string; interpretation: string; source: string; significance: string }> }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="mb-3">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center justify-between p-3 rounded-lg bg-slate-50 hover:bg-slate-100 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className={`text-sm font-medium ${RISK_COLORS[category.risk_summary] || 'text-slate-700'}`}>
            {category.name}
          </span>
          <span className="text-slate-400 text-xs">{variants.length} variants</span>
        </div>
        <span className="text-slate-400">{open ? '\u25B2' : '\u25BC'}</span>
      </button>
      {open && (
        <div className="mt-2 space-y-2 pl-2">
          {variants.map((v) => (
            <div
              key={v.rsid}
              className={`p-3 rounded-lg border ${RISK_BG[v.risk_level] || RISK_BG.unknown}`}
            >
              <div className="flex items-center justify-between mb-1">
                <div>
                  <span className="text-slate-800 font-medium text-sm">{v.gene}</span>
                  <span className="text-slate-400 text-xs ml-2">{v.rsid}</span>
                </div>
                <div className="flex items-center gap-2">
                  {v.user_genotype ? (
                    <span className="text-slate-700 text-xs font-mono bg-slate-200 px-2 py-0.5 rounded">
                      {v.user_genotype}
                    </span>
                  ) : (
                    <span className="text-slate-400 text-xs italic">estimated</span>
                  )}
                  <span className={`text-xs font-medium ${RISK_COLORS[v.risk_level] || 'text-slate-500'}`}>
                    {v.risk_level}
                  </span>
                </div>
              </div>
              <p className="text-slate-600 text-xs">{v.condition}</p>
              <p className="text-slate-400 text-xs mt-1">{v.interpretation}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
