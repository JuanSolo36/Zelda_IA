import { create } from 'zustand';
import { VoiceState, VoiceMode, VoiceEvent } from '../types/voice';
import { audioRecorder } from '../services/audioRecorder';
import { audioPlayer } from '../services/audioPlayer';
import { VADDetector, VADConfig, DEFAULT_VAD_CONFIG } from '../services/vadDetector';
import { sendVoiceChatMessage, synthesizeText, getVoiceStatus } from '../services/api';
import { useChatStore } from './useChatStore';
import { useZeldaStore } from './useZeldaStore';

interface VoiceDiagnostics {
  sttStatus: 'READY' | 'ERROR' | 'CHECKING';
  ttsStatus: 'READY' | 'ERROR' | 'CHECKING';
  audioPlayerStatus: 'READY' | 'ERROR';
  vadStatus: 'READY' | 'INACTIVE' | 'ERROR';
}

interface VoiceStoreState {
  voiceState: VoiceState;
  voiceMode: VoiceMode;
  isVoiceAudioEnabled: boolean; // 🔊 Voz Zelda: ON / OFF
  currentAmplitude: number;
  currentRms: number;
  voiceError: string | null;
  vadConfig: VADConfig;
  diagnostics: VoiceDiagnostics;

  // Acciones de ciclo de vida y configuración
  initVoiceEngine: () => Promise<void>;
  setVoiceMode: (mode: VoiceMode) => Promise<void>;
  setVoiceAudioEnabled: (enabled: boolean) => void;
  toggleVoiceAudio: () => void;
  updateVadConfig: (config: Partial<VADConfig>) => void;

  // Métodos Push-to-Talk y grabación
  startListening: () => Promise<void>;
  stopListeningAndProcess: () => Promise<void>;
  cancelListening: () => void;

  // Reproducción y control de voz
  playAudioResponse: (base64Audio: string, amplitudeData?: number[], durationSeconds?: number) => Promise<void>;
  speakText: (text: string) => Promise<void>;
  stopSpeaking: () => void;
  clearError: () => void;
  checkDiagnostics: () => Promise<void>;
}

let vadInstance: VADDetector | null = null;
let sharedStream: MediaStream | null = null;
let cooldownTimer: number | null = null;
let isProcessingTurn = false;
let currentTurnCount = 0;

/**
 * Obtiene o refresca el MediaStream del micrófono asegurando que tenga tracks activos ('live').
 */
async function getValidMicrophoneStream(forceRefresh = false): Promise<MediaStream> {
  if (
    !forceRefresh &&
    sharedStream &&
    sharedStream.getAudioTracks().some((t) => t.readyState === 'live' && t.enabled)
  ) {
    return sharedStream;
  }

  console.log('[ZELDA][VOICE] Solicitando nuevo MediaStream (getUserMedia)...');
  
  // Limpiar stream anterior si existía
  if (sharedStream) {
    try {
      sharedStream.getTracks().forEach((t) => t.stop());
    } catch (e) {
      // ignore
    }
    sharedStream = null;
  }

  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
      sampleRate: 16000,
    },
  });

  sharedStream = stream;
  const liveCount = stream.getAudioTracks().filter((t) => t.readyState === 'live').length;
  console.log(`[ZELDA][VOICE] microphone ready | tracks=${liveCount}`);
  return stream;
}

export const useVoiceStore = create<VoiceStoreState>((set, get) => {
  // Configurar listener de eventos del reproductor de audio para alimentar el avatar
  audioPlayer.setEventListener((event: VoiceEvent) => {
    if (event.type === 'voice_started') {
      console.log('[ZELDA][VOICE] transitioning to SPEAKING');
      set({ voiceState: 'SPEAKING' });
      useZeldaStore.getState().setAvatarTalking(true);
      if (vadInstance) {
        vadInstance.setMuted(true);
      }
    } else if (event.type === 'voice_amplitude') {
      set({ currentAmplitude: event.value || 0 });
    } else if (event.type === 'voice_finished') {
      useZeldaStore.getState().setAvatarTalking(false);
      set({ currentAmplitude: 0 });

      // Iniciar COOLDOWN para evitar autoescucha (anti-eco)
      console.log('[ZELDA][VOICE] entering COOLDOWN (750ms)...');
      set({ voiceState: 'COOLDOWN' });

      if (cooldownTimer) {
        clearTimeout(cooldownTimer);
      }

      cooldownTimer = window.setTimeout(async () => {
        cooldownTimer = null;
        isProcessingTurn = false;
        console.log('[ZELDA][VOICE] leaving COOLDOWN');

        const currentMode = get().voiceMode;
        if (currentMode === 'continuous') {
          try {
            // Asegurar que el stream siga vivo para el siguiente turno
            const stream = await getValidMicrophoneStream();
            if (vadInstance) {
              if (!vadInstance.isStreamLive()) {
                await vadInstance.start(stream);
              }
              vadInstance.setMuted(false);
            }
            console.log('[ZELDA][VOICE] transitioning to LISTENING');
            set({ voiceState: 'LISTENING' });
          } catch (err) {
            console.error('[ZELDA][VOICE][ERROR] Fallo al reanudar escucha en COOLDOWN:', err);
            set({ voiceState: 'IDLE' });
          }
        } else {
          set({ voiceState: 'IDLE' });
        }
      }, 750); // 750ms de cooldown anti-eco
    }
  });

  const handleSpeechStart = async () => {
    const { voiceState, voiceMode } = get();
    // REGLA ESTRICTA: El VAD solo puede iniciar grabación si está en LISTENING, en modo continuo y sin procesar turno
    if (voiceState !== 'LISTENING' || voiceMode !== 'continuous' || isProcessingTurn) {
      return;
    }

    currentTurnCount++;
    console.log(`[ZELDA][TURN] turn_id=${currentTurnCount} speech detected -> transitioning to RECORDING`);
    set({ voiceState: 'RECORDING', voiceError: null });

    try {
      const stream = await getValidMicrophoneStream();
      await audioRecorder.start(stream);
    } catch (err: any) {
      console.error('[ZELDA][VOICE][ERROR] Error al iniciar grabación en handleSpeechStart:', err);

      // Auto-recuperación: Si el MediaRecorder o stream falló, forzar stream fresco e intentar de nuevo
      try {
        console.log('[ZELDA][VOICE] Intentando auto-recuperación de MediaStream y MediaRecorder...');
        const freshStream = await getValidMicrophoneStream(true);
        if (vadInstance) {
          await vadInstance.start(freshStream);
        }
        await audioRecorder.start(freshStream);
        console.log('[ZELDA][VOICE] Auto-recuperación exitosa.');
      } catch (retryErr: any) {
        console.error('[ZELDA][VOICE][ERROR] Auto-recuperación fallida:', retryErr);
        set({ voiceState: 'LISTENING', voiceError: retryErr.message });
      }
    }
  };

  const handleSpeechEnd = async () => {
    const { voiceState, voiceMode, isVoiceAudioEnabled } = get();
    if (voiceState !== 'RECORDING' || isProcessingTurn) {
      return;
    }

    isProcessingTurn = true;
    console.log(`[ZELDA][TURN] turn_id=${currentTurnCount} silence detected -> transitioning to TRANSCRIBING`);
    set({ voiceState: 'TRANSCRIBING' });

    try {
      const audioBlob = await audioRecorder.stop();
      console.log(`[ZELDA][RECORDER] blob ready type=${audioBlob.type} size=${audioBlob.size} bytes`);

      if (audioBlob.size < 600) {
        console.log('[ZELDA][VOICE] Audio demasiado corto o vacío, regresando a LISTENING.');
        isProcessingTurn = false;
        set({ voiceState: voiceMode === 'continuous' ? 'LISTENING' : 'IDLE' });
        if (vadInstance) vadInstance.setMuted(false);
        return;
      }

      console.log(`[ZELDA][TURN] turn_id=${currentTurnCount} transitioning to THINKING`);
      set({ voiceState: 'THINKING' });
      if (vadInstance) {
        vadInstance.setMuted(true);
      }

      // Enviar audio completo al backend
      const response = await sendVoiceChatMessage(audioBlob, 'default', 'es');

      if (response && response.success) {
        const { user_text, assistant_data, audio_base64, amplitude_data, duration_seconds, latency_ms } = response;

        // Si el backend descartó el audio por silencio o vacío total, no ensuciar el chat
        if (!user_text && !assistant_data.response) {
          console.log('[ZELDA][VOICE] Turno descartado por silencio/vacío.');
          isProcessingTurn = false;
          set({ voiceState: voiceMode === 'continuous' ? 'LISTENING' : 'IDLE' });
          if (vadInstance) vadInstance.setMuted(false);
          return;
        }

        // 1. Registrar turnos en ChatStore
        if (user_text && user_text.trim()) {
          useChatStore.getState().addMessage({
            sender: 'user',
            text: user_text,
          });
        }

        if (assistant_data.response && assistant_data.response.trim()) {
          useChatStore.getState().addMessage({
            sender: 'zelda',
            text: assistant_data.response,
            emotion: {
              primary: assistant_data.emotion?.primary || 'neutral',
              intensity: assistant_data.emotion?.intensity || 0.8,
            },
            avatar: {
              expression: assistant_data.avatar?.expression || 'smile',
              gesture: assistant_data.avatar?.gesture || 'idle',
              isTalking: false,
              isBlinking: false,
            },
            latencyMs: latency_ms,
          });
        }

        // 2. Actualizar emoción y gesto en Live2D
        if (assistant_data.emotion) {
          useZeldaStore.getState().setEmotion(assistant_data.emotion);
        }
        if (assistant_data.avatar) {
          useZeldaStore.getState().setAvatarExpression(assistant_data.avatar.expression);
          useZeldaStore.getState().setAvatarGesture(assistant_data.avatar.gesture);
        }

        // 3. Reproducir audio si la voz está habilitada
        if (isVoiceAudioEnabled && audio_base64) {
          await audioPlayer.playBase64Wav(audio_base64, amplitude_data, duration_seconds);
        } else {
          isProcessingTurn = false;
          set({ voiceState: voiceMode === 'continuous' ? 'LISTENING' : 'IDLE' });
          if (vadInstance) vadInstance.setMuted(false);
        }
      } else {
        isProcessingTurn = false;
        set({
          voiceState: voiceMode === 'continuous' ? 'LISTENING' : 'IDLE',
          voiceError: 'No se obtuvo respuesta del motor de voz.',
        });
        if (vadInstance) vadInstance.setMuted(false);
      }
    } catch (err: any) {
      console.error('[ZELDA][VOICE][ERROR] Error en pipeline de voz:', err);
      isProcessingTurn = false;
      set({
        voiceState: voiceMode === 'continuous' ? 'LISTENING' : 'IDLE',
        voiceError: err.response?.data?.detail || err.message || 'Error al procesar el audio.',
      });
      if (vadInstance) vadInstance.setMuted(false);
    }
  };

  return {
    voiceState: 'IDLE',
    voiceMode: 'push_to_talk',
    isVoiceAudioEnabled: true,
    currentAmplitude: 0,
    currentRms: 0,
    voiceError: null,
    vadConfig: DEFAULT_VAD_CONFIG,
    diagnostics: {
      sttStatus: 'CHECKING',
      ttsStatus: 'CHECKING',
      audioPlayerStatus: 'READY',
      vadStatus: 'INACTIVE',
    },

    initVoiceEngine: async () => {
      await get().checkDiagnostics();
    },

    setVoiceAudioEnabled: (enabled: boolean) => {
      set({ isVoiceAudioEnabled: enabled });
      if (!enabled) {
        audioPlayer.stop();
      }
    },

    toggleVoiceAudio: () => {
      const next = !get().isVoiceAudioEnabled;
      get().setVoiceAudioEnabled(next);
    },

    setVoiceMode: async (mode: VoiceMode) => {
      const prevMode = get().voiceMode;
      if (prevMode === mode) return;

      console.log(`[ZELDA][VOICE] Cambiando modo de voz de '${prevMode}' a '${mode}'`);
      set({ voiceMode: mode, voiceError: null });

      if (mode === 'continuous') {
        try {
          const stream = await getValidMicrophoneStream();

          if (!vadInstance) {
            vadInstance = new VADDetector(
              {
                onSpeechStart: handleSpeechStart,
                onSpeechEnd: handleSpeechEnd,
                onVolumeChange: (rms) => set({ currentRms: rms }),
              },
              get().vadConfig
            );
          }

          await vadInstance.start(stream);
          console.log('[ZELDA][VOICE] Modo continuo activo -> transitioning to LISTENING');
          set({
            voiceState: 'LISTENING',
            diagnostics: { ...get().diagnostics, vadStatus: 'READY' },
          });
        } catch (err: any) {
          console.error('[ZELDA][VOICE][ERROR] Error al activar modo continuo:', err);
          set({
            voiceMode: 'push_to_talk',
            voiceState: 'IDLE',
            voiceError: 'No se pudo acceder al micrófono para escucha continua.',
          });
        }
      } else {
        if (vadInstance) {
          vadInstance.stop();
        }
        audioRecorder.cancel();
        isProcessingTurn = false;
        set({
          voiceState: 'IDLE',
          diagnostics: { ...get().diagnostics, vadStatus: 'INACTIVE' },
        });
      }
    },

    updateVadConfig: (newConfig) => {
      const updated = { ...get().vadConfig, ...newConfig };
      set({ vadConfig: updated });
      if (vadInstance) {
        vadInstance.updateConfig(updated);
      }
    },

    startListening: async () => {
      if (get().voiceState === 'SPEAKING') {
        audioPlayer.stop();
      }

      set({ voiceError: null, voiceState: 'RECORDING' });

      try {
        const stream = await getValidMicrophoneStream();
        await audioRecorder.start(stream);
      } catch (err: any) {
        console.error('[ZELDA][VOICE][ERROR] Error al iniciar micrófono Push-to-Talk:', err);
        set({
          voiceError: err.message || 'No se pudo acceder al micrófono.',
          voiceState: 'IDLE',
        });
      }
    },

    stopListeningAndProcess: async () => {
      await handleSpeechEnd();
    },

    cancelListening: () => {
      audioRecorder.cancel();
      isProcessingTurn = false;
      set({ voiceState: get().voiceMode === 'continuous' ? 'LISTENING' : 'IDLE' });
    },

    playAudioResponse: async (base64Audio: string, amplitudeData: number[] = [], durationSeconds: number = 0) => {
      if (!get().isVoiceAudioEnabled || !base64Audio) return;
      set({ voiceState: 'SPEAKING' });
      await audioPlayer.playBase64Wav(base64Audio, amplitudeData, durationSeconds);
    },

    speakText: async (text: string) => {
      if (!get().isVoiceAudioEnabled || !text || !text.trim()) return;

      try {
        set({ voiceState: 'THINKING' });
        if (vadInstance) vadInstance.setMuted(true);

        const res = await synthesizeText(text);
        if (res.success && res.audio_base64) {
          await audioPlayer.playBase64Wav(res.audio_base64, res.amplitude_data, res.duration_seconds);
        } else {
          set({ voiceState: get().voiceMode === 'continuous' ? 'LISTENING' : 'IDLE' });
          if (vadInstance) vadInstance.setMuted(false);
        }
      } catch (err: any) {
        console.error('[ZELDA][TTS][ERROR] Error al sintetizar texto:', err);
        set({
          voiceState: get().voiceMode === 'continuous' ? 'LISTENING' : 'IDLE',
          voiceError: 'Fallo al sintetizar voz.',
        });
        if (vadInstance) vadInstance.setMuted(false);
      }
    },

    stopSpeaking: () => {
      audioPlayer.stop();
      isProcessingTurn = false;
      set({ voiceState: get().voiceMode === 'continuous' ? 'LISTENING' : 'IDLE', currentAmplitude: 0 });
    },

    clearError: () => set({ voiceError: null }),

    checkDiagnostics: async () => {
      try {
        const status = await getVoiceStatus();
        set((state) => ({
          diagnostics: {
            ...state.diagnostics,
            sttStatus: status.stt_enabled ? 'READY' : 'ERROR',
            ttsStatus: status.tts_enabled ? 'READY' : 'ERROR',
          },
        }));
      } catch {
        set((state) => ({
          diagnostics: {
            ...state.diagnostics,
            sttStatus: 'ERROR',
            ttsStatus: 'ERROR',
          },
        }));
      }
    },
  };
});
