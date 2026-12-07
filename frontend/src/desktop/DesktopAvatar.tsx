import React, { useState } from 'react';
import { GripHorizontal, MessageCircle, X, Volume2 } from 'lucide-react';
import { Live2DAvatar } from '../components/avatar/Live2DAvatar';
import { DesktopContextMenu } from './DesktopContextMenu';
import { useVoiceStore } from '../stores/useVoiceStore';
import { useChatStore } from '../stores/useChatStore';
import { VOICE_STATE_META } from '../types/voice';

import { desktopAvatarController } from './DesktopAvatarController';

interface DesktopAvatarProps {
  onOpenControlCenter: () => void;
}

export const DesktopAvatar: React.FC<DesktopAvatarProps> = ({ onOpenControlCenter }) => {
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number } | null>(null);
  const [isQuickChatOpen, setIsQuickChatOpen] = useState(false);
  const [quickInput, setQuickInput] = useState('');

  const { voiceState } = useVoiceStore();
  const { messages, sendMessage, isThinking } = useChatStore();

  const stateMeta = VOICE_STATE_META[voiceState] || VOICE_STATE_META.IDLE;
  const lastZeldaMessage = messages.filter((m) => m.sender === 'zelda').slice(-1)[0];

  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    setContextMenu({ x: e.clientX, y: e.clientY });
  };

  const handleSendQuickChat = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickInput.trim() || isThinking) return;
    sendMessage(quickInput.trim());
    setQuickInput('');
  };

  const dragStyle: React.CSSProperties = {
    WebkitAppRegion: 'drag',
  } as any;

  return (
    <div
      className="relative w-full h-full flex flex-col justify-end select-none overflow-visible group"
      onContextMenu={handleContextMenu}
    >
      {/* Drag Handle Bar on Top */}
      <div
        className="absolute top-2 left-1/2 -translate-x-1/2 flex items-center gap-1.5 px-3 py-1 bg-slate-900/80 hover:bg-slate-900 border border-slate-700/60 rounded-full shadow-lg backdrop-blur-md cursor-grab active:cursor-grabbing z-30 transition opacity-60 hover:opacity-100"
        style={dragStyle}
        title="Arrastra para mover a Zelda"
      >
        <GripHorizontal className="w-3.5 h-3.5 text-slate-400" />
        <span className="text-[10px] font-bold text-slate-300">Zelda</span>
        <div className={`w-1.5 h-1.5 rounded-full ${voiceState === 'LISTENING' ? 'bg-sky-400 animate-ping' : voiceState === 'RECORDING' ? 'bg-rose-500 animate-pulse' : 'bg-emerald-400'}`} />
      </div>

      {/* Floating Subtitle / Last Message Bubble */}
      {lastZeldaMessage && (voiceState === 'SPEAKING' || isThinking) && (
        <div className="absolute top-12 left-4 right-4 bg-slate-950/90 border border-purple-500/40 rounded-2xl p-3 shadow-2xl backdrop-blur-xl z-30 animate-fade-in pointer-events-auto">
          <div className="flex items-center gap-1.5 text-[10px] text-purple-300 font-semibold mb-1">
            <Volume2 className="w-3 h-3 text-purple-400 animate-bounce" />
            <span>Zelda:</span>
          </div>
          <p className="text-xs text-slate-100 leading-snug line-clamp-3">
            {lastZeldaMessage.text}
          </p>
        </div>
      )}

      {/* Main Avatar Display (Transparent Canvas) */}
      <div
        className="relative w-full flex-1 flex items-end justify-center pointer-events-auto cursor-pointer"
        onClick={() => desktopAvatarController.handleAvatarClick()}
        title="Click para interactuar / despertar"
      >
        <Live2DAvatar />
      </div>

      {/* Quick Chat Overlay Drawer */}
      {isQuickChatOpen && (
        <div className="absolute bottom-16 left-2 right-2 bg-slate-900/95 border border-slate-700 rounded-2xl p-3 shadow-2xl backdrop-blur-xl z-40 space-y-2 animate-fade-in pointer-events-auto">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-200">Chat Rápido</span>
            <button
              onClick={() => setIsQuickChatOpen(false)}
              className="p-1 text-slate-400 hover:text-slate-200"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
          <form onSubmit={handleSendQuickChat} className="flex gap-1.5">
            <input
              type="text"
              value={quickInput}
              onChange={(e) => setQuickInput(e.target.value)}
              placeholder="Escribe a Zelda..."
              className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-2.5 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500"
              autoFocus
            />
            <button
              type="submit"
              disabled={isThinking || !quickInput.trim()}
              className="px-3 py-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold disabled:opacity-50"
            >
              Enviar
            </button>
          </form>
        </div>
      )}

      {/* Bottom Floating Control Bar */}
      <div className="absolute bottom-2 left-1/2 -translate-x-1/2 flex items-center gap-2 px-3 py-1 bg-slate-950/80 border border-slate-800 rounded-2xl shadow-xl backdrop-blur-md z-30 opacity-70 group-hover:opacity-100 transition pointer-events-auto">
        {/* State Badge */}
        <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${stateMeta.bg} ${stateMeta.color}`}>
          {stateMeta.emoji} {stateMeta.label}
        </span>

        {/* Quick Chat Button */}
        <button
          onClick={() => setIsQuickChatOpen(!isQuickChatOpen)}
          className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          title="Abrir Chat Rápido"
        >
          <MessageCircle className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Desktop Context Menu (Right-Click) */}
      {contextMenu && (
        <DesktopContextMenu
          x={contextMenu.x}
          y={contextMenu.y}
          onClose={() => setContextMenu(null)}
          onOpenChat={() => setIsQuickChatOpen(true)}
          onOpenControlCenter={onOpenControlCenter}
        />
      )}
    </div>
  );
};
