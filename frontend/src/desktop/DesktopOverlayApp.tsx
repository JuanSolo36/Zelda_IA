import React, { useEffect } from 'react';
import { DesktopAvatar } from './DesktopAvatar';
import { MemoryModal } from '../components/memory/MemoryModal';
import { ActionConfirmationModal } from '../components/tools/ActionConfirmationModal';
import { useZeldaStore } from '../stores/useZeldaStore';
import { useVoiceStore } from '../stores/useVoiceStore';
import { useToolsStore } from '../stores/useToolsStore';

export const DesktopOverlayApp: React.FC = () => {
  const { fetchHealth, fetchPersonalityProfile } = useZeldaStore();
  const { initVoiceEngine, setVoiceMode } = useVoiceStore();
  const { fetchPending } = useToolsStore();

  useEffect(() => {
    fetchHealth();
    fetchPersonalityProfile();
    initVoiceEngine();
    fetchPending();

    // Activar modo continuo de escucha manos libres automáticamente en Desktop
    setVoiceMode('continuous');
  }, [fetchHealth, fetchPersonalityProfile, initVoiceEngine, fetchPending, setVoiceMode]);

  const handleOpenControlCenter = () => {
    if ((window as any).electronAPI?.openControlCenter) {
      (window as any).electronAPI.openControlCenter();
    } else {
      window.open('/?mode=control-center', '_blank');
    }
  };

  return (
    <div className="w-screen h-screen bg-transparent overflow-hidden flex flex-col justify-end p-2 select-none">
      <DesktopAvatar onOpenControlCenter={handleOpenControlCenter} />

      {/* Modales secundarios integrados */}
      <MemoryModal />
      <ActionConfirmationModal />
    </div>
  );
};
