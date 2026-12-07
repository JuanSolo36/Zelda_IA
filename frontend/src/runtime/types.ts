import { EmotionType } from '../types/emotion';
import { BehaviorState } from '../avatar/BehaviorEngine';

export type CompanionDecisionReason =
  | 'conversation'
  | 'conversation_continuation'
  | 'spontaneous_thought'
  | 'reaction'
  | 'proactive'
  | 'non_verbal'
  | 'presence';

export interface CompanionDecision {
  speak: boolean;
  text?: string;
  emoji?: string;
  emotion?: EmotionType | string;
  intensity?: number;
  expression?: string;
  gesture?: string;
  tts: boolean;
  reason: CompanionDecisionReason;
}

export type DesktopActivity =
  | 'coding'
  | 'media'
  | 'browsing'
  | 'gaming'
  | 'resting'
  | 'general';

export interface ZeldaRuntimeState {
  mood: number;         // -1.0 a 1.0
  energy: number;       // 0.0 a 1.0
  attention: number;    // 0.0 a 1.0
  curiosity: number;    // 0.0 a 1.0
  playfulness: number;  // 0.0 a 1.0
  presence: BehaviorState;
  currentActivity: DesktopActivity;
  lastInteraction: number;
  lastSpokenAt: number;
  shouldSpeak: boolean;
  currentEmotion: string;
  currentGesture: string;
  currentExpression: string;
}

export type StimulusType =
  | 'USER_MESSAGE'
  | 'VOICE_SPEECH_START'
  | 'VOICE_SPEECH_END'
  | 'APP_CONTEXT_CHANGED'
  | 'IDLE_TICK'
  | 'USER_CLICK';
