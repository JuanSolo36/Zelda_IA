export interface DesktopPosition {
  x: number;
  y: number;
}

export type DesktopTerritory = 'HOME' | 'BOTTOM_RIGHT' | 'TOP_RIGHT';
export type MovementIntensity = 'subtle' | 'normal' | 'playful';

export interface MovementConfig {
  intensity: MovementIntensity;
  homePosition: DesktopPosition;
  lastPosition: DesktopPosition;
  currentTerritory: DesktopTerritory;
}

export const DEFAULT_MOVEMENT_CONFIG: MovementConfig = {
  intensity: 'subtle',
  homePosition: { x: 40, y: 100 },
  lastPosition: { x: 40, y: 100 },
  currentTerritory: 'HOME',
};

export class DesktopPresenceController {
  private config: MovementConfig;
  private isElectron: boolean = false;

  constructor() {
    this.isElectron = typeof window !== 'undefined' && !!(window as any).electronAPI;
    this.config = this.loadConfig();
  }

  private loadConfig(): MovementConfig {
    try {
      const saved = localStorage.getItem('zelda_desktop_movement_config');
      if (saved) {
        return { ...DEFAULT_MOVEMENT_CONFIG, ...JSON.parse(saved) };
      }
    } catch (e) {
      console.warn('[ZELDA][DESKTOP] Error al cargar configuración de posición:', e);
    }
    return { ...DEFAULT_MOVEMENT_CONFIG };
  }

  saveConfig(newConfig: Partial<MovementConfig>): void {
    this.config = { ...this.config, ...newConfig };
    try {
      localStorage.setItem('zelda_desktop_movement_config', JSON.stringify(this.config));
    } catch (e) {
      console.warn('[ZELDA][DESKTOP] Error al guardar configuración de posición:', e);
    }
  }

  getConfig(): MovementConfig {
    return { ...this.config };
  }

  saveCurrentPosition(x: number, y: number): void {
    this.config.lastPosition = { x, y };
    this.saveConfig({ lastPosition: { x, y } });
  }

  resetToHome(): void {
    this.relocateToTerritory('HOME');
  }

  relocateToTerritory(territory: DesktopTerritory): void {
    const screenW = typeof window !== 'undefined' ? window.screen.availWidth || 1920 : 1920;
    const screenH = typeof window !== 'undefined' ? window.screen.availHeight || 1080 : 1080;

    let targetX = this.config.homePosition.x;
    let targetY = this.config.homePosition.y;

    if (territory === 'BOTTOM_RIGHT') {
      targetX = Math.max(100, screenW - 420);
      targetY = Math.max(100, screenH - 520);
    } else if (territory === 'TOP_RIGHT') {
      targetX = Math.max(100, screenW - 420);
      targetY = 60;
    } else {
      // HOME
      targetX = this.config.homePosition.x;
      targetY = this.config.homePosition.y;
    }

    this.config.currentTerritory = territory;
    this.setPosition(targetX, targetY);
  }

  setPosition(x: number, y: number): void {
    this.saveCurrentPosition(x, y);
    if (this.isElectron && (window as any).electronAPI?.setPosition) {
      (window as any).electronAPI.setPosition(x, y);
    }
  }
}

export const desktopPresenceController = new DesktopPresenceController();
