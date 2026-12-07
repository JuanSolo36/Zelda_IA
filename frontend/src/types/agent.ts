export type TaskState =
  | 'PLANNED'
  | 'WAITING_APPROVAL'
  | 'WAITING_FOR_USER'
  | 'APPROVED'
  | 'EXECUTING'
  | 'VERIFYING'
  | 'COMPLETED'
  | 'FAILED'
  | 'REJECTED'
  | 'CANCELLED'
  | 'EXPIRED';

export type StepState =
  | 'PLANNED'
  | 'WAITING_APPROVAL'
  | 'WAITING_FOR_USER'
  | 'APPROVED'
  | 'EXECUTING'
  | 'VERIFYING'
  | 'COMPLETED'
  | 'FAILED'
  | 'REJECTED'
  | 'CANCELLED'
  | 'SKIPPED'
  | 'EXPIRED';

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export interface VerificationResult {
  verified: boolean;
  details: string;
  metrics?: Record<string, any>;
}

export interface AgentTaskStep {
  id: string;
  task_id: string;
  step_order: number;
  tool_name: string;
  parameters: Record<string, any>;
  reason: string;
  risk_level: RiskLevel;
  requires_confirmation: boolean;
  state: StepState;
  permission_request_id?: string;
  param_hash?: string;
  result?: Record<string, any>;
  verification_result?: VerificationResult;
  error?: string;
  started_at?: string;
  completed_at?: string;
}

export interface AgentTask {
  id: string;
  conversation_id: string;
  goal: string;
  state: TaskState;
  steps: AgentTaskStep[];
  clarification_prompt?: string;
  clarification_options?: string[];
  created_at: string;
  updated_at: string;
  completed_at?: string;
  error?: string;
}

export interface TaskPlanProposal {
  goal: string;
  steps: Array<{
    tool_name: string;
    parameters: Record<string, any>;
    reason: string;
    risk_level: RiskLevel;
    requires_confirmation: boolean;
  }>;
  requires_user_clarification?: boolean;
  clarification_prompt?: string;
  clarification_options?: string[];
}
