import React, { useEffect } from 'react';
import { X, Shield, Trash2, History } from 'lucide-react';
import { useMemoryStore } from '../../stores/useMemoryStore';

export const MemorySettingsModal: React.FC = () => {
  const {
    config,
    auditLogs,
    isSettingsModalOpen,
    setSettingsModalOpen,
    updateConfig,
    clearAll,
    fetchAuditLogs
  } = useMemoryStore();

  useEffect(() => {
    if (isSettingsModalOpen) {
      fetchAuditLogs();
    }
  }, [isSettingsModalOpen, fetchAuditLogs]);

  if (!isSettingsModalOpen || !config) return null;

  const handleClearAll = async () => {
    if (window.confirm('⚠️ ¿Estás seguro de que deseas eliminar TODOS los recuerdos de Zelda? Esta acción no se puede deshacer.')) {
      await clearAll();
      setSettingsModalOpen(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden animate-fade-in">
        {/* Header */}
        <div className="px-6 py-4 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-100">Configuración y Privacidad de Memoria</h2>
              <p className="text-[11px] text-slate-400">Controla qué recuerda Zelda y consulta la auditoría</p>
            </div>
          </div>

          <button
            onClick={() => setSettingsModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 p-6 overflow-y-auto space-y-6">
          {/* Privacy Toggles */}
          <div className="space-y-3">
            <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider">Políticas de Almacenamiento</h3>

            {/* Master Toggle */}
            <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
              <div>
                <div className="text-xs font-semibold text-slate-200">Activar Sistema de Memoria</div>
                <div className="text-[11px] text-slate-400">Si se desactiva, Zelda no recordará ni recuperará información previa.</div>
              </div>
              <input
                type="checkbox"
                checked={config.memory_enabled}
                onChange={(e) => updateConfig({ memory_enabled: e.target.checked })}
                className="w-4 h-4 accent-purple-500 rounded cursor-pointer"
              />
            </div>

            {/* Auto Inference Toggle */}
            <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
              <div>
                <div className="text-xs font-semibold text-slate-200">Aprendizaje Automático de Conversaciones</div>
                <div className="text-[11px] text-slate-400">Permite a Zelda deducir preferencias o soluciones en segundo plano.</div>
              </div>
              <input
                type="checkbox"
                checked={config.auto_memory_enabled}
                disabled={!config.memory_enabled}
                onChange={(e) => updateConfig({ auto_memory_enabled: e.target.checked })}
                className="w-4 h-4 accent-purple-500 rounded cursor-pointer disabled:opacity-40"
              />
            </div>

            {/* Explicit Commands Toggle */}
            <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
              <div>
                <div className="text-xs font-semibold text-slate-200">Comandos Explícitos ("Recuerda que...")</div>
                <div className="text-[11px] text-slate-400">Permite guardar recuerdos cuando des una orden directa.</div>
              </div>
              <input
                type="checkbox"
                checked={config.explicit_memory_enabled}
                disabled={!config.memory_enabled}
                onChange={(e) => updateConfig({ explicit_memory_enabled: e.target.checked })}
                className="w-4 h-4 accent-purple-500 rounded cursor-pointer disabled:opacity-40"
              />
            </div>

            {/* Decay Toggle */}
            <div className="flex items-center justify-between p-3 bg-slate-950 border border-slate-800 rounded-xl">
              <div>
                <div className="text-xs font-semibold text-slate-200">Caducidad y Decaimiento de Memorias Temporales</div>
                <div className="text-[11px] text-slate-400">Expira recuerdos de corto plazo y archiva notas inactivas.</div>
              </div>
              <input
                type="checkbox"
                checked={config.decay_enabled}
                disabled={!config.memory_enabled}
                onChange={(e) => updateConfig({ decay_enabled: e.target.checked })}
                className="w-4 h-4 accent-purple-500 rounded cursor-pointer disabled:opacity-40"
              />
            </div>
          </div>

          {/* Audit History */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
                <History className="w-3.5 h-3.5 text-purple-400" />
                <span>Auditoría de Actividad ({auditLogs.length})</span>
              </h3>
              <button
                onClick={() => fetchAuditLogs()}
                className="text-[11px] text-purple-400 hover:text-purple-300 font-medium"
              >
                Actualizar
              </button>
            </div>

            <div className="bg-slate-950 border border-slate-800 rounded-xl p-3 max-h-40 overflow-y-auto space-y-1.5 text-[11px]">
              {auditLogs.length === 0 ? (
                <div className="text-slate-500 text-center py-3">No hay registros de auditoría aún.</div>
              ) : (
                auditLogs.map((entry) => (
                  <div key={entry.id} className="flex items-start justify-between gap-2 border-b border-slate-900 pb-1">
                    <span className="font-mono text-purple-300 font-semibold">{entry.action}</span>
                    <span className="text-slate-400 truncate flex-1 px-2">{entry.details}</span>
                    <span className="text-slate-600 text-[10px] whitespace-nowrap">
                      {new Date(entry.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Danger Zone */}
          <div className="space-y-2 pt-2 border-t border-slate-800">
            <h3 className="text-xs font-bold text-rose-400 uppercase tracking-wider">Zona de Peligro</h3>
            <div className="p-3 bg-rose-500/10 border border-rose-500/20 rounded-xl flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold text-rose-300">Borrar Todas las Memorias</div>
                <div className="text-[11px] text-rose-400/80">Elimina permanentemente todos los recuerdos almacenados.</div>
              </div>
              <button
                onClick={handleClearAll}
                className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold transition flex items-center gap-1 shadow-sm"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Borrar Todo</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
