import React, { useEffect } from 'react';
import {
  X,
  Camera,
  Eye,
  ShieldCheck,
  Clock,
  Sparkles,
  AlertTriangle,
  Layers,
  Cpu,
} from 'lucide-react';
import { useVisionStore } from '../../stores/useVisionStore';
import { VisionMode } from '../../types/vision';

export const VisionModal: React.FC = () => {
  const {
    isModalOpen,
    config,
    isAnalyzing,
    latestResult,
    error,
    setIsModalOpen,
    fetchStatus,
    fetchConfig,
    updateConfig,
    analyzeNow,
  } = useVisionStore();

  useEffect(() => {
    if (isModalOpen) {
      fetchStatus();
      fetchConfig();
      const interval = setInterval(fetchStatus, 3000);
      return () => clearInterval(interval);
    }
  }, [isModalOpen, fetchStatus, fetchConfig]);

  if (!isModalOpen) return null;

  const currentMode = config?.mode || 'off';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="relative w-full max-w-2xl max-h-[90vh] bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-950/60">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
              <Camera className="w-5 h-5 text-indigo-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">Visión Local de Pantalla</h2>
              <p className="text-xs text-slate-400">Análisis multimodal local en memoria RAM (Fase 8)</p>
            </div>
          </div>
          <button
            onClick={() => setIsModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-5 flex-1">
          {/* 1. Selector de Modo de Visión */}
          <div className="space-y-2">
            <label className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
              <Eye className="w-3.5 h-3.5 text-indigo-400" />
              <span>Modo de Visión</span>
            </label>
            <div className="grid grid-cols-3 gap-2.5">
              {/* OFF */}
              <button
                type="button"
                onClick={() => updateConfig({ mode: 'off' as VisionMode, enabled: false })}
                className={`p-3 rounded-xl border text-left transition flex flex-col gap-1 ${
                  currentMode === 'off'
                    ? 'bg-rose-500/10 border-rose-500/40 text-rose-300 ring-1 ring-rose-500/30'
                    : 'bg-slate-950/50 border-slate-800 hover:border-slate-700 text-slate-400'
                }`}
              >
                <div className="flex items-center gap-1.5 font-bold text-xs">
                  <span className="w-2 h-2 rounded-full bg-rose-500" />
                  <span>Desactivada</span>
                </div>
                <p className="text-[10px] text-slate-400 leading-tight">Cero capturas ni análisis</p>
              </button>

              {/* ON_DEMAND */}
              <button
                type="button"
                onClick={() => updateConfig({ mode: 'on_demand' as VisionMode, enabled: true, allow_screen_capture: true })}
                className={`p-3 rounded-xl border text-left transition flex flex-col gap-1 ${
                  currentMode === 'on_demand'
                    ? 'bg-sky-500/10 border-sky-500/40 text-sky-300 ring-1 ring-sky-500/30'
                    : 'bg-slate-950/50 border-slate-800 hover:border-slate-700 text-slate-400'
                }`}
              >
                <div className="flex items-center gap-1.5 font-bold text-xs">
                  <span className="w-2 h-2 rounded-full bg-sky-500" />
                  <span>Bajo demanda</span>
                </div>
                <p className="text-[10px] text-slate-400 leading-tight">Solo cuando preguntas o pulsas</p>
              </button>

              {/* PROACTIVE */}
              <button
                type="button"
                onClick={() => updateConfig({ mode: 'proactive' as VisionMode, enabled: true, allow_screen_capture: true })}
                className={`p-3 rounded-xl border text-left transition flex flex-col gap-1 ${
                  currentMode === 'proactive'
                    ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300 ring-1 ring-emerald-500/30'
                    : 'bg-slate-950/50 border-slate-800 hover:border-slate-700 text-slate-400'
                }`}
              >
                <div className="flex items-center gap-1.5 font-bold text-xs">
                  <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  <span>Proactiva</span>
                </div>
                <p className="text-[10px] text-slate-400 leading-tight">Con enfriamiento de 60s</p>
              </button>
            </div>
          </div>

          {/* 2. Botón de Acción Principal y Alertas */}
          <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-200 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
                <span>Captura & Análisis en Vivo</span>
              </span>
              <span className="text-[10px] font-mono text-slate-400 flex items-center gap-1">
                <Cpu className="w-3 h-3 text-indigo-400" />
                <span>Modelo: {config?.model || 'moondream'}</span>
              </span>
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="button"
              disabled={isAnalyzing || currentMode === 'off'}
              onClick={() => analyzeNow()}
              className={`w-full py-3 px-4 rounded-xl font-bold text-xs flex items-center justify-center gap-2 transition shadow-lg ${
                currentMode === 'off'
                  ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                  : isAnalyzing
                  ? 'bg-indigo-600/50 text-indigo-200 cursor-wait animate-pulse'
                  : 'bg-gradient-to-r from-indigo-600 to-sky-600 hover:from-indigo-500 hover:to-sky-500 text-white shadow-indigo-500/20 cursor-pointer'
              }`}
            >
              <Camera className="w-4 h-4" />
              <span>{isAnalyzing ? 'Capturando en RAM y analizando...' : '📸 Analizar pantalla ahora'}</span>
            </button>
          </div>

          {/* 3. Resultado del Análisis Visual Reciente */}
          {latestResult && (
            <div className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-3 animate-fade-in">
              <div className="flex items-center justify-between text-xs border-b border-slate-800 pb-2">
                <span className="font-bold text-slate-200 flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5 text-sky-400" />
                  <span>Lo que Zelda ve en tu pantalla</span>
                </span>
                <span className="text-[10px] text-slate-500 font-mono flex items-center gap-1">
                  <Clock className="w-3 h-3" />
                  <span>{latestResult.analysis_latency_ms} ms</span>
                </span>
              </div>

              <p className="text-xs text-slate-200 leading-relaxed font-sans bg-slate-900/60 p-3 rounded-lg border border-slate-800/80">
                "{latestResult.screen_description}"
              </p>

              {latestResult.detected_elements?.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {latestResult.detected_elements.map((el, i) => (
                    <span
                      key={i}
                      className="px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 text-[10px] font-semibold"
                    >
                      {el}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* 4. Garantía de Seguridad */}
          <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-start gap-2.5 text-xs text-emerald-300">
            <ShieldCheck className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>100% Local y Privado:</strong> La captura se realiza directamente en la memoria RAM de tu computador y se analiza con tu modelo multimodal local de Ollama. La imagen se descarta de la memoria inmediatamente tras el análisis y nunca se guarda en disco ni se envía a internet.
            </p>
          </div>
        </div>

        {/* Footer */}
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
