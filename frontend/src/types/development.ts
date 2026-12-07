export type ProjectKind = 'frontend' | 'backend' | 'fullstack' | 'library' | 'unknown';

export type ErrorSeverity = 'error' | 'warning' | 'syntax' | 'type' | 'test_failure';

export interface ErrorDetail {
  file_path: string;
  line_number?: number;
  column_number?: number;
  error_type: string;
  message: string;
  test_function?: string;
  snippet?: string;
  severity: ErrorSeverity;
  source?: string;
}

export interface DiagnosticReport {
  id: string;
  project_path: string;
  timestamp: string;
  total_errors: number;
  total_warnings: number;
  passed_tests: number;
  failed_tests: number;
  errors: ErrorDetail[];
  build_ok: boolean;
  tests_ok: boolean;
  summary: string;
  source?: string;
}

export interface FileChangeProposal {
  file_path: string;
  operation: string;
  start_line?: number;
  end_line?: number;
  reason: string;
  proposed_content: string;
  confidence: number;
  diff?: string;
  source?: string;
}

export interface RepairProposal {
  id: string;
  diagnostic_id: string;
  project_path: string;
  summary: string;
  file_changes: FileChangeProposal[];
  recommended_tests: string[];
  iteration: number;
  max_iterations: number;
  created_at: string;
}

export interface ProjectInfo {
  project_path: string;
  project_name: string;
  project_type: ProjectKind;
  frameworks: string[];
  languages: string[];
  directories: Record<string, string>;
  test_frameworks: string[];
  available_scripts: string[];
  total_test_files: number;
  has_git: boolean;
  config_files: string[];
}

export interface GitStatus {
  current_branch: string;
  is_clean: boolean;
  modified_files: string[];
  staged_files: string[];
  untracked_files: string[];
  total_changed_files: number;
  source?: string;
}

export interface GitDiff {
  diff_content: string;
  files_changed: string[];
  insertions: number;
  deletions: number;
  source?: string;
}

export interface GitCheckpoint {
  checkpoint_id: string;
  tag_name: string;
  message: string;
  commit_hash?: string;
  created_at: string;
  source?: string;
}
