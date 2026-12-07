import { create } from 'zustand';
import {
  ProjectInfo,
  DiagnosticReport,
  RepairProposal,
  GitStatus,
  GitDiff,
  GitCheckpoint,
} from '../types/development';
import {
  detectProject as apiDetectProject,
  diagnoseProject as apiDiagnoseProject,
  searchCode as apiSearchCode,
  getGitStatus as apiGetGitStatus,
  getGitDiff as apiGetGitDiff,
  createGitCheckpoint as apiCreateGitCheckpoint,
  restoreGitCheckpoint as apiRestoreGitCheckpoint,
  listGitCheckpoints as apiListGitCheckpoints,
} from '../services/api';

interface DevAssistantState {
  activeProject: ProjectInfo | null;
  activeDiagnostic: DiagnosticReport | null;
  activeProposal: RepairProposal | null;
  gitStatus: GitStatus | null;
  gitDiff: GitDiff | null;
  gitCheckpoints: GitCheckpoint[];
  searchResults: any | null;
  isLoading: boolean;
  isDevModalOpen: boolean;
  isSearchModalOpen: boolean;
  isGitModalOpen: boolean;
  error: string | null;

  setIsDevModalOpen: (open: boolean) => void;
  setIsSearchModalOpen: (open: boolean) => void;
  setIsGitModalOpen: (open: boolean) => void;

  detectProject: (projectPath?: string) => Promise<ProjectInfo | null>;
  diagnoseProject: (projectPath?: string, runTests?: boolean, runBuild?: boolean) => Promise<DiagnosticReport | null>;
  searchCode: (query: string, projectPath?: string, isRegex?: boolean) => Promise<void>;
  fetchGitStatus: (repoDir?: string) => Promise<void>;
  fetchGitDiff: (repoDir?: string, targetFile?: string) => Promise<void>;
  createGitCheckpoint: (repoDir?: string, message?: string) => Promise<GitCheckpoint | null>;
  restoreGitCheckpoint: (repoDir: string, tagName: string) => Promise<boolean>;
  listGitCheckpoints: (repoDir?: string) => Promise<void>;
}

const DEFAULT_PROJECT_PATH = 'C:\\Users\\JUANB\\.gemini\\antigravity\\scratch\\zelda';

export const useDevAssistantStore = create<DevAssistantState>((set) => ({
  activeProject: null,
  activeDiagnostic: null,
  activeProposal: null,
  gitStatus: null,
  gitDiff: null,
  gitCheckpoints: [],
  searchResults: null,
  isLoading: false,
  isDevModalOpen: false,
  isSearchModalOpen: false,
  isGitModalOpen: false,
  error: null,

  setIsDevModalOpen: (open) => set({ isDevModalOpen: open }),
  setIsSearchModalOpen: (open) => set({ isSearchModalOpen: open }),
  setIsGitModalOpen: (open) => set({ isGitModalOpen: open }),

  detectProject: async (projectPath = DEFAULT_PROJECT_PATH) => {
    set({ isLoading: true, error: null });
    try {
      const data = await apiDetectProject(projectPath);
      set({ activeProject: data, isLoading: false });
      return data;
    } catch (err: any) {
      set({ error: err.message || 'Error detectando proyecto', isLoading: false });
      return null;
    }
  },

  diagnoseProject: async (projectPath = DEFAULT_PROJECT_PATH, runTests = true, runBuild = false) => {
    set({ isLoading: true, error: null });
    try {
      const data = await apiDiagnoseProject({
        project_path: projectPath,
        run_tests: runTests,
        run_build: runBuild,
      });
      set({ activeDiagnostic: data, isLoading: false });
      return data;
    } catch (err: any) {
      set({ error: err.message || 'Error diagnosticando proyecto', isLoading: false });
      return null;
    }
  },

  searchCode: async (query, projectPath = DEFAULT_PROJECT_PATH, isRegex = false) => {
    set({ isLoading: true, error: null });
    try {
      const data = await apiSearchCode({
        project_path: projectPath,
        query,
        is_regex: isRegex,
      });
      set({ searchResults: data, isLoading: false });
    } catch (err: any) {
      set({ error: err.message || 'Error en búsqueda de código', isLoading: false });
    }
  },

  fetchGitStatus: async (repoDir = DEFAULT_PROJECT_PATH) => {
    try {
      const data = await apiGetGitStatus(repoDir);
      set({ gitStatus: data });
    } catch (err: any) {
      console.error('Error fetching git status:', err);
    }
  },

  fetchGitDiff: async (repoDir = DEFAULT_PROJECT_PATH, targetFile) => {
    try {
      const data = await apiGetGitDiff(repoDir, targetFile);
      set({ gitDiff: data });
    } catch (err: any) {
      console.error('Error fetching git diff:', err);
    }
  },

  createGitCheckpoint: async (repoDir = DEFAULT_PROJECT_PATH, message = 'Checkpoint automático') => {
    set({ isLoading: true, error: null });
    try {
      const data = await apiCreateGitCheckpoint(repoDir, message);
      set((state) => ({
        gitCheckpoints: [data, ...state.gitCheckpoints],
        isLoading: false,
      }));
      return data;
    } catch (err: any) {
      set({ error: err.message || 'Error creando checkpoint', isLoading: false });
      return null;
    }
  },

  restoreGitCheckpoint: async (repoDir, tagName) => {
    set({ isLoading: true, error: null });
    try {
      await apiRestoreGitCheckpoint(repoDir, tagName);
      set({ isLoading: false });
      return true;
    } catch (err: any) {
      set({ error: err.message || 'Error restaurando checkpoint', isLoading: false });
      return false;
    }
  },

  listGitCheckpoints: async (repoDir = DEFAULT_PROJECT_PATH) => {
    try {
      const data = await apiListGitCheckpoints(repoDir);
      set({ gitCheckpoints: data });
    } catch (err: any) {
      console.error('Error listing checkpoints:', err);
    }
  },
}));
