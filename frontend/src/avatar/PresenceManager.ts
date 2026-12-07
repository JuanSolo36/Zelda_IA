import { Live2DAvatarEngine } from './Live2DAvatarEngine';
import { behaviorEngine, BehaviorState } from './BehaviorEngine';

export type PresenceState = BehaviorState;

export class PresenceManager {
  private engine: Live2DAvatarEngine | null = null;
  private expressionDecayTimer: any = null;

  setEngine(engine: Live2DAvatarEngine | null): void {
    this.engine = engine;
    behaviorEngine.setEngine(engine);
  }

  getState(): PresenceState {
    return behaviorEngine.getState();
  }

  setState(state: PresenceState): void {
    behaviorEngine.transitionTo(state);
  }

  recordInteraction(): void {
    behaviorEngine.recordInteraction();
  }

  getLastInteractionTime(): number {
    return behaviorEngine.getContext().lastInteractionAt;
  }

  // Activa una expresión manual con decaimiento suave a los N segundos
  triggerManualExpression(expressionName: string, holdSeconds: number = 7, intensity: number = 1.0): void {
    if (!this.engine) return;

    this.recordInteraction();
    this.engine.setExpression(expressionName, intensity);

    if (this.expressionDecayTimer) {
      clearTimeout(this.expressionDecayTimer);
    }

    if (expressionName === 'sleepy') {
      this.setState('SLEEPING');
      return;
    }

    this.expressionDecayTimer = setTimeout(() => {
      if (this.engine && this.getState() !== 'SLEEPING') {
        console.log('[ZELDA][PRESENCE] Decaimiento suave de expresión a reposo.');
        this.engine.setExpression('smile', 0.6);
      }
    }, holdSeconds * 1000);
  }

  destroy(): void {
    if (this.expressionDecayTimer) clearTimeout(this.expressionDecayTimer);
    behaviorEngine.destroy();
  }
}

export const presenceManager = new PresenceManager();
