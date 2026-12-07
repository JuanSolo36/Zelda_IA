import React, { useEffect, useRef, useState } from 'react';
import { Copy, Check, ArrowDown, AlertTriangle } from 'lucide-react';
import { CommandOutputChunk } from '../../types/command';

interface CommandOutputViewerProps {
  chunks: CommandOutputChunk[];
  rawStdout?: string[];
  rawStderr?: string[];
  isTruncated?: boolean;
}

export const CommandOutputViewer: React.FC<CommandOutputViewerProps> = ({
  chunks,
  rawStdout = [],
  rawStderr = [],
  isTruncated = false,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [autoScroll, setAutoScroll] = useState<boolean>(true);
  const [copied, setCopied] = useState<boolean>(false);

  // Determinar líneas consolidadas
  const displayLines: Array<{ stream: 'stdout' | 'stderr'; text: string; lineNum?: number }> = [];

  if (chunks.length > 0) {
    chunks.forEach((c) => {
      displayLines.push({ stream: c.stream, text: c.text, lineNum: c.line_number });
    });
  } else {
    rawStdout.forEach((line, idx) => {
      displayLines.push({ stream: 'stdout', text: line, lineNum: idx + 1 });
    });
    rawStderr.forEach((line) => {
      displayLines.push({ stream: 'stderr', text: line });
    });
  }

  useEffect(() => {
    if (autoScroll && containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [displayLines, autoScroll]);

  const handleCopy = () => {
    const fullText = displayLines.map((l) => l.text).join('\n');
    navigator.clipboard.writeText(fullText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatLineClass = (stream: 'stdout' | 'stderr', text: string) => {
    if (stream === 'stderr') return 'text-rose-300';
    if (text.includes('PASSED') || text.includes('✓') || text.includes('passed')) return 'text-emerald-400 font-bold';
    if (text.includes('FAILED') || text.includes('ERROR') || text.includes('FAIL')) return 'text-rose-400 font-bold';
    if (text.includes('WARNING') || text.includes('WARN')) return 'text-amber-300';
    if (text.startsWith('==') || text.startsWith('>>') || text.startsWith('$')) return 'text-sky-300 font-semibold';
    return 'text-slate-300';
  };

  return (
    <div className="relative flex flex-col h-full bg-slate-950 rounded-xl border border-slate-800 overflow-hidden font-mono text-xs shadow-inner">
      {/* Terminal Toolbar */}
      <div className="flex items-center justify-between px-3 py-2 bg-slate-900/90 border-b border-slate-800 text-[11px] text-slate-400">
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5">
            <div className="w-2.5 h-2.5 rounded-full bg-rose-500/80" />
            <div className="w-2.5 h-2.5 rounded-full bg-amber-500/80" />
            <div className="w-2.5 h-2.5 rounded-full bg-emerald-500/80" />
          </div>
          <span className="font-semibold text-slate-300 ml-1">Terminal de Salida</span>
          <span className="text-[10px] text-slate-500">({displayLines.length} líneas)</span>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setAutoScroll(!autoScroll)}
            className={`flex items-center gap-1 px-2 py-0.5 rounded text-[10px] border transition ${
              autoScroll
                ? 'bg-sky-500/20 text-sky-300 border-sky-500/40'
                : 'bg-slate-800 text-slate-400 border-slate-700'
            }`}
            title="Auto-scroll"
          >
            <ArrowDown className="w-3 h-3" />
            <span>Auto-scroll</span>
          </button>

          <button
            onClick={handleCopy}
            className="flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition"
            title="Copiar salida"
          >
            {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
            <span>{copied ? 'Copiado' : 'Copiar'}</span>
          </button>
        </div>
      </div>

      {/* Truncated Warning */}
      {isTruncated && (
        <div className="px-3 py-1.5 bg-amber-500/10 border-b border-amber-500/30 text-amber-300 text-[11px] flex items-center gap-2">
          <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
          <span>Salida truncada al superar el límite de seguridad (1 MB).</span>
        </div>
      )}

      {/* Console Lines */}
      <div
        ref={containerRef}
        className="flex-1 p-3 overflow-y-auto space-y-0.5 select-text selection:bg-sky-500/30"
      >
        {displayLines.length === 0 ? (
          <div className="text-slate-600 italic py-4 text-center">Esperando salida del proceso...</div>
        ) : (
          displayLines.map((line, i) => (
            <div key={i} className="flex items-start gap-2 leading-relaxed">
              {line.lineNum && (
                <span className="text-slate-600 select-none text-[10px] w-6 text-right flex-shrink-0">
                  {line.lineNum}
                </span>
              )}
              <span className={`break-all whitespace-pre-wrap flex-1 ${formatLineClass(line.stream, line.text)}`}>
                {line.text}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
