import { create } from 'zustand';
import { ChatMessage } from '../types/chat';
import { sendChatMessage } from '../services/api';
import { useZeldaStore } from './useZeldaStore';

interface ChatState {
  messages: ChatMessage[];
  inputText: string;
  isThinking: boolean;
  isRecordingVoice: boolean;
  sessionId: string;

  setInputText: (text: string) => void;
  setIsThinking: (thinking: boolean) => void;
  setIsRecordingVoice: (recording: boolean) => void;
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  sendMessage: (text: string) => Promise<void>;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [
    {
      id: 'welcome-1',
      sender: 'zelda',
      text: '¡Hola! Soy Zelda, tu asistente de escritorio. Estoy lista para conversar, ayudarte con tus proyectos o ejecutar tareas por ti.',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      emotion: {
        primary: 'curious',
        intensity: 0.9,
      },
      avatar: {
        expression: 'curious_tilt',
        gesture: 'wave',
        isTalking: false,
        isBlinking: false,
      },
    },
  ],
  inputText: '',
  isThinking: false,
  isRecordingVoice: false,
  sessionId: `session-${Date.now().toString(36)}`,

  setInputText: (text) => set({ inputText: text }),
  setIsThinking: (thinking) => set({ isThinking: thinking }),
  setIsRecordingVoice: (recording) => set({ isRecordingVoice: recording }),

  addMessage: (msg) =>
    set((state) => ({
      messages: [
        ...state.messages,
        {
          ...msg,
          id: `msg-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ],
    })),

  sendMessage: async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || get().isThinking) return;

    // 1. Agregar mensaje del usuario
    get().addMessage({
      sender: 'user',
      text: trimmed,
    });
    set({ inputText: '', isThinking: true });

    try {
      // 2. Obtener personalidad actual de Zelda
      const currentPersonality = useZeldaStore.getState().personality;
      const sessionId = get().sessionId;

      // 3. Llamar a la API real de FastAPI y Ollama (con síntesis TTS integrada)
      const response = await sendChatMessage(trimmed, sessionId, currentPersonality);

      if (response.success && response.data) {
        const responseData = response.data;

        // Actualizar estado emocional y de avatar en ZeldaStore
        useZeldaStore.getState().setEmotion({
          primary: responseData.emotion?.primary || 'neutral',
          intensity: responseData.emotion?.intensity || 0.8,
        });
        useZeldaStore.getState().setAvatarExpression(responseData.avatar?.expression || 'smile');
        useZeldaStore.getState().setAvatarGesture(responseData.avatar?.gesture || 'idle');

        // Agregar mensaje de respuesta real
        get().addMessage({
          sender: 'zelda',
          text: responseData.response,
          emotion: {
            primary: responseData.emotion?.primary || 'neutral',
            intensity: responseData.emotion?.intensity || 0.8,
          },
          avatar: {
            expression: responseData.avatar?.expression || 'smile',
            gesture: responseData.avatar?.gesture || 'idle',
            isTalking: false,
            isBlinking: false,
          },
          latencyMs: response.latency_ms,
        });

        // 4. Reproducir audio TTS y activar Lip-Sync si la voz está habilitada
        try {
          const { useVoiceStore } = await import('./useVoiceStore');
          const isVoiceEnabled = useVoiceStore.getState().isVoiceAudioEnabled;
          if (isVoiceEnabled) {
            if (response.audio_base64) {
              await useVoiceStore.getState().playAudioResponse(
                response.audio_base64,
                response.amplitude_data || [],
                response.duration_seconds || 0
              );
            } else {
              await useVoiceStore.getState().speakText(responseData.response);
            }
          }
        } catch (voiceErr) {
          console.warn('[ZELDA][VOICE] No se pudo reproducir audio para la respuesta:', voiceErr);
        }

        // 5. Si la respuesta incluye una solicitud de herramienta pendiente, abrir modal de confirmación
        if (response.pending_tool_request) {
          try {
            const { useToolsStore } = await import('./useToolsStore');
            useToolsStore.getState().setActiveConfirmation(response.pending_tool_request);
            useToolsStore.getState().fetchPending();
          } catch (e) {
            console.error('Error al abrir modal de confirmación de herramienta:', e);
          }
        }

        // 6. Si la respuesta incluye una tarea compuesta del Agente, sincronizarla
        if (response.active_agent_task) {
          try {
            const { useAgentStore } = await import('./useAgentStore');
            useAgentStore.getState().setActiveTask(response.active_agent_task);
          } catch (e) {
            console.error('Error al sincronizar tarea del agente:', e);
          }
        }
      } else {
        // Respuesta con advertencia o fallback
        get().addMessage({
          sender: 'zelda',
          text: response.data?.response || `Error: ${response.error || 'No se pudo generar respuesta.'}`,
          isError: true,
          latencyMs: response.latency_ms,
        });
      }
    } catch (err: any) {
      const errorMessage =
        err.response?.data?.error ||
        err.message ||
        'Error de conexión con el backend de Zelda o el servidor Ollama.';

      get().addMessage({
        sender: 'zelda',
        text: `⚠️ No pude comunicarme con mi motor de IA: ${errorMessage}`,
        isError: true,
      });

      useZeldaStore.getState().setEmotion({
        primary: 'sad',
        intensity: 0.7,
      });
      useZeldaStore.getState().setAvatarExpression('worried');
    } finally {
      set({ isThinking: false });
    }
  },

  clearMessages: () => set({ messages: [] }),
}));
