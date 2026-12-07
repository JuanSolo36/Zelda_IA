import React from 'react';
import {
  Clock,
  Play,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Search,
  StopCircle,
} from 'lucide-react';
import { CommandState } from '../../types/command';

interface CommandStatusBadgeProps {
  state: CommandState;
}

export const CommandStatusBadge: React.FC<CommandStatusBadgeProps> = ({ state }) => {
  const getMeta = () => {
    switch (state) {
      case 'PENDING':
        return {
          label: '○ Pendiente',
          color: 'text-slate-400',
          bg: 'bg-slate-900 border-slate-700',
          icon: <Clock className="w-3 h-3 text-slate-400" />,
        };
      case 'STARTING':
        return {
          label: '🟡 Iniciando...',
          color: 'text-amber-300',
          bg: 'bg-amber-500/10 border-amber-500/30',
          icon: <Play className="w-3 h-3 text-amber-400 animate-spin" />,
        };
      case 'RUNNING':
        return {
          label: '🔵 Ejecutando...',
          color: 'text-sky-300',
          bg: 'bg-sky-500/10 border-sky-500/40',
          icon: <Play className="w-3 h-3 text-sky-400 animate-spin" />,
        };
      case 'CANCELLING':
        return {
          label: '🟠 Deteniendo...',
          color: 'text-orange-300',
          bg: 'bg-orange-500/10 border-orange-500/40',
          icon: <StopCircle className="w-3 h-3 text-orange-400 animate-pulse" />,
        };
      case 'COMPLETED':
        return {
          label: '🟢 Completado',
          color: 'text-emerald-300',
          bg: 'bg-emerald-500/10 border-emerald-500/30',
          icon: <CheckCircle className="w-3 h-3 text-emerald-400" />,
        };
      case 'FAILED':
        return {
          label: '🔴 Fallido',
          color: 'text-rose-300',
          bg: 'bg-rose-500/10 border-rose-500/40',
          icon: <XCircle className="w-3 h-3 text-rose-400" />,
        };
      case 'TIMEOUT':
        return {
          label: '⌛ Tiempo agotado',
          color: 'text-amber-300',
          bg: 'bg-amber-500/10 border-amber-500/40',
          icon: <AlertTriangle className="w-3 h-3 text-amber-400" />,
        };
      case 'CANCELLED':
        return {
          label: '⚫ Cancelado',
          color: 'text-slate-400',
          bg: 'bg-slate-900/60 border-slate-800',
          icon: <StopCircle className="w-3 h-3 text-slate-500" />,
        };
      default:
        return {
          label: state,
          color: 'text-slate-300',
          bg: 'bg-slate-800 border-slate-700',
          icon: <Search className="w-3 h-3" />,
        };
    }
  };

  const meta = getMeta();

  return (
    <div
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${meta.bg} ${meta.color}`}
    >
      {meta.icon}
      <span>{meta.label}</span>
    </div>
  );
};
