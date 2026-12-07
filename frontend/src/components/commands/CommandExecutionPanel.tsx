import React, { useEffect } from 'react';
import {
  Terminal,
  X,
  StopCircle,
  Folder,
  ShieldCheck,
  AlertCircle,
  RotateCcw,
} from 'lucide-react';
import { useCommandStore } from '../../stores/useCommandStore';
import { CommandOutputViewer } from './CommandOutputViewer';
import { CommandStatusBadge } from './CommandStatusBadge';

export const CommandExecutionPanel: React.FC = () => {
  const {
    activeExecution,
    outputChunks,
    isPanelOpen,
    isLoading,
    setIsPanelOpen,
    cancelExecution,
    fetchActiveExecution,
    clearTerminal,
  } = useCommandStore();

  useEffect(() => {
    if (isPanelOpen) {
      fetchActiveExecution();
    }
  }, [isPanelOpen, fetchActiveExecution]);

  if (!isPanelOpen) return null;

  const isRunning = activeExecution?.state === 'RUNNING' || activeExecution?.state === 'STARTING';
  const isTerminated =
    activeExecution &&
    ['COMPLETED', 'FAILED', 'CANCELLED', 'TIMEOUT'].includes(activeExecution.state);

  return (
    <div className="fixed inset-4 md:inset-x-12 md:inset-y-8 z-50 bg-slate-900/95 border border-slate-700/80 rounded-2xl shadow-2xl backdrop-blur-md flex flex-col overflow-hidden animate-fade-in">
      {/* Panel Header */}
      <div className="px-5 py-3.5 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-xl bg-sky-500/10 border border-sky-500/20 text-sky-400">
            <Terminal className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-100">
                {activeExecution ? `Ejecución: ${activeExecution.command_id}` : 'Terminal de Comandos Seguros'}
              </h2>
              {activeExecution && <CommandStatusBadge state={activeExecution.state} />}
            </div>
            <p className="text-xs text-slate-400">
              {activeExecution?.pid ? `PID: ${activeExecution.pid} | ` : ''}
              Aislamiento seguro de subprocesos (Fase 11)
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {isTerminated && (
            <button
              onClick={clearTerminal}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
              title="Limpiar salida"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          )}
          <button
            onClick={() => setIsPanelOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
      </div>

      {/* Execution Context Info */}
      {activeExecution && (
        <div className="px-5 py-2.5 bg-slate-950/40 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-1.5 text-slate-300 truncate max-w-xl">
            <Folder className="w-3.5 h-3.5 text-indigo-400 flex-shrink-0" />
            <span className="text-slate-500">Directorio:</span>
            <span className="font-mono text-slate-200 truncate">{activeExecution.working_directory}</span>
          </div>

          <div className="flex items-center gap-4 text-slate-400 font-mono text-[11px]">
            {activeExecution.duration_ms !== undefined && (
              <div>
                Duración: <span className="text-sky-300 font-bold">{(activeExecution.duration_ms / 1000).toFixed(2)}s</span>
              </div>
            )}
            {activeExecution.exit_code !== undefined && activeExecution.exit_code !== null && (
              <div>
                Exit Code: <span className={activeExecution.exit_code === 0 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                  {activeExecution.exit_code}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Verification / Result Alert */}
      {activeExecution?.verification && (
        <div
          className={`px-5 py-2 text-xs flex items-center gap-2 border-b ${
            activeExecution.verification.verified
              ? 'bg-emerald-950/30 border-emerald-500/30 text-emerald-300'
              : 'bg-rose-950/30 border-rose-500/30 text-rose-300'
          }`}
        >
          {activeExecution.verification.verified ? (
            <ShieldCheck className="w-4 h-4 flex-shrink-0 text-emerald-400" />
          ) : (
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
          )}
          <span className="font-semibold">{activeExecution.verification.details}</span>
        </div>
      )}

      {/* Terminal View Body */}
      <div className="flex-1 p-4 overflow-hidden">
        <CommandOutputViewer
          chunks={outputChunks}
          rawStdout={activeExecution?.stdout_lines}
          rawStderr={activeExecution?.stderr_lines}
          isTruncated={activeExecution?.output_truncated}
        />
      </div>

      {/* Panel Footer */}
      <div className="px-5 py-3 bg-slate-950/80 border-t border-slate-800 flex items-center justify-between">
        <div className="text-xs text-slate-400 flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
          <span>Ejecución estrictamente estructurada (`shell=False`)</span>
        </div>

        {isRunning && (
          <button
            type="button"
            disabled={isLoading}
            onClick={cancelExecution}
            className="px-4 py-2 rounded-xl text-xs font-bold bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/40 transition flex items-center gap-2 active:scale-95 shadow-lg"
          >
            <StopCircle className="w-4 h-4 text-rose-400" />
            <span>🛑 Detener ejecución</span>
          </button>
        )}
      </div>
    </div>
  );
};
