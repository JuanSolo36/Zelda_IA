import { EmotionType } from '../types/emotion';
import { Live2DAvatarEngine } from './Live2DAvatarEngine';
import { presenceManager, PresenceState } from './PresenceManager';

export type AvatarCommandType = 'expression' | 'motion' | 'emotion' | 'presence';

export interface AvatarCommand {
  type: AvatarCommandType;
  name?: string;
  intensity?: number;
  emotion?: EmotionType | string;
  expression?: string;
  gesture?: string;
  presence?: PresenceState;
}

export class AvatarController {
  private engine: Live2DAvatarEngine | null = null;
  private static instance: AvatarController | null = null;

  public static getInstance(): AvatarController {
    if (!AvatarController.instance) {
      AvatarController.instance = new AvatarController();
    }
    return AvatarController.instance;
  }

  setEngine(engine: Live2DAvatarEngine | null): void {
    this.engine = engine;
    presenceManager.setEngine(engine);
    console.log('[ZELDA][AVATAR] AvatarController y PresenceManager vinculados con Live2DAvatarEngine.');
  }

  getEngine(): Live2DAvatarEngine | null {
    return this.engine;
  }

  executeCommand(command: AvatarCommand): boolean {
    if (!this.engine) {
      console.warn('[ZELDA][AVATAR][WARN] Comando ignorado: engine no activo.');
      return false;
    }

    console.log(`[ZELDA][AVATAR] executeCommand type=${command.type}`, command);

    switch (command.type) {
      case 'expression':
        if (command.name) {
          return this.setExpression(command.name, command.intensity || 1.0);
        }
        break;

      case 'motion':
        if (command.name) {
          return this.playMotion(command.name);
        }
        break;

      case 'emotion':
        if (command.emotion) {
          return this.applyEmotion(
            command.emotion as EmotionType,
            command.intensity || 0.85,
            command.expression,
            command.gesture
          );
        }
        break;

      case 'presence':
        if (command.presence) {
          presenceManager.setState(command.presence);
          return true;
        }
        break;
    }

    return false;
  }

  setExpression(expressionName: string, intensity: number = 1.0): boolean {
    if (!this.engine) return false;

    console.log(`[AVATAR TEST] expression requested=${expressionName}`);
    presenceManager.triggerManualExpression(expressionName, 7, intensity);
    console.log(`[AVATAR TEST] expression applied=${expressionName}`);
    return true;
  }

  playMotion(motionGroup: string): boolean {
    if (!this.engine) return false;

    console.log(`[AVATAR TEST] motion requested=${motionGroup}`);
    this.engine.playMotion(motionGroup, 3);
    console.log(`[AVATAR TEST] motion started group=${motionGroup}`);
    return true;
  }

  applyEmotion(
    emotion: EmotionType | string,
    intensity: number = 0.85,
    explicitExpression?: string,
    explicitGesture?: string
  ): boolean {
    if (!this.engine) return false;

    presenceManager.recordInteraction();
    console.log(`[ZELDA][EMOTION] primary=${emotion} intensity=${intensity}`);
    this.engine.applyEmotion(emotion, intensity, explicitExpression, explicitGesture);
    return true;
  }

  setPresence(state: PresenceState): void {
    presenceManager.setState(state);
  }
}

export const avatarController = AvatarController.getInstance();
