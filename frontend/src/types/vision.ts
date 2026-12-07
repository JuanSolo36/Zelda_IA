export type VisionMode = 'off' | 'on_demand' | 'proactive';

export interface VisualContext {
  timestamp: string;
  application_observed?: string;
  window_title_observed?: string;
  screen_description: string;
  detected_elements: string[];
  confidence: number;
  analysis_latency_ms: number;
  source_model: string;
}

export interface VisionConfig {
  enabled: boolean;
  mode: VisionMode;
  model: string;
  allow_screen_capture: boolean;
  cooldown_seconds: number;
  resize_max_width: number;
  jpeg_quality: number;
  timeout_seconds: number;
  sensitive_applications: string[];
}

export interface VisionStatus {
  enabled: boolean;
  mode: VisionMode;
  model: string;
  allow_screen_capture: boolean;
  sensitive_apps_count: number;
  has_cached_context: boolean;
  last_analysis_timestamp?: string;
  cooldown_remaining_seconds: number;
  latest_context?: VisualContext;
}

export interface VisionAnalysisResponse {
  success: boolean;
  context?: VisualContext;
  error?: string;
  blocked_reason?: string;
}
