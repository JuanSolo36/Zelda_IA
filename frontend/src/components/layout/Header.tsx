import React from 'react';
import { Sliders, Sparkles, Database, Brain, Zap, Eye, Camera, Wrench, Bot, Terminal, Code2, GitBranch } from 'lucide-react';
import { useZeldaStore } from '../../stores/useZeldaStore';
import { useMemoryStore } from '../../stores/useMemoryStore';
import { useEventsStore } from '../../stores/useEventsStore';
import { usePerceptionStore } from '../../stores/usePerceptionStore';
import { useVisionStore } from '../../stores/useVisionStore';
import { useToolsStore } from '../../stores/useToolsStore';
import { useAgentStore } from '../../stores/useAgentStore';
import { useCommandStore } from '../../stores/useCommandStore';
import { useDevAssistantStore } from '../../stores/useDevAssistantStore';

export const Header: React.FC = () => {
  const { health, togglePersonalityDrawer, isPersonalityDrawerOpen } = useZeldaStore();
  const { toggleMemoryModal, memories } = useMemoryStore();
  const isHealthy = health?.status === 'healthy';
  const isDbConnected = health?.database?.connected;

  return (
    <header className="h-16 px-6 border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md flex items-center justify-between z-20">
      {/* Brand & Identity */}
      <div className="flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 p-[2px] shadow-lg shadow-emerald-500/20">
          <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-emerald-400" />
          </div>
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-bold text-lg text-slate-100 tracking-wide">ZELDA</h1>
            <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              v0.1.0 MVP
            </span>
          </div>
          <p className="text-xs text-slate-400">Asistente Virtual con IA y Personalidad</p>
        </div>
      </div>

      {/* Status Indicators & Controls */}
      <div className="flex items-center gap-3">
        {/* Backend Status */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-800/60 border border-slate-700/50 text-xs">
          <div className="flex items-center gap-1.5">
            <span
              className={`w-2 h-2 rounded-full ${
                isHealthy ? 'bg-emerald-400 animate-pulse' : 'bg-amber-500'
              }`}
            />
            <span className="text-slate-300 font-medium">
              API: {isHealthy ? 'Online' : 'Conectando...'}
            </span>
          </div>

          <div className="h-3 w-[1px] bg-slate-700 mx-1" />

          {/* Database Status */}
          <div className="flex items-center gap-1.5 text-slate-400">
            <Database className="w-3.5 h-3.5" />
            <span className={isDbConnected ? 'text-emerald-400' : 'text-slate-500'}>
              {isDbConnected ? 'PostgreSQL' : 'SQLite Local'}
            </span>
          </div>
        </div>

        {/* Memory Modal Button */}
        <button
          onClick={toggleMemoryModal}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 hover:border-purple-500/50 transition"
          title="Ver recuerdos persistentes de Zelda"
        >
          <Brain className="w-4 h-4 text-purple-400" />
          <span>Memoria</span>
          {memories.length > 0 && (
            <span className="text-[10px] bg-purple-500/30 px-1.5 py-0.2 rounded-full font-bold">
              {memories.length}
            </span>
          )}
        </button>

        {/* Proactivity Modal Button */}
        <button
          onClick={() => useEventsStore.getState().setIsModalOpen(true)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/30 hover:border-amber-500/50 transition"
          title="Configurar interacción proactiva y eventos"
        >
          <Zap className="w-4 h-4 text-amber-400" />
          <span>Proactividad</span>
        </button>

        {/* Perception Modal Button */}
        <button
          onClick={() => usePerceptionStore.getState().setIsModalOpen(true)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-sky-500/10 hover:bg-sky-500/20 text-sky-300 border border-sky-500/30 hover:border-sky-500/50 transition"
          title="Ver contexto de percepción local del computador"
        >
          <Eye className="w-4 h-4 text-sky-400" />
          <span>Percepción</span>
        </button>

        {/* Vision Modal Button */}
        <button
          onClick={() => useVisionStore.getState().setIsModalOpen(true)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 hover:border-indigo-500/50 transition"
          title="Ver y configurar visión local de pantalla (Fase 8)"
        >
          <Camera className="w-4 h-4 text-indigo-400" />
          <span>Visión</span>
        </button>

        {/* Tools Modal Button */}
        <button
          onClick={() => useToolsStore.getState().setIsToolsManagementOpen(true)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-teal-500/10 hover:bg-teal-500/20 text-teal-300 border border-teal-500/30 hover:border-teal-500/50 transition"
          title="Ver herramientas controladas, permisos y auditoría (Fase 9)"
        >
          <Wrench className="w-4 h-4 text-teal-400" />
          <span>Herramientas</span>
        </button>

        {/* Agent Task Panel Button */}
        <button
          onClick={() => useAgentStore.getState().setIsPanelOpen(!useAgentStore.getState().isPanelOpen)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-sky-500/10 hover:bg-sky-500/20 text-sky-300 border border-sky-500/30 hover:border-sky-500/50 transition"
          title="Ver tareas secuenciales del agente autónomo (Fase 10)"
        >
          <Bot className="w-4 h-4 text-sky-400" />
          <span>Agente</span>
        </button>

        {/* Safe Commands Terminal Panel Button */}
        <button
          onClick={() => useCommandStore.getState().setIsPanelOpen(!useCommandStore.getState().isPanelOpen)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 hover:border-emerald-500/50 transition"
          title="Ver ejecución de comandos seguros y pruebas (Fase 11)"
        >
          <Terminal className="w-4 h-4 text-emerald-400" />
          <span>Terminal</span>
        </button>

        {/* Dev Assistant Diagnostic Modal Button */}
        <button
          onClick={() => {
            useDevAssistantStore.getState().detectProject();
            useDevAssistantStore.getState().setIsDevModalOpen(true);
          }}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 hover:border-indigo-500/50 transition"
          title="Ver diagnóstico y análisis del proyecto (Fase 12)"
        >
          <Code2 className="w-4 h-4 text-indigo-400" />
          <span>Dev</span>
        </button>

        {/* Git Checkpoint Modal Button */}
        <button
          onClick={() => useDevAssistantStore.getState().setIsGitModalOpen(true)}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/30 hover:border-rose-500/50 transition"
          title="Ver estado de Git y puntos de restauración (Fase 12)"
        >
          <GitBranch className="w-4 h-4 text-rose-400" />
          <span>Git</span>
        </button>

        {/* Personality Drawer Toggle */}
        <button
          onClick={togglePersonalityDrawer}
          className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 ${
            isPersonalityDrawerOpen
              ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 shadow-sm'
              : 'bg-slate-800/80 hover:bg-slate-800 text-slate-300 border border-slate-700 hover:border-slate-600'
          }`}
          title="Ajustar Personalidad de Zelda"
        >
          <Sliders className="w-4 h-4 text-emerald-400" />
          <span>Personalidad</span>
        </button>
      </div>
    </header>
  );
};
