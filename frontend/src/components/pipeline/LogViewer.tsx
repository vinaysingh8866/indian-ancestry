import { useEffect, useRef } from 'react';

export function LogViewer({ logs }: { logs: string[] }) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs.length]);

  return (
    <div className="bg-slate-900 rounded-xl p-4 h-64 overflow-y-auto font-mono text-xs">
      {logs.length === 0 && (
        <span className="text-slate-500">Pipeline logs will appear here...</span>
      )}
      {logs.map((line, i) => (
        <div key={i} className="text-slate-300 leading-5">
          <span className="text-slate-600 mr-2">{String(i + 1).padStart(4, ' ')}</span>
          {line}
        </div>
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
