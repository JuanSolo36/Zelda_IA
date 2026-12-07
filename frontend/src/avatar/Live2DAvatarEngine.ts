import * as PIXI from 'pixi.js';
import { Live2DModel } from 'pixi-live2d-display/cubism4';
import { EmotionType } from '../types/emotion';
import { VoiceState } from '../types/voice';

// Parche de compatibilidad PixiJS v7 <-> pixi-live2d-display
if (typeof (PIXI.DisplayObject.prototype as any).isInteractive !== 'function') {
  (PIXI.DisplayObject.prototype as any).isInteractive = function () {
    return false;
  };
}
if (typeof (PIXI.Container.prototype as any).isInteractive !== 'function') {
  (PIXI.Container.prototype as any).isInteractive = function () {
    return false;
  };
}

// Registrar Ticker de Pixi en el runtime de Live2D
(Live2DModel as any).registerTicker(PIXI.Ticker);

export interface Live2DEngineOptions {
  modelPath?: string;
  autoBlink?: boolean;
  autoBreath?: boolean;
}

export interface Live2DDiagnostics {
  isLoaded: boolean;
  currentEmotion: string;
  currentIntensity: number;
  currentExpression: string;
  currentGesture: string;
  activeMotionGroup: string;
  isSpeaking: boolean;
  mouthOpenAmplitude: number;
  availableMotions: string[];
  availableExpressions: string[];
}

export class Live2DAvatarEngine {
  private app: PIXI.Application | null = null;
  private model: any = null;
  private container: HTMLDivElement | null = null;
  private isLoaded: boolean = false;
  private isDestroyed: boolean = false;

  // Estado observable
  private currentEmotionName: string = 'curious';
  private currentIntensityVal: number = 0.85;
  private currentExpressionName: string = 'smile';
  private currentGestureName: string = 'idle';
  private currentActiveMotionGroup: string = 'Idle';

  // Parámetros faciales continuos (interpolación suave y bloqueo por frame)
  private targetMouthOpen: number = 0;
  private currentMouthOpen: number = 0;
  private targetMouthForm: number = 0.8; // Por defecto ligera sonrisa
  private currentMouthForm: number = 0.8;
  private targetEyeSmile: number = 0.6;
  private currentEyeSmile: number = 0.6;
  private targetCheek: number = 0.4;
  private currentCheek: number = 0.4;
  private targetBrowY: number = 0.0;
  private currentBrowY: number = 0.0;
  private targetBrowAngle: number = 0.0;
  private currentBrowAngle: number = 0.0;
  private targetEyeOpenFactor: number = 1.0;
  private currentEyeOpenFactor: number = 1.0;

  // Parámetros especiales de Huohuo
  private param107: number = 0; // Sombra negra de enfado (angry)
  private param108: number = 0; // Lágrimas (cry)
  private param106: number = 0; // Ojos en espiral / blanco (white_eyes)
  private param99: number = 0;  // Abrazo de cojín (baozhen)

  // Cabeza / Mirada
  private targetHeadX: number = 0;
  private targetHeadY: number = 0;
  private currentHeadX: number = 0;
  private currentHeadY: number = 0;

  // Parpadeo natural
  private blinkTimer: number = 0;
  private nextBlinkInterval: number = 3.0;
  private blinkProgress: number = -1;

  // Estado de voz
  private currentVoiceState: VoiceState = 'IDLE';

  // Grupos de animación y expresiones REALES del modelo Huohuo
  public readonly AVAILABLE_MOTIONS = ['Idle', 'haoqi', 'keshui', 'linghun', 'yaotou', 'zhentou', 'qizi'];
  public readonly AVAILABLE_EXPRESSIONS = ['smile', 'big_smile', 'neutral', 'white_eyes', 'angry', 'cry', 'baozhen', 'sleepy'];

  async initialize(container: HTMLDivElement, options: Live2DEngineOptions = {}): Promise<void> {
    this.container = container;
    this.isDestroyed = false;

    // 1. Inicializar PixiJS Application
    const width = container.clientWidth || 400;
    const height = container.clientHeight || 450;

    this.app = new PIXI.Application({
      width,
      height,
      backgroundAlpha: 0,
      antialias: true,
      autoDensity: true,
      resolution: window.devicePixelRatio || 1,
      powerPreference: 'high-performance',
      eventMode: 'none',
      eventFeatures: {
        move: false,
        globalMove: false,
        click: false,
        wheel: false,
      },
    });

    this.app.stage.eventMode = 'none';
    this.app.stage.interactiveChildren = false;

    const canvas = this.app.view as HTMLCanvasElement;
    canvas.style.display = 'block';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.pointerEvents = 'auto';

    container.appendChild(canvas);

    // 2. Cargar modelo Live2D Cubism 4 (Huohuo)
    const modelUrl = options.modelPath || '/assets/avatar/huohuo/huohuo.model3.json';

    try {
      console.log(`[ZELDA][AVATAR] Cargando modelo Live2D Huohuo desde ${modelUrl}...`);
      this.model = await Live2DModel.from(modelUrl, {
        autoInteract: false,
      });

      if (this.isDestroyed || !this.app) {
        this.model.destroy();
        return;
      }

      this.model.eventMode = 'none';
      this.model.interactiveChildren = false;
      if (typeof this.model.isInteractive !== 'function') {
        this.model.isInteractive = () => false;
      }

      this.app.stage.addChild(this.model);
      this.isLoaded = true;

      // 3. Ajustar escala y posición
      this.fitModel();

      // 4. Hook post-motion: para garantizar que las expresiones faciales NO sean pisadas por los motions
      if (this.model.internalModel) {
        this.model.internalModel.on('afterMotionUpdate', () => {
          this.applyPersistentFaceParameters();
        });
      }

      // 5. Iniciar bucle Ticker de actualización por frame
      this.app.ticker.add(this.update, this);

      // 6. Configurar expresión inicial y reposo
      this.setExpression('smile', 0.85);
      this.playMotion('Idle', 1);

      console.log('[ZELDA][AVATAR] Modelo Live2D Huohuo listo y bloque facial activo.');
    } catch (err) {
      console.error('[ZELDA][AVATAR] Error al cargar el modelo Live2D Huohuo:', err);
      throw err;
    }
  }

  fitModel(): void {
    if (!this.model || !this.app || !this.container) return;

    const contWidth = this.container.clientWidth || 340;
    const contHeight = this.container.clientHeight || 420;

    this.app.renderer.resize(contWidth, contHeight);

    const scaleY = (contHeight * 0.95) / (this.model.height || 1000);
    const scaleX = (contWidth * 0.95) / (this.model.width || 1000);
    const scale = Math.min(scaleX, scaleY) * 1.05;

    this.model.scale.set(scale);
    this.model.anchor.set(0.5, 0.5);

    this.model.x = contWidth * 0.5;
    this.model.y = contHeight * 0.52;
  }

  /**
   * Se ejecuta en cada frame para interpolar suavemente los valores hacia los objetivos.
   */
  private update = (delta: number): void => {
    if (!this.model || !this.model.internalModel || !this.isLoaded) return;

    const dt = delta / 60.0;

    // 1. Interpolación de boca
    this.currentMouthOpen += (this.targetMouthOpen - this.currentMouthOpen) * 0.45;
    this.currentMouthForm += (this.targetMouthForm - this.currentMouthForm) * 0.15;

    // 2. Interpolación de ojos y mejillas
    this.currentEyeSmile += (this.targetEyeSmile - this.currentEyeSmile) * 0.15;
    this.currentCheek += (this.targetCheek - this.currentCheek) * 0.12;
    this.currentEyeOpenFactor += (this.targetEyeOpenFactor - this.currentEyeOpenFactor) * 0.15;

    // 3. Interpolación de cejas
    this.currentBrowY += (this.targetBrowY - this.currentBrowY) * 0.15;
    this.currentBrowAngle += (this.targetBrowAngle - this.currentBrowAngle) * 0.15;

    // 4. Parpadeo natural
    this.updateBlinking(dt);

    // 5. Mirada / Cabeza
    this.updateHeadTracking();

    // 6. Aplicar parámetros directamente al modelo
    this.applyPersistentFaceParameters();
  };

  /**
   * Aplica directamente los parámetros al CoreModel de Live2D.
   * Al ejecutarse tanto en el Ticker como en el hook 'afterMotionUpdate',
   * los parámetros faciales de emoción permanecen visibles sin ser sobrescritos por los motions.
   */
  private applyPersistentFaceParameters(): void {
    if (!this.model || !this.model.internalModel || !this.model.internalModel.coreModel) return;

    // Forma de boca (Sonrisa = +1.0, Tristeza = -1.0)
    this.setParameterValue('ParamMouthForm', this.currentMouthForm);

    // Apertura de boca para Lip-Sync
    this.setParameterValue('ParamMouthOpenY', Math.max(0.0, Math.min(1.0, this.currentMouthOpen)));

    // Ojos sonrientes
    this.setParameterValue('ParamEyeLSmile', this.currentEyeSmile);
    this.setParameterValue('ParamEyeRSmile', this.currentEyeSmile);

    // Rubor / Mejillas sonrojadas
    this.setParameterValue('ParamCheek', this.currentCheek);

    // Cejas
    this.setParameterValue('ParamBrowLY', this.currentBrowY);
    this.setParameterValue('ParamBrowRY', this.currentBrowY);
    this.setParameterValue('ParamBrowLAngle', this.currentBrowAngle);
    this.setParameterValue('ParamBrowRAngle', -this.currentBrowAngle);

    // Efectos especiales nativos de Huohuo
    this.setParameterValue('Param107', this.param107); // Sombra enfado
    this.setParameterValue('Param108', this.param108); // Lágrimas
    this.setParameterValue('Param106', this.param106); // Ojos espiral
    this.setParameterValue('Param99', this.param99);   // Abrazo cojín

    // Respiración sutil
    const breath = (Math.sin(Date.now() * 0.002) + 1.0) * 0.5;
    this.setParameterValue('ParamBreath', breath);
  }

  private updateBlinking(dt: number): void {
    if (this.blinkProgress < 0) {
      this.blinkTimer += dt;
      if (this.blinkTimer >= this.nextBlinkInterval) {
        this.blinkTimer = 0;
        this.blinkProgress = 0.0;
        this.nextBlinkInterval = 2.5 + Math.random() * 3.5;
      }
    } else {
      this.blinkProgress += dt / 0.18;
      if (this.blinkProgress >= 1.0) {
        this.blinkProgress = -1;
        this.setParameterValue('ParamEyeLOpen', 1.0 * this.currentEyeOpenFactor);
        this.setParameterValue('ParamEyeROpen', 1.0 * this.currentEyeOpenFactor);
      } else {
        const eyeOpen = Math.sin(this.blinkProgress * Math.PI);
        const openVal = Math.max(0.0, 1.0 - eyeOpen) * this.currentEyeOpenFactor;
        this.setParameterValue('ParamEyeLOpen', openVal);
        this.setParameterValue('ParamEyeROpen', openVal);
      }
    }
  }

  private updateHeadTracking(): void {
    if (this.currentVoiceState === 'LISTENING') {
      this.targetHeadX = 2.0;
      this.targetHeadY = 3.0;
    } else if (this.currentVoiceState === 'THINKING') {
      this.targetHeadX = -5.0;
      this.targetHeadY = 6.0;
    } else {
      const t = Date.now() * 0.0008;
      this.targetHeadX = Math.sin(t) * 3.0;
      this.targetHeadY = Math.cos(t * 0.8) * 2.0;
    }

    this.currentHeadX += (this.targetHeadX - this.currentHeadX) * 0.05;
    this.currentHeadY += (this.targetHeadY - this.currentHeadY) * 0.05;

    this.setParameterValue('ParamAngleX', this.currentHeadX);
    this.setParameterValue('ParamAngleY', this.currentHeadY);
    this.setParameterValue('ParamEyeBallX', this.currentHeadX / 30.0);
    this.setParameterValue('ParamEyeBallY', this.currentHeadY / 30.0);
  }

  // --- CONTROL DE LIP-SYNC ---
  setMouthOpen(amplitude: number): void {
    const boosted = Math.pow(Math.min(1.0, Math.max(0.0, amplitude)), 0.85);
    this.targetMouthOpen = boosted;
  }

  // --- SEPARACIÓN REAL 1: CONTROL DE EXPRESIÓN FACIAL ---
  setExpression(expressionName: string, intensity: number = 1.0): void {
    this.currentExpressionName = expressionName;
    console.log(`[ZELDA][AVATAR] setExpression('${expressionName}', intensity=${intensity})`);

    // Resetear parámetros especiales previos
    this.param106 = 0;
    this.param107 = 0;
    this.param108 = 0;
    this.param99 = 0;
    this.targetEyeOpenFactor = 1.0;

    const exp = expressionName.toLowerCase().trim();

    switch (exp) {
      case 'smile':
      case 'sonrisa':
        this.targetMouthForm = 1.0 * intensity;
        this.targetEyeSmile = 0.9 * intensity;
        this.targetCheek = 0.6 * intensity;
        this.targetBrowY = 0.1;
        this.targetBrowAngle = 0.0;
        break;

      case 'big_smile':
      case 'gran_sonrisa':
        this.targetMouthForm = 1.0 * intensity;
        this.targetEyeSmile = 1.0 * intensity;
        this.targetCheek = 1.0 * intensity;
        this.targetBrowY = 0.3 * intensity;
        this.targetBrowAngle = 0.1 * intensity;
        break;

      case 'neutral':
      case 'normal':
        this.targetMouthForm = 0.0;
        this.targetEyeSmile = 0.0;
        this.targetCheek = 0.0;
        this.targetBrowY = 0.0;
        this.targetBrowAngle = 0.0;
        break;

      case 'white_eyes':
      case 'surprise':
      case 'sorpresa':
        this.param106 = 1.0 * intensity; // Ojos en espiral Huohuo
        this.targetMouthForm = 0.3;
        this.targetBrowY = 0.6 * intensity;
        this.targetBrowAngle = 0.2;
        break;

      case 'angry':
      case 'enojada':
        this.param107 = 1.0 * intensity; // Sombra negra Huohuo
        this.targetMouthForm = -0.7 * intensity;
        this.targetBrowAngle = -0.7 * intensity;
        this.targetBrowY = -0.2;
        break;

      case 'cry':
      case 'triste':
      case 'sad':
        this.param108 = 1.0 * intensity; // Lágrimas Huohuo
        this.targetMouthForm = -0.8 * intensity;
        this.targetBrowY = -0.4 * intensity;
        break;

      case 'sleepy':
      case 'sueño':
        this.targetEyeOpenFactor = 0.35;
        this.targetMouthForm = 0.1;
        this.targetBrowY = -0.2;
        break;

      case 'baozhen':
        this.param99 = 1.0 * intensity;
        this.targetCheek = 0.8;
        this.targetMouthForm = 0.6;
        break;

      default:
        console.warn(`[ZELDA][AVATAR][WARN] Expresión '${expressionName}' no reconocida. Aplicando neutral.`);
        this.targetMouthForm = 0.0;
        this.targetEyeSmile = 0.0;
        break;
    }

    console.log(`[ZELDA][AVATAR] expression '${expressionName}' aplicada con éxito.`);
  }

  // --- SEPARACIÓN REAL 2: CONTROL DE MOTION / GESTO ---
  playMotion(motionGroup: string, priority: number = 3): void {
    if (!this.model) return;

    const g = motionGroup.trim();
    let resolvedGroup = 'Idle';

    // Mapeo robusto a los 7 grupos reales de Huohuo
    const lower = g.toLowerCase();
    if (lower === 'haoqi' || lower.includes('curious') || lower.includes('wave') || lower.includes('mirar') || lower.includes('tilt')) {
      resolvedGroup = 'haoqi';
    } else if (lower === 'zhentou' || lower.includes('laugh') || lower.includes('happy') || lower.includes('pillow') || lower.includes('risa')) {
      resolvedGroup = 'zhentou';
    } else if (lower === 'qizi' || lower.includes('flag') || lower.includes('excited') || lower.includes('victoria') || lower.includes('cheer')) {
      resolvedGroup = 'qizi';
    } else if (lower === 'linghun' || lower.includes('surpris') || lower.includes('shock') || lower.includes('alma') || lower.includes('panic')) {
      resolvedGroup = 'linghun';
    } else if (lower === 'yaotou' || lower.includes('shake') || lower.includes('no') || lower.includes('negar') || lower.includes('disagree')) {
      resolvedGroup = 'yaotou';
    } else if (lower === 'keshui' || lower.includes('think') || lower.includes('sleep') || lower.includes('sueño') || lower.includes('nod')) {
      resolvedGroup = 'keshui';
    } else if (lower === 'idle' || lower === 'reposo' || lower === 'scene1') {
      resolvedGroup = 'Idle';
    } else {
      console.warn(`[ZELDA][AVATAR][WARN] Motion '${motionGroup}' no disponible en Huohuo. Grupos válidos: [Idle, haoqi, keshui, linghun, yaotou, zhentou, qizi].`);
      resolvedGroup = 'Idle';
    }

    this.currentActiveMotionGroup = resolvedGroup;
    this.currentGestureName = motionGroup;

    try {
      if (this.model.motion) {
        this.model.motion(resolvedGroup, 0, priority);
        console.log(`[ZELDA][AVATAR] motion started group=${resolvedGroup} index=0 priority=${priority}`);
      }
    } catch (e) {
      console.debug(`No se pudo reproducir motion '${resolvedGroup}':`, e);
    }
  }

  // --- MÉTODO MAESTRO: APLICAR EMOCIÓN COMPLETA ---
  applyEmotion(
    emotion: EmotionType | string,
    intensity: number = 0.85,
    explicitExpression?: string,
    explicitGesture?: string
  ): void {
    this.currentEmotionName = emotion;
    this.currentIntensityVal = intensity;
    console.log(`[ZELDA][EMOTION] received primary=${emotion} intensity=${intensity}`);

    const em = emotion.toLowerCase();

    // 1. Determinar y aplicar expresión facial persistente
    let resolvedExp = explicitExpression || 'smile';
    if (!explicitExpression) {
      if (em === 'happy' || em === 'amused' || em === 'playful') {
        resolvedExp = intensity > 0.8 ? 'big_smile' : 'smile';
      } else if (em === 'excited') {
        resolvedExp = 'big_smile';
      } else if (em === 'sad') {
        resolvedExp = 'cry';
      } else if (em === 'angry' || em === 'mildly_frustrated') {
        resolvedExp = 'angry';
      } else if (em === 'surprised' || em === 'shocked') {
        resolvedExp = 'white_eyes';
      } else if (em === 'thoughtful' || em === 'curious') {
        resolvedExp = 'smile';
      } else if (em === 'calm' || em === 'neutral') {
        resolvedExp = 'neutral';
      }
    }

    this.setExpression(resolvedExp, intensity);

    // 2. Determinar y reproducir motion transitorio (sin resetear la cara)
    if (explicitGesture) {
      this.playMotion(explicitGesture);
    } else {
      let defaultMotion = 'Idle';
      if (em === 'happy' || em === 'amused') defaultMotion = 'zhentou';
      else if (em === 'excited') defaultMotion = 'qizi';
      else if (em === 'curious') defaultMotion = 'haoqi';
      else if (em === 'surprised') defaultMotion = 'linghun';
      else if (em === 'thoughtful') defaultMotion = 'keshui';
      else if (em === 'mildly_frustrated') defaultMotion = 'yaotou';

      this.playMotion(defaultMotion, 2);
    }
  }

  setVoiceState(state: VoiceState): void {
    this.currentVoiceState = state;

    if (state === 'LISTENING') {
      this.targetHeadY = 3.0;
    } else if (state === 'THINKING') {
      this.targetHeadY = 6.0;
    } else if (state === 'IDLE') {
      this.setMouthOpen(0);
    }
  }

  getDiagnostics(): Live2DDiagnostics {
    return {
      isLoaded: this.isLoaded,
      currentEmotion: this.currentEmotionName,
      currentIntensity: this.currentIntensityVal,
      currentExpression: this.currentExpressionName,
      currentGesture: this.currentGestureName,
      activeMotionGroup: this.currentActiveMotionGroup,
      isSpeaking: this.currentVoiceState === 'SPEAKING',
      mouthOpenAmplitude: Math.round(this.currentMouthOpen * 100) / 100,
      availableMotions: this.AVAILABLE_MOTIONS,
      availableExpressions: this.AVAILABLE_EXPRESSIONS,
    };
  }

  private setParameterValue(paramId: string, value: number): void {
    if (!this.model || !this.model.internalModel || !this.model.internalModel.coreModel) return;

    try {
      const core = this.model.internalModel.coreModel;
      if (typeof core.setParameterValueById === 'function') {
        core.setParameterValueById(paramId, value);
      } else if (typeof core.setParamFloat === 'function') {
        core.setParamFloat(paramId, value);
      }
    } catch (e) {
      // ignore
    }
  }

  destroy(): void {
    this.isDestroyed = true;
    this.isLoaded = false;

    if (this.app) {
      this.app.ticker.remove(this.update, this);
      if (this.model) {
        try {
          this.app.stage.removeChild(this.model);
          this.model.destroy({ children: true });
        } catch (e) {
          // ignore
        }
        this.model = null;
      }
      try {
        this.app.destroy(true, { children: true, texture: true, baseTexture: true });
      } catch (e) {
        // ignore
      }
      this.app = null;
    }

    if (this.container) {
      this.container.innerHTML = '';
      this.container = null;
    }
  }
}
