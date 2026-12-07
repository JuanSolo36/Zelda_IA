export type VoiceState =
  | 'IDLE'
  | 'LISTENING'
  | 'RECORDING'
  | 'TRANSCRIBING'
  | 'THINKING'
  | 'SPEAKING'
  | 'COOLDOWN';

export type VoiceMode = 'continuous' | 'push_to_talk' | 'muted';

export interface VoiceEvent {
  type: 'voice_started' | 'voice_amplitude' | 'voice_finished';
  value?: number;
  duration?: number;
  timestamp?: string;
}

export interface VoiceChatApiResponse {
  success: boolean;
  user_text: string;
  session_id: string;
  assistant_data: {
    response: string;
    emotion: { primary: string; intensity?: number };
    avatar: { expression: string; gesture: string };
    voice: { style: string; speed?: number };
  };
  audio_base64: string;
  format: string;
  sample_rate: number;
  duration_seconds: number;
  amplitude_data: number[];
  latency_ms: number;
}

export interface TTSSynthesisApiResponse {
  success: boolean;
  audio_base64: string;
  format: string;
  sample_rate: number;
  duration_seconds: number;
  amplitude_data: number[];
}

export const VOICE_STATE_META: Record<VoiceState, { label: string; emoji: string; color: string; bg: string; border: string }> = {
  IDLE: { label: 'En espera', emoji: '⚪', color: 'text-slate-400', bg: 'bg-slate-500/10', border: 'border-slate-700/40' },
  LISTENING: { label: 'Escuchando...', emoji: '🔵', color: 'text-sky-400', bg: 'bg-sky-500/20', border: 'border-sky-500/50' },
  RECORDING: { label: 'Grabando voz...', emoji: '🔴', color: 'text-rose-400', bg: 'bg-rose-500/20', border: 'border-rose-500/50' },
  TRANSCRIBING: { label: 'Transcribiendo...', emoji: '🟡', color: 'text-amber-400', bg: 'bg-amber-500/20', border: 'border-amber-500/50' },
  THINKING: { label: 'Pensando...', emoji: '🟣', color: 'text-purple-400', bg: 'bg-purple-500/20', border: 'border-purple-500/50' },
  SPEAKING: { label: 'Hablando...', emoji: '🟢', color: 'text-emerald-400', bg: 'bg-emerald-500/20', border: 'border-emerald-500/50' },
  COOLDOWN: { label: 'Silencio post-habla', emoji: '⏳', color: 'text-slate-400', bg: 'bg-slate-800/40', border: 'border-slate-700/30' },
};
