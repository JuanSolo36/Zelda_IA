export interface PrivacySettings {
  observe_active_window: boolean;
  observe_application: boolean;
  observe_window_title: boolean;
  observe_processes: boolean;
  allow_screenshot: boolean;
}

export interface ComputerContext {
  active_application?: string;
  active_process?: string;
  active_window_title?: string;
  user_idle_seconds: number;
  is_user_active: boolean;
  session_duration_seconds: number;
  is_game_active: boolean;
  game_name?: string;
  timestamp: string;
}

export interface PerceptionStatus {
  enabled: boolean;
  active_application?: string;
  active_window_title?: string;
  is_user_active: boolean;
  idle_seconds: number;
  session_duration_seconds: number;
  is_game_active: boolean;
  privacy: PrivacySettings;
}

export interface PerceptionLogEntry {
  id: string;
  timestamp: string;
  event_type: string;
  app_name?: string;
  details: string;
}
