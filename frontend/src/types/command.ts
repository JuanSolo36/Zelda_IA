export type CommandState =
  | 'PENDING'
  | 'STARTING'
  | 'RUNNING'
  | 'CANCELLING'
  | 'COMPLETED'
  | 'FAILED'
  | 'TIMEOUT'
  | 'CANCELLED';

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export interface CommandDefinition {
  command_id: string;
  title: string;
  description: string;
  executable_type: 'python' | 'npm';
  fixed_args: string[];
  allowed_project_types: string[];
  timeout_seconds: number;
  max_output_bytes: number;
  risk_level: RiskLevel;
  requires_confirmation: boolean;
  expected_output_artifacts?: string[];
}

export interface CommandOutputChunk {
  stream: 'stdout' | 'stderr';
  text: string;
  timestamp: string;
  line_number: number;
}

export interface CommandVerificationResult {
  verified: boolean;
  details: string;
  exit_code?: number;
  passed_tests?: number;
  total_tests?: number;
  artifacts_found?: string[];
}

export interface CommandExecutionRecord {
  id: string;
  command_id: string;
  working_directory: string;
  state: CommandState;
  task_id?: string;
  step_id?: string;
  pid?: number;
  exit_code?: number;
  started_at?: string;
  completed_at?: string;
  duration_ms?: number;
  stdout_lines: string[];
  stderr_lines: string[];
  output_truncated: boolean;
  error?: string;
  cancelled_by?: string;
  verification?: CommandVerificationResult;
}

export interface CommandExecutionRequest {
  command_id: string;
  working_directory: string;
  task_id?: string;
  step_id?: string;
}
