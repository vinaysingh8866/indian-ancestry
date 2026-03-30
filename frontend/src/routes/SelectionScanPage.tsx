export default function SelectionScanPage() {
  return (
    <div className="max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold text-slate-900 mb-1">Selection Scan</h1>
      <p className="text-slate-500 text-sm mb-6">
        Genome-wide scan for regions with ancestry deviation from the genome-wide average
      </p>

      <div className="bg-white rounded-xl border border-slate-200 p-6 min-h-[250px] md:min-h-[400px] flex items-center justify-center">
        <div className="text-center text-slate-400">
          <p className="text-lg mb-2">Manhattan Plot</p>
          <p className="text-sm">Run the full pipeline including local ancestry inference.</p>
          <p className="text-sm">Points above/below threshold indicate selected Steppe/AASI regions.</p>
        </div>
      </div>
    </div>
  );
}
