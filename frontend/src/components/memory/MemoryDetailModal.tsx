import React, { useState, useEffect } from 'react';
import { X, Check, Brain } from 'lucide-react';
import { MemoryCategory, MEMORY_CATEGORY_META } from '../../types/memory';
import { useMemoryStore } from '../../stores/useMemoryStore';

export const MemoryDetailModal: React.FC = () => {
  const { isDetailModalOpen, editingMemory, setDetailModalOpen, addMemory, editMemory } = useMemoryStore();

  const [content, setContent] = useState('');
  const [category, setCategory] = useState<MemoryCategory>('preference');
  const [importance, setImportance] = useState(0.8);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (editingMemory) {
      setContent(editingMemory.content);
      setCategory(editingMemory.category);
      setImportance(editingMemory.importance);
    } else {
      setContent('');
      setCategory('preference');
      setImportance(0.8);
    }
  }, [editingMemory, isDetailModalOpen]);

  if (!isDetailModalOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) return;

    setIsLoading(true);
    try {
      if (editingMemory) {
        await editMemory(editingMemory.id, content.trim(), category, importance);
      } else {
        await addMemory(content.trim(), category, importance);
      }
      setDetailModalOpen(false);
    } catch (err) {
      console.error('Error guardando memoria:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const categories = Object.keys(MEMORY_CATEGORY_META) as MemoryCategory[];

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-lg w-full flex flex-col shadow-2xl overflow-hidden animate-fade-in">
        {/* Header */}
        <div className="px-6 py-4 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-purple-500/10 border border-purple-500/20 text-purple-400">
              <Brain className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-100">
                {editingMemory ? 'Editar Recuerdo' : 'Nuevo Recuerdo Explícito'}
              </h2>
              <p className="text-[11px] text-slate-400">
                {editingMemory ? 'Modifica el contenido o categoría' : 'Guarda una preferencia, dato de proyecto o experiencia'}
              </p>
            </div>
          </div>

          <button
            onClick={() => setDetailModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {/* Content Input */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">Contenido del Recuerdo</label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Ejemplo: Mi proyecto principal se llama CallShift y utiliza React con FastAPI..."
              rows={4}
              required
              className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition resize-none"
            />
          </div>

          {/* Category Select */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">Categoría</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as MemoryCategory)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-purple-500 transition"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {MEMORY_CATEGORY_META[cat]?.emoji} {MEMORY_CATEGORY_META[cat]?.label || cat}
                </option>
              ))}
            </select>
          </div>

          {/* Importance Slider */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-300">Nivel de Importancia</span>
              <span className="font-mono text-purple-300 font-bold">{(importance * 100).toFixed(0)}%</span>
            </div>
            <input
              type="range"
              min="0.2"
              max="1.0"
              step="0.05"
              value={importance}
              onChange={(e) => setImportance(parseFloat(e.target.value))}
              className="w-full accent-purple-500 cursor-pointer"
            />
            <div className="flex justify-between text-[10px] text-slate-500">
              <span>Bajo (0.25)</span>
              <span>Medio (0.50)</span>
              <span>Alto (0.75)</span>
              <span>Crítico (1.00)</span>
            </div>
          </div>

          {/* Footer Actions */}
          <div className="pt-3 border-t border-slate-800 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setDetailModalOpen(false)}
              className="px-4 py-2 rounded-xl text-xs font-medium text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={isLoading || !content.trim()}
              className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition flex items-center gap-1.5 disabled:opacity-50"
            >
              <Check className="w-4 h-4" />
              <span>{editingMemory ? 'Guardar Cambios' : 'Crear Recuerdo'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
