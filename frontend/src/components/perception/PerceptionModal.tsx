import React, { useEffect, useState } from 'react';
import {
  X,
  Eye,
  Monitor,
  Activity,
  Clock,
  Gamepad2,
  Lock,
  Terminal,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { usePerceptionStore } from '../../stores/usePerceptionStore';

export const PerceptionModal: React.FC = () => {
  const {
    isModalOpen,
    status,
    privacy,
    logs,
    setIsModalOpen,
    fetchStatus,
    fetchConfig,
    fetchLogs,
    updateConfig,
  } = usePerceptionStore();

  const [activeTab, setActiveTab] = useState<'overview' | 'logs'>('overview');

  useEffect(() => {
    if (isModalOpen) {
      fetchStatus();
      fetchConfig();
      fetchLogs();
      const interval = setInterval(() => {
        fetchStatus();
        fetchLogs();
      }, 3000);
      return () => clearInterval(interval);
    }
  }, [isModalOpen, fetchStatus, fetchConfig, fetchLogs]);

  if (!isModalOpen) return null;

  const sessionMinutes = status ? Math.floor(status.session_duration_seconds / 60) : 0;
  const sessionHours = Math.floor(sessionMinutes / 60);
  const remainingMins = sessionMinutes % 60;
  const sessionTimeStr = sessionHours > 0 ? `${sessionHours}h ${remainingMins}m` : `${sessionMinutes} min`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[90vh] bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950/60">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-sky-500/10 border border-sky-500/20">
              <Eye className="w-5 h-5 text-sky-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Percepción Local de Zelda</h2>
              <p className="text-xs text-slate-400">Contexto del computador y privacidad local en tiempo real</p>
            </div>
          </div>
          <button
            onClick={() => setIsModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Navigation */}
        <div className="flex px-6 border-b border-slate-800 bg-slate-900/50">
          <button
            onClick={() => setActiveTab('overview')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'overview'
                ? 'border-sky-500 text-sky-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Monitor className="w-3.5 h-3.5" />
            <span>Estado & Privacidad</span>
          </button>
          <button
            onClick={() => setActiveTab('logs')}
            className={`py-2.5 px-4 text-xs font-semibold border-b-2 transition flex items-center gap-1.5 ${
              activeTab === 'logs'
                ? 'border-sky-500 text-sky-400'
                : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Terminal className="w-3.5 h-3.5" />
            <span>Registro de Percepción ({logs.length})</span>
          </button>
        </div>

        {/* Tab Content */}
        <div className="p-6 overflow-y-auto space-y-5 flex-1">
          {activeTab === 'overview' ? (
            <>
              {/* 1. Metric Cards Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {/* Active App Card */}
                <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
                  <div className="flex items-center gap-1.5 text-slate-400 text-xs">
                    <Monitor className="w-3.5 h-3.5 text-sky-400" />
                    <span>App Activa</span>
                  </div>
                  <p className="text-xs font-bold text-slate-100 truncate" title={status?.active_application || 'Ninguna'}>
                    {status?.active_application || 'Detectando...'}
                  </p>
                </div>

                {/* User Activity State */}
                <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
                  <div className="flex items-center gap-1.5 text-slate-400 text-xs">
                    <Activity className="w-3.5 h-3.5 text-emerald-400" />
                    <span>Actividad</span>
                  </div>
                  <p className="text-xs font-bold text-emerald-400 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                    <span>{status?.is_user_active ? 'Usuario Activo' : `Inactivo (${Math.round(status?.idle_seconds || 0)}s)`}</span>
                  </p>
                </div>

                {/* Session Uptime */}
                <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
                  <div className="flex items-center gap-1.5 text-slate-400 text-xs">
                    <Clock className="w-3.5 h-3.5 text-amber-400" />
                    <span>Sesión</span>
                  </div>
                  <p className="text-xs font-bold text-slate-100 font-mono">
                    {sessionTimeStr}
                  </p>
                </div>

                {/* Game Detection */}
                <div className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 space-y-1">
                  <div className="flex items-center gap-1.5 text-slate-400 text-xs">
                    <Gamepad2 className="w-3.5 h-3.5 text-purple-400" />
                    <span>Juegos</span>
                  </div>
                  <p className="text-xs font-bold text-slate-300">
                    {status?.is_game_active ? '🎮 Detectado' : 'Inactivo'}
                  </p>
                </div>
              </div>

              {/* 2. Configuración de Privacidad */}
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200 flex items-center gap-1.5">
                    <Lock className="w-3.5 h-3.5 text-sky-400" />
                    <span>Políticas de Privacidad de Percepción</span>
                  </span>
                  <span className="text-[10px] text-slate-500 font-mono">Fase 7</span>
                </div>

                <div className="space-y-2.5 text-xs">
                  {/* Observe Application */}
                  <label className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 hover:border-slate-700 cursor-pointer transition">
                    <div>
                      <p className="font-semibold text-slate-200">Detectar aplicación activa</p>
                      <p className="text-[10px] text-slate-400">Permite a Zelda saber el nombre de la app abierta (ej. VS Code, Chrome)</p>
                    </div>
                    <input
                      type="checkbox"
                      checked={privacy.observe_application}
                      onChange={(e) => updateConfig({ observe_application: e.target.checked })}
                      className="w-4 h-4 rounded text-sky-500 bg-slate-800 border-slate-700 focus:ring-0 focus:ring-offset-0 cursor-pointer"
                    />
                  </label>

                  {/* Observe Window Title */}
                  <label className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 hover:border-slate-700 cursor-pointer transition">
                    <div>
                      <p className="font-semibold text-slate-200 flex items-center gap-1.5">
                        <span>Leer título de la ventana</span>
                        <span className="text-[10px] px-1.5 py-0.2 rounded bg-amber-500/10 text-amber-300 border border-amber-500/20">
                          Protegido
                        </span>
                      </p>
                      <p className="text-[10px] text-slate-400">Por defecto desactivado para no leer nombres de archivos confidenciales</p>
                    </div>
                    <input
                      type="checkbox"
                      checked={privacy.observe_window_title}
                      onChange={(e) => updateConfig({ observe_window_title: e.target.checked })}
                      className="w-4 h-4 rounded text-sky-500 bg-slate-800 border-slate-700 focus:ring-0 focus:ring-offset-0 cursor-pointer"
                    />
                  </label>

                  {/* Observe Activity */}
                  <label className="flex items-center justify-between p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 hover:border-slate-700 cursor-pointer transition">
                    <div>
                      <p className="font-semibold text-slate-200">Detectar inactividad del usuario</p>
                      <p className="text-[10px] text-slate-400">Calcula el tiempo transcurrido sin input global (sin registrar teclas)</p>
                    </div>
                    <input
                      type="checkbox"
                      checked={privacy.observe_active_window}
                      onChange={(e) => updateConfig({ observe_active_window: e.target.checked })}
                      className="w-4 h-4 rounded text-sky-500 bg-slate-800 border-slate-700 focus:ring-0 focus:ring-offset-0 cursor-pointer"
                    />
                  </label>
                </div>
              </div>

              {/* 3. Garantía de Seguridad y Privacidad */}
              <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-start gap-2.5 text-xs text-emerald-300">
                <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                <p className="leading-relaxed">
                  <strong>Garantía de Privacidad:</strong> La percepción de Zelda se ejecuta 100% de forma local en tu computadora. No se almacenan pulsaciones de teclado, no se capturan pantallas automáticamente ni se envían datos a servidores externos.
                </p>
              </div>
            </>
          ) : (
            /* Logs Tab */
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
                <span>Eventos de percepción detectados en el sistema:</span>
                <button
                  onClick={() => fetchLogs()}
                  className="flex items-center gap-1 text-sky-400 hover:underline"
                >
                  <RefreshCw className="w-3 h-3" />
                  <span>Actualizar</span>
                </button>
              </div>

              {logs.length === 0 ? (
                <div className="p-8 text-center text-slate-500 text-xs">
                  No hay eventos de percepción registrados aún.
                </div>
              ) : (
                <div className="space-y-1.5 font-mono text-[11px]">
                  {logs.map((log) => (
                    <div
                      key={log.id}
                      className="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800/80 text-slate-300 flex items-center justify-between"
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-sky-400 font-bold">[{log.timestamp}]</span>
                        <span className="uppercase px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700 text-[10px]">
                          {log.event_type}
                        </span>
                        <span className="text-slate-200 font-semibold">{log.app_name}</span>
                      </div>
                      <span className="text-[10px] text-slate-500">{log.details}</span>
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
