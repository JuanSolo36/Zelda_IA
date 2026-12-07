import React from 'react';
import {
  CheckCircle,
  Clock,
  AlertTriangle,
  Play,
  Search,
  XCircle,
  AppWindow,
  FolderOpen,
  FileText,
  FileEdit,
  HelpCircle,
  ShieldCheck,
} from 'lucide-react';
import { AgentTaskStep, StepState } from '../../types/agent';

interface TaskStepCardProps {
  step: AgentTaskStep;
  isCurrent: boolean;
}

export const TaskStepCard: React.FC<TaskStepCardProps> = ({ step, isCurrent }) => {
  const getToolIcon = () => {
    switch (step.tool_name) {
      case 'open_application':
        return <AppWindow className="w-4 h-4 text-sky-400" />;
      case 'open_folder':
        return <FolderOpen className="w-4 h-4 text-indigo-400" />;
      case 'read_file':
        return <FileText className="w-4 h-4 text-teal-400" />;
      case 'write_file':
        return <FileEdit className="w-4 h-4 text-amber-400" />;
      default:
        return <HelpCircle className="w-4 h-4 text-slate-400" />;
    }
  };

  const getStateMeta = (state: StepState) => {
    switch (state) {
      case 'PLANNED':
        return {
          label: '○ Pendiente',
          color: 'text-slate-400',
          bg: 'bg-slate-950/60',
          border: 'border-slate-800',
          icon: <Clock className="w-3.5 h-3.5 text-slate-500" />,
        };
      case 'WAITING_APPROVAL':
        return {
          label: '🟡 Esperando autorización',
          color: 'text-amber-300',
          bg: 'bg-amber-500/10',
          border: 'border-amber-500/40',
          icon: <AlertTriangle className="w-3.5 h-3.5 text-amber-400 animate-pulse" />,
        };
      case 'WAITING_FOR_USER':
        return {
          label: '🟣 Esperando respuesta',
          color: 'text-purple-300',
          bg: 'bg-purple-500/10',
          border: 'border-purple-500/40',
          icon: <HelpCircle className="w-3.5 h-3.5 text-purple-400 animate-pulse" />,
        };
      case 'EXECUTING':
        return {
          label: '🔵 Ejecutando...',
          color: 'text-sky-300',
          bg: 'bg-sky-500/10',
          border: 'border-sky-500/40',
          icon: <Play className="w-3.5 h-3.5 text-sky-400 animate-spin" />,
        };
      case 'VERIFYING':
        return {
          label: '🟣 Verificando...',
          color: 'text-purple-300',
          bg: 'bg-purple-500/10',
          border: 'border-purple-500/40',
          icon: <Search className="w-3.5 h-3.5 text-purple-400 animate-bounce" />,
        };
      case 'COMPLETED':
        return {
          label: '🟢 Completado',
          color: 'text-emerald-300',
          bg: 'bg-emerald-500/10',
          border: 'border-emerald-500/30',
          icon: <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />,
        };
      case 'FAILED':
        return {
          label: '🔴 Fallido',
          color: 'text-rose-300',
          bg: 'bg-rose-500/10',
          border: 'border-rose-500/40',
          icon: <XCircle className="w-3.5 h-3.5 text-rose-400" />,
        };
      case 'REJECTED':
      case 'CANCELLED':
      case 'SKIPPED':
        return {
          label: `⚫ ${state.toLowerCase()}`,
          color: 'text-slate-500',
          bg: 'bg-slate-900/40',
          border: 'border-slate-800',
          icon: <XCircle className="w-3.5 h-3.5 text-slate-500" />,
        };
      default:
        return {
          label: state,
          color: 'text-slate-400',
          bg: 'bg-slate-900',
          border: 'border-slate-800',
          icon: <Clock className="w-3.5 h-3.5" />,
        };
    }
  };

  const meta = getStateMeta(step.state);

  return (
    <div
      className={`p-3.5 rounded-xl border transition-all duration-200 ${meta.bg} ${meta.border} ${
        isCurrent ? 'ring-1 ring-sky-500/50 shadow-lg' : ''
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="flex items-center justify-center w-6 h-6 rounded-lg bg-slate-900 border border-slate-800 text-xs font-mono font-bold text-slate-300">
            {step.step_order}
          </div>
          <div className="flex items-center gap-1.5 font-semibold text-xs text-slate-200">
            {getToolIcon()}
            <span className="font-mono">{step.tool_name}</span>
          </div>
        </div>

        <div className={`flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full ${meta.color} bg-slate-950/60 border border-slate-800`}>
          {meta.icon}
          <span>{meta.label}</span>
        </div>
      </div>

      <p className="text-xs text-slate-300 mt-2">{step.reason || 'Paso de la tarea'}</p>

      {/* Parámetros */}
      {step.parameters && Object.keys(step.parameters).length > 0 && (
        <div className="mt-2 text-[11px] font-mono text-slate-400 bg-slate-950/80 p-2 rounded-lg border border-slate-900 overflow-x-auto truncate">
          {Object.entries(step.parameters).map(([k, v]) => (
            <div key={k} className="truncate">
              <span className="text-slate-500">{k}: </span>
              <span className="text-sky-300">{typeof v === 'string' ? v : JSON.stringify(v)}</span>
            </div>
          ))}
        </div>
      )}

      {/* Verificación real */}
      {step.verification_result && (
        <div className={`mt-2 p-2 rounded-lg text-[11px] flex items-center gap-1.5 ${
          step.verification_result.verified
            ? 'bg-emerald-950/40 border border-emerald-500/30 text-emerald-300'
            : 'bg-rose-950/40 border border-rose-500/30 text-rose-300'
        }`}>
          <ShieldCheck className="w-3.5 h-3.5 flex-shrink-0" />
          <span className="truncate">{step.verification_result.details}</span>
        </div>
      )}
    </div>
  );
};
