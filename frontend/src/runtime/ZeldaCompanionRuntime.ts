import {
  CompanionDecision,
  DesktopActivity,
  StimulusType,
  ZeldaRuntimeState,
} from './types';
import { behaviorEngine } from '../avatar/BehaviorEngine';
import { avatarController } from '../avatar/AvatarController';
import { audioPlayer } from '../services/audioPlayer';

export class ZeldaCompanionRuntime {
  private static instance: ZeldaCompanionRuntime | null = null;

  private state: ZeldaRuntimeState = {
    mood: 0.75,
    energy: 0.8,
    attention: 0.85,
    curiosity: 0.8,
    playfulness: 0.7,
    presence: 'IDLE',
    currentActivity: 'general',
    lastInteraction: Date.now(),
    lastSpokenAt: Date.now(),
    shouldSpeak: false,
    currentEmotion: 'happy',
    currentGesture: 'idle',
    currentExpression: 'smile',
  };

  private continuationPollingActive = false;
  private isCheckingContinuation = false;

  public static getInstance(): ZeldaCompanionRuntime {
    if (!ZeldaCompanionRuntime.instance) {
      ZeldaCompanionRuntime.instance = new ZeldaCompanionRuntime();
    }
    return ZeldaCompanionRuntime.instance;
  }

  constructor() {
    this.syncWithBehaviorEngine();
    this.startMomentumContinuationMonitor();
  }

  private syncWithBehaviorEngine(): void {
    setInterval(() => {
      const bState = behaviorEngine.getInternalState();
      this.state.presence = behaviorEngine.getState();
      this.state.mood = bState.mood;
      this.state.energy = bState.energy;
      this.state.curiosity = bState.curiosity;
      this.state.attention = bState.attention;
    }, 1000);
  }

  private startMomentumContinuationMonitor(): void {
    if (this.continuationPollingActive) return;
    this.continuationPollingActive = true;

    setInterval(async () => {
      if (this.isCheckingContinuation) return;

      const now = Date.now();
      const elapsedSinceSpoken = (now - this.state.lastSpokenAt) / 1000.0;
      const elapsedSinceInteraction = (now - this.state.lastInteraction) / 1000.0;

      // Evaluar continuación únicamente en la ventana de silencio fértil (6s a 20s)
      if (elapsedSinceSpoken >= 6.0 && elapsedSinceSpoken <= 20.0 && elapsedSinceInteraction >= 6.0) {
        if (this.state.presence === 'ATTENTIVE' || this.state.presence === 'IDLE' || this.state.presence === 'THINKING') {
          await this.checkAndTriggerContinuation(elapsedSinceSpoken);
        }
      }
    }, 3000);
  }

  async checkAndTriggerContinuation(elapsedSeconds: number): Promise<void> {
    try {
      this.isCheckingContinuation = true;
      const res = await fetch('http://127.0.0.1:8000/chat/evaluate-continuation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: 'default',
          elapsed_silence_seconds: elapsedSeconds,
          enable_voice: true,
        }),
      });

      if (!res.ok) return;
      const data = await res.json();

      if (data.should_continue && data.data?.response) {
        console.log('[ZELDA][MOMENTUM] Recibida continuación espontánea:', data.data.response);
        this.state.lastSpokenAt = Date.now();

        const decision: CompanionDecision = {
          speak: true,
          text: data.data.response,
          emotion: data.data.emotion?.primary,
          intensity: data.data.emotion?.intensity || 0.8,
          expression: data.data.avatar?.expression || 'smile',
          gesture: data.data.avatar?.gesture || 'haoqi',
          tts: !!data.audio_base64,
          reason: 'conversation_continuation',
        };

        this.applyDecision(decision);

        if (data.audio_base64) {
          behaviorEngine.onZeldaSpeechStart();
          await audioPlayer.playBase64Wav(
            data.audio_base64,
            data.amplitude_data || [],
            data.duration_seconds || 0
          );
          behaviorEngine.onZeldaSpeechEnd();
        }
      }
    } catch (e) {
      // Backend offline o sin momentum
    } finally {
      this.isCheckingContinuation = false;
    }
  }

  getRuntimeState(): ZeldaRuntimeState {
    return { ...this.state };
  }

  // Procesa un estímulo y produce una decisión deliberada
  evaluateStimulus(type: StimulusType, payload?: any): CompanionDecision {
    const now = Date.now();
    this.state.lastInteraction = now;
    behaviorEngine.recordInteraction();

    switch (type) {
      case 'USER_MESSAGE': {
        const text = (payload?.text || '').trim().toLowerCase();

        // 1. Detección rápida de risas no verbales
        if (/^(ja|je|ji|xd|lol|😂|🤣)+[.!?,]?$/.test(text) || text === 'jajaja') {
          const decision: CompanionDecision = {
            speak: false,
            emoji: '😂',
            emotion: 'amused',
            intensity: 0.85,
            expression: 'big_smile',
            gesture: 'zhentou',
            tts: false,
            reason: 'non_verbal',
          };
          this.applyDecision(decision);
          return decision;
        }

        // 2. Detección de suspiro / frustración no verbal
        if (['dios...', 'dios', 'uf', 'uff', 'vaya'].includes(text)) {
          const decision: CompanionDecision = {
            speak: false,
            emoji: '😅',
            emotion: 'empathetic',
            intensity: 0.7,
            expression: 'smile',
            gesture: 'haoqi',
            tts: false,
            reason: 'non_verbal',
          };
          this.applyDecision(decision);
          return decision;
        }

        // 3. Estímulo conversacional completo
        return {
          speak: true,
          tts: true,
          reason: 'conversation',
        };
      }

      case 'APP_CONTEXT_CHANGED': {
        const appName = (payload?.appName || '').toLowerCase();
        let activity: DesktopActivity = 'general';

        if (appName.includes('code') || appName.includes('cursor') || appName.includes('terminal')) {
          activity = 'coding';
          behaviorEngine.transitionTo('WATCHING');
        } else if (appName.includes('spotify') || appName.includes('vlc')) {
          activity = 'media';
          behaviorEngine.transitionTo('PLAYFUL');
        }

        this.state.currentActivity = activity;

        const decision: CompanionDecision = {
          speak: false,
          tts: false,
          reason: 'presence',
          expression: activity === 'coding' ? 'smile' : 'big_smile',
          gesture: activity === 'coding' ? 'haoqi' : 'Idle',
        };
        this.applyDecision(decision);
        return decision;
      }

      case 'VOICE_SPEECH_START': {
        behaviorEngine.onUserSpeechStart();
        return {
          speak: false,
          tts: false,
          reason: 'presence',
        };
      }

      case 'VOICE_SPEECH_END': {
        behaviorEngine.onUserSpeechEnd();
        return {
          speak: false,
          tts: false,
          reason: 'presence',
        };
      }

      case 'USER_CLICK':
      case 'IDLE_TICK':
      default: {
        return {
          speak: false,
          tts: false,
          reason: 'presence',
        };
      }
    }
  }

  // Aplica la decisión al avatar y subsistemas
  applyDecision(decision: CompanionDecision): void {
    if (decision.expression) {
      avatarController.setExpression(decision.expression, decision.intensity || 0.85);
      this.state.currentExpression = decision.expression;
    }

    if (decision.gesture) {
      avatarController.playMotion(decision.gesture);
      this.state.currentGesture = decision.gesture;
    }

    if (decision.emotion) {
      avatarController.applyEmotion(decision.emotion, decision.intensity || 0.8);
      this.state.currentEmotion = String(decision.emotion);
    }
  }
}

export const companionRuntime = ZeldaCompanionRuntime.getInstance();
