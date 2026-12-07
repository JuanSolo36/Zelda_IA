export type EmotionType = 
  | 'neutral'
  | 'happy'
  | 'curious'
  | 'excited'
  | 'thoughtful'
  | 'surprised'
  | 'empathetic'
  | 'embarrassed'
  | 'sad';

export interface EmotionState {
  primary: EmotionType;
  secondary?: EmotionType;
  intensity: number; // 0.0 - 1.0
}

export type AvatarExpression = 
  | 'neutral'
  | 'smile'
  | 'big_smile'
  | 'curious_tilt'
  | 'thinking'
  | 'surprised_eyes'
  | 'worried'
  | 'blush';

export type AvatarGesture = 
  | 'idle'
  | 'wave'
  | 'nod'
  | 'lean_forward'
  | 'head_tilt'
  | 'clap'
  | 'shrug';

export interface AvatarState {
  expression: AvatarExpression;
  gesture: AvatarGesture;
  isTalking: boolean;
  isBlinking: boolean;
}

export const EMOTION_META: Record<EmotionType, { label: string; emoji: string; color: string }> = {
  neutral: { label: "Neutral", emoji: "😐", color: "text-slate-400" },
  happy: { label: "Alegre", emoji: "😊", color: "text-emerald-400" },
  curious: { label: "Curiosa", emoji: "🧐", color: "text-amber-400" },
  excited: { label: "Entusiasmada", emoji: "🤩", color: "text-yellow-400" },
  thoughtful: { label: "Pensativa", emoji: "🤔", color: "text-blue-400" },
  surprised: { label: "Sorprendida", emoji: "😲", color: "text-purple-400" },
  empathetic: { label: "Empática", emoji: "🥺", color: "text-rose-400" },
  embarrassed: { label: "Apenada", emoji: "😳", color: "text-pink-400" },
  sad: { label: "Melancólica", emoji: "😔", color: "text-indigo-400" },
};
