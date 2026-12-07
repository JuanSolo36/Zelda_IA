import { create } from 'zustand';
import {
  ProactiveSettings,
  ProactiveState,
  EventLogEntry,
} from '../types/events';
import {
  getProactiveConfig,
  updateProactiveConfig,
  getProactiveState,
  getEventLogs,
  triggerSystemEvent,
} from '../services/api';
import { useZeldaStore } from './useZeldaStore';
import { useChatStore } from './useChatStore';
import { audioPlayer } from '../services/audioPlayer';

interface EventsStoreState {
  settings: ProactiveSettings;
  state: ProactiveState | null;
  logs: EventLogEntry[];
  isModalOpen: boolean;
  isLoading: boolean;

  setIsModalOpen: (open: boolean) => void;
  fetchConfig: () => Promise<void>;
  updateSettings: (partial: Partial<ProactiveSettings>) => Promise<void>;
  fetchState: () => Promise<void>;
  fetchLogs: () => Promise<void>;
  triggerEvent: (type: string, metadata?: any) => Promise<void>;
}

export const useEventsStore = create<EventsStoreState>((set, get) => ({
  settings: {
    proactive_enabled: true,
    proactivity_level: 50,
    interaction_mode: 'normal',
    speech_cooldown_seconds: 180,
    visual_cooldown_seconds: 30,
    emotion_decay_enabled: true,
    rules: {},
  },
  state: null,
  logs: [],
  isModalOpen: false,
  isLoading: false,

  setIsModalOpen: (open) => set({ isModalOpen: open }),

  fetchConfig: async () => {
    try {
      const config = await getProactiveConfig();
      set({ settings: config });
    } catch (e) {
      console.error('Error al obtener configuración proactiva:', e);
    }
  },

  updateSettings: async (partial) => {
    set({ isLoading: true });
    try {
      const updated = await updateProactiveConfig(partial);
      set({ settings: updated });
    } catch (e) {
      console.error('Error al actualizar configuración proactiva:', e);
    } finally {
      set({ isLoading: false });
    }
  },

  fetchState: async () => {
    try {
      const s = await getProactiveState();
      set({ state: s });
      // Sincronizar emoción global si viene en el estado
      if (s.current_emotion) {
        useZeldaStore.getState().setEmotion({
          primary: s.current_emotion.primary as any,
          intensity: s.current_emotion.intensity,
        });
      }
    } catch (e) {
      console.error('Error al obtener estado proactivo:', e);
    }
  },

  fetchLogs: async () => {
    try {
      const l = await getEventLogs(50);
      set({ logs: l });
    } catch (e) {
      console.error('Error al obtener logs de eventos:', e);
    }
  },

  triggerEvent: async (type, metadata = {}) => {
    try {
      const reaction = await triggerSystemEvent(type, metadata);
      // Refrescar logs y estado inmediatamente
      get().fetchLogs();
      get().fetchState();

      if (reaction && reaction.should_react) {
        // 1. Actualizar emoción y avatar en ZeldaStore
        if (reaction.emotion) {
          useZeldaStore.getState().setEmotion({
            primary: reaction.emotion.primary as any,
            intensity: reaction.emotion.intensity || 0.8,
          });
        }
        if (reaction.avatar) {
          if (reaction.avatar.expression) {
            useZeldaStore.getState().setAvatarExpression(reaction.avatar.expression);
          }
          if (reaction.avatar.gesture) {
            useZeldaStore.getState().setAvatarGesture(reaction.avatar.gesture);
          }
        }

        // 2. Si la reacción incluye voz y texto, agregar al chat y reproducir audio
        if (reaction.reaction_type === 'voice_and_visual' && reaction.response_text) {
          useChatStore.getState().addMessage({
            sender: 'zelda',
            text: reaction.response_text,
            emotion: reaction.emotion,
            avatar: reaction.avatar,
          });

          if (reaction.audio_base64) {
            audioPlayer.playBase64Wav(
              reaction.audio_base64,
              reaction.amplitude_data || []
            ).catch(console.error);
          }
        }
      }
    } catch (e) {
      console.error('Error al disparar evento:', e);
    }
  },
}));
