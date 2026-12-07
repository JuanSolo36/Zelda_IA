import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  XCircle,
  FolderOpen,
  FileText,
  FileEdit,
  AppWindow,
  Clock,
  ShieldCheck,
} from 'lucide-react';
import { useToolsStore } from '../../stores/useToolsStore';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { useChatStore } from '../../stores/useChatStore';

export const ActionConfirmationModal: React.FC = () => {
  const { activeConfirmation, isExecuting, approve, reject, cancel } = useToolsStore();
  const { setAvatarExpression, setAvatarGesture } = useZeldaStore();
  const { addMessage } = useChatStore();
  const [remainingSeconds, setRemainingSeconds] = useState<number>(60);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeConfirmation) return;

    setActionError(null);
    const expiresAtMs = new Date(activeConfirmation.expires_at).getTime();

    const updateTimer = () => {
      const diffSec = Math.max(0, Math.round((expiresAtMs - Date.now()) / 1000));
      setRemainingSeconds(diffSec);
      if (diffSec <= 0) {
        cancel(activeConfirmation.request_id);
      }
    };

    updateTimer();
    const interval = setInterval(updateTimer, 1000);
    return () => clearInterval(interval);
  }, [activeConfirmation, cancel]);

  if (!activeConfirmation) return null;

  const isCritical = activeConfirmation.permission_level === 'critical_confirmation';
  const toolName = activeConfirmation.tool_name;

  const handleApprove = async () => {
    setActionError(null);
    const res = await approve(activeConfirmation.request_id);
    if (res.success) {
      addMessage({
        sender: 'zelda',
        text: `✅ ${res.message}`,
        emotion: { primary: 'happy', intensity: 0.9 },
        avatar: { expression: 'smile', gesture: 'nod', isTalking: false, isBlinking: false },
      });
      setAvatarExpression('smile');
      setAvatarGesture('nod');
    } else {
      setActionError(res.message);
      setAvatarExpression('worried');
    }
  };

  const handleReject = async () => {
    await reject(activeConfirmation.request_id);
    addMessage({
      sender: 'zelda',
      text: 'Entendido. He cancelado la acción según tu indicación.',
      emotion: { primary: 'neutral', intensity: 0.5 },
      avatar: { expression: 'neutral', gesture: 'idle', isTalking: false, isBlinking: false },
    });
    setAvatarExpression('neutral');
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md animate-fade-in">
      <div className="relative w-full max-w-xl bg-slate-900 border border-slate-700/80 rounded-2xl shadow-2xl overflow-hidden flex flex-col">
        {/* Modal Header */}
        <div
          className={`px-6 py-4 border-b flex items-center justify-between ${
            isCritical
              ? 'bg-amber-950/40 border-amber-500/30'
              : 'bg-slate-950/60 border-slate-800'
          }`}
        >
          <div className="flex items-center gap-2.5">
            <div
              className={`p-2 rounded-xl border ${
                isCritical
                  ? 'bg-amber-500/10 border-amber-500/30 text-amber-400'
                  : 'bg-sky-500/10 border-sky-500/30 text-sky-400'
              }`}
            >
              {toolName === 'open_application' && <AppWindow className="w-5 h-5" />}
              {toolName === 'open_folder' && <FolderOpen className="w-5 h-5" />}
              {toolName === 'read_file' && <FileText className="w-5 h-5" />}
              {toolName === 'write_file' && <FileEdit className="w-5 h-5" />}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-slate-100">
                  {isCritical ? 'Confirmación de Acción Crítica' : 'Zelda solicita tu permiso'}
                </h2>
                {isCritical && (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-amber-500/20 text-amber-300 border border-amber-500/40">
                    Modificación
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-400">{activeConfirmation.summary}</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-800/80 border border-slate-700 text-xs font-mono text-slate-300">
            <Clock className="w-3.5 h-3.5 text-sky-400" />
            <span>{remainingSeconds}s</span>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-4 overflow-y-auto max-h-[60vh]">
          {actionError && (
            <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 flex-shrink-0" />
              <span>{actionError}</span>
            </div>
          )}

          {/* Razón del LLM */}
          <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
            <span className="text-[11px] font-semibold text-slate-400">Motivo:</span>
            <p className="text-xs text-slate-200">{activeConfirmation.reason}</p>
          </div>

          {/* Parámetros de la Acción */}
          <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2 text-xs">
            <div className="flex items-center justify-between text-slate-400 text-[11px] border-b border-slate-800 pb-1.5">
              <span>Detalles de la operación</span>
              <span className="font-mono text-sky-400">{toolName}</span>
            </div>

            {activeConfirmation.parameters.application && (
              <div className="flex justify-between">
                <span className="text-slate-400">Aplicación:</span>
                <span className="font-semibold text-slate-200">
                  {activeConfirmation.parameters.app_name || activeConfirmation.parameters.application}
                </span>
              </div>
            )}

            {activeConfirmation.parameters.path && (
              <div className="space-y-1">
                <span className="text-slate-400">Ruta objetivo:</span>
                <p className="font-mono text-[11px] text-sky-300 break-all bg-slate-900/90 p-2 rounded border border-slate-800">
                  {activeConfirmation.parameters.path}
                </p>
              </div>
            )}
          </div>

          {/* Diff Preview para write_file */}
          {toolName === 'write_file' && activeConfirmation.diff_preview && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-semibold text-slate-300 flex items-center gap-1.5">
                  <FileEdit className="w-3.5 h-3.5 text-amber-400" />
                  <span>Previsualización de Cambios (Diff):</span>
                </span>
                <span className="text-[10px] text-slate-500 font-mono">Unified Diff</span>
              </div>
              <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 font-mono text-[11px] overflow-x-auto max-h-48 leading-relaxed">
                {activeConfirmation.diff_preview.split('\n').map((line, idx) => {
                  let lineClass = 'text-slate-400';
                  if (line.startsWith('+') && !line.startsWith('+++')) lineClass = 'text-emerald-400 bg-emerald-950/40 px-1';
                  else if (line.startsWith('-') && !line.startsWith('---')) lineClass = 'text-rose-400 bg-rose-950/40 px-1';
                  else if (line.startsWith('@@')) lineClass = 'text-sky-400 font-bold';

                  return (
                    <div key={idx} className={lineClass}>
                      {line}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Seguridad y Privacidad */}
          <div className="p-3 rounded-xl bg-slate-950/40 border border-slate-800/80 flex items-center gap-2 text-[11px] text-slate-400">
            <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            <span>La acción se ejecutará de forma local sin comandos de shell arbitrarios.</span>
          </div>
        </div>

        {/* Modal Actions */}
        <div className="px-6 py-4 bg-slate-950/70 border-t border-slate-800 flex items-center justify-end gap-3">
          <button
            type="button"
            disabled={isExecuting}
            onClick={handleReject}
            className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-slate-800 border border-slate-700 transition flex items-center gap-1.5"
          >
            <XCircle className="w-4 h-4 text-slate-400" />
            <span>Rechazar</span>
          </button>

          <button
            type="button"
            disabled={isExecuting || remainingSeconds <= 0}
            onClick={handleApprove}
            className={`px-5 py-2 rounded-xl text-xs font-bold text-white transition flex items-center gap-2 shadow-lg ${
              isCritical
                ? 'bg-amber-600 hover:bg-amber-500 shadow-amber-600/20'
                : 'bg-sky-600 hover:bg-sky-500 shadow-sky-600/20'
            }`}
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>{isExecuting ? 'Ejecutando...' : isCritical ? 'Aplicar cambio' : 'Permitir acción'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
