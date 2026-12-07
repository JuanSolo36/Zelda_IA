import React, { useState, useEffect } from 'react';
import { Smile } from 'lucide-react';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { useVoiceStore } from '../../stores/useVoiceStore';
import { EMOTION_META, EmotionType } from '../../types/emotion';
import { VOICE_STATE_META } from '../../types/voice';

export const AvatarPlaceholder: React.FC = () => {
  const { emotion, avatar, setEmotion, setAvatarExpression } = useZeldaStore();
  const { voiceState, currentAmplitude } = useVoiceStore();
  const [blinking, setBlinking] = useState(false);

  // Simulación de parpadeo natural cada pocos segundos
  useEffect(() => {
    const blinkInterval = setInterval(() => {
      setBlinking(true);
      setTimeout(() => setBlinking(false), 150);
    }, 4000);
    return () => clearInterval(blinkInterval);
  }, []);

  const currentEmotionMeta = EMOTION_META[emotion.primary] || EMOTION_META.neutral;
  const isSpeaking = voiceState === 'SPEAKING' || avatar.isTalking;
  const stateMeta = VOICE_STATE_META[voiceState];

  // Cálculo dinámico de apertura de boca para lip-sync
  const mouthRy = isSpeaking ? Math.max(3, Math.min(10, 3 + currentAmplitude * 10)) : 3;
  const mouthRx = isSpeaking ? Math.max(6, Math.min(14, 6 + currentAmplitude * 8)) : 6;

  // Lista de emociones para probar interactivamente
  const emotionOptions: EmotionType[] = ['happy', 'curious', 'thoughtful', 'excited', 'empathetic', 'embarrassed', 'sad'];

  return (
    <div className="flex flex-col items-center justify-center p-6 h-full select-none">
      {/* Avatar Display Frame */}
      <div className="relative group">
        {/* Glowing Background Rings */}
        <div
          className={`absolute -inset-4 rounded-full blur-xl transition duration-500 ${
            voiceState === 'LISTENING'
              ? 'bg-sky-500/30 animate-pulse'
              : voiceState === 'SPEAKING'
              ? 'bg-emerald-500/30 animate-pulse'
              : voiceState === 'THINKING'
              ? 'bg-purple-500/30 animate-pulse'
              : 'bg-gradient-to-r from-emerald-500/20 via-teal-500/20 to-purple-500/20 opacity-75'
          }`}
        />
        
        {/* Main Avatar Circular Frame */}
        <div className="relative w-56 h-56 rounded-full bg-slate-900/90 border-2 border-emerald-500/40 p-3 shadow-2xl shadow-emerald-950/50 flex flex-col items-center justify-center overflow-hidden">
          
          {/* Subtle Cyber Grid Accent */}
          <div className="absolute inset-0 bg-[radial-gradient(#10b981_1px,transparent_1px)] [background-size:16px_16px] opacity-10 pointer-events-none" />

          {/* SVG Animated Expressive Face */}
          <svg className="w-36 h-36 relative z-10 transition-transform duration-300 transform" viewBox="0 0 100 100">
            {/* Soft Glow Background */}
            <circle cx="50" cy="50" r="46" fill="url(#avatarGradient)" opacity="0.15" />
            <defs>
              <linearGradient id="avatarGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#10b981" />
                <stop offset="100%" stopColor="#8b5cf6" />
              </linearGradient>
            </defs>

            {/* Cheeks Blush (when embarrassed or happy) */}
            {(emotion.primary === 'embarrassed' || emotion.primary === 'happy' || avatar.expression === 'blush') && (
              <>
                <ellipse cx="28" cy="62" rx="6" ry="3" fill="#f43f5e" opacity="0.35" />
                <ellipse cx="72" cy="62" rx="6" ry="3" fill="#f43f5e" opacity="0.35" />
              </>
            )}

            {/* Left Eye */}
            {blinking ? (
              <line x1="28" y1="46" x2="42" y2="46" stroke="#34d399" strokeWidth="3.5" strokeLinecap="round" />
            ) : emotion.primary === 'happy' || avatar.expression === 'big_smile' ? (
              <path d="M 28 47 Q 35 38 42 47" fill="none" stroke="#34d399" strokeWidth="3.5" strokeLinecap="round" />
            ) : emotion.primary === 'curious' ? (
              <ellipse cx="35" cy="45" rx="7" ry="8" fill="#10b981" />
            ) : (
              <ellipse cx="35" cy="45" rx="6" ry="6" fill="#34d399" />
            )}

            {/* Right Eye */}
            {blinking ? (
              <line x1="58" y1="46" x2="72" y2="46" stroke="#34d399" strokeWidth="3.5" strokeLinecap="round" />
            ) : emotion.primary === 'happy' || avatar.expression === 'big_smile' ? (
              <path d="M 58 47 Q 65 38 72 47" fill="none" stroke="#34d399" strokeWidth="3.5" strokeLinecap="round" />
            ) : emotion.primary === 'curious' ? (
              <ellipse cx="65" cy="45" rx="7" ry="8" fill="#10b981" />
            ) : (
              <ellipse cx="65" cy="45" rx="6" ry="6" fill="#34d399" />
            )}

            {/* Eyebrows */}
            {emotion.primary === 'curious' || avatar.expression === 'curious_tilt' ? (
              <>
                <path d="M 26 34 Q 35 30 44 36" fill="none" stroke="#6ee7b7" strokeWidth="2.5" strokeLinecap="round" />
                <path d="M 56 36 Q 65 30 74 34" fill="none" stroke="#6ee7b7" strokeWidth="2.5" strokeLinecap="round" />
              </>
            ) : emotion.primary === 'thoughtful' ? (
              <>
                <path d="M 26 38 Q 35 34 44 38" fill="none" stroke="#6ee7b7" strokeWidth="2.5" strokeLinecap="round" />
                <path d="M 56 35 Q 65 33 74 37" fill="none" stroke="#6ee7b7" strokeWidth="2.5" strokeLinecap="round" />
              </>
            ) : (
              <>
                <path d="M 27 35 Q 35 32 43 35" fill="none" stroke="#6ee7b7" strokeWidth="2" strokeLinecap="round" />
                <path d="M 57 35 Q 65 32 73 35" fill="none" stroke="#6ee7b7" strokeWidth="2" strokeLinecap="round" />
              </>
            )}

            {/* Mouth / Lip Sync sincronizado con la amplitud de voz */}
            {isSpeaking ? (
              <ellipse
                cx="50"
                cy="69"
                rx={mouthRx}
                ry={mouthRy}
                fill="#10b981"
                className="transition-all duration-75"
              />
            ) : emotion.primary === 'happy' || avatar.expression === 'big_smile' ? (
              <path d="M 38 66 Q 50 78 62 66" fill="none" stroke="#34d399" strokeWidth="3" strokeLinecap="round" />
            ) : emotion.primary === 'curious' ? (
              <path d="M 42 68 Q 50 73 58 68" fill="none" stroke="#34d399" strokeWidth="3" strokeLinecap="round" />
            ) : (
              <path d="M 44 69 Q 50 72 56 69" fill="none" stroke="#34d399" strokeWidth="2.5" strokeLinecap="round" />
            )}
          </svg>

          {/* Active Speaking Wave Indicator */}
          {isSpeaking && (
            <div className="absolute bottom-4 flex items-center gap-1 z-20">
              <span className="w-1 h-3 bg-emerald-400 rounded-full animate-bounce" />
              <span className="w-1 h-5 bg-emerald-300 rounded-full animate-bounce [animation-delay:0.1s]" />
              <span className="w-1 h-3 bg-emerald-400 rounded-full animate-bounce [animation-delay:0.2s]" />
            </div>
          )}
        </div>

        {/* Live Voice State Indicator Badge */}
        <div
          className={`absolute -top-1 -right-1 px-2.5 py-1 rounded-full border shadow-lg text-[10px] font-semibold flex items-center gap-1 transition-all ${stateMeta.bg} ${stateMeta.color} ${stateMeta.border}`}
        >
          <span>{stateMeta.emoji}</span>
          <span>{stateMeta.label}</span>
        </div>
      </div>

      {/* Avatar Status Details */}
      <div className="mt-4 text-center">
        <h2 className="text-base font-bold text-slate-100 flex items-center justify-center gap-2">
          <span>Zelda</span>
          <span className="text-xs font-normal text-slate-400">
            • {currentEmotionMeta.emoji} {currentEmotionMeta.label}
          </span>
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Expresión: <span className="text-slate-300 font-mono">{avatar.expression}</span> • Gesto: <span className="text-slate-300 font-mono">{avatar.gesture}</span>
        </p>
      </div>

      {/* Quick Interactive Expression & Emotion Tester */}
      <div className="mt-5 w-full max-w-sm p-3 rounded-xl bg-slate-900/60 border border-slate-800/80">
        <div className="flex items-center justify-between mb-2">
          <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1">
            <Smile className="w-3.5 h-3.5 text-emerald-400" />
            <span>Simulador Emocional</span>
          </span>
          <span className="text-[10px] text-slate-500">
            {isSpeaking ? '🔊 Voz activa' : '🔇 Silencio'}
          </span>
        </div>

        {/* Emotion Pills */}
        <div className="flex flex-wrap gap-1.5">
          {emotionOptions.map((e) => {
            const meta = EMOTION_META[e];
            const isSelected = emotion.primary === e;
            return (
              <button
                key={e}
                onClick={() => {
                  setEmotion({ primary: e, intensity: 0.85 });
                  if (e === 'happy') setAvatarExpression('big_smile');
                  else if (e === 'curious') setAvatarExpression('curious_tilt');
                  else if (e === 'thoughtful') setAvatarExpression('thinking');
                  else if (e === 'embarrassed') setAvatarExpression('blush');
                  else setAvatarExpression('smile');
                }}
                className={`px-2 py-1 rounded-md text-[11px] transition-all duration-150 flex items-center gap-1 ${
                  isSelected
                    ? 'bg-emerald-500 text-slate-950 font-semibold shadow-sm'
                    : 'bg-slate-800/80 hover:bg-slate-750 text-slate-300 hover:text-white border border-slate-700/50'
                }`}
              >
                <span>{meta.emoji}</span>
                <span>{meta.label}</span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};
