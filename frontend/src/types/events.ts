export type EventType =
  | 'session_started'
  | 'session_ended'
  | 'user_returned'
  | 'user_inactive'
  | 'application_started'
  | 'application_closed'
  | 'window_changed'
  | 'system_idle'
  | 'system_active'
  | 'timer'
  | 'custom';

export type InteractionMode = 'active' | 'normal' | 'quiet' | 'dnd';

export interface EventRule {
  event_type: EventType;
  enabled: boolean;
  priority: number;
  min_interval: number;
  allow_speech: boolean;
  relevance_threshold: number;
}

export interface ProactiveSettings {
  proactive_enabled: boolean;
  proactivity_level: number;
  interaction_mode: InteractionMode;
  speech_cooldown_seconds: number;
  visual_cooldown_seconds: number;
  emotion_decay_enabled: boolean;
  rules: Record<string, EventRule>;
}

export interface ProactiveReaction {
  event_id: string;
  event_type: EventType;
  should_react: boolean;
  reaction_type: 'none' | 'visual_only' | 'voice_and_visual';
  response_text?: string;
  emotion?: {
    primary: string;
    intensity: number;
    expression?: string;
  };
  avatar?: {
    expression: string;
    gesture: string;
    state: string;
  };
  audio_base64?: string;
  duration_seconds?: number;
  amplitude_data?: number[];
  relevance_score: number;
  reason: string;
  timestamp: string;
}

export interface EventLogEntry {
  id: string;
  timestamp: string;
  event_type: string;
  source: string;
  relevance_score: number;
  cooldown_ok: boolean;
  decision: string;
  reaction_type: string;
  emotion?: string;
  avatar_gesture?: string;
  response_text?: string;
}

export interface ProactiveState {
  proactive_enabled: boolean;
  proactivity_level: number;
  interaction_mode: InteractionMode;
  speech_cooldown_remaining_seconds: number;
  last_interaction_elapsed_seconds: number;
  current_emotion: {
    primary: string;
    intensity: number;
    secondary?: string;
    source: string;
  };
  latest_reaction?: ProactiveReaction;
}
