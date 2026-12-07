import React from 'react';
import {
  Bot,
  X,
  StopCircle,
  HelpCircle,
  AlertCircle,
  RefreshCw,
} from 'lucide-react';
import { useAgentStore } from '../../stores/useAgentStore';
import { TaskStepList } from './TaskStepList';

export const AgentTaskPanel: React.FC = () => {
  const {
    activeTask,
    isPanelOpen,
    isExecuting,
    setIsPanelOpen,
    cancelActiveTask,
    provideClarification,
    fetchActiveTask,
  } = useAgentStore();

  if (!isPanelOpen || !activeTask) return null;

  const totalSteps = activeTask.steps.length;
  const completedSteps = activeTask.steps.filter((s) => s.state === 'COMPLETED').length;
  const progressPercent = totalSteps > 0 ? Math.round((completedSteps / totalSteps) * 100) : 0;

  const isTerminal = ['COMPLETED', 'FAILED', 'REJECTED', 'CANCELLED', 'EXPIRED'].includes(activeTask.state);

  return (
    <div className="fixed top-14 right-4 z-40 w-96 max-w-[calc(100vw-2rem)] max-h-[85vh] bg-slate-900/95 border border-slate-700/80 rounded-2xl shadow-2xl backdrop-blur-md flex flex-col overflow-hidden animate-fade-in">
      {/* Panel Header */}
      <div className="px-4 py-3 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-sky-500/10 border border-sky-500/20 text-sky-400">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-100 flex items-center gap-1.5">
              <span>Agente Autónomo</span>
              <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-sky-500/20 text-sky-300">
                Fase 10
              </span>
            </h3>
            <p className="text-[10px] text-slate-400">Ejecución secuencial controlada</p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={fetchActiveTask}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
            title="Actualizar estado"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setIsPanelOpen(false)}
            className="p-1 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Goal & Progress Bar */}
      <div className="p-4 bg-slate-950/40 border-b border-slate-800/80 space-y-2.5">
        <div>
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">🎯 Objetivo</span>
          <p className="text-xs font-semibold text-slate-200 mt-0.5 line-clamp-2">{activeTask.goal}</p>
        </div>

        {/* Progress bar */}
        <div className="space-y-1">
          <div className="flex justify-between text-[10px] text-slate-400 font-mono">
            <span>Progreso ({completedSteps}/{totalSteps} pasos)</span>
            <span className="font-bold text-sky-400">{progressPercent}%</span>
          </div>
          <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-300 ${
                activeTask.state === 'COMPLETED'
                  ? 'bg-emerald-500'
                  : activeTask.state === 'FAILED'
                  ? 'bg-rose-500'
                  : 'bg-sky-500'
              }`}
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      {/* Clarification Section (WAITING_FOR_USER) */}
      {activeTask.state === 'WAITING_FOR_USER' && activeTask.clarification_prompt && (
        <div className="p-3.5 m-3 rounded-xl bg-purple-950/40 border border-purple-500/40 space-y-2.5">
          <div className="flex items-center gap-1.5 text-xs font-bold text-purple-300">
            <HelpCircle className="w-4 h-4 text-purple-400 animate-pulse" />
            <span>Zelda necesita tu respuesta:</span>
          </div>
          <p className="text-xs text-slate-200">{activeTask.clarification_prompt}</p>

          {activeTask.clarification_options && activeTask.clarification_options.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {activeTask.clarification_options.map((opt) => (
                <button
                  key={opt}
                  disabled={isExecuting}
                  onClick={() => provideClarification(opt)}
                  className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-purple-600/30 hover:bg-purple-600/50 text-purple-200 border border-purple-500/50 transition active:scale-95"
                >
                  {opt}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Error message */}
      {activeTask.error && (
        <div className="p-3 mx-3 my-2 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{activeTask.error}</span>
        </div>
      )}

      {/* Steps List */}
      <div className="p-4 overflow-y-auto max-h-72 flex-1">
        <TaskStepList steps={activeTask.steps} />
      </div>

      {/* Panel Footer / Cancel Button */}
      <div className="p-3 bg-slate-950/80 border-t border-slate-800 flex items-center justify-between">
        <div className="text-[10px] font-mono text-slate-500">
          Estado: <span className="text-slate-300 font-bold">{activeTask.state}</span>
        </div>

        {!isTerminal && (
          <button
            type="button"
            disabled={isExecuting}
            onClick={cancelActiveTask}
            className="px-3 py-1.5 rounded-lg text-xs font-bold bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/40 transition flex items-center gap-1.5"
          >
            <StopCircle className="w-3.5 h-3.5" />
            <span>🛑 Cancelar tarea</span>
          </button>
        )}
      </div>
    </div>
  );
};
