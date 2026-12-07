import { create } from 'zustand';
import {
  VisionStatus,
  VisionConfig,
  VisualContext,
} from '../types/vision';
import {
  getVisionStatus,
  getVisionConfig,
  updateVisionConfig,
  analyzeScreenNow,
  captureScreenPreview,
} from '../services/api';

interface VisionStoreState {
  status: VisionStatus | null;
  config: VisionConfig | null;
  isAnalyzing: boolean;
  previewImage: string | null;
  latestResult: VisualContext | null;
  error: string | null;
  isModalOpen: boolean;

  setIsModalOpen: (open: boolean) => void;
  fetchStatus: () => Promise<void>;
  fetchConfig: () => Promise<void>;
  updateConfig: (partial: Partial<VisionConfig>) => Promise<void>;
  analyzeNow: (prompt?: string) => Promise<void>;
  capturePreview: () => Promise<void>;
}

export const useVisionStore = create<VisionStoreState>((set, get) => ({
  status: null,
  config: null,
  isAnalyzing: false,
  previewImage: null,
  latestResult: null,
  error: null,
  isModalOpen: false,

  setIsModalOpen: (open) => set({ isModalOpen: open }),

  fetchStatus: async () => {
    try {
      const s = await getVisionStatus();
      set({ status: s, latestResult: s.latest_context || get().latestResult });
    } catch (e) {
      console.error('Error al obtener estado de visión:', e);
    }
  },

  fetchConfig: async () => {
    try {
      const c = await getVisionConfig();
      set({ config: c });
    } catch (e) {
      console.error('Error al obtener configuración de visión:', e);
    }
  },

  updateConfig: async (partial) => {
    try {
      const updated = await updateVisionConfig(partial);
      set({ config: updated });
      await get().fetchStatus();
    } catch (e) {
      console.error('Error al actualizar configuración de visión:', e);
    }
  },

  analyzeNow: async (prompt?: string) => {
    set({ isAnalyzing: true, error: null });
    try {
      const res = await analyzeScreenNow(prompt, true);
      if (res.success && res.context) {
        set({ latestResult: res.context });
      } else {
        set({ error: res.error || 'Análisis no exitoso' });
      }
      await get().fetchStatus();
    } catch (e: any) {
      const detail = e.response?.data?.detail || e.message || 'Error al analizar pantalla';
      set({ error: detail });
    } finally {
      set({ isAnalyzing: false });
    }
  },

  capturePreview: async () => {
    try {
      const res = await captureScreenPreview();
      if (res.success && res.image_base64) {
        set({ previewImage: `data:image/jpeg;base64,${res.image_base64}` });
      }
    } catch (e) {
      console.error('Error al obtener vista previa de captura:', e);
    }
  },
}));
