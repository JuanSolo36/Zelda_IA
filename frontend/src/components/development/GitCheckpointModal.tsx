import React, { useEffect, useState } from 'react';
import { GitBranch, X, Plus, RotateCcw } from 'lucide-react';
import { useDevAssistantStore } from '../../stores/useDevAssistantStore';

export const GitCheckpointModal: React.FC = () => {
  const {
    gitStatus,
    gitCheckpoints,
    isGitModalOpen,
    isLoading,
    setIsGitModalOpen,
    fetchGitStatus,
    listGitCheckpoints,
    createGitCheckpoint,
    restoreGitCheckpoint,
  } = useDevAssistantStore();

  const [message, setMessage] = useState('');

  useEffect(() => {
    if (isGitModalOpen) {
      fetchGitStatus();
      listGitCheckpoints();
    }
  }, [isGitModalOpen, fetchGitStatus, listGitCheckpoints]);

  if (!isGitModalOpen) return null;

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim()) {
      await createGitCheckpoint(undefined, message.trim());
      setMessage('');
      fetchGitStatus();
    }
  };

  const handleRestore = async (tagName: string) => {
    if (window.confirm(`¿Estás seguro de restaurar el estado del proyecto al checkpoint '${tagName}'?`)) {
      await restoreGitCheckpoint('C:\\Users\\JUANB\\.gemini\\antigravity\\scratch\\zelda', tagName);
      fetchGitStatus();
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden animate-fade-in">
        {/* Header */}
        <div className="px-6 py-4 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400">
              <GitBranch className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Gestión de Checkpoints Git</h2>
              <p className="text-xs text-slate-400">
                Puntos de restauración locales y seguros para reversión de cambios
              </p>
            </div>
          </div>

          <button
            onClick={() => setIsGitModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 p-6 overflow-y-auto space-y-5">
          {/* Status Summary */}
          {gitStatus && (
            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-slate-400">Rama:</span>
                  <span className="font-mono text-slate-200 font-bold">{gitStatus.current_branch}</span>
                </div>
                <span
                  className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${
                    gitStatus.is_clean
                      ? 'bg-emerald-500/10 text-emerald-300 border border-emerald-500/20'
                      : 'bg-amber-500/10 text-amber-300 border border-amber-500/20'
                  }`}
                >
                  {gitStatus.is_clean ? '✓ Árbol limpio' : `${gitStatus.total_changed_files} archivos cambiados`}
                </span>
              </div>

              {gitStatus.modified_files.length > 0 && (
                <div className="pt-2 border-t border-slate-800/80 space-y-1">
                  <span className="text-slate-400 font-medium text-[11px]">Archivos modificados:</span>
                  <div className="font-mono text-[11px] text-amber-300/90 space-y-0.5 max-h-24 overflow-y-auto">
                    {gitStatus.modified_files.map((f, i) => (
                      <div key={i} className="flex items-center gap-1">
                        <span>•</span>
                        <span>{f}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Create Checkpoint Form */}
          <form onSubmit={handleCreate} className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-3">
            <h4 className="text-xs font-bold text-slate-200">Crear Nuevo Checkpoint</h4>
            <div className="flex gap-2">
              <input
                type="text"
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Motivo del checkpoint (ej. Antes de refactorizar autenticación)..."
                className="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-rose-500 transition"
              />
              <button
                type="submit"
                disabled={isLoading || !message.trim()}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold transition flex items-center gap-1.5 disabled:opacity-50"
              >
                <Plus className="w-4 h-4" />
                <span>Guardar</span>
              </button>
            </div>
          </form>

          {/* Checkpoints List */}
          <div className="space-y-2">
            <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
              Checkpoints Disponibles ({gitCheckpoints.length})
            </h4>

            {gitCheckpoints.length === 0 ? (
              <div className="text-center text-slate-500 text-xs py-6">
                No hay checkpoints guardados aún.
              </div>
            ) : (
              gitCheckpoints.map((chk, i) => (
                <div
                  key={i}
                  className="p-3.5 bg-slate-950 border border-slate-800/80 rounded-xl flex items-center justify-between gap-3 text-xs"
                >
                  <div className="space-y-0.5 truncate">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-rose-300 font-bold">{chk.tag_name}</span>
                      <span className="text-slate-500 text-[10px]">
                        {new Date(chk.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                    <p className="text-slate-400 truncate">{chk.message}</p>
                  </div>

                  <button
                    onClick={() => handleRestore(chk.tag_name)}
                    disabled={isLoading}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px] font-medium transition flex items-center gap-1 disabled:opacity-50"
                    title="Restaurar a este checkpoint"
                  >
                    <RotateCcw className="w-3.5 h-3.5 text-amber-400" />
                    <span>Restaurar</span>
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
