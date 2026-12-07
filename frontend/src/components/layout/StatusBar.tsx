import React from 'react';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { useVoiceStore } from '../../stores/useVoiceStore';
import { EMOTION_META } from '../../types/emotion';
import { VOICE_STATE_META } from '../../types/voice';
import { Mic, Volume2 } from 'lucide-react';

export const StatusBar: React.FC = () => {
  const { emotion } = useZeldaStore();
  const { voiceState } = useVoiceStore();
  const emotionMeta = EMOTION_META[emotion.primary] || EMOTION_META.neutral;
  const voiceMeta = VOICE_STATE_META[voiceState];

  return (
    <div className="h-10 px-6 bg-slate-950/80 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
      {/* Emotion State & Voice State */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-1.5">
          <span className="text-slate-500">Emoción:</span>
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800/80 border border-slate-700/60">
            <span>{emotionMeta.emoji}</span>
            <span className={`font-medium ${emotionMeta.color}`}>{emotionMeta.label}</span>
          </span>
        </div>

        {/* Voice Pipeline Status */}
        <div className="flex items-center gap-1.5">
          <span className="text-slate-500">Voz:</span>
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-semibold ${voiceMeta.bg} ${voiceMeta.color} ${voiceMeta.border}`}>
            <span>{voiceMeta.emoji}</span>
            <span>{voiceMeta.label}</span>
          </span>
        </div>
      </div>

      {/* Trait Snippet */}
      <div className="hidden md:flex items-center gap-3">
        <span className="text-slate-500">Motores:</span>
        <span className="text-slate-300 flex items-center gap-1">
          <Mic className="w-3 h-3 text-sky-400" />
          <span>Whisper Local</span>
        </span>
        <span className="text-slate-600">•</span>
        <span className="text-slate-300 flex items-center gap-1">
          <Volume2 className="w-3 h-3 text-emerald-400" />
          <span>TTS Sabina</span>
        </span>
      </div>

      {/* Mode Indicator */}
      <div className="flex items-center gap-2">
        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
        <span className="text-slate-400 font-mono text-[11px]">100% Local • Offline</span>
      </div>
    </div>
  );
};
