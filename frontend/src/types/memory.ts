export type MemoryCategory =
  | 'project'
  | 'preference'
  | 'interest'
  | 'instruction'
  | 'personal_context'
  | 'habit'
  | 'relationship'
  | 'experience'
  | 'solution'
  | 'problem'
  | 'fact'
  | 'short_term'
  | 'general';

export type MemoryType =
  | 'short_term'
  | 'preference'
  | 'personal_context'
  | 'project'
  | 'experience'
  | 'fact'
  | 'problem'
  | 'solution'
  | 'relationship'
  | 'system';

export type MemoryImportance = 'low' | 'medium' | 'high' | 'critical';

export type MemorySource =
  | 'user_explicit'
  | 'conversation'
  | 'system_observed'
  | 'user_corrected';

export type MemoryStatus = 'active' | 'archived' | 'forgotten' | 'superseded';

export interface MemoryItem {
  id: string;
  type: MemoryType;
  content: string;
  summary?: string;
  importance: MemoryImportance;
  confidence: number;
  source: MemorySource;
  status: MemoryStatus;
  created_at: string;
  updated_at: string;
  last_accessed_at?: string;
  access_count: number;
  expires_at?: string;
  related_project?: string;
  tags: string[];
  metadata?: Record<string, any>;
}

export interface Memory {
  id: string;
  content: string;
  category: MemoryCategory;
  importance: number;
  confidence: number;
  source: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_used_at?: string;
  similarity?: number;
}

export interface MemoryConfig {
  memory_enabled: boolean;
  auto_memory_enabled: boolean;
  explicit_memory_enabled: boolean;
  max_retrieved_memories: number;
  decay_enabled: boolean;
  short_term_retention_minutes: number;
  min_confidence_threshold: number;
}

export interface MemoryAuditEntry {
  id: string;
  action: string;
  memory_id?: string;
  memory_type?: string;
  details: string;
  timestamp: string;
}

export interface MemorySearchResult {
  memory: MemoryItem;
  similarity_score: number;
  final_score: number;
  match_reason: string;
}

export const MEMORY_CATEGORY_META: Record<string, { label: string; emoji: string; color: string; bg: string }> = {
  project: { label: "Proyecto", emoji: "📌", color: "text-blue-400", bg: "bg-blue-500/10 border-blue-500/30" },
  preference: { label: "Preferencia", emoji: "⭐", color: "text-amber-400", bg: "bg-amber-500/10 border-amber-500/30" },
  experience: { label: "Experiencia", emoji: "🎉", color: "text-emerald-400", bg: "bg-emerald-500/10 border-emerald-500/30" },
  solution: { label: "Solución", emoji: "💡", color: "text-purple-400", bg: "bg-purple-500/10 border-purple-500/30" },
  problem: { label: "Problema", emoji: "⚠️", color: "text-rose-400", bg: "bg-rose-500/10 border-rose-500/30" },
  fact: { label: "Hecho", emoji: "📖", color: "text-teal-400", bg: "bg-teal-500/10 border-teal-500/30" },
  personal_context: { label: "Contexto Personal", emoji: "👤", color: "text-cyan-400", bg: "bg-cyan-500/10 border-cyan-500/30" },
  short_term: { label: "Corto Plazo", emoji: "⏳", color: "text-orange-400", bg: "bg-orange-500/10 border-orange-500/30" },
  relationship: { label: "Relación", emoji: "🤝", color: "text-pink-400", bg: "bg-pink-500/10 border-pink-500/30" },
  interest: { label: "Interés", emoji: "🎮", color: "text-emerald-400", bg: "bg-emerald-500/10 border-emerald-500/30" },
  instruction: { label: "Instrucción", emoji: "💡", color: "text-purple-400", bg: "bg-purple-500/10 border-purple-500/30" },
  habit: { label: "Hábito", emoji: "⏰", color: "text-indigo-400", bg: "bg-indigo-500/10 border-indigo-500/30" },
  general: { label: "General", emoji: "✨", color: "text-slate-400", bg: "bg-slate-500/10 border-slate-500/30" },
};
