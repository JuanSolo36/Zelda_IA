import { create } from 'zustand';
import { AgentTask } from '../types/agent';
import {
  listAgentTasks,
  getAgentTaskById,
  approveAgentStep,
  rejectAgentStep,
  cancelAgentTask,
  provideTaskClarification,
  createAgentTask,
} from '../services/api';

interface AgentStoreState {
  activeTask: AgentTask | null;
  tasksList: AgentTask[];
  isPanelOpen: boolean;
  isExecuting: boolean;

  setActiveTask: (task: AgentTask | null) => void;
  setIsPanelOpen: (open: boolean) => void;
  fetchTasks: () => Promise<void>;
  fetchActiveTask: () => Promise<void>;
  createTask: (prompt: string) => Promise<boolean>;
  approveStep: (taskId: string, stepId: string) => Promise<boolean>;
  rejectStep: (taskId: string, stepId: string) => Promise<boolean>;
  cancelActiveTask: () => Promise<boolean>;
  provideClarification: (choice: string) => Promise<boolean>;
}

export const useAgentStore = create<AgentStoreState>((set, get) => ({
  activeTask: null,
  tasksList: [],
  isPanelOpen: false,
  isExecuting: false,

  setActiveTask: (task) => {
    set({ activeTask: task });
    if (task && task.state !== 'COMPLETED' && task.state !== 'CANCELLED' && task.state !== 'FAILED') {
      set({ isPanelOpen: true });
    }
  },

  setIsPanelOpen: (open) => set({ isPanelOpen: open }),

  fetchTasks: async () => {
    try {
      const list = await listAgentTasks(20);
      set({ tasksList: list });
      // Si hay una tarea en curso y no tenemos activeTask, sincronizarla
      const active = list.find((t) =>
        ['PLANNED', 'WAITING_APPROVAL', 'WAITING_FOR_USER', 'APPROVED', 'EXECUTING', 'VERIFYING'].includes(t.state)
      );
      if (active) {
        set({ activeTask: active });
      }
    } catch (e) {
      console.error('Error al obtener lista de tareas del agente:', e);
    }
  },

  fetchActiveTask: async () => {
    const current = get().activeTask;
    if (!current) {
      await get().fetchTasks();
      return;
    }
    try {
      const updated = await getAgentTaskById(current.id);
      set({ activeTask: updated });
    } catch (e) {
      console.error('Error al actualizar tarea activa:', e);
    }
  },

  createTask: async (prompt: string) => {
    set({ isExecuting: true });
    try {
      const task = await createAgentTask({ prompt });
      set({ activeTask: task, isPanelOpen: true });
      await get().fetchTasks();
      return true;
    } catch (e) {
      console.error('Error al crear tarea del agente:', e);
      return false;
    } finally {
      set({ isExecuting: false });
    }
  },

  approveStep: async (taskId: string, stepId: string) => {
    set({ isExecuting: true });
    try {
      const updated = await approveAgentStep(taskId, stepId);
      set({ activeTask: updated });
      await get().fetchTasks();
      return true;
    } catch (e) {
      console.error('Error al aprobar paso del agente:', e);
      return false;
    } finally {
      set({ isExecuting: false });
    }
  },

  rejectStep: async (taskId: string, stepId: string) => {
    set({ isExecuting: true });
    try {
      const updated = await rejectAgentStep(taskId, stepId);
      set({ activeTask: updated });
      await get().fetchTasks();
      return true;
    } catch (e) {
      console.error('Error al rechazar paso del agente:', e);
      return false;
    } finally {
      set({ isExecuting: false });
    }
  },

  cancelActiveTask: async () => {
    const current = get().activeTask;
    if (!current) return false;
    set({ isExecuting: true });
    try {
      const updated = await cancelAgentTask(current.id);
      set({ activeTask: updated });
      await get().fetchTasks();
      return true;
    } catch (e) {
      console.error('Error al cancelar tarea del agente:', e);
      return false;
    } finally {
      set({ isExecuting: false });
    }
  },

  provideClarification: async (choice: string) => {
    const current = get().activeTask;
    if (!current) return false;
    set({ isExecuting: true });
    try {
      const updated = await provideTaskClarification(current.id, choice);
      set({ activeTask: updated });
      await get().fetchTasks();
      return true;
    } catch (e) {
      console.error('Error al proveer clarificación:', e);
      return false;
    } finally {
      set({ isExecuting: false });
    }
  },
}));
