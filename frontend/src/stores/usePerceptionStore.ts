import { create } from 'zustand';
import {
  PerceptionStatus,
  ComputerContext,
  PrivacySettings,
  PerceptionLogEntry,
} from '../types/perception';
import {
  getPerceptionStatus,
  getComputerContext,
  getPerceptionConfig,
  updatePerceptionConfig,
  getPerceptionLogs,
} from '../services/api';

interface PerceptionStoreState {
  status: PerceptionStatus | null;
  context: ComputerContext | null;
  privacy: PrivacySettings;
  logs: PerceptionLogEntry[];
  isModalOpen: boolean;
  isLoading: boolean;

  setIsModalOpen: (open: boolean) => void;
  fetchStatus: () => Promise<void>;
  fetchContext: () => Promise<void>;
  fetchConfig: () => Promise<void>;
  updateConfig: (partial: Partial<PrivacySettings & { enabled: boolean }>) => Promise<void>;
  fetchLogs: () => Promise<void>;
}

export const usePerceptionStore = create<PerceptionStoreState>((set) => ({
  status: null,
  context: null,
  privacy: {
    observe_active_window: true,
    observe_application: true,
    observe_window_title: false,
    observe_processes: true,
    allow_screenshot: false,
  },
  logs: [],
  isModalOpen: false,
  isLoading: false,

  setIsModalOpen: (open) => set({ isModalOpen: open }),

  fetchStatus: async () => {
    try {
      const s = await getPerceptionStatus();
      set({ status: s, privacy: s.privacy || getPerceptionStore.getState().privacy });
    } catch (e) {
      console.error('Error al obtener estado de percepción:', e);
    }
  },

  fetchContext: async () => {
    try {
      const c = await getComputerContext();
      set({ context: c });
    } catch (e) {
      console.error('Error al obtener contexto del computador:', e);
    }
  },

  fetchConfig: async () => {
    try {
      const p = await getPerceptionConfig();
      set({ privacy: p });
    } catch (e) {
      console.error('Error al obtener políticas de privacidad:', e);
    }
  },

  updateConfig: async (partial) => {
    set({ isLoading: true });
    try {
      const updated = await updatePerceptionConfig(partial);
      set({ privacy: updated });
    } catch (e) {
      console.error('Error al actualizar políticas de privacidad:', e);
    } finally {
      set({ isLoading: false });
    }
  },

  fetchLogs: async () => {
    try {
      const l = await getPerceptionLogs(50);
      set({ logs: l });
    } catch (e) {
      console.error('Error al obtener logs de percepción:', e);
    }
  },
}));

const getPerceptionStore = usePerceptionStore;
