import React, { useState, useEffect } from 'react';
import { X, RotateCcw, Sparkles, Sliders, History } from 'lucide-react';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { PersonalityTraits, TRAIT_LABELS, PersonalityChangeLog } from '../../types/personality';
import { getPersonalityHistory, restorePersonality, setEvolutionSettings, updatePersonality } from '../../services/api';

export const PersonalityDrawer: React.FC = () => {
  const {
    personality,
    autoEvolution,
    isPersonalityDrawerOpen,
    setPersonalityDrawerOpen,
    setPersonalityTrait,
    setPersonalityState,
    setAutoEvolution,
  } = useZeldaStore();

  const [activeTab, setActiveTab] = useState<'traits' | 'audit'>('traits');
  const [auditLogs, setAuditLogs] = useState<PersonalityChangeLog[]>([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [isRestoring, setIsRestoring] = useState(false);

  useEffect(() => {
    if (isPersonalityDrawerOpen && activeTab === 'audit') {
      fetchAuditHistory();
    }
  }, [isPersonalityDrawerOpen, activeTab]);

  const fetchAuditHistory = async () => {
    setIsLoadingHistory(true);
    try {
      const res = await getPersonalityHistory(40);
      if (res.success) {
        setAuditLogs(res.changes);
      }
    } catch (err) {
      console.error('Error al obtener historial de cambios:', err);
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const handleRestore = async () => {
    if (window.confirm('¿Restaurar todos los rasgos de personalidad a los valores iniciales de fábrica?')) {
      setIsRestoring(true);
      try {
        const restored = await restorePersonality();
        setPersonalityState(restored);
        alert('Personalidad de Zelda restaurada a sus valores originales.');
      } catch (err) {
        console.error('Error al restaurar personalidad:', err);
      } finally {
        setIsRestoring(false);
      }
    }
  };

  const handleToggleEvolution = async () => {
    const nextState = !autoEvolution;
    try {
      await setEvolutionSettings(nextState);
      setAutoEvolution(nextState);
    } catch (err) {
      console.error('Error al cambiar configuración de evolución:', err);
    }
  };

  const handleSliderChange = async (key: keyof PersonalityTraits, val: number) => {
    setPersonalityTrait(key, val);
  };

  const handleSliderCommit = async () => {
    try {
      const current = useZeldaStore.getState().personality;
      await updatePersonality(current);
    } catch (err) {
      console.error('Error al guardar cambios de rasgos en backend:', err);
    }
  };

  if (!isPersonalityDrawerOpen) return null;

  const traitKeys = Object.keys(personality) as (keyof PersonalityTraits)[];

  return (
    <div className="fixed inset-0 z-50 overflow-hidden">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm transition-opacity"
        onClick={() => setPersonalityDrawerOpen(false)}
      />

      <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
        <div className="w-screen max-w-md bg-slate-900 border-l border-slate-800 shadow-2xl flex flex-col">
          {/* Header */}
          <div className="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
                <Sliders className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-100">Personalidad de Zelda</h3>
                <p className="text-xs text-slate-400">Rasgos cognitivos, evolución y auditoría</p>
              </div>
            </div>

            <button
              onClick={() => setPersonalityDrawerOpen(false)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation Tabs */}
          <div className="flex border-b border-slate-800 bg-slate-950/40 px-4 pt-2">
            <button
              onClick={() => setActiveTab('traits')}
              className={`flex items-center gap-1.5 px-4 py-2 text-xs font-semibold border-b-2 transition ${
                activeTab === 'traits'
                  ? 'border-emerald-400 text-emerald-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <Sliders className="w-3.5 h-3.5" />
              <span>Rasgos Activos</span>
            </button>

            <button
              onClick={() => setActiveTab('audit')}
              className={`flex items-center gap-1.5 px-4 py-2 text-xs font-semibold border-b-2 transition ${
                activeTab === 'audit'
                  ? 'border-emerald-400 text-emerald-300'
                  : 'border-transparent text-slate-400 hover:text-slate-200'
              }`}
            >
              <History className="w-3.5 h-3.5" />
              <span>Auditoría de Cambios</span>
            </button>
          </div>

          {/* Tab Content */}
          <div className="flex-1 overflow-y-auto p-5 space-y-5">
            {activeTab === 'traits' ? (
              <>
                {/* Auto Evolution Toggle Card */}
                <div className="p-4 rounded-xl bg-slate-800/60 border border-slate-700/60 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-emerald-400" />
                      <span className="text-xs font-semibold text-slate-200">Evolución Automática</span>
                    </div>
                    <button
                      onClick={handleToggleEvolution}
                      className={`text-[10px] font-semibold px-2.5 py-1 rounded-full border transition ${
                        autoEvolution
                          ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40 hover:bg-emerald-500/30'
                          : 'bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200'
                      }`}
                    >
                      {autoEvolution ? '✓ Activada' : 'Pausada'}
                    </button>
                  </div>
                  <p className="text-[11px] text-slate-400 leading-relaxed">
                    Zelda adapta sus rasgos de manera gradual ante patrones repetidos, manteniendo la estabilidad de sus rasgos centrales.
                  </p>
                </div>

                {/* Trait Sliders */}
                <div className="space-y-3.5">
                  <h4 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Rasgos Principales
                  </h4>

                  {traitKeys.map((key) => {
                    const meta = TRAIT_LABELS[key];
                    const value = personality[key];
                    const percentage = Math.round(value * 100);

                    return (
                      <div
                        key={key}
                        className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 hover:border-slate-700 transition"
                      >
                        <div className="flex items-center justify-between mb-1">
                          <div className="flex items-center gap-2">
                            <span className="text-sm">{meta.emoji}</span>
                            <div>
                              <span className="text-xs font-semibold text-slate-200">{meta.label}</span>
                              <span className="text-[10px] text-slate-500 block leading-none">
                                {meta.description}
                              </span>
                            </div>
                          </div>
                          <span className="text-xs font-mono font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                            {percentage}%
                          </span>
                        </div>

                        {/* Range Slider */}
                        <input
                          type="range"
                          min="0"
                          max="1"
                          step="0.01"
                          value={value}
                          onChange={(e) => handleSliderChange(key, parseFloat(e.target.value))}
                          onMouseUp={handleSliderCommit}
                          onTouchEnd={handleSliderCommit}
                          className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-emerald-400 mt-2"
                        />

                        {/* Progress Bar */}
                        <div className="w-full bg-slate-800/80 h-1 rounded-full overflow-hidden mt-1">
                          <div
                            className="bg-gradient-to-r from-emerald-500 to-teal-400 h-full rounded-full transition-all duration-150"
                            style={{ width: `${percentage}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </>
            ) : (
              /* Audit History Tab */
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-300">
                    Registro de Auditoría ({auditLogs.length})
                  </span>
                  <button
                    onClick={fetchAuditHistory}
                    className="text-[10px] text-emerald-400 hover:underline"
                  >
                    Actualizar
                  </button>
                </div>

                {isLoadingHistory ? (
                  <div className="py-12 text-center text-xs text-slate-400">
                    Cargando historial de cambios...
                  </div>
                ) : auditLogs.length === 0 ? (
                  <div className="py-12 text-center text-xs text-slate-500 space-y-1">
                    <History className="w-8 h-8 mx-auto text-slate-600" />
                    <p>No se han registrado modificaciones todavía.</p>
                  </div>
                ) : (
                  auditLogs.map((log) => {
                    const traitMeta = TRAIT_LABELS[log.trait as keyof PersonalityTraits];
                    const isIncrease = log.new_value > log.old_value;

                    return (
                      <div
                        key={log.id}
                        className="p-3 rounded-xl bg-slate-950/60 border border-slate-800/80 space-y-1.5"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-1.5">
                            <span>{traitMeta?.emoji || '✨'}</span>
                            <span className="text-xs font-semibold text-slate-200">
                              {traitMeta?.label || log.trait}
                            </span>
                            <span
                              className={`text-[10px] font-mono font-bold px-1.5 py-0.2 rounded ${
                                isIncrease
                                  ? 'text-emerald-400 bg-emerald-500/10'
                                  : 'text-amber-400 bg-amber-500/10'
                              }`}
                            >
                              {Math.round(log.old_value * 100)}% → {Math.round(log.new_value * 100)}%
                            </span>
                          </div>

                          <span
                            className={`text-[10px] px-1.5 py-0.2 rounded font-semibold ${
                              log.automatic
                                ? 'bg-purple-500/10 text-purple-300 border border-purple-500/20'
                                : 'bg-slate-800 text-slate-400'
                            }`}
                          >
                            {log.automatic ? 'Automático' : 'Manual'}
                          </span>
                        </div>

                        <p className="text-[11px] text-slate-400 leading-relaxed">
                          {log.reason}
                        </p>

                        <span className="text-[10px] text-slate-600 block">
                          {new Date(log.created_at).toLocaleString()}
                        </span>
                      </div>
                    );
                  })
                )}
              </div>
            )}
          </div>

          {/* Footer Controls */}
          <div className="p-4 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between">
            <button
              onClick={handleRestore}
              disabled={isRestoring}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium text-slate-400 hover:text-white bg-slate-800/80 hover:bg-slate-800 border border-slate-700 transition"
              title="Restaurar rasgos a los valores de fábrica"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Restaurar Original</span>
            </button>

            <button
              onClick={() => setPersonalityDrawerOpen(false)}
              className="px-4 py-2 rounded-lg text-xs font-semibold text-slate-950 bg-emerald-400 hover:bg-emerald-300 shadow-md shadow-emerald-400/20 transition"
            >
              Listo
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
