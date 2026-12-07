import { create } from 'zustand';
import { ToolRequest, ToolAuditEntry } from '../types/tools';
import {
  listPendingToolRequests,
  approveToolRequest,
  rejectToolRequest,
  cancelToolRequest,
  getToolAuditLogs,
  getToolsStatus,
  updateToolsConfig,
} from '../services/api';

interface ToolsStoreState {
  pendingRequests: ToolRequest[];
  activeConfirmation: ToolRequest | null;
  auditLogs: ToolAuditEntry[];
  toolsEnabled: boolean;
  isExecuting: boolean;
  isToolsManagementOpen: boolean;

  setActiveConfirmation: (req: ToolRequest | null) => void;
  setIsToolsManagementOpen: (open: boolean) => void;
  fetchPending: () => Promise<void>;
  fetchStatus: () => Promise<void>;
  fetchAudit: () => Promise<void>;
  approve: (requestId: string) => Promise<{ success: boolean; message: string; result?: any }>;
  reject: (requestId: string) => Promise<void>;
  cancel: (requestId: string) => Promise<void>;
  setToolsEnabled: (enabled: boolean) => Promise<void>;
}

export const useToolsStore = create<ToolsStoreState>((set, get) => ({
  pendingRequests: [],
  activeConfirmation: null,
  auditLogs: [],
  toolsEnabled: true,
  isExecuting: false,
  isToolsManagementOpen: false,

  setActiveConfirmation: (req) => set({ activeConfirmation: req }),
  setIsToolsManagementOpen: (open) => set({ isToolsManagementOpen: open }),

  fetchPending: async () => {
    try {
      const list = await listPendingToolRequests();
      set({ pendingRequests: list });
      // Si hay una solicitud pendiente y no hay ninguna activa en el modal, abrirla
      if (list.length > 0 && !get().activeConfirmation) {
        set({ activeConfirmation: list[0] });
      }
    } catch (e) {
      console.error('Error al obtener solicitudes pendientes de herramientas:', e);
    }
  },

  fetchStatus: async () => {
    try {
      const st = await getToolsStatus();
      set({ toolsEnabled: st.tools_enabled });
    } catch (e) {
      console.error('Error al obtener estado de herramientas:', e);
    }
  },

  fetchAudit: async () => {
    try {
      const logs = await getToolAuditLogs(50);
      set({ auditLogs: logs });
    } catch (e) {
      console.error('Error al obtener logs de auditoría de herramientas:', e);
    }
  },

  approve: async (requestId: string) => {
    set({ isExecuting: true });
    try {
      const res = await approveToolRequest(requestId);
      set({ activeConfirmation: null });
      await get().fetchPending();
      await get().fetchAudit();
      return { success: true, message: res.message, result: res.execution_result };
    } catch (e: any) {
      const msg = e.response?.data?.detail || e.message || 'Error al ejecutar herramienta';
      return { success: false, message: msg };
    } finally {
      set({ isExecuting: false });
    }
  },

  reject: async (requestId: string) => {
    try {
      await rejectToolRequest(requestId);
      set({ activeConfirmation: null });
      await get().fetchPending();
      await get().fetchAudit();
    } catch (e) {
      console.error('Error al rechazar solicitud:', e);
    }
  },

  cancel: async (requestId: string) => {
    try {
      await cancelToolRequest(requestId);
      set({ activeConfirmation: null });
      await get().fetchPending();
    } catch (e) {
      console.error('Error al cancelar solicitud:', e);
    }
  },

  setToolsEnabled: async (enabled: boolean) => {
    try {
      await updateToolsConfig({ tools_enabled: enabled });
      set({ toolsEnabled: enabled });
      await get().fetchPending();
    } catch (e) {
      console.error('Error al actualizar estado de herramientas:', e);
    }
  },
}));
