import React from 'react';
import { Trash2, Edit3, Clock, Sparkles } from 'lucide-react';
import { Memory, MEMORY_CATEGORY_META } from '../../types/memory';

interface MemoryCardProps {
  memory: Memory;
  onEdit: (memory: Memory) => void;
  onDelete: (id: string) => void;
}

export const MemoryCard: React.FC<MemoryCardProps> = ({ memory, onEdit, onDelete }) => {
  const meta = MEMORY_CATEGORY_META[memory.category] || MEMORY_CATEGORY_META.general;

  const getImportanceBadge = (importance: number) => {
    if (importance >= 0.85) {
      return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/20 text-rose-300 border border-rose-500/30">Crítico</span>;
    }
    if (importance >= 0.65) {
      return <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">Alto</span>;
    }
    if (importance >= 0.35) {
      return <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-sky-500/20 text-sky-300 border border-sky-500/30">Medio</span>;
    }
    return <span className="px-2 py-0.5 rounded text-[10px] font-normal bg-slate-500/20 text-slate-300 border border-slate-500/30">Bajo</span>;
  };

  const getSourceLabel = (src: string) => {
    if (src.includes('explicit')) return 'Explícito';
    if (src.includes('corrected')) return 'Corregido';
    return 'Conversación';
  };

  return (
    <div className="group relative bg-slate-950/80 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-xl p-4 transition-all duration-200 shadow-sm flex flex-col justify-between gap-3">
      <div className="space-y-2">
        {/* Header */}
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <span className="text-base">{meta.emoji}</span>
            <span className={`text-xs font-semibold ${meta.color}`}>{meta.label}</span>
          </div>

          <div className="flex items-center gap-1.5">
            {getImportanceBadge(memory.importance)}
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
              {getSourceLabel(memory.source)}
            </span>
          </div>
        </div>

        {/* Content */}
        <p className="text-xs text-slate-200 leading-relaxed break-words font-sans">
          {memory.content}
        </p>
      </div>

      {/* Footer */}
      <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-500">
        <div className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          <span>{new Date(memory.created_at).toLocaleDateString()}</span>
          {memory.confidence && (
            <span className="ml-1 flex items-center gap-0.5 text-emerald-400/80 text-[10px]">
              <Sparkles className="w-2.5 h-2.5" />
              {(memory.confidence * 100).toFixed(0)}%
            </span>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-1 opacity-80 group-hover:opacity-100 transition">
          <button
            onClick={() => onEdit(memory)}
            className="p-1 rounded text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
            title="Editar recuerdo"
          >
            <Edit3 className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => onDelete(memory.id)}
            className="p-1 rounded text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
            title="Olvidar recuerdo"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
