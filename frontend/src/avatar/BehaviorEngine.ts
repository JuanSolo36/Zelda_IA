import { Live2DAvatarEngine } from './Live2DAvatarEngine';

export type BehaviorState =
  | 'IDLE'
  | 'ATTENTIVE'
  | 'CURIOUS'
  | 'PLAYFUL'
  | 'THINKING'
  | 'TIRED'
  | 'SLEEPING'
  | 'WATCHING'
  | 'LISTENING'
  | 'SPEAKING';

export interface InternalState {
  mood: number;         // -1.0 (triste) a 1.0 (feliz)
  energy: number;       // 0.0 (somnolienta) a 1.0 (activa)
  curiosity: number;    // 0.0 a 1.0
  playfulness: number;  // 0.0 a 1.0
  socialNeed: number;   // 0.0 a 1.0
  attention: number;    // 0.0 a 1.0
  currentActivity: 'resting' | 'watching' | 'thinking' | 'waiting' | 'talking' | 'sleeping';
  lastEmotion: string;
}

export interface BehaviorContext {
  lastInteractionAt: number;
  lastSpeechAt: number;
  lastUserActivityAt: number;
  isUserSpeaking: boolean;
  isZeldaSpeaking: boolean;
  isUserInteracting: boolean;
  autoMoveEnabled: boolean;
}

// Mapa oficial de motions exclusivos del modelo Huohuo
export const HUOHUO_MOTION_MAP: Record<string, string> = {
  idle: 'Idle',
  curious: 'haoqi',
  sleepy: 'keshui',
  surprised: 'linghun',
  disagree: 'yaotou',
  playful: 'zhentou',
  celebrate: 'qizi',
};

export class ZeldaBehaviorEngine {
  private engine: Live2DAvatarEngine | null = null;
  private state: BehaviorState = 'IDLE';
  private schedulerInterval: any = null;

  private internalState: InternalState = {
    mood: 0.7,
    energy: 0.8,
    curiosity: 0.75,
    playfulness: 0.65,
    socialNeed: 0.5,
    attention: 0.8,
    currentActivity: 'waiting',
    lastEmotion: 'happy',
  };

  private context: BehaviorContext = {
    lastInteractionAt: Date.now(),
    lastSpeechAt: Date.now(),
    lastUserActivityAt: Date.now(),
    isUserSpeaking: false,
    isZeldaSpeaking: false,
    isUserInteracting: false,
    autoMoveEnabled: true,
  };

  constructor() {
    this.startScheduler();
  }

  setEngine(engine: Live2DAvatarEngine | null): void {
    this.engine = engine;
  }

  getState(): BehaviorState {
    return this.state;
  }

  getInternalState(): InternalState {
    return { ...this.internalState };
  }

  getContext(): BehaviorContext {
    return { ...this.context };
  }

  // Notificar interacción directa del usuario (clic, texto o comando)
  recordInteraction(): void {
    const wasSleeping = this.state === 'SLEEPING' || this.state === 'TIRED';
    this.context.lastInteractionAt = Date.now();
    this.context.lastUserActivityAt = Date.now();
    this.context.isUserInteracting = true;

    // Reactivar energía y atención
    this.internalState.energy = Math.min(1.0, this.internalState.energy + 0.15);
    this.internalState.attention = 0.9;

    if (wasSleeping) {
      console.log('[ZELDA][BEHAVIOR] Despertar instantáneo por interacción.');
      this.transitionTo('ATTENTIVE');
      if (this.engine) {
        this.engine.setExpression('smile', 0.8);
        this.engine.playMotion('Idle', 2);
      }
    }
  }

  // Despertar explícito (click o voz) sin invocar Ollama ni TTS
  wake(): void {
    this.recordInteraction();
    this.transitionTo('ATTENTIVE');
    if (this.engine) {
      this.engine.setExpression('smile', 0.8);
      this.engine.playMotion('Idle', 2);
    }
  }

  // Evento cuando el usuario empieza a hablar por micrófono
  onUserSpeechStart(): void {
    this.recordInteraction();
    this.context.isUserSpeaking = true;
    this.transitionTo('LISTENING');
  }

  // Evento cuando el usuario termina de hablar
  onUserSpeechEnd(): void {
    this.context.isUserSpeaking = false;
    this.transitionTo('THINKING');
  }

  // Evento cuando Zelda empieza a hablar (TTS)
  onZeldaSpeechStart(): void {
    this.context.isZeldaSpeaking = true;
    this.context.lastSpeechAt = Date.now();
    this.internalState.currentActivity = 'talking';
    this.transitionTo('SPEAKING');
  }

  // Evento cuando Zelda termina de hablar
  onZeldaSpeechEnd(): void {
    this.context.isZeldaSpeaking = false;
    this.internalState.currentActivity = 'waiting';
    this.transitionTo('ATTENTIVE');
  }

  // Transición de estado de comportamiento
  transitionTo(newState: BehaviorState): void {
    if (this.state === newState) return;

    console.log(`[ZELDA][BEHAVIOR] State transition: ${this.state} -> ${newState}`);
    this.state = newState;

    if (!this.engine) return;

    switch (newState) {
      case 'SLEEPING':
        this.internalState.currentActivity = 'sleeping';
        this.engine.setExpression('sleepy', 1.0);
        this.engine.playMotion('keshui', 2);
        break;

      case 'WATCHING':
        this.internalState.currentActivity = 'watching';
        this.engine.setExpression('smile', 0.6);
        this.engine.playMotion('haoqi', 1);
        break;

      case 'TIRED':
        this.internalState.currentActivity = 'resting';
        this.engine.setExpression('sleepy', 0.6);
        this.engine.playMotion('keshui', 1);
        break;

      case 'CURIOUS':
        this.internalState.currentActivity = 'watching';
        this.engine.setExpression('smile', 0.8);
        this.engine.playMotion('haoqi', 2);
        break;

      case 'PLAYFUL':
        this.engine.setExpression('big_smile', 0.9);
        this.engine.playMotion('zhentou', 2);
        break;

      case 'ATTENTIVE':
        this.internalState.currentActivity = 'waiting';
        this.engine.setExpression('smile', 0.7);
        break;

      case 'LISTENING':
        this.engine.setVoiceState('LISTENING');
        break;

      case 'THINKING':
        this.engine.setVoiceState('THINKING');
        break;

      case 'SPEAKING':
        this.engine.setVoiceState('SPEAKING');
        break;

      case 'IDLE':
      default:
        this.internalState.currentActivity = 'waiting';
        this.engine.setVoiceState('IDLE');
        break;
    }
  }

  // Scheduler de comportamiento desacoplado (ejecuta cada 750ms)
  private startScheduler(): void {
    this.schedulerInterval = setInterval(() => {
      this.evaluateBehaviorTick();
    }, 750);
  }

  private evaluateBehaviorTick(): void {
    const now = Date.now();
    const idleSeconds = (now - this.context.lastInteractionAt) / 1000;

    // Si Zelda o el usuario están hablando o pensando, no interrumpir con idle automático
    if (this.context.isUserSpeaking || this.context.isZeldaSpeaking || this.state === 'THINKING') {
      return;
    }

    // 1. Ciclo biológico de inactividad progresiva
    if (idleSeconds > 1200) {
      // Más de 20 minutos sin interacción -> SLEEPING
      if (this.state !== 'SLEEPING') {
        this.transitionTo('SLEEPING');
      }
      return;
    } else if (idleSeconds > 600) {
      // 10 a 20 minutos -> TIRED (bostezo / cansancio)
      if (this.state !== 'TIRED' && this.state !== 'SLEEPING') {
        this.transitionTo('TIRED');
      }
      return;
    } else if (idleSeconds > 180) {
      // 3 a 10 minutos -> IDLE relajado
      if (this.state !== 'IDLE' && this.state !== 'TIRED' && this.state !== 'SLEEPING') {
        this.transitionTo('IDLE');
      }
    }

    // 2. Micro-gestos espontáneos durante IDLE o ATTENTIVE (probabilidad calibrada por tick)
    if (this.state === 'IDLE' || this.state === 'ATTENTIVE') {
      const rand = Math.random();
      // Ocurre aproximadamente una vez cada 15-25 segundos (rand < 0.04 en un ciclo de 750ms)
      if (rand < 0.04 && this.engine) {
        this.performSpontaneousMicroGesture();
      }
    }
  }

  private performSpontaneousMicroGesture(): void {
    if (!this.engine) return;

    const weights = [
      { name: 'breathe', motion: 'Idle', weight: 45 },
      { name: 'curious', motion: 'haoqi', weight: 15 },
      { name: 'shy_pillow', motion: 'zhentou', weight: 10 },
      { name: 'head_shake', motion: 'yaotou', weight: 8 },
      { name: 'yawn', motion: 'keshui', weight: 7 },
    ];

    const total = weights.reduce((acc, w) => acc + w.weight, 0);
    let r = Math.random() * total;
    let chosen = weights[0];

    for (const w of weights) {
      if (r < w.weight) {
        chosen = w;
        break;
      }
      r -= w.weight;
    }

    console.log(`[ZELDA][BEHAVIOR][SPONTANEOUS] Micro-gesto: ${chosen.name} (${chosen.motion})`);
    this.engine.playMotion(chosen.motion, 1);
  }

  destroy(): void {
    if (this.schedulerInterval) {
      clearInterval(this.schedulerInterval);
      this.schedulerInterval = null;
    }
  }
}

export const behaviorEngine = new ZeldaBehaviorEngine();
