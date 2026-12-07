import { create } from 'zustand';
import {
  CommandDefinition,
  CommandExecutionRecord,
  CommandOutputChunk,
} from '../types/command';
import {
  listCommandDefinitions,
  getActiveCommandExecution,
  cancelActiveCommand,
  executeCommand,
  listCommandExecutions,
} from '../services/api';

interface CommandStoreState {
  definitions: CommandDefinition[];
  activeExecution: CommandExecutionRecord | null;
  executionsList: CommandExecutionRecord[];
  outputChunks: CommandOutputChunk[];
  isPanelOpen: boolean;
  isAutoScroll: boolean;
  isLoading: boolean;

  setIsPanelOpen: (open: boolean) => void;
  setIsAutoScroll: (autoScroll: boolean) => void;
  fetchDefinitions: () => Promise<void>;
  fetchActiveExecution: () => Promise<void>;
  fetchExecutionsList: () => Promise<void>;
  runCommand: (commandId: string, workingDirectory: string) => Promise<boolean>;
  cancelExecution: () => Promise<boolean>;
  addOutputChunk: (chunk: CommandOutputChunk) => void;
  setActiveExecution: (execution: CommandExecutionRecord | null) => void;
  clearTerminal: () => void;
}

export const useCommandStore = create<CommandStoreState>((set, get) => ({
  definitions: [],
  activeExecution: null,
  executionsList: [],
  outputChunks: [],
  isPanelOpen: false,
  isAutoScroll: true,
  isLoading: false,

  setIsPanelOpen: (open) => set({ isPanelOpen: open }),
  setIsAutoScroll: (autoScroll) => set({ isAutoScroll: autoScroll }),

  fetchDefinitions: async () => {
    try {
      const defs = await listCommandDefinitions();
      set({ definitions: defs });
    } catch (e) {
      console.error('Error al obtener definiciones de comandos:', e);
    }
  },

  fetchActiveExecution: async () => {
    try {
      const active = await getActiveCommandExecution();
      if (active) {
        set({ activeExecution: active, isPanelOpen: true });
      } else {
        set({ activeExecution: null });
      }
    } catch (e) {
      console.error('Error al consultar ejecución activa:', e);
    }
  },

  fetchExecutionsList: async () => {
    try {
      const list = await listCommandExecutions(20);
      set({ executionsList: list });
    } catch (e) {
      console.error('Error al listar ejecuciones:', e);
    }
  },

  runCommand: async (commandId: string, workingDirectory: string) => {
    set({ isLoading: true, outputChunks: [] });
    try {
      const record = await executeCommand({
        command_id: commandId,
        working_directory: workingDirectory,
      });
      set({ activeExecution: record, isPanelOpen: true });
      await get().fetchExecutionsList();
      return true;
    } catch (e) {
      console.error('Error al ejecutar comando:', e);
      return false;
    } finally {
      set({ isLoading: false });
    }
  },

  cancelExecution: async () => {
    set({ isLoading: true });
    try {
      await cancelActiveCommand();
      await get().fetchActiveExecution();
      await get().fetchExecutionsList();
      return true;
    } catch (e) {
      console.error('Error al cancelar comando:', e);
      return false;
    } finally {
      set({ isLoading: false });
    }
  },

  addOutputChunk: (chunk: CommandOutputChunk) => {
    set((state) => ({
      outputChunks: [...state.outputChunks, chunk],
    }));
  },

  setActiveExecution: (execution) => {
    set({ activeExecution: execution });
    if (execution && (execution.state === 'RUNNING' || execution.state === 'STARTING')) {
      set({ isPanelOpen: true });
    }
  },

  clearTerminal: () => {
    set({ outputChunks: [] });
  },
}));
