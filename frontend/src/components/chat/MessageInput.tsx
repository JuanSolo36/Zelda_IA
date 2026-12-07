import React, { useState, useRef } from 'react';
import { Send, Mic, MicOff, Sparkles, Square, AlertCircle, Radio } from 'lucide-react';
import { useChatStore } from '../../stores/useChatStore';
import { useVoiceStore } from '../../stores/useVoiceStore';
import { VOICE_STATE_META } from '../../types/voice';

export const MessageInput: React.FC = () => {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { isThinking, sendMessage } = useChatStore();
  const {
    voiceState,
    voiceMode,
    currentRms,
    voiceError,
    setVoiceMode,
    startListening,
    stopListeningAndProcess,
    stopSpeaking,
    clearError,
  } = useVoiceStore();

  const handleSend = () => {
    if (!text.trim() || isThinking) return;
    sendMessage(text);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setText(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = `${Math.min(e.target.scrollHeight, 120)}px`;
  };

  const toggleContinuousMode = () => {
    if (voiceMode === 'continuous') {
      setVoiceMode('push_to_talk');
    } else {
      setVoiceMode('continuous');
    }
  };

  const isBusy = isThinking || voiceState === 'TRANSCRIBING' || voiceState === 'THINKING';
  const stateMeta = VOICE_STATE_META[voiceState] || VOICE_STATE_META.IDLE;
  const isContinuous = voiceMode === 'continuous';

  return (
    <div className="p-4 border-t border-slate-800/80 bg-slate-900/60 backdrop-blur-md relative">
      {/* Voice Error Notification */}
      {voiceError && (
        <div className="mb-2 p-2 rounded-lg bg-rose-500/10 border border-rose-500/30 flex items-center justify-between text-xs text-rose-300 animate-fade-in">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{voiceError}</span>
          </div>
          <button
            onClick={clearError}
            className="text-[10px] text-rose-400 hover:text-white px-2 py-0.5"
          >
            ✕
          </button>
        </div>
      )}

      {/* Voice State Banner */}
      {voiceState !== 'IDLE' && (
        <div
          className={`mb-2 px-3 py-1.5 rounded-xl flex items-center justify-between text-xs font-semibold border transition-all duration-200 ${stateMeta.bg} ${stateMeta.color} ${stateMeta.border}`}
        >
          <div className="flex items-center gap-2">
            <span className="animate-pulse">{stateMeta.emoji}</span>
            <span>{stateMeta.label}</span>
            {isContinuous && voiceState === 'LISTENING' && (
              <span className="text-[10px] text-sky-300 font-normal">
                (Habla naturalmente, Zelda detecta el fin de voz)
              </span>
            )}
            {!isContinuous && voiceState === 'RECORDING' && (
              <span className="text-[10px] text-rose-300 font-normal">
                (Suelta el botón para enviar)
              </span>
            )}
          </div>

          {/* VAD Live Volume Meter */}
          {(voiceState === 'LISTENING' || voiceState === 'RECORDING') && (
            <div className="flex items-center gap-1.5 px-2 py-0.5 bg-slate-950/60 rounded-full border border-slate-700">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
              <div className="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-emerald-400 to-rose-400 transition-all duration-75"
                  style={{ width: `${Math.min(100, currentRms * 1200)}%` }}
                />
              </div>
            </div>
          )}

          {voiceState === 'SPEAKING' && (
            <button
              onClick={stopSpeaking}
              className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-500/20 hover:bg-emerald-500/40 text-emerald-200 text-[10px] transition"
              title="Interrumpir a Zelda"
            >
              <Square className="w-3 h-3 fill-current" />
              <span>Interrumpir</span>
            </button>
          )}
        </div>
      )}

      {/* Input Form */}
      <div className="flex items-end gap-2 bg-slate-950/80 border border-slate-800 rounded-2xl p-2 focus-within:border-emerald-500/50 transition-colors shadow-inner">
        {/* Toggle Continuous Mode Button */}
        <button
          type="button"
          onClick={toggleContinuousMode}
          className={`p-2.5 rounded-xl transition-all duration-150 select-none flex items-center justify-center shrink-0 ${
            isContinuous
              ? 'bg-sky-500/20 text-sky-400 border border-sky-500/40 shadow-sm shadow-sky-500/20'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/80'
          }`}
          title={isContinuous ? 'Modo Manos Libres Activo (Clic para cambiar a Push-to-Talk)' : 'Activar Modo Manos Libres (Escucha continua VAD)'}
        >
          {isContinuous ? <Radio className="w-4 h-4 animate-pulse" /> : <MicOff className="w-4 h-4" />}
        </button>

        {/* Push-To-Talk Button (Only active when not in continuous mode) */}
        {!isContinuous && (
          <button
            type="button"
            onMouseDown={startListening}
            onMouseUp={stopListeningAndProcess}
            onTouchStart={startListening}
            onTouchEnd={stopListeningAndProcess}
            disabled={isBusy}
            className={`p-2.5 rounded-xl transition-all duration-150 select-none flex items-center justify-center shrink-0 ${
              voiceState === 'RECORDING'
                ? 'bg-red-500 text-white shadow-lg shadow-red-500/40 scale-105 animate-pulse'
                : voiceState === 'SPEAKING'
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                : 'text-slate-400 hover:text-emerald-400 hover:bg-slate-800/80 active:scale-95'
            }`}
            title="Mantén presionado para hablar (Push-to-Talk)"
          >
            <Mic className={`w-4 h-4 ${voiceState === 'RECORDING' ? 'animate-bounce' : ''}`} />
          </button>
        )}

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={text}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder={
            isContinuous
              ? 'Escucha activa por voz habilitada... o escribe un mensaje'
              : voiceState === 'RECORDING'
              ? 'Grabando tu voz...'
              : 'Escribe un mensaje o habla con Zelda...'
          }
          disabled={voiceState === 'RECORDING'}
          rows={1}
          className="flex-1 bg-transparent border-0 resize-none outline-none text-xs text-slate-100 placeholder-slate-500 max-h-32 py-2 px-1 focus:ring-0 leading-relaxed"
        />

        {/* Send Button */}
        <button
          type="button"
          onClick={handleSend}
          disabled={!text.trim() || isBusy}
          className={`p-2.5 rounded-xl transition-all shrink-0 ${
            text.trim() && !isBusy
              ? 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 shadow-md shadow-emerald-500/20 scale-100'
              : 'text-slate-600 bg-slate-900 cursor-not-allowed opacity-50'
          }`}
          title="Enviar mensaje (Enter)"
        >
          {isBusy ? (
            <Sparkles className="w-4 h-4 animate-spin text-emerald-400" />
          ) : (
            <Send className="w-4 h-4" />
          )}
        </button>
      </div>
    </div>
  );
};
