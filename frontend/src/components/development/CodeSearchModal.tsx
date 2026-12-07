import React, { useState } from 'react';
import { Search, X, FileText } from 'lucide-react';
import { useDevAssistantStore } from '../../stores/useDevAssistantStore';

export const CodeSearchModal: React.FC = () => {
  const {
    searchResults,
    isSearchModalOpen,
    isLoading,
    setIsSearchModalOpen,
    searchCode,
  } = useDevAssistantStore();

  const [query, setQuery] = useState('');
  const [isRegex, setIsRegex] = useState(false);

  if (!isSearchModalOpen) return null;

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      searchCode(query.trim(), undefined, isRegex);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-2xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden animate-fade-in">
        {/* Header */}
        <div className="px-6 py-4 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-sky-500/10 border border-sky-500/20 text-sky-400">
              <Search className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Búsqueda de Código Segura</h2>
              <p className="text-xs text-slate-400">Exploración de símbolos y referencias en el proyecto</p>
            </div>
          </div>

          <button
            onClick={() => setIsSearchModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Search Bar Form */}
        <form onSubmit={handleSearch} className="p-4 bg-slate-950/40 border-b border-slate-800 flex gap-2">
          <div className="relative flex-1">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar símbolo o texto (ej. UserService, handleAuth)..."
              className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-sky-500 transition"
            />
          </div>

          <label className="flex items-center gap-1.5 px-3 py-2 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-400 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={isRegex}
              onChange={(e) => setIsRegex(e.target.checked)}
              className="rounded bg-slate-800 border-slate-700 text-sky-500 focus:ring-0"
            />
            <span>Regex</span>
          </label>

          <button
            type="submit"
            disabled={isLoading || !query.trim()}
            className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-xs font-bold transition disabled:opacity-50"
          >
            {isLoading ? 'Buscando...' : 'Buscar'}
          </button>
        </form>

        {/* Search Results */}
        <div className="flex-1 p-4 overflow-y-auto space-y-2">
          {!searchResults ? (
            <div className="text-center text-slate-500 text-xs py-8">
              Introduce un término para buscar en los archivos autorizados del proyecto.
            </div>
          ) : searchResults.matches.length === 0 ? (
            <div className="text-center text-slate-400 text-xs py-8">
              No se encontraron coincidencias para "{searchResults.query}".
            </div>
          ) : (
            searchResults.matches.map((m: any, idx: number) => (
              <div
                key={idx}
                className="p-3 bg-slate-950 border border-slate-800/80 rounded-xl space-y-1 font-mono text-xs"
              >
                <div className="flex items-center justify-between text-slate-300">
                  <div className="flex items-center gap-1.5 text-sky-300 font-semibold">
                    <FileText className="w-3.5 h-3.5" />
                    <span>{m.file}</span>
                  </div>
                  <span className="text-slate-500 text-[11px]">Línea {m.line}</span>
                </div>
                <div className="text-slate-400 bg-slate-900/60 p-2 rounded-lg border border-slate-800/60 whitespace-pre-wrap break-all">
                  {m.content}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
