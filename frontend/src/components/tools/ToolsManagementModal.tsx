import React, { useEffect, useState } from 'react';
import {
  X,
  Wrench,
  Terminal,
  RefreshCw,
  Power,
  AppWindow,
  FolderOpen,
  FileText,
  FileEdit,
} from 'lucide-react';
import { useToolsStore } from '../../stores/useToolsStore';

export const ToolsManagementModal: React.FC = () => {
  const {
    isToolsManagementOpen,
    toolsEnabled,
    auditLogs,
    setIsToolsManagementOpen,
    fetchStatus,
    fetchAudit,
    setToolsEnabled,
  } = useToolsStore();

  const [activeTab, setActiveTab] = useState<'tools' | 'audit'>('tools');

  useEffect(() => {
    if (isToolsManagementOpen) {
      fetchStatus();
      fetchAudit();
    }
  }, [isToolsManagementOpen, fetchStatus, fetchAudit]);

  if (!isToolsManagementOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[90vh] bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950/60">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-teal-500/10 border border-teal-500/20">
              <Wrench className="w-5 h-5 text-teal-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Herramientas & Acciones Controladas</h2>
              <p className="text-xs text-slate-400">Permisos, whitelist y auditoría de seguridad (Fase 9)</p>
            </div>
          </div>
          <button
            onClick={() => setIsToolsManagementOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Emergency Kill Switch Banner */}
        <div className="px-6 py-3 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Power className={`w-4 h-4 ${toolsEnabled ? 'text-emerald-400' : 'text-rose-400'}`} />
            <span className="text-xs font-semibold text-slate-200">
              Estado del Sistema:{' '}
              <span className={toolsEnabled ? 'text-emerald-400' : 'text-rose-400'}>
                {toolsEnabled ? '🟢 Activo' : '🔴 Desactivado por Emergencia'}
              </span>
            </span>
          </div>

          <button
            onClick={() => setToolsEnabled(!toolsEnabled)}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition flex items-center gap-1.5 ${
              toolsEnabled
                ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40 hover:bg-rose-500/30'
                : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30'
            }`}
          >
            {toolsEnabled ? '🛑 Desactivar herramientas' : '⚡ Activar herramientas'}
          </button>
        </div>

        {/* Tab Navigation */}
        <div className="flex px-6 border-b border-slate-800 bg-slate-900/50">
          <button
            onClick={() => setActiveTab('tools')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'tools'
                ? 'border-teal-500 text-teal-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Wrench className="w-3.5 h-3.5" />
            <span>Herramientas Registradas (4)</span>
          </button>
          <button
            onClick={() => setActiveTab('audit')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'audit'
                ? 'border-teal-500 text-teal-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Terminal className="w-3.5 h-3.5" />
            <span>Auditoría de Acciones ({auditLogs.length})</span>
          </button>
        </div>

        {/* Tab Content */}
        <div className="p-6 overflow-y-auto space-y-4 flex-1">
          {activeTab === 'tools' ? (
            <div className="space-y-3">
              {/* 1. Open VS Code */}
              <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-start gap-3">
                <div className="p-2 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400 mt-0.5">
                  <AppWindow className="w-4 h-4" />
                </div>
                <div className="flex-1 text-xs">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-slate-200">open_application</h4>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/20 font-mono">
                      action_confirmation
                    </span>
                  </div>
                  <p className="text-slate-400 mt-1">Abre Visual Studio Code desde la whitelist de ejecutables verificados.</p>
                </div>
              </div>

              {/* 2. Open Folder */}
              <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-start gap-3">
                <div className="p-2 rounded-lg bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 mt-0.5">
                  <FolderOpen className="w-4 h-4" />
                </div>
                <div className="flex-1 text-xs">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-slate-200">open_folder</h4>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 font-mono">
                      action_confirmation
                    </span>
                  </div>
                  <p className="text-slate-400 mt-1">Abre carpetas contenidas en las ubicaciones permitidas en el Explorador de Windows.</p>
                </div>
              </div>

              {/* 3. Read File */}
              <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-start gap-3">
                <div className="p-2 rounded-lg bg-teal-500/10 border border-teal-500/20 text-teal-400 mt-0.5">
                  <FileText className="w-4 h-4" />
                </div>
                <div className="flex-1 text-xs">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-slate-200">read_file</h4>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-teal-500/10 text-teal-300 border border-teal-500/20 font-mono">
                      read_confirmation
                    </span>
                  </div>
                  <p className="text-slate-400 mt-1">Lee archivos de código y texto previa confirmación, bloqueando .env y secretos.</p>
                </div>
              </div>

              {/* 4. Write File */}
              <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-start gap-3">
                <div className="p-2 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-400 mt-0.5">
                  <FileEdit className="w-4 h-4" />
                </div>
                <div className="flex-1 text-xs">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-slate-200">write_file</h4>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20 font-mono">
                      critical_confirmation
                    </span>
                  </div>
                  <p className="text-slate-400 mt-1">Modifica archivos de texto/código generando un diff previo y requiriendo confirmación crítica.</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-2 font-mono text-[11px]">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-2 font-sans">
                <span>Historial de solicitudes y ejecuciones:</span>
                <button onClick={fetchAudit} className="flex items-center gap-1 text-teal-400 hover:underline">
                  <RefreshCw className="w-3 h-3" />
                  <span>Actualizar</span>
                </button>
              </div>

              {auditLogs.length === 0 ? (
                <div className="p-8 text-center text-slate-500 text-xs font-sans">
                  No hay registros de auditoría de herramientas todavía.
                </div>
              ) : (
                <div className="space-y-1.5">
                  {auditLogs.map((log) => (
                    <div
                      key={log.id}
                      className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 text-slate-300 flex items-center justify-between"
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-teal-400 font-bold">[{log.created_at.slice(11, 19)}]</span>
                        <span
                          className={`uppercase px-1.5 py-0.2 rounded text-[10px] font-bold border ${
                            log.status === 'executed'
                              ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30'
                              : log.status === 'rejected'
                              ? 'bg-rose-500/20 text-rose-400 border-rose-500/30'
                              : log.status === 'expired'
                              ? 'bg-slate-800 text-slate-400 border-slate-700'
                              : 'bg-sky-500/20 text-sky-400 border-sky-500/30'
                          }`}
                        >
                          {log.status}
                        </span>
                        <span className="text-slate-200 font-semibold">{log.tool_name}</span>
                      </div>
                      <span className="text-[10px] text-slate-500 truncate max-w-xs">{log.result_summary}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 bg-slate-950/60 border-t border-slate-800 flex justify-end">
          <button
            onClick={() => setIsToolsManagementOpen(false)}
            className="px-4 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold transition"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};
