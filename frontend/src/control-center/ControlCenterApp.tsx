import React, { useEffect } from 'react';
import { Header } from '../components/layout/Header';
import { StatusBar } from '../components/layout/StatusBar';
import { Live2DAvatar } from '../components/avatar/Live2DAvatar';
import { ChatContainer } from '../components/chat/ChatContainer';
import { PersonalityDrawer } from '../components/personality/PersonalityDrawer';
import { MemoryModal } from '../components/memory/MemoryModal';
import { ProactiveModal } from '../components/events/ProactiveModal';
import { PerceptionModal } from '../components/perception/PerceptionModal';
import { VisionModal } from '../components/vision/VisionModal';
import { ActionConfirmationModal } from '../components/tools/ActionConfirmationModal';
import { ToolsManagementModal } from '../components/tools/ToolsManagementModal';
import { AgentTaskPanel } from '../components/agent/AgentTaskPanel';
import { CommandExecutionPanel } from '../components/commands/CommandExecutionPanel';
import { DiagnosticReportModal } from '../components/development/DiagnosticReportModal';
import { CodeSearchModal } from '../components/development/CodeSearchModal';
import { GitCheckpointModal } from '../components/development/GitCheckpointModal';
import { useZeldaStore } from '../stores/useZeldaStore';
import { useMemoryStore } from '../stores/useMemoryStore';
import { useEventsStore } from '../stores/useEventsStore';
import { usePerceptionStore } from '../stores/usePerceptionStore';
import { useVisionStore } from '../stores/useVisionStore';
import { useToolsStore } from '../stores/useToolsStore';
import { useAgentStore } from '../stores/useAgentStore';
import { useCommandStore } from '../stores/useCommandStore';
import { useVoiceStore } from '../stores/useVoiceStore';

export const ControlCenterApp: React.FC = () => {
  const { fetchHealth, fetchPersonalityProfile } = useZeldaStore();
  const { fetchMemories } = useMemoryStore();
  const { fetchState } = useEventsStore();
  const { fetchStatus: fetchPerceptionStatus } = usePerceptionStore();
  const { fetchStatus: fetchVisionStatus } = useVisionStore();
  const { fetchPending: fetchPendingTools, fetchStatus: fetchToolsStatus } = useToolsStore();
  const { fetchActiveTask } = useAgentStore();
  const { fetchActiveExecution, fetchDefinitions } = useCommandStore();
  const { initVoiceEngine } = useVoiceStore();

  useEffect(() => {
    fetchHealth();
    fetchPersonalityProfile();
    fetchMemories();
    fetchState();
    fetchPerceptionStatus();
    fetchVisionStatus();
    fetchPendingTools();
    fetchToolsStatus();
    fetchActiveTask();
    fetchDefinitions();
    fetchActiveExecution();
    initVoiceEngine();

    const interval = setInterval(() => {
      fetchHealth();
      fetchState();
      fetchPerceptionStatus();
      fetchVisionStatus();
      fetchPendingTools();
      fetchActiveTask();
      fetchActiveExecution();
    }, 10000);
    return () => clearInterval(interval);
  }, [
    fetchHealth,
    fetchPersonalityProfile,
    fetchMemories,
    fetchState,
    fetchPerceptionStatus,
    fetchVisionStatus,
    fetchPendingTools,
    fetchToolsStatus,
    fetchActiveTask,
    fetchDefinitions,
    fetchActiveExecution,
    initVoiceEngine,
  ]);

  return (
    <div className="flex flex-col h-screen w-screen bg-slate-950 text-slate-100 font-sans overflow-hidden">
      {/* Top Global Navigation Bar */}
      <Header />

      {/* Main Split Layout: Live2D Avatar Stage & Conversation Stage */}
      <main className="flex-1 flex flex-col md:flex-row overflow-hidden relative">
        {/* Left Side: Live2D Avatar Stage */}
        <section className="w-full md:w-1/2 lg:w-5/12 h-1/2 md:h-full bg-slate-950/40 border-b md:border-b-0 md:border-r border-slate-800/80 flex flex-col items-center justify-center p-2 overflow-hidden">
          <Live2DAvatar />
        </section>

        {/* Right Side: Conversation Area */}
        <section className="w-full md:w-1/2 lg:w-7/12 h-1/2 md:h-full flex flex-col">
          <ChatContainer />
        </section>
      </main>

      {/* Bottom Global Status Bar */}
      <StatusBar />

      {/* Configuration & Management Modals */}
      <PersonalityDrawer />
      <MemoryModal />
      <ProactiveModal />
      <PerceptionModal />
      <VisionModal />
      <ActionConfirmationModal />
      <ToolsManagementModal />
      <AgentTaskPanel />
      <CommandExecutionPanel />
      <DiagnosticReportModal />
      <CodeSearchModal />
      <GitCheckpointModal />
    </div>
  );
};
