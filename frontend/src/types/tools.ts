export type PermissionLevel =
  | 'read_confirmation'
  | 'action_confirmation'
  | 'critical_confirmation';

export type ToolRequestStatus =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'expired'
  | 'executed'
  | 'failed'
  | 'cancelled';

export interface ToolRequest {
  request_id: string;
  tool_name: string;
  parameters: Record<string, any>;
  permission_level: PermissionLevel;
  reason: string;
  summary: string;
  diff_preview?: string;
  created_at: string;
  expires_at: string;
  status: ToolRequestStatus;
  result_data?: Record<string, any>;
  error_message?: string;
  executed_at?: string;
}

export interface ToolConfig {
  tools_enabled: boolean;
  request_ttl_seconds: number;
  max_file_size_bytes: number;
  allowed_roots: string[];
  allowed_read_extensions: string[];
  allowed_write_extensions: string[];
  sensitive_filenames: string[];
}

export interface ToolAuditEntry {
  id: string;
  request_id: string;
  tool_name: string;
  permission_level: PermissionLevel;
  sanitized_parameters: Record<string, any>;
  status: ToolRequestStatus;
  created_at: string;
  approved_at?: string;
  executed_at?: string;
  result_summary: string;
  error?: string;
}
