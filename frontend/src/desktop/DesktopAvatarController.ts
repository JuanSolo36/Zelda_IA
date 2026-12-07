import { behaviorEngine } from '../avatar/BehaviorEngine';
import { avatarController } from '../avatar/AvatarController';
import { desktopPresenceController, DesktopPosition } from './DesktopPresenceController';

export class DesktopAvatarController {
  private static instance: DesktopAvatarController | null = null;
  private isElectron: boolean = false;
  private isInteractive: boolean = true;
  private isClickThrough: boolean = false;

  public static getInstance(): DesktopAvatarController {
    if (!DesktopAvatarController.instance) {
      DesktopAvatarController.instance = new DesktopAvatarController();
    }
    return DesktopAvatarController.instance;
  }

  constructor() {
    this.isElectron = typeof window !== 'undefined' && !!(window as any).electronAPI;
  }

  show(): void {
    if (this.isElectron && (window as any).electronAPI?.showAvatar) {
      (window as any).electronAPI.showAvatar();
    }
  }

  hide(): void {
    if (this.isElectron && (window as any).electronAPI?.hideAvatar) {
      (window as any).electronAPI.hideAvatar();
    }
  }

  moveTo(x: number, y: number): void {
    this.setPosition(x, y);
  }

  setPosition(x: number, y: number): void {
    desktopPresenceController.setPosition(x, y);
  }

  async getPosition(): Promise<DesktopPosition> {
    if (this.isElectron && (window as any).electronAPI?.getPosition) {
      return await (window as any).electronAPI.getPosition();
    }
    return desktopPresenceController.getConfig().lastPosition;
  }

  focus(): void {
    if (this.isElectron && (window as any).electronAPI?.focusAvatar) {
      (window as any).electronAPI.focusAvatar();
    }
  }

  // Despierta inmediatamente a Zelda (0 llamadas a Ollama/LLM)
  wake(): void {
    const currentState = behaviorEngine.getState();
    console.log(`[ZELDA][AVATAR_CONTROLLER] Wake trigger from state: ${currentState}`);
    behaviorEngine.recordInteraction();
    behaviorEngine.transitionTo('ATTENTIVE');
    avatarController.setExpression('smile', 0.8);
    avatarController.playMotion('Idle');
  }

  // Manejador de click directo en el avatar
  handleAvatarClick(): void {
    const currentState = behaviorEngine.getState();
    if (currentState === 'SLEEPING' || currentState === 'TIRED' || currentState === 'IDLE') {
      this.wake();
    } else {
      behaviorEngine.recordInteraction();
      avatarController.setExpression('smile', 0.7);
      avatarController.playMotion('Idle');
    }
  }

  setInteractive(enable: boolean): void {
    this.isInteractive = enable;
  }

  getIsInteractive(): boolean {
    return this.isInteractive;
  }

  setClickThrough(enable: boolean): void {
    this.isClickThrough = enable;
    if (this.isElectron && (window as any).electronAPI?.setClickThrough) {
      (window as any).electronAPI.setClickThrough(enable);
    }
  }

  getIsClickThrough(): boolean {
    return this.isClickThrough;
  }
}

export const desktopAvatarController = DesktopAvatarController.getInstance();
