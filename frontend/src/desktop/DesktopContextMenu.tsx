import React from 'react';
import {
  MessageSquare,
  Radio,
  Volume2,
  VolumeX,
  Brain,
  Sliders,
  Minimize2,
  X,
  Check
} from 'lucide-react';
import { useVoiceStore } from '../stores/useVoiceStore';
import { useMemoryStore } from '../stores/useMemoryStore';

interface DesktopContextMenuProps {
  x: number;
  y: number;
  onClose: () => void;
  onOpenChat: () => void;
  onOpenControlCenter: () => void;
}

export const DesktopContextMenu: React.FC<DesktopContextMenuProps> = ({
  x,
  y,
  onClose,
  onOpenChat,
  onOpenControlCenter,
}) => {
  const {
    voiceMode,
    setVoiceMode,
    isVoiceAudioEnabled,
    toggleVoiceAudio,
    diagnostics
  } = useVoiceStore();
  const { setMemoryModalOpen } = useMemoryStore();

  const isContinuous = voiceMode === 'continuous';

  const handleToggleListening = () => {
    setVoiceMode(isContinuous ? 'push_to_talk' : 'continuous');
    onClose();
  };

  const handleToggleVoice = () => {
    toggleVoiceAudio();
    onClose();
  };

  const handleOpenMemory = () => {
    setMemoryModalOpen(true);
    onClose();
  };

  const handleMinimize = () => {
    if ((window as any).electronAPI?.minimize) {
      (window as any).electronAPI.minimize();
    }
    onClose();
  };

  const handleClose = () => {
    if ((window as any).electronAPI?.close) {
      (window as any).electronAPI.close();
    } else {
      window.close();
    }
  };

  // Ajustar posición para que no se desborde de la pantalla
  const menuStyle: React.CSSProperties = {
    top: `${Math.max(10, Math.min(window.innerHeight - 340, y))}px`,
    left: `${Math.max(10, Math.min(window.innerWidth - 230, x))}px`,
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-transparent select-none"
      onClick={onClose}
      onContextMenu={(e) => {
        e.preventDefault();
        onClose();
      }}
    >
      <div
        style={menuStyle}
        className="absolute w-60 bg-slate-900/95 border border-slate-700/80 rounded-2xl p-1.5 shadow-2xl backdrop-blur-xl text-xs text-slate-200 animate-fade-in space-y-1 pointer-events-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-3 py-2 border-b border-slate-800 flex items-center justify-between">
          <span className="font-bold text-slate-100 flex items-center gap-1.5">
            <span>🧝</span> Zelda Desktop
          </span>
          <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 font-mono">
            {diagnostics.sttStatus === 'READY' ? 'Online' : 'Voz Ready'}
          </span>
        </div>

        {/* Action Items */}
        <button
          onClick={() => {
            onOpenChat();
            onClose();
          }}
          className="w-full px-3 py-2 rounded-xl flex items-center gap-2.5 hover:bg-slate-800 text-left transition"
        >
          <MessageSquare className="w-4 h-4 text-sky-400" />
          <span>Abrir Conversación</span>
        </button>

        <button
          onClick={handleToggleListening}
          className="w-full px-3 py-2 rounded-xl flex items-center justify-between hover:bg-slate-800 text-left transition"
        >
          <div className="flex items-center gap-2.5">
            <Radio className={`w-4 h-4 ${isContinuous ? 'text-emerald-400 animate-pulse' : 'text-slate-400'}`} />
            <span>Escucha Continua (VAD)</span>
          </div>
          {isContinuous && <Check className="w-3.5 h-3.5 text-emerald-400" />}
        </button>

        <button
          onClick={handleToggleVoice}
          className="w-full px-3 py-2 rounded-xl flex items-center justify-between hover:bg-slate-800 text-left transition"
        >
          <div className="flex items-center gap-2.5">
            {isVoiceAudioEnabled ? (
              <Volume2 className="w-4 h-4 text-emerald-400" />
            ) : (
              <VolumeX className="w-4 h-4 text-slate-400" />
            )}
            <span>Voz Zelda (TTS)</span>
          </div>
          {isVoiceAudioEnabled && <Check className="w-3.5 h-3.5 text-emerald-400" />}
        </button>

        <button
          onClick={handleOpenMemory}
          className="w-full px-3 py-2 rounded-xl flex items-center gap-2.5 hover:bg-slate-800 text-left transition"
        >
          <Brain className="w-4 h-4 text-purple-400" />
          <span>Memoria Adaptativa</span>
        </button>

        <div className="h-px bg-slate-800 my-1" />

        <button
          onClick={() => {
            onOpenControlCenter();
            onClose();
          }}
          className="w-full px-3 py-2 rounded-xl flex items-center gap-2.5 hover:bg-slate-800 text-left transition"
        >
          <Sliders className="w-4 h-4 text-amber-400" />
          <span>Zelda Control Center</span>
        </button>

        <button
          onClick={handleMinimize}
          className="w-full px-3 py-1.5 rounded-xl flex items-center gap-2.5 hover:bg-slate-800 text-left transition text-slate-400 hover:text-slate-200"
        >
          <Minimize2 className="w-4 h-4" />
          <span>Minimizar a Bandeja</span>
        </button>

        <button
          onClick={handleClose}
          className="w-full px-3 py-1.5 rounded-xl flex items-center gap-2.5 hover:bg-rose-500/20 text-rose-300 text-left transition"
        >
          <X className="w-4 h-4 text-rose-400" />
          <span>Cerrar Zelda</span>
        </button>
      </div>
    </div>
  );
};
