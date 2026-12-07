import { create } from 'zustand';
import { Memory, MemoryCategory, MemoryConfig, MemoryAuditEntry } from '../types/memory';
import {
  getMemories,
  createMemory,
  updateMemory,
  deleteMemory,
  deleteAllMemories,
  forgetMemory,
  correctMemory,
  getMemoryConfig,
  updateMemoryConfig,
  getMemoryAudit
} from '../services/api';

interface MemoryState {
  memories: Memory[];
  isLoading: boolean;
  selectedCategory: MemoryCategory | 'all';
  searchQuery: string;
  isMemoryModalOpen: boolean;
  isSettingsModalOpen: boolean;
  isDetailModalOpen: boolean;
  editingMemory: Memory | null;
  config: MemoryConfig | null;
  auditLogs: MemoryAuditEntry[];

  fetchMemories: () => Promise<void>;
  addMemory: (content: string, category?: MemoryCategory | string, importance?: number) => Promise<void>;
  editMemory: (id: string, content?: string, category?: string, importance?: number) => Promise<void>;
  removeMemory: (id: string) => Promise<void>;
  forgetByQuery: (target: string) => Promise<void>;
  correctByQuery: (correction: string) => Promise<void>;
  clearAll: () => Promise<void>;
  fetchConfig: () => Promise<void>;
  updateConfig: (newConfig: Partial<MemoryConfig>) => Promise<void>;
  fetchAuditLogs: () => Promise<void>;

  setSelectedCategory: (category: MemoryCategory | 'all') => void;
  setSearchQuery: (query: string) => void;
  setMemoryModalOpen: (open: boolean) => void;
  toggleMemoryModal: () => void;
  setSettingsModalOpen: (open: boolean) => void;
  setDetailModalOpen: (open: boolean, memory?: Memory | null) => void;
}

export const useMemoryStore = create<MemoryState>((set, get) => ({
  memories: [],
  isLoading: false,
  selectedCategory: 'all',
  searchQuery: '',
  isMemoryModalOpen: false,
  isSettingsModalOpen: false,
  isDetailModalOpen: false,
  editingMemory: null,
  config: null,
  auditLogs: [],

  fetchMemories: async () => {
    set({ isLoading: true });
    try {
      const { selectedCategory, searchQuery } = get();
      const res = await getMemories(selectedCategory, searchQuery);
      if (res.success) {
        set({ memories: res.memories });
      }
    } catch (err) {
      console.error('Error al obtener memorias:', err);
    } finally {
      set({ isLoading: false });
    }
  },

  addMemory: async (content: string, category = 'preference', importance = 0.8) => {
    try {
      const newMemory = await createMemory(content, category, importance);
      set((state) => ({
        memories: [newMemory, ...state.memories],
      }));
    } catch (err) {
      console.error('Error al crear memoria:', err);
      throw err;
    }
  },

  editMemory: async (id: string, content?: string, category?: string, importance?: number) => {
    try {
      const updated = await updateMemory(id, content, category, importance);
      set((state) => ({
        memories: state.memories.map((m) => (m.id === id ? updated : m)),
      }));
    } catch (err) {
      console.error(`Error al editar memoria ${id}:`, err);
      throw err;
    }
  },

  removeMemory: async (id: string) => {
    try {
      await deleteMemory(id);
      set((state) => ({
        memories: state.memories.filter((m) => m.id !== id),
      }));
    } catch (err) {
      console.error(`Error al eliminar memoria ${id}:`, err);
    }
  },

  forgetByQuery: async (target: string) => {
    try {
      await forgetMemory(target);
      get().fetchMemories();
    } catch (err) {
      console.error('Error al olvidar por consulta:', err);
    }
  },

  correctByQuery: async (correction: string) => {
    try {
      await correctMemory(correction);
      get().fetchMemories();
    } catch (err) {
      console.error('Error al corregir por consulta:', err);
    }
  },

  clearAll: async () => {
    try {
      await deleteAllMemories();
      set({ memories: [] });
    } catch (err) {
      console.error('Error al limpiar todas las memorias:', err);
    }
  },

  fetchConfig: async () => {
    try {
      const config = await getMemoryConfig();
      set({ config });
    } catch (err) {
      console.error('Error al obtener configuración de memoria:', err);
    }
  },

  updateConfig: async (newConfig: Partial<MemoryConfig>) => {
    try {
      const updated = await updateMemoryConfig(newConfig);
      set({ config: updated });
    } catch (err) {
      console.error('Error al actualizar configuración de memoria:', err);
    }
  },

  fetchAuditLogs: async () => {
    try {
      const logs = await getMemoryAudit(50);
      set({ auditLogs: logs });
    } catch (err) {
      console.error('Error al obtener auditoría de memoria:', err);
    }
  },

  setSelectedCategory: (category) => {
    set({ selectedCategory: category });
    get().fetchMemories();
  },

  setSearchQuery: (query) => {
    set({ searchQuery: query });
    get().fetchMemories();
  },

  setMemoryModalOpen: (open) => {
    set({ isMemoryModalOpen: open });
    if (open) {
      get().fetchMemories();
      get().fetchConfig();
    }
  },

  toggleMemoryModal: () => {
    const nextState = !get().isMemoryModalOpen;
    set({ isMemoryModalOpen: nextState });
    if (nextState) {
      get().fetchMemories();
      get().fetchConfig();
    }
  },

  setSettingsModalOpen: (open) => {
    set({ isSettingsModalOpen: open });
    if (open) {
      get().fetchConfig();
      get().fetchAuditLogs();
    }
  },

  setDetailModalOpen: (open, memory = null) => {
    set({ isDetailModalOpen: open, editingMemory: memory });
  },
}));
