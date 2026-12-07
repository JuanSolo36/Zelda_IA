import React, { useRef, useEffect } from 'react';
import { Bot, User, Sparkles, AlertCircle, Zap } from 'lucide-react';
import { useChatStore } from '../../stores/useChatStore';
import { EMOTION_META } from '../../types/emotion';

export const MessageList: React.FC = () => {
  const { messages, isThinking } = useChatStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isThinking]);

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.map((msg) => {
        const isZelda = msg.sender === 'zelda';
        const emotionMeta = msg.emotion ? EMOTION_META[msg.emotion.primary] : null;

        return (
          <div
            key={msg.id}
            className={`flex items-start gap-3 ${isZelda ? 'justify-start' : 'justify-end'}`}
          >
            {/* Zelda Avatar Icon */}
            {isZelda && (
              <div
                className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5 shadow-sm ${
                  msg.isError
                    ? 'bg-rose-500/20 border border-rose-500/40 text-rose-400'
                    : 'bg-emerald-500/20 border border-emerald-500/30 text-emerald-400'
                }`}
              >
                {msg.isError ? <AlertCircle className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>
            )}

            {/* Message Bubble */}
            <div className={`flex flex-col max-w-[80%] ${isZelda ? 'items-start' : 'items-end'}`}>
              <div className="flex items-center gap-2 mb-1 px-1">
                <span className="text-[11px] font-semibold text-slate-400">
                  {isZelda ? 'Zelda' : 'Tú'}
                </span>
                {emotionMeta && !msg.isError && (
                  <span className="text-[10px] px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700/60 flex items-center gap-0.5">
                    <span>{emotionMeta.emoji}</span>
                    <span className="text-[10px]">{emotionMeta.label}</span>
                  </span>
                )}
                {msg.latencyMs && (
                  <span className="text-[10px] text-emerald-400/80 font-mono flex items-center gap-0.5">
                    <Zap className="w-2.5 h-2.5" />
                    <span>{Math.round(msg.latencyMs)}ms</span>
                  </span>
                )}
                <span className="text-[10px] text-slate-500">{msg.timestamp}</span>
              </div>

              <div
                className={`p-3.5 rounded-2xl text-sm leading-relaxed ${
                  msg.isError
                    ? 'bg-rose-950/40 border border-rose-800/60 text-rose-200 rounded-tl-sm'
                    : isZelda
                    ? 'bg-slate-800/90 text-slate-100 border border-slate-700/60 rounded-tl-sm shadow-sm'
                    : 'bg-emerald-600 text-white rounded-tr-sm shadow-md shadow-emerald-900/30'
                }`}
              >
                {msg.text}
              </div>
            </div>

            {/* User Avatar Icon */}
            {!isZelda && (
              <div className="w-8 h-8 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-4 h-4 text-slate-300" />
              </div>
            )}
          </div>
        );
      })}

      {/* Thinking Indicator */}
      {isThinking && (
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center shrink-0">
            <Sparkles className="w-4 h-4 text-emerald-400 animate-spin" />
          </div>
          <div className="p-3.5 rounded-2xl bg-slate-800/90 border border-slate-700/60 rounded-tl-sm flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs text-slate-300 font-medium">Zelda está pensando...</span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
};
