import React from 'react';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { MessageSquare } from 'lucide-react';

export const ChatContainer: React.FC = () => {
  return (
    <div className="flex flex-col h-full bg-slate-900/40 border-l border-slate-800/80 backdrop-blur-sm">
      {/* Chat Sub-Header */}
      <div className="h-11 px-4 border-b border-slate-800/60 bg-slate-950/40 flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-semibold text-slate-300">
          <MessageSquare className="w-3.5 h-3.5 text-emerald-400" />
          <span>Conversación</span>
        </div>
        <span className="text-[11px] text-slate-500 font-mono">Modo Interactivo</span>
      </div>

      {/* Message List */}
      <MessageList />

      {/* Message Input */}
      <MessageInput />
    </div>
  );
};
