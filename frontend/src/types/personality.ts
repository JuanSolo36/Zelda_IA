export interface PersonalityTraits {
  friendly: number;
  curiosity: number;
  empathy: number;
  humor: number;
  confidence: number;
  energy: number;
  formality: number;
  sarcasm: number;
}

export interface PersonalityChangeLog {
  id: string;
  trait: string;
  old_value: number;
  new_value: number;
  reason: string;
  evidence?: string;
  confidence: number;
  automatic: boolean;
  created_at: string;
}

export interface PersonalityAuditHistoryResponse {
  success: boolean;
  changes: PersonalityChangeLog[];
  total: number;
}

export interface PersonalityProfile {
  id: string;
  name: string;
  auto_evolution: boolean;
  version: number;
  traits: PersonalityTraits;
  original_traits: PersonalityTraits;
  created_at?: string;
  updated_at?: string;
}

export const DEFAULT_PERSONALITY_TRAITS: PersonalityTraits = {
  friendly: 0.85,
  curiosity: 0.90,
  empathy: 0.85,
  humor: 0.65,
  confidence: 0.65,
  energy: 0.70,
  formality: 0.30,
  sarcasm: 0.25
};

export const TRAIT_LABELS: Record<keyof PersonalityTraits, { label: string; description: string; emoji: string }> = {
  friendly: { label: "Amigable", description: "Calidez y cercanía en el trato", emoji: "🤝" },
  curiosity: { label: "Curiosa", description: "Interés por aprender e indagar más", emoji: "🔍" },
  empathy: { label: "Empática", description: "Sensibilidad hacia las emociones del usuario", emoji: "💖" },
  humor: { label: "Humor", description: "Frecuencia de toques cómicos y diversión", emoji: "😄" },
  confidence: { label: "Confianza", description: "Firmeza y seguridad al responder", emoji: "✨" },
  energy: { label: "Energía", description: "Entusiasmo y dinamismo expresivo", emoji: "⚡" },
  formality: { label: "Formalidad", description: "Estructura y seriedad en el lenguaje", emoji: "🎩" },
  sarcasm: { label: "Sarcasmo", description: "Ironía fina y comentarios agudos", emoji: "😏" },
};
