import React from 'react';
import { Brain, X, Plus, Search, Settings } from 'lucide-react';
import { useMemoryStore } from '../../stores/useMemoryStore';
import { MEMORY_CATEGORY_META, MemoryCategory, Memory } from '../../types/memory';
import { MemoryCard } from './MemoryCard';
import { MemoryDetailModal } from './MemoryDetailModal';
import { MemorySettingsModal } from './MemorySettingsModal';

export const MemoryModal: React.FC = () => {
  const {
    memories,
    isLoading,
    selectedCategory,
    searchQuery,
    isMemoryModalOpen,
    setMemoryModalOpen,
    setSelectedCategory,
    setSearchQuery,
    setSettingsModalOpen,
    setDetailModalOpen,
    removeMemory,
  } = useMemoryStore();

  if (!isMemoryModalOpen) return null;

  const categories: (MemoryCategory | 'all')[] = [
    'all',
    'project',
    'preference',
    'experience',
    'solution',
    'problem',
    'fact',
    'personal_context',
  ];

  return (
    <div className="fixed inset-0 z-50 overflow-hidden flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-950/80 backdrop-blur-md transition-opacity"
        onClick={() => setMemoryModalOpen(false)}
      />

      {/* Modal Container */}
      <div className="relative w-full max-w-3xl max-h-[85vh] bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl flex flex-col overflow-hidden z-10 animate-fade-in">
        {/* Header */}
        <div className="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-950/80">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-purple-500/10 border border-purple-500/30 text-purple-400">
              <Brain className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-slate-100">Memoria Adaptativa de Zelda</h3>
                <span className="text-xs px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 font-semibold border border-purple-500/30">
                  {memories.length} {memories.length === 1 ? 'recuerdo' : 'recuerdos'}
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Recuerdos a largo plazo, preferencias aprendidas y contexto de proyectos
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setSettingsModalOpen(true)}
              className="p-2 rounded-xl text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition border border-slate-700"
              title="Configuración y Privacidad"
            >
              <Settings className="w-4 h-4" />
            </button>

            <button
              onClick={() => setDetailModalOpen(true)}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold bg-purple-600 hover:bg-purple-500 text-white transition shadow-sm"
            >
              <Plus className="w-4 h-4" />
              <span>Nuevo Recuerdo</span>
            </button>

            <button
              onClick={() => setMemoryModalOpen(false)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Search & Filter Bar */}
        <div className="p-4 bg-slate-950/40 border-b border-slate-800/80 space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Buscar semánticamente en los recuerdos de Zelda (ej. 'CallShift', 'tecnologías')..."
              className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-9 pr-4 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition"
            />
          </div>

          {/* Category Tabs */}
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-none">
            {categories.map((cat) => {
              const meta = cat === 'all' ? { label: 'Todos', emoji: '🌐' } : MEMORY_CATEGORY_META[cat];
              const isSelected = selectedCategory === cat;
              return (
                <button
                  key={cat}
                  onClick={() => setSelectedCategory(cat)}
                  className={`flex items-center gap-1 px-3 py-1 rounded-lg text-xs font-medium whitespace-nowrap transition ${
                    isSelected
                      ? 'bg-purple-500/20 text-purple-200 border border-purple-500/40 shadow-sm font-semibold'
                      : 'bg-slate-800/60 hover:bg-slate-800 text-slate-400 hover:text-slate-200 border border-transparent'
                  }`}
                >
                  <span>{meta?.emoji || '•'}</span>
                  <span>{meta?.label || cat}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Memories Grid */}
        <div className="flex-1 p-5 overflow-y-auto">
          {isLoading ? (
            <div className="flex items-center justify-center py-12 text-slate-500 text-xs">
              Cargando recuerdos...
            </div>
          ) : memories.length === 0 ? (
            <div className="text-center py-12 space-y-2">
              <div className="text-2xl">🧠</div>
              <p className="text-xs text-slate-400 font-medium">No se encontraron recuerdos guardados.</p>
              <p className="text-[11px] text-slate-500 max-w-sm mx-auto">
                Puedes pedirle a Zelda en el chat: <span className="text-purple-300 font-mono">"Zelda, recuerda que mi proyecto se llama CallShift"</span> o añadir uno manualmente.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {memories.map((mem) => (
                <MemoryCard
                  key={mem.id}
                  memory={mem}
                  onEdit={(m: Memory) => setDetailModalOpen(true, m)}
                  onDelete={(id: string) => removeMemory(id)}
                />
              ))}
            </div>
          )}
        </div>

        {/* Modals */}
        <MemoryDetailModal />
        <MemorySettingsModal />
      </div>
    </div>
  );
};
