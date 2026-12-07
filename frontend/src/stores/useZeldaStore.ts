import { create } from 'zustand';
import { PersonalityTraits, DEFAULT_PERSONALITY_TRAITS } from '../types/personality';
import { EmotionState, AvatarState } from '../types/emotion';
import { BackendHealthResponse } from '../types/chat';
import { WebSocketConnectionStatus } from '../types/websocket';
import { checkHealth, getPersonalityProfile } from '../services/api';

interface ZeldaState {
  // Backend & Connection
  health: BackendHealthResponse | null;
  wsStatus: WebSocketConnectionStatus;
  isPollingHealth: boolean;

  // Personality
  personality: PersonalityTraits;
  autoEvolution: boolean;
  isPersonalityDrawerOpen: boolean;

  // Emotion & Avatar
  emotion: EmotionState;
  avatar: AvatarState;

  // Actions
  setWsStatus: (status: WebSocketConnectionStatus) => void;
  setPersonalityTrait: (trait: keyof PersonalityTraits, value: number) => void;
  setPersonalityState: (traits: PersonalityTraits) => void;
  setAutoEvolution: (enabled: boolean) => void;
  resetPersonality: () => void;
  togglePersonalityDrawer: () => void;
  setPersonalityDrawerOpen: (open: boolean) => void;
  setEmotion: (emotion: EmotionState) => void;
  setAvatarExpression: (expression: AvatarState['expression']) => void;
  setAvatarGesture: (gesture: AvatarState['gesture']) => void;
  setAvatarTalking: (talking: boolean) => void;
  fetchHealth: () => Promise<void>;
  fetchPersonalityProfile: () => Promise<void>;
}

export const useZeldaStore = create<ZeldaState>((set) => ({
  health: null,
  wsStatus: 'disconnected',
  isPollingHealth: false,

  personality: { ...DEFAULT_PERSONALITY_TRAITS },
  autoEvolution: true,
  isPersonalityDrawerOpen: false,

  emotion: {
    primary: 'curious',
    intensity: 0.85,
  },

  avatar: {
    expression: 'curious_tilt',
    gesture: 'idle',
    isTalking: false,
    isBlinking: false,
  },

  setWsStatus: (status) => set({ wsStatus: status }),

  setPersonalityTrait: (trait, value) =>
    set((state) => ({
      personality: {
        ...state.personality,
        [trait]: Math.min(1.0, Math.max(0.0, value)),
      },
    })),

  setPersonalityState: (traits) => set({ personality: traits }),

  setAutoEvolution: (enabled) => set({ autoEvolution: enabled }),

  resetPersonality: () =>
    set({
      personality: { ...DEFAULT_PERSONALITY_TRAITS },
    }),

  togglePersonalityDrawer: () =>
    set((state) => ({ isPersonalityDrawerOpen: !state.isPersonalityDrawerOpen })),

  setPersonalityDrawerOpen: (open) => set({ isPersonalityDrawerOpen: open }),

  setEmotion: (emotion) => set({ emotion }),

  setAvatarExpression: (expression) =>
    set((state) => ({ avatar: { ...state.avatar, expression } })),

  setAvatarGesture: (gesture) =>
    set((state) => ({ avatar: { ...state.avatar, gesture } })),

  setAvatarTalking: (talking) =>
    set((state) => ({ avatar: { ...state.avatar, isTalking: talking } })),

  fetchHealth: async () => {
    try {
      const healthData = await checkHealth();
      set({ health: healthData });
    } catch (err) {
      set({
        health: {
          status: 'unreachable',
          app_name: 'Zelda',
          version: '0.1.0',
          environment: 'offline',
          database: { connected: false, details: 'Backend offline' },
          timestamp: new Date().toISOString(),
        },
      });
    }
  },

  fetchPersonalityProfile: async () => {
    try {
      const profile = await getPersonalityProfile();
      if (profile && profile.traits) {
        set({
          personality: profile.traits,
          autoEvolution: profile.auto_evolution,
        });
      }
    } catch (err) {
      console.debug('No se pudo cargar perfil de personalidad inicial:', err);
    }
  },
}));
