import axios from 'axios';
import { BackendHealthResponse, ChatApiResponse } from '../types/chat';
import { PersonalityTraits, PersonalityProfile, PersonalityAuditHistoryResponse } from '../types/personality';
import { Memory, MemoryCategory, MemoryConfig, MemoryAuditEntry, MemorySearchResult } from '../types/memory';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

// Health
export const checkHealth = async (): Promise<BackendHealthResponse> => {
  const response = await apiClient.get<BackendHealthResponse>('/health');
  return response.data;
};

// Personality
export const getPersonalityProfile = async (): Promise<PersonalityProfile> => {
  const response = await apiClient.get<PersonalityProfile>('/personality');
  return response.data;
};

export const updatePersonality = async (traits: PersonalityTraits): Promise<PersonalityTraits> => {
  const response = await apiClient.put<PersonalityTraits>('/personality', traits);
  return response.data;
};

export const restorePersonality = async (): Promise<PersonalityTraits> => {
  const response = await apiClient.post<PersonalityTraits>('/personality/restore');
  return response.data;
};

export const setEvolutionSettings = async (enabled: boolean): Promise<{ success: boolean; personality_evolution_enabled: boolean }> => {
  const response = await apiClient.put('/personality/evolution', {
    personality_evolution_enabled: enabled,
  });
  return response.data;
};

export const getPersonalityHistory = async (limit: number = 50): Promise<PersonalityAuditHistoryResponse> => {
  const response = await apiClient.get<PersonalityAuditHistoryResponse>(`/personality/history?limit=${limit}`);
  return response.data;
};

export const getDefaultPersonality = async (): Promise<PersonalityTraits> => {
  const response = await apiClient.get<PersonalityTraits>('/personality/defaults');
  return response.data;
};

// Chat
export const sendChatMessage = async (
  message: string,
  conversationId: string = 'default',
  personality?: PersonalityTraits
): Promise<ChatApiResponse> => {
  const payload = {
    message,
    conversation_id: conversationId,
    personality,
  };
  const response = await apiClient.post<ChatApiResponse>('/chat', payload);
  return response.data;
};

// Memory (Memoria Adaptativa Fase 13)
export const getMemories = async (
  category?: MemoryCategory | string,
  search?: string
): Promise<{ success: boolean; memories: Memory[]; total: number }> => {
  const params = new URLSearchParams();
  if (category && category !== 'all') params.append('category', category);
  if (search && search.trim()) params.append('search', search.trim());

  const response = await apiClient.get<{ success: boolean; memories: Memory[]; total: number }>(
    `/memories?${params.toString()}`
  );
  return response.data;
};

export const createMemory = async (
  content: string,
  category: MemoryCategory | string = 'preference',
  importance: number = 0.8
): Promise<Memory> => {
  const response = await apiClient.post<Memory>('/memories', {
    content,
    category,
    importance,
    confidence: 1.0,
    source: 'user_manual',
  });
  return response.data;
};

export const updateMemory = async (
  id: string,
  content?: string,
  category?: string,
  importance?: number
): Promise<Memory> => {
  const response = await apiClient.put<Memory>(`/memories/${id}`, {
    content,
    category,
    importance,
  });
  return response.data;
};

export const deleteMemory = async (id: string): Promise<{ success: boolean; message: string }> => {
  const response = await apiClient.delete<{ success: boolean; message: string }>(`/memories/${id}`);
  return response.data;
};

export const forgetMemory = async (target: string): Promise<{ success: boolean; message: string }> => {
  const response = await apiClient.post<{ success: boolean; message: string }>('/memories/forget', { target });
  return response.data;
};

export const correctMemory = async (correction: string): Promise<{ success: boolean; memory: any }> => {
  const response = await apiClient.post<{ success: boolean; memory: any }>('/memories/correct', { correction });
  return response.data;
};

export const searchMemories = async (query: string, top_k: number = 8): Promise<MemorySearchResult[]> => {
  const response = await apiClient.post<MemorySearchResult[]>('/memories/search', { query, top_k });
  return response.data;
};

export const getMemoryConfig = async (): Promise<MemoryConfig> => {
  const response = await apiClient.get<MemoryConfig>('/memories/config');
  return response.data;
};

export const updateMemoryConfig = async (config: Partial<MemoryConfig>): Promise<MemoryConfig> => {
  const response = await apiClient.put<MemoryConfig>('/memories/config', config);
  return response.data;
};

export const getMemoryAudit = async (limit: number = 50): Promise<MemoryAuditEntry[]> => {
  const response = await apiClient.get<MemoryAuditEntry[]>(`/memories/audit?limit=${limit}`);
  return response.data;
};

export const deleteAllMemories = async (): Promise<{ success: boolean; deleted_count: number; message: string }> => {
  const response = await apiClient.delete<{ success: boolean; deleted_count: number; message: string }>('/memories');
  return response.data;
};

// Voice
export const sendVoiceChatMessage = async (
  audioBlob: Blob,
  sessionId: string = 'default',
  language: string = 'es'
): Promise<any> => {
  const mime = audioBlob.type || 'audio/webm';
  const ext = mime.includes('ogg') ? 'ogg' : mime.includes('wav') ? 'wav' : mime.includes('mp4') ? 'mp4' : 'webm';
  const fileName = `mic_recording.${ext}`;

  const formData = new FormData();
  formData.append('file', audioBlob, fileName);
  formData.append('session_id', sessionId);
  formData.append('language', language);

  const response = await apiClient.post('/voice/chat', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 60000,
  });
  return response.data;
};

export const transcribeAudioFile = async (
  audioBlob: Blob,
  language: string = 'es'
): Promise<{ success: boolean; text: string; language: string; confidence: number; duration_seconds: number }> => {
  const mime = audioBlob.type || 'audio/webm';
  const ext = mime.includes('ogg') ? 'ogg' : mime.includes('wav') ? 'wav' : mime.includes('mp4') ? 'mp4' : 'webm';
  const fileName = `audio.${ext}`;

  const formData = new FormData();
  formData.append('file', audioBlob, fileName);
  formData.append('language', language);

  const response = await apiClient.post('/voice/transcribe', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const synthesizeText = async (
  text: string,
  speed: number = 1.0,
  voice?: string
): Promise<{ success: boolean; audio_base64: string; format: string; sample_rate: number; duration_seconds: number; amplitude_data: number[] }> => {
  const response = await apiClient.post('/voice/synthesize', {
    text,
    speed,
    voice,
  });
  return response.data;
};

export const getVoiceStatus = async (): Promise<{ stt_enabled: boolean; tts_enabled: boolean; available_voices: any[] }> => {
  const response = await apiClient.get('/voice/status');
  return response.data;
};

// Proactive & Events
export const getProactiveConfig = async (): Promise<any> => {
  const response = await apiClient.get('/events/config');
  return response.data;
};

export const updateProactiveConfig = async (payload: any): Promise<any> => {
  const response = await apiClient.put('/events/config', payload);
  return response.data;
};

export const getProactiveState = async (): Promise<any> => {
  const response = await apiClient.get('/events/state');
  return response.data;
};

export const getEventLogs = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/events/logs?limit=${limit}`);
  return response.data;
};

export const triggerSystemEvent = async (type: string, metadata: any = {}, source: string = 'frontend'): Promise<any> => {
  const response = await apiClient.post('/events/trigger', {
    type,
    metadata,
    source,
  });
  return response.data;
};

// Perception & Local Computer Context
export const getPerceptionStatus = async (): Promise<any> => {
  const response = await apiClient.get('/perception/status');
  return response.data;
};

export const getComputerContext = async (): Promise<any> => {
  const response = await apiClient.get('/perception/context');
  return response.data;
};

export const getPerceptionConfig = async (): Promise<any> => {
  const response = await apiClient.get('/perception/config');
  return response.data;
};

export const updatePerceptionConfig = async (payload: any): Promise<any> => {
  const response = await apiClient.put('/perception/config', payload);
  return response.data;
};

export const getPerceptionLogs = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/perception/logs?limit=${limit}`);
  return response.data;
};

// Vision & Screen Multimodal Analysis (Phase 8)
export const getVisionStatus = async (): Promise<any> => {
  const response = await apiClient.get('/vision/status');
  return response.data;
};

export const getVisionConfig = async (): Promise<any> => {
  const response = await apiClient.get('/vision/config');
  return response.data;
};

export const updateVisionConfig = async (payload: any): Promise<any> => {
  const response = await apiClient.put('/vision/config', payload);
  return response.data;
};

export const analyzeScreenNow = async (prompt?: string, force: boolean = false): Promise<any> => {
  const response = await apiClient.post('/vision/analyze', { prompt, force });
  return response.data;
};

export const describeScreen = async (prompt?: string): Promise<any> => {
  const response = await apiClient.post('/vision/describe', { prompt });
  return response.data;
};

export const captureScreenPreview = async (): Promise<any> => {
  const response = await apiClient.post('/vision/capture');
  return response.data;
};

// Controlled Tools & Actions (Phase 9)
export const getRegisteredTools = async (): Promise<any[]> => {
  const response = await apiClient.get('/tools');
  return response.data;
};

export const getToolsStatus = async (): Promise<any> => {
  const response = await apiClient.get('/tools/status');
  return response.data;
};

export const getToolsConfig = async (): Promise<any> => {
  const response = await apiClient.get('/tools/config');
  return response.data;
};

export const updateToolsConfig = async (payload: any): Promise<any> => {
  const response = await apiClient.put('/tools/config', payload);
  return response.data;
};

export const planToolIntent = async (message: string): Promise<any> => {
  const response = await apiClient.post('/tools/plan', { message });
  return response.data;
};

export const listPendingToolRequests = async (): Promise<any[]> => {
  const response = await apiClient.get('/tools/requests');
  return response.data;
};

export const listAllToolRequests = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/tools/requests/all?limit=${limit}`);
  return response.data;
};

export const getToolRequestById = async (requestId: string): Promise<any> => {
  const response = await apiClient.get(`/tools/requests/${requestId}`);
  return response.data;
};

export const approveToolRequest = async (requestId: string): Promise<any> => {
  const response = await apiClient.post(`/tools/requests/${requestId}/approve`);
  return response.data;
};

export const rejectToolRequest = async (requestId: string): Promise<any> => {
  const response = await apiClient.post(`/tools/requests/${requestId}/reject`);
  return response.data;
};

export const cancelToolRequest = async (requestId: string): Promise<any> => {
  const response = await apiClient.post(`/tools/requests/${requestId}/cancel`);
  return response.data;
};

export const getToolAuditLogs = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/tools/audit?limit=${limit}`);
  return response.data;
};

// Autonomous Agent System (Phase 10)
export const createAgentTask = async (payload: { prompt?: string; plan?: any; conversation_id?: string }): Promise<any> => {
  const response = await apiClient.post('/agent/tasks', payload);
  return response.data;
};

export const listAgentTasks = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/agent/tasks?limit=${limit}`);
  return response.data;
};

export const getAgentTaskById = async (taskId: string): Promise<any> => {
  const response = await apiClient.get(`/agent/tasks/${taskId}`);
  return response.data;
};

export const approveAgentStep = async (taskId: string, stepId: string): Promise<any> => {
  const response = await apiClient.post(`/agent/tasks/${taskId}/approve-step/${stepId}`);
  return response.data;
};

export const rejectAgentStep = async (taskId: string, stepId: string): Promise<any> => {
  const response = await apiClient.post(`/agent/tasks/${taskId}/reject-step/${stepId}`);
  return response.data;
};

export const cancelAgentTask = async (taskId: string): Promise<any> => {
  const response = await apiClient.post(`/agent/tasks/${taskId}/cancel`);
  return response.data;
};

export const provideTaskClarification = async (taskId: string, choice: string): Promise<any> => {
  const response = await apiClient.post(`/agent/tasks/${taskId}/clarify`, { choice });
  return response.data;
};

export const getAgentTaskAudit = async (taskId: string): Promise<any[]> => {
  const response = await apiClient.get(`/agent/tasks/${taskId}/audit`);
  return response.data;
};

// Safe Command Execution System (Phase 11)
export const listCommandDefinitions = async (): Promise<any[]> => {
  const response = await apiClient.get('/commands/definitions');
  return response.data;
};

export const getCommandDefinition = async (commandId: string): Promise<any> => {
  const response = await apiClient.get(`/commands/definitions/${commandId}`);
  return response.data;
};

export const executeCommand = async (payload: { command_id: string; working_directory: string; task_id?: string; step_id?: string }): Promise<any> => {
  const response = await apiClient.post('/commands/execute', payload);
  return response.data;
};

export const getActiveCommandExecution = async (): Promise<any> => {
  const response = await apiClient.get('/commands/executions/active');
  return response.data;
};

export const getCommandExecutionById = async (executionId: string): Promise<any> => {
  const response = await apiClient.get(`/commands/executions/${executionId}`);
  return response.data;
};

export const cancelActiveCommand = async (): Promise<any> => {
  const response = await apiClient.post('/commands/cancel-active');
  return response.data;
};

export const cancelCommandExecution = async (executionId: string): Promise<any> => {
  const response = await apiClient.post(`/commands/executions/${executionId}/cancel`);
  return response.data;
};

export const listCommandExecutions = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/commands/executions?limit=${limit}`);
  return response.data;
};

export const getCommandAuditLogs = async (limit: number = 50): Promise<any[]> => {
  const response = await apiClient.get(`/commands/audit?limit=${limit}`);
  return response.data;
};

// Intelligent Development Assistant (Phase 12)
export const detectProject = async (project_path: string): Promise<any> => {
  const response = await apiClient.post('/development/detect', { project_path });
  return response.data;
};

export const diagnoseProject = async (payload: { project_path: string; run_tests?: boolean; run_build?: boolean }): Promise<any> => {
  const response = await apiClient.post('/development/diagnose', payload);
  return response.data;
};

export const proposeRepair = async (payload: { diagnostic_report: any; target_changes: any[]; summary?: string; iteration?: number }): Promise<any> => {
  const response = await apiClient.post('/development/propose-repair', payload);
  return response.data;
};

export const verifyRepair = async (payload: { project_path: string; run_tests?: boolean }): Promise<any> => {
  const response = await apiClient.post('/development/verify-repair', payload);
  return response.data;
};

export const getVerificationState = async (): Promise<any> => {
  const response = await apiClient.get('/development/verification-state');
  return response.data;
};

export const searchCode = async (payload: { project_path: string; query: string; is_regex?: boolean }): Promise<any> => {
  const response = await apiClient.post('/development/search', payload);
  return response.data;
};

// Git Safe Operations (Phase 12)
export const getGitStatus = async (repo_dir: string): Promise<any> => {
  const response = await apiClient.get(`/git/status?repo_dir=${encodeURIComponent(repo_dir)}`);
  return response.data;
};

export const getGitDiff = async (repo_dir: string, target_file?: string): Promise<any> => {
  const url = target_file
    ? `/git/diff?repo_dir=${encodeURIComponent(repo_dir)}&target_file=${encodeURIComponent(target_file)}`
    : `/git/diff?repo_dir=${encodeURIComponent(repo_dir)}`;
  const response = await apiClient.get(url);
  return response.data;
};

export const createGitCheckpoint = async (repo_dir: string, message?: string): Promise<any> => {
  const response = await apiClient.post('/git/checkpoint', { repo_dir, message: message || 'Checkpoint automático' });
  return response.data;
};

export const restoreGitCheckpoint = async (repo_dir: string, tag_name: string): Promise<any> => {
  const response = await apiClient.post('/git/restore', { repo_dir, tag_name });
  return response.data;
};

export const listGitCheckpoints = async (repo_dir: string): Promise<any[]> => {
  const response = await apiClient.get(`/git/checkpoints?repo_dir=${encodeURIComponent(repo_dir)}`);
  return response.data;
};

