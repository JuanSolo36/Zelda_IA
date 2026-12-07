import { EmotionState, AvatarState, EmotionType, AvatarExpression, AvatarGesture } from './emotion';

export interface StructuredResponseData {
  response: string;
  emotion: {
    primary: EmotionType;
    secondary?: string;
    intensity: number;
  };
  avatar: {
    expression: AvatarExpression;
    gesture: AvatarGesture;
  };
  voice?: {
    style: string;
    speed: number;
  };
  memory?: {
    should_store: boolean;
    importance: number;
    category?: string;
  };
}

export interface ChatMessage {
  id: string;
  sender: 'user' | 'zelda' | 'system';
  text: string;
  timestamp: string;
  emotion?: EmotionState;
  avatar?: AvatarState;
  latencyMs?: number;
  isError?: boolean;
}

export interface ChatApiResponse {
  success: boolean;
  data: StructuredResponseData;
  session_id: string;
  latency_ms: number;
  error?: string;
  audio_base64?: string | null;
  amplitude_data?: number[];
  duration_seconds?: number;
  format?: string;
  pending_tool_request?: any;
  active_agent_task?: any;
}

export interface BackendHealthResponse {
  status: string;
  app_name: string;
  version: string;
  environment: string;
  database: {
    connected: boolean;
    details: string;
  };
  timestamp: string;
}
