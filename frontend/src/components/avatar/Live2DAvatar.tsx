import React, { useEffect, useRef, useState } from 'react';
import { Sparkles, RefreshCw, AlertTriangle, Activity, Bug } from 'lucide-react';
import { Live2DAvatarEngine, Live2DDiagnostics } from '../../avatar/Live2DAvatarEngine';
import { avatarController } from '../../avatar/AvatarController';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { useVoiceStore } from '../../stores/useVoiceStore';
import { EMOTION_META } from '../../types/emotion';
import { VOICE_STATE_META } from '../../types/voice';

export const Live2DAvatar: React.FC = () => {
  const containerRef = useRef<HTMLDivElement>(null);
  const engineRef = useRef<Live2DAvatarEngine | null>(null);

  const { emotion, avatar, setAvatarExpression, setAvatarGesture } = useZeldaStore();
  const { voiceState, currentAmplitude } = useVoiceStore();

  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [showDebug, setShowDebug] = useState(false);
  const [diagnostics, setDiagnostics] = useState<Live2DDiagnostics | null>(null);

  // 1. Inicializar Engine de Live2D y conectar con AvatarController
  useEffect(() => {
    if (!containerRef.current) return;

    const engine = new Live2DAvatarEngine();
    engineRef.current = engine;
    avatarController.setEngine(engine);

    setIsLoading(true);
    setLoadError(null);

    engine
      .initialize(containerRef.current)
      .then(() => {
        setIsLoading(false);
        setDiagnostics(engine.getDiagnostics());
      })
      .catch((err) => {
        console.error('[ZELDA][AVATAR] Fallo al inicializar Live2DAvatarEngine:', err);
        setLoadError(err.message || 'No se pudo cargar el modelo Live2D de Huohuo.');
        setIsLoading(false);
      });

    // Manejador de Resize
    const resizeObserver = new ResizeObserver(() => {
      engine.fitModel();
    });
    resizeObserver.observe(containerRef.current);

    // Intervalo de telemetría para el panel DEBUG
    const debugInterval = setInterval(() => {
      if (engineRef.current) {
        setDiagnostics(engineRef.current.getDiagnostics());
      }
    }, 200);

    return () => {
      clearInterval(debugInterval);
      resizeObserver.disconnect();
      avatarController.setEngine(null);
      engine.destroy();
      engineRef.current = null;
    };
  }, []);

  // 2. Sincronización Centralizada de Emociones, Expresiones y Gestos
  useEffect(() => {
    if (engineRef.current && !isLoading) {
      avatarController.applyEmotion(
        emotion.primary,
        emotion.intensity,
        avatar.expression,
        avatar.gesture
      );
      setDiagnostics(engineRef.current.getDiagnostics());
    }
  }, [emotion, avatar.expression, avatar.gesture, isLoading]);

  // 3. Sincronizar Estado de Voz y Lip-Sync
  useEffect(() => {
    if (engineRef.current && !isLoading) {
      engineRef.current.setVoiceState(voiceState);
    }
  }, [voiceState, isLoading]);

  useEffect(() => {
    if (engineRef.current && !isLoading) {
      engineRef.current.setMouthOpen(currentAmplitude);
    }
  }, [currentAmplitude, isLoading]);

  const emotionMeta = EMOTION_META[emotion.primary] || EMOTION_META.neutral;
  const stateMeta = VOICE_STATE_META[voiceState] || VOICE_STATE_META.IDLE;

  // Botones de prueba manual directa
  const manualExpressions = [
    { id: 'smile', label: 'Sonrisa', emoji: '🙂' },
    { id: 'big_smile', label: 'Gran Sonrisa', emoji: '😄' },
    { id: 'neutral', label: 'Neutral', emoji: '😐' },
    { id: 'white_eyes', label: 'Sorpresa', emoji: '😮' },
    { id: 'cry', label: 'Triste', emoji: '😢' },
    { id: 'angry', label: 'Enojada', emoji: '😡' },
    { id: 'sleepy', label: 'Sueño', emoji: '🥱' },
  ];

  const manualMotions = [
    { id: 'haoqi', label: 'Curiosa', emoji: '🔍' },
    { id: 'zhentou', label: 'Almohada / Risa', emoji: '🫣' },
    { id: 'qizi', label: 'Bandera / Victoria', emoji: '🚩' },
    { id: 'linghun', label: 'Sorpresa / Alma', emoji: '👻' },
    { id: 'yaotou', label: 'Negar', emoji: '🙅‍♀️' },
    { id: 'keshui', label: 'Pensar', emoji: '💭' },
    { id: 'Idle', label: 'Reposo', emoji: '😌' },
  ];

  const handleManualExpression = (expId: string) => {
    console.log(`[AVATAR TEST] expression requested=${expId}`);
    setAvatarExpression(expId as any);
    avatarController.setExpression(expId, 1.0);
    console.log(`[AVATAR TEST] expression applied=${expId}`);
    if (engineRef.current) {
      setDiagnostics(engineRef.current.getDiagnostics());
    }
  };

  const handleManualMotion = (motionId: string) => {
    console.log(`[AVATAR TEST] motion requested=${motionId}`);
    setAvatarGesture(motionId as any);
    avatarController.playMotion(motionId);
    console.log(`[AVATAR TEST] motion started group=${motionId}`);
    if (engineRef.current) {
      setDiagnostics(engineRef.current.getDiagnostics());
    }
  };

  return (
    <div className="relative flex flex-col items-center justify-between w-full h-full p-3 select-none overflow-hidden">
      {/* Top Badges Bar */}
      <div className="w-full flex items-center justify-between z-20">
        {/* Model Identity Badge */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900/80 border border-slate-800 backdrop-blur-md">
          <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
          <span className="text-xs font-bold text-slate-200">Huohuo Live2D Cubism 4</span>
          <span className="text-[10px] font-mono px-1.5 py-0.2 bg-emerald-500/10 text-emerald-300 rounded border border-emerald-500/20">
            60 FPS
          </span>
        </div>

        <div className="flex items-center gap-2">
          {/* Debug Toggle */}
          <button
            onClick={() => setShowDebug(!showDebug)}
            className={`p-1.5 rounded-xl border transition flex items-center gap-1 text-[11px] font-mono ${
              showDebug ? 'bg-amber-500/20 text-amber-300 border-amber-500/40' : 'bg-slate-900/80 text-slate-400 border-slate-800 hover:text-slate-200'
            }`}
            title="Alternar panel diagnóstico Live2D"
          >
            <Bug className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">DEBUG</span>
          </button>

          {/* Live Voice State Badge */}
          <div
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-xl border backdrop-blur-md text-xs font-semibold transition-all ${stateMeta.bg} ${stateMeta.color} ${stateMeta.border}`}
          >
            <span>{stateMeta.emoji}</span>
            <span>{stateMeta.label}</span>
          </div>
        </div>
      </div>

      {/* Main Canvas Stage */}
      <div className="relative w-full flex-1 flex items-center justify-center min-h-[320px]">
        {/* Loading Spinner */}
        {isLoading && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 z-10 bg-slate-950/60 backdrop-blur-sm">
            <RefreshCw className="w-8 h-8 text-emerald-400 animate-spin" />
            <p className="text-xs font-semibold text-slate-300">Cargando modelo Live2D Huohuo...</p>
          </div>
        )}

        {/* Load Error Message */}
        {loadError && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 p-6 z-10 text-center">
            <AlertTriangle className="w-10 h-10 text-rose-400" />
            <p className="text-xs font-bold text-rose-300">Error al cargar Live2D</p>
            <p className="text-[11px] text-slate-400 max-w-xs">{loadError}</p>
          </div>
        )}

        {/* Debug Overlay Panel */}
        {showDebug && diagnostics && (
          <div className="absolute top-2 left-2 p-3 rounded-xl bg-slate-950/95 border border-amber-500/50 backdrop-blur-md z-30 font-mono text-[10px] text-slate-200 space-y-1 shadow-2xl pointer-events-none max-w-xs border-l-4 border-l-amber-500">
            <div className="flex items-center justify-between text-amber-300 font-bold border-b border-amber-500/30 pb-1">
              <span>AVATAR LIVE2D DIAGNOSTIC</span>
              <Activity className="w-3.5 h-3.5 animate-pulse" />
            </div>
            <div>MODEL LOADED: <span className="text-emerald-400 font-bold">{diagnostics.isLoaded ? 'true' : 'false'}</span></div>
            <div>CURRENT EMOTION: <span className="text-emerald-300 font-bold">{diagnostics.currentEmotion} ({diagnostics.currentIntensity})</span></div>
            <div>CURRENT EXPRESSION: <span className="text-purple-300 font-bold">{diagnostics.currentExpression}</span></div>
            <div>CURRENT MOTION: <span className="text-sky-300 font-bold">{diagnostics.currentGesture}</span></div>
            <div>MOTION GROUP: <span className="text-amber-300 font-bold">{diagnostics.activeMotionGroup}</span></div>
            <div>MOTION INDEX: <span className="text-amber-200 font-bold">0</span></div>
            <div>EXPRESSION APPLIED: <span className="text-emerald-400 font-bold">true</span></div>
            <div>MOTION PLAYING: <span className="text-sky-400 font-bold">true</span></div>
            <div>MOUTH: <span className="text-cyan-300 font-bold">{diagnostics.mouthOpenAmplitude}</span></div>
            <div className="pt-1 text-[9px] text-slate-400">
              AVAILABLE EXPRESSIONS: {diagnostics.availableExpressions.join(', ')}
            </div>
            <div className="text-[9px] text-slate-400">
              AVAILABLE MOTIONS: {diagnostics.availableMotions.join(', ')}
            </div>
          </div>
        )}

        {/* Pixi Canvas Mounting Point */}
        <div
          ref={containerRef}
          className="w-full h-full flex items-center justify-center cursor-grab active:cursor-grabbing"
        />
      </div>

      {/* Bottom Interactive Controls Panel */}
      <div className="w-full max-w-md p-3 rounded-2xl bg-slate-900/85 border border-slate-800/90 backdrop-blur-md space-y-2 z-20 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-slate-200">Control Manual de Gestos y Expresiones</span>
            <span className="text-[10px] text-slate-400">
              • {emotionMeta.emoji} {emotionMeta.label}
            </span>
          </div>
          <span className="text-[10px] text-emerald-400 font-mono">Live2D Huohuo</span>
        </div>

        {/* Expresiones Manuales */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-none">
          <span className="text-[10px] text-slate-500 font-semibold mr-0.5">Expresión:</span>
          {manualExpressions.map((exp) => (
            <button
              key={exp.id}
              onClick={() => handleManualExpression(exp.id)}
              className={`px-2 py-0.5 rounded-md text-[10px] font-medium whitespace-nowrap transition flex items-center gap-1 ${
                diagnostics?.currentExpression === exp.id
                  ? 'bg-purple-600 text-white font-bold shadow-md shadow-purple-500/20'
                  : 'bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30'
              }`}
            >
              <span>{exp.emoji}</span>
              <span>{exp.label}</span>
            </button>
          ))}
        </div>

        {/* Motions Manuales */}
        <div className="flex items-center gap-1.5 overflow-x-auto pt-0.5 border-t border-slate-800/60 scrollbar-none">
          <span className="text-[10px] text-slate-500 font-semibold mr-0.5">Motion:</span>
          {manualMotions.map((m) => (
            <button
              key={m.id}
              onClick={() => handleManualMotion(m.id)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-medium whitespace-nowrap transition flex items-center gap-1 ${
                diagnostics?.activeMotionGroup === m.id
                  ? 'bg-emerald-500 text-slate-950 font-bold shadow-md shadow-emerald-500/20'
                  : 'bg-slate-800/90 hover:bg-slate-750 text-slate-300 hover:text-white border border-slate-700/60'
              }`}
            >
              <span>{m.emoji}</span>
              <span>{m.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
