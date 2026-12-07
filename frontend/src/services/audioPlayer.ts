import { VoiceEvent } from '../types/voice';

export class AudioPlayer {
  private currentAudio: HTMLAudioElement | null = null;
  private amplitudeInterval: number | null = null;
  private onEventListener: ((event: VoiceEvent) => void) | null = null;

  setEventListener(listener: (event: VoiceEvent) => void): void {
    this.onEventListener = listener;
  }

  async playBase64Wav(
    base64Data: string,
    amplitudeData: number[] = [],
    durationSeconds: number = 0
  ): Promise<void> {
    this.stop();

    if (!base64Data || base64Data.length < 100) {
      console.warn('[ZELDA][PLAYER] Audio data vacío o inválido, saltando reproducción.');
      this.emitEvent({ type: 'voice_finished' });
      return;
    }

    console.log(
      `[ZELDA][PLAYER] Received audio: bytes_b64=${base64Data.length} | ` +
      `duration=${durationSeconds}s | amplitude_points=${amplitudeData.length}`
    );

    return new Promise((resolve) => {
      try {
        const audioSrc = `data:audio/wav;base64,${base64Data}`;
        const audio = new Audio(audioSrc);
        this.currentAudio = audio;

        audio.onplay = () => {
          console.log('[ZELDA][PLAYER] Playback started');
          this.emitEvent({
            type: 'voice_started',
            duration: durationSeconds || audio.duration || 1.0,
            timestamp: new Date().toISOString(),
          });

          // Sincronizar envolvente de amplitudes para mover la boca del avatar
          if (amplitudeData && amplitudeData.length > 0) {
            const totalPoints = amplitudeData.length;
            const effectiveDurationMs = (durationSeconds || audio.duration || 1.0) * 1000;
            const intervalMs = Math.max(25, effectiveDurationMs / totalPoints);
            let index = 0;

            if (this.amplitudeInterval) {
              clearInterval(this.amplitudeInterval);
            }

            this.amplitudeInterval = window.setInterval(() => {
              if (index < totalPoints && this.currentAudio && !this.currentAudio.paused) {
                const amp = amplitudeData[index];
                this.emitEvent({ type: 'voice_amplitude', value: amp });
                index++;
              } else {
                if (this.amplitudeInterval) {
                  clearInterval(this.amplitudeInterval);
                  this.amplitudeInterval = null;
                }
              }
            }, intervalMs);
          }
        };

        audio.onended = () => {
          console.log('[ZELDA][PLAYER] Playback finished');
          this.cleanup();
          this.emitEvent({ type: 'voice_finished', timestamp: new Date().toISOString() });
          resolve();
        };

        audio.onerror = (e) => {
          console.error('[ZELDA][PLAYER] Error de reproducción de audio:', e);
          this.cleanup();
          this.emitEvent({ type: 'voice_finished', timestamp: new Date().toISOString() });
          resolve();
        };

        audio.play().catch((err) => {
          console.warn('[ZELDA][PLAYER] Autoplay bloqueado por el navegador o error:', err);
          this.cleanup();
          this.emitEvent({ type: 'voice_finished' });
          resolve();
        });
      } catch (err) {
        console.error('[ZELDA][PLAYER] Excepción al reproducir audio:', err);
        this.cleanup();
        this.emitEvent({ type: 'voice_finished' });
        resolve();
      }
    });
  }

  stop(): void {
    if (this.currentAudio) {
      try {
        this.currentAudio.pause();
        this.currentAudio.currentTime = 0;
      } catch (e) {
        // ignore
      }
    }
    this.cleanup();
    this.emitEvent({ type: 'voice_finished', timestamp: new Date().toISOString() });
  }

  private cleanup(): void {
    if (this.amplitudeInterval) {
      clearInterval(this.amplitudeInterval);
      this.amplitudeInterval = null;
    }
    this.currentAudio = null;
  }

  private emitEvent(event: VoiceEvent): void {
    if (this.onEventListener) {
      this.onEventListener(event);
    }
  }
}

export const audioPlayer = new AudioPlayer();
