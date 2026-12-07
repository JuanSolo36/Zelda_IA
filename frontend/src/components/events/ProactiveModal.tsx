import React, { useEffect, useState } from 'react';
import {
  X,
  Zap,
  Activity,
  Volume2,
  VolumeX,
  ShieldAlert,
  Play,
  Terminal,
  RefreshCw,
} from 'lucide-react';
import { useEventsStore } from '../../stores/useEventsStore';
import { InteractionMode } from '../../types/events';

export const ProactiveModal: React.FC = () => {
  const {
    isModalOpen,
    settings,
    state,
    logs,
    isLoading,
    setIsModalOpen,
    fetchConfig,
    fetchState,
    fetchLogs,
    updateSettings,
    triggerEvent,
  } = useEventsStore();

  const [activeTab, setActiveTab] = useState<'config' | 'logs'>('config');

  useEffect(() => {
    if (isModalOpen) {
      fetchConfig();
      fetchState();
      fetchLogs();
      const interval = setInterval(() => {
        fetchState();
        fetchLogs();
      }, 4000);
      return () => clearInterval(interval);
    }
  }, [isModalOpen, fetchConfig, fetchState, fetchLogs]);

  if (!isModalOpen) return null;

  const modeColors: Record<InteractionMode, { bg: string; text: string; border: string }> = {
    active: { bg: 'bg-emerald-500/20', text: 'text-emerald-400', border: 'border-emerald-500/40' },
    normal: { bg: 'bg-sky-500/20', text: 'text-sky-400', border: 'border-sky-500/40' },
    quiet: { bg: 'bg-purple-500/20', text: 'text-purple-400', border: 'border-purple-500/40' },
    dnd: { bg: 'bg-rose-500/20', text: 'text-rose-400', border: 'border-rose-500/40' },
  };

  const modeDescriptions: Record<InteractionMode, string> = {
    active: 'Inicia interacciones y conversaciones frecuentemente.',
    normal: 'Reacciones equilibradas y moderadas con voz y gestos.',
    quiet: 'Solo expresiones visuales y movimientos (sin voz TTS).',
    dnd: 'No molestar: Zelda no inicia ninguna interacción.',
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[90vh] bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950/60">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-amber-500/10 border border-amber-500/20">
              <Zap className="w-5 h-5 text-amber-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Interacción Proactiva & Eventos</h2>
              <p className="text-xs text-slate-400">Controla cómo y cuándo Zelda reacciona de forma autónoma</p>
            </div>
          </div>
          <button
            onClick={() => setIsModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Live Status Card */}
        <div className="px-6 py-3 bg-slate-950/40 border-b border-slate-800/80 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                settings.interaction_mode === 'dnd'
                  ? 'bg-rose-500'
                  : settings.interaction_mode === 'quiet'
                  ? 'bg-purple-500'
                  : 'bg-emerald-400 animate-pulse'
              }`}
            />
            <span className="font-semibold text-slate-300">
              {settings.interaction_mode === 'dnd'
                ? 'Modo No Molestar Activo'
                : settings.interaction_mode === 'quiet'
                ? 'Modo Silencioso (Visual)'
                : 'Zelda Disponible para Interacción'}
            </span>
          </div>

          <div className="flex items-center gap-4 text-slate-400">
            <span>
              Enfriamiento de voz:{' '}
              <strong className="text-amber-400 font-mono">
                {state ? `${state.speech_cooldown_remaining_seconds}s` : '0s'}
              </strong>
            </span>
            <span>
              Emoción global:{' '}
              <strong className="text-emerald-400 capitalize">
                {state?.current_emotion?.primary || 'neutral'}
              </strong>
            </span>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex px-6 border-b border-slate-800 bg-slate-900/50">
          <button
            onClick={() => setActiveTab('config')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition ${
              activeTab === 'config'
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            Configuración & Modos
          </button>
          <button
            onClick={() => setActiveTab('logs')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'logs'
                ? 'border-emerald-500 text-emerald-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Terminal className="w-3.5 h-3.5" />
            <span>Registro de Decisiones ({logs.length})</span>
          </button>
        </div>

        {/* Tab Content */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1">
          {activeTab === 'config' ? (
            <>
              {/* 1. Modo de Interacción */}
              <div>
                <label className="text-xs font-bold text-slate-300 block mb-2">Modo de Interacción</label>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  {(['active', 'normal', 'quiet', 'dnd'] as InteractionMode[]).map((mode) => {
                    const isSelected = settings.interaction_mode === mode;
                    const colors = modeColors[mode];
                    return (
                      <button
                        key={mode}
                        onClick={() => updateSettings({ interaction_mode: mode })}
                        className={`p-3 rounded-xl border text-left transition flex flex-col justify-between ${
                          isSelected
                            ? `${colors.bg} ${colors.border} ${colors.text} ring-1 ring-emerald-500/50`
                            : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-bold text-xs capitalize">{mode}</span>
                          {mode === 'quiet' ? (
                            <VolumeX className="w-3.5 h-3.5" />
                          ) : mode === 'dnd' ? (
                            <ShieldAlert className="w-3.5 h-3.5" />
                          ) : mode === 'active' ? (
                            <Activity className="w-3.5 h-3.5" />
                          ) : (
                            <Volume2 className="w-3.5 h-3.5" />
                          )}
                        </div>
                        <span className="text-[10px] text-slate-500 leading-tight">
                          {modeDescriptions[mode]}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* 2. Nivel de Proactividad Slider */}
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200">Nivel de Proactividad</span>
                  <span className="text-xs font-mono font-bold text-emerald-400">
                    {settings.proactivity_level}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="5"
                  value={settings.proactivity_level}
                  onChange={(e) => updateSettings({ proactivity_level: parseInt(e.target.value, 10) })}
                  className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-emerald-500"
                />
                <div className="flex justify-between text-[10px] text-slate-500">
                  <span>0% (Completamente Reactiva)</span>
                  <span>50% (Equilibrada)</span>
                  <span>100% (Muy Proactiva)</span>
                </div>
              </div>

              {/* 3. Simulador de Eventos para Pruebas Rápidas */}
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200 flex items-center gap-1.5">
                    <Play className="w-3.5 h-3.5 text-amber-400" />
                    <span>Simulador de Eventos (Prueba Manual)</span>
                  </span>
                  <span className="text-[10px] text-slate-500">Dispara un evento al EventBus</span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                  <button
                    onClick={() => triggerEvent('session_started', { app: 'zelda_client' })}
                    disabled={isLoading}
                    className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-750 text-slate-200 text-xs font-medium border border-slate-700 transition flex items-center justify-center gap-1.5"
                  >
                    <span>⚡ Inicio Sesión</span>
                  </button>

                  <button
                    onClick={() => triggerEvent('user_returned', { inactive_minutes: 15 })}
                    disabled={isLoading}
                    className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-750 text-slate-200 text-xs font-medium border border-slate-700 transition flex items-center justify-center gap-1.5"
                  >
                    <span>👋 Usuario Regresa</span>
                  </button>

                  <button
                    onClick={() => triggerEvent('user_inactive', { idle_seconds: 300 })}
                    disabled={isLoading}
                    className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-750 text-slate-200 text-xs font-medium border border-slate-700 transition flex items-center justify-center gap-1.5"
                  >
                    <span>⏳ Inactividad</span>
                  </button>
                </div>
              </div>
            </>
          ) : (
            /* Tab Logs */
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
                <span>Historial de evaluación y decisiones de Zelda:</span>
                <button
                  onClick={() => fetchLogs()}
                  className="flex items-center gap-1 text-emerald-400 hover:underline"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>Actualizar</span>
                </button>
              </div>

              {logs.length === 0 ? (
                <div className="p-8 text-center text-slate-500 text-xs">
                  No hay eventos registrados aún. Dispara un evento desde la pestaña de configuración.
                </div>
              ) : (
                <div className="space-y-1.5 font-mono text-[11px]">
                  {logs.map((log) => (
                    <div
                      key={log.id}
                      className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800/80 text-slate-300 space-y-1"
                    >
                      <div className="flex items-center justify-between text-slate-400 text-[10px]">
                        <span className="text-amber-400 font-bold">[{log.timestamp}]</span>
                        <span className="uppercase px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700">
                          {log.event_type}
                        </span>
                      </div>
                      <div className="flex items-center justify-between">
                        <span className="text-slate-200">{log.decision}</span>
                        <span
                          className={`text-[10px] font-bold ${
                            log.reaction_type === 'voice_and_visual'
                              ? 'text-emerald-400'
                              : log.reaction_type === 'visual_only'
                              ? 'text-purple-400'
                              : 'text-slate-500'
                          }`}
                        >
                          {log.reaction_type}
                        </span>
                      </div>
                      {log.response_text && (
                        <p className="text-emerald-300 font-sans italic text-xs pt-1 border-t border-slate-800/60">
                          "{log.response_text}"
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 bg-slate-950/60 border-t border-slate-800 flex justify-end">
          <button
            onClick={() => setIsModalOpen(false)}
            className="px-4 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold transition"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};
