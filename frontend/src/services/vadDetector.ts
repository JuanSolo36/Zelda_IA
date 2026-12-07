export interface VADConfig {
  voiceThreshold: number;       // RMS mínimo para considerar voz (default 0.015)
  minSpeechDurationMs: number;  // Duración mínima de voz continua para iniciar captura (default 250ms)
  silenceDurationMs: number;    // Duración de silencio continuo para finalizar (default 1800ms para pausas naturales)
  maxRecordingDurationMs: number; // Duración máxima de un turno de voz (default 30000ms)
  preRollMs: number;            // Buffer previo para no cortar la primera sílaba (default 350ms)
  postRollMs: number;           // Margen posterior (default 250ms)
}

export const DEFAULT_VAD_CONFIG: VADConfig = {
  voiceThreshold: 0.015,
  minSpeechDurationMs: 250,
  silenceDurationMs: 1800, // 1.8 segundos: permite pausas intermedias naturales de 700-900ms
  maxRecordingDurationMs: 30000,
  preRollMs: 350,
  postRollMs: 250,
};

export type VADState = 'INACTIVE' | 'LISTENING' | 'SPEECH_DETECTED' | 'RECORDING' | 'SILENCE_WAIT';

export interface VADCallbacks {
  onSpeechStart: () => void;
  onSpeechEnd: () => void;
  onVolumeChange?: (rms: number) => void;
  onStateChange?: (state: VADState) => void;
}

export class VADDetector {
  private config: VADConfig;
  private callbacks: VADCallbacks;
  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private mediaStreamSource: MediaStreamAudioSourceNode | null = null;
  private stream: MediaStream | null = null;
  private checkInterval: number | null = null;

  private currentState: VADState = 'INACTIVE';
  private speechStartTime: number = 0;
  private silenceStartTime: number = 0;
  private isSpeaking: boolean = false;
  private isMuted: boolean = false;

  constructor(callbacks: VADCallbacks, config: Partial<VADConfig> = {}) {
    this.callbacks = callbacks;
    this.config = { ...DEFAULT_VAD_CONFIG, ...config };
  }

  updateConfig(newConfig: Partial<VADConfig>): void {
    this.config = { ...this.config, ...newConfig };
  }

  getCurrentState(): VADState {
    return this.currentState;
  }

  getStream(): MediaStream | null {
    return this.stream;
  }

  isStreamLive(): boolean {
    if (!this.stream) return false;
    return this.stream.getAudioTracks().some((t) => t.readyState === 'live' && t.enabled);
  }

  setMuted(muted: boolean): void {
    this.isMuted = muted;
    if (muted) {
      this.resetSpeechState();
    }
  }

  async start(stream: MediaStream): Promise<void> {
    this.stop();
    this.stream = stream;

    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      if (!this.audioContext || this.audioContext.state === 'closed') {
        this.audioContext = new AudioCtx();
      }
      
      if (this.audioContext.state === 'suspended') {
        await this.audioContext.resume();
      }

      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 512;
      this.analyser.smoothingTimeConstant = 0.2;

      this.mediaStreamSource = this.audioContext.createMediaStreamSource(stream);
      this.mediaStreamSource.connect(this.analyser);

      this.currentState = 'LISTENING';
      this.callbacks.onStateChange?.('LISTENING');

      const dataArray = new Float32Array(this.analyser.fftSize);

      this.checkInterval = window.setInterval(() => {
        if (!this.analyser || this.isMuted) {
          if (this.callbacks.onVolumeChange) this.callbacks.onVolumeChange(0);
          return;
        }

        this.analyser.getFloatTimeDomainData(dataArray);

        // Calcular RMS (Root Mean Square)
        let sumSquares = 0;
        for (let i = 0; i < dataArray.length; i++) {
          sumSquares += dataArray[i] * dataArray[i];
        }
        const rms = Math.sqrt(sumSquares / dataArray.length);

        if (this.callbacks.onVolumeChange) {
          this.callbacks.onVolumeChange(rms);
        }

        this.processRms(rms);
      }, 40); // 25 mediciones por segundo

      console.log('[ZELDA][VAD] Detector de actividad de voz iniciado con soporte de pausas intermedias (1800ms).');
    } catch (err) {
      console.error('[ZELDA][VAD] Fallo al inicializar VADDetector:', err);
      this.stop();
      throw err;
    }
  }

  private processRms(rms: number): void {
    const now = performance.now();
    const isAboveThreshold = rms >= this.config.voiceThreshold;

    if (isAboveThreshold) {
      // Si el usuario reanuda el habla tras una pausa intermedia, reseteamos el contador de silencio
      this.silenceStartTime = 0;

      if (!this.isSpeaking) {
        if (this.speechStartTime === 0) {
          this.speechStartTime = now;
        } else if (now - this.speechStartTime >= this.config.minSpeechDurationMs) {
          // Voz confirmada tras superar la duración mínima (evita clicks y ruidos instantáneos)
          this.isSpeaking = true;
          this.currentState = 'RECORDING';
          this.callbacks.onStateChange?.('RECORDING');
          this.callbacks.onSpeechStart();
        }
      } else {
        // Grabación en curso: comprobar límite máximo
        if (now - this.speechStartTime >= this.config.maxRecordingDurationMs) {
          console.log('[ZELDA][VAD] Duración máxima de turno alcanzada, finalizando...');
          this.triggerSpeechEnd();
        }
      }
    } else {
      // Nivel por debajo del umbral (posible silencio o pausa intermedia)
      this.speechStartTime = 0;

      if (this.isSpeaking) {
        if (this.silenceStartTime === 0) {
          this.silenceStartTime = now;
        } else if (now - this.silenceStartTime >= this.config.silenceDurationMs) {
          // Silencio real confirmado tras superar el umbral completo (1800ms)
          console.log(`[ZELDA][VAD] Silencio sostenido detectado (${this.config.silenceDurationMs}ms). Finalizando turno.`);
          this.triggerSpeechEnd();
        }
      }
    }
  }

  private triggerSpeechEnd(): void {
    this.resetSpeechState();
    this.currentState = 'LISTENING';
    this.callbacks.onStateChange?.('LISTENING');
    this.callbacks.onSpeechEnd();
  }

  private resetSpeechState(): void {
    this.isSpeaking = false;
    this.speechStartTime = 0;
    this.silenceStartTime = 0;
  }

  stop(): void {
    if (this.checkInterval) {
      clearInterval(this.checkInterval);
      this.checkInterval = null;
    }

    if (this.mediaStreamSource) {
      try {
        this.mediaStreamSource.disconnect();
      } catch (e) {
        // ignore
      }
      this.mediaStreamSource = null;
    }

    if (this.analyser) {
      try {
        this.analyser.disconnect();
      } catch (e) {
        // ignore
      }
      this.analyser = null;
    }

    this.resetSpeechState();
    this.currentState = 'INACTIVE';
    this.callbacks.onStateChange?.('INACTIVE');
  }

  dispose(): void {
    this.stop();
    if (this.audioContext && this.audioContext.state !== 'closed') {
      try {
        this.audioContext.close();
      } catch (e) {
        // ignore
      }
      this.audioContext = null;
    }
    this.stream = null;
  }
}
