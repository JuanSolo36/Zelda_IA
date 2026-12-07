export type AudioRecorderState = 'idle' | 'recording' | 'stopping';

export class AudioRecorder {
  private mediaRecorder: MediaRecorder | null = null;
  private audioChunks: Blob[] = [];
  private activeMimeType: string = 'audio/webm';
  private state: AudioRecorderState = 'idle';
  private stopPromiseResolver: ((blob: Blob) => void) | null = null;

  static getSupportedMimeType(): string {
    const candidates = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/ogg',
      'audio/mp4',
      'audio/wav',
    ];
    for (const type of candidates) {
      if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(type)) {
        return type;
      }
    }
    return 'audio/webm';
  }

  static getFileExtensionForMime(mimeType: string): string {
    const lower = mimeType.toLowerCase();
    if (lower.includes('webm')) return 'webm';
    if (lower.includes('ogg')) return 'ogg';
    if (lower.includes('mp4') || lower.includes('m4a') || lower.includes('aac')) return 'mp4';
    if (lower.includes('wav')) return 'wav';
    return 'webm';
  }

  getState(): AudioRecorderState {
    return this.state;
  }

  isRecording(): boolean {
    return this.state === 'recording';
  }

  /**
   * Inicia una nueva sesión de grabación utilizando el MediaStream provisto.
   * Crea un nuevo MediaRecorder por cada turno y NO finaliza los tracks del stream externo.
   */
  async start(stream: MediaStream): Promise<void> {
    if (this.state === 'recording') {
      console.warn('[ZELDA][VOICE] AudioRecorder ya está grabando. Ignorando llamada duplicada a start().');
      return;
    }

    if (!stream) {
      throw new Error('MediaStream no válido o nulo.');
    }

    const liveTracks = stream.getAudioTracks().filter((t) => t.readyState === 'live' && t.enabled);
    if (liveTracks.length === 0) {
      throw new Error('El MediaStream proporcionado no tiene tracks de audio activos ("live").');
    }

    this.audioChunks = [];
    this.activeMimeType = AudioRecorder.getSupportedMimeType();

    try {
      console.log(`[ZELDA][VOICE] Creando nuevo MediaRecorder | MIME=${this.activeMimeType} | LiveTracks=${liveTracks.length}`);
      
      const recorder = new MediaRecorder(stream, {
        mimeType: this.activeMimeType,
        audioBitsPerSecond: 64000,
      });

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data && event.data.size > 0) {
          this.audioChunks.push(event.data);
          console.log(`[ZELDA][VOICE] recorder dataavailable chunk=${event.data.size} bytes | total_chunks=${this.audioChunks.length}`);
        }
      };

      recorder.onstop = () => {
        console.log(`[ZELDA][VOICE] recorder onstop recibido | total_chunks=${this.audioChunks.length}`);
        const mime = recorder.mimeType || this.activeMimeType || 'audio/webm';
        const finalBlob = new Blob(this.audioChunks, { type: mime });
        this.state = 'idle';
        this.mediaRecorder = null;
        this.audioChunks = [];

        if (this.stopPromiseResolver) {
          const resolver = this.stopPromiseResolver;
          this.stopPromiseResolver = null;
          resolver(finalBlob);
        }
      };

      recorder.onerror = (err: any) => {
        console.error('[ZELDA][VOICE][ERROR] Error interno en MediaRecorder:', err);
        this.state = 'idle';
        this.mediaRecorder = null;
      };

      this.mediaRecorder = recorder;
      this.state = 'recording';
      
      // Graba en segmentos de 100ms para recolectar datos de inmediato
      recorder.start(100);
      console.log(`[ZELDA][VOICE] recorder start exitoso | state=${recorder.state}`);
    } catch (err: any) {
      this.state = 'idle';
      this.mediaRecorder = null;
      console.error('[ZELDA][VOICE][ERROR] Fallo al instanciar o iniciar MediaRecorder:', err);
      throw err;
    }
  }

  /**
   * Detiene la grabación actual y devuelve una Promise que se resuelve con el Blob completo.
   * Es idempotente y espera el evento 'onstop' real.
   */
  async stop(): Promise<Blob> {
    if (this.state === 'idle' || !this.mediaRecorder) {
      console.warn('[ZELDA][VOICE] stop() llamado en estado idle. Devolviendo Blob vacío.');
      return new Blob([], { type: this.activeMimeType });
    }

    if (this.state === 'stopping' && this.stopPromiseResolver) {
      // Ya se solicitó la detención; devolvemos una promesa vinculada
      return new Promise<Blob>((resolve) => {
        const prevResolver = this.stopPromiseResolver;
        this.stopPromiseResolver = (blob) => {
          if (prevResolver) prevResolver(blob);
          resolve(blob);
        };
      });
    }

    this.state = 'stopping';
    console.log('[ZELDA][VOICE] recorder stop solicitado...');

    return new Promise<Blob>((resolve) => {
      this.stopPromiseResolver = resolve;

      try {
        if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
          this.mediaRecorder.stop();
        } else {
          // Si ya estaba inactivo, resolver de inmediato
          const finalBlob = new Blob(this.audioChunks, { type: this.activeMimeType });
          this.state = 'idle';
          this.mediaRecorder = null;
          this.audioChunks = [];
          this.stopPromiseResolver = null;
          resolve(finalBlob);
        }
      } catch (err) {
        console.error('[ZELDA][VOICE][ERROR] Error al detener MediaRecorder:', err);
        const finalBlob = new Blob(this.audioChunks, { type: this.activeMimeType });
        this.state = 'idle';
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stopPromiseResolver = null;
        resolve(finalBlob);
      }
    });
  }

  cancel(): void {
    console.log('[ZELDA][VOICE] recorder cancel solicitado');
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      try {
        this.mediaRecorder.stop();
      } catch (e) {
        // ignore
      }
    }
    this.state = 'idle';
    this.mediaRecorder = null;
    this.audioChunks = [];
    this.stopPromiseResolver = null;
  }

  dispose(): void {
    this.cancel();
  }
}

export const audioRecorder = new AudioRecorder();
