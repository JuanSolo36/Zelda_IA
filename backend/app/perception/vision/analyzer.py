import io
import time
import hashlib
import logging
import datetime
from typing import Optional, List, Dict, Any, Tuple
import ctypes
from ctypes import wintypes
from PIL import Image

from app.perception.vision.types import (
    VisionConfig,
    VisionStatus,
    VisionMode,
    VisualContext,
    VisionAnalysisResponse,
)
from app.perception.vision.privacy import VisionPrivacyGuard
from app.perception.vision.ollama_vision import OllamaVisionProvider
from app.perception.vision.prompts import SCREEN_DESCRIPTION_PROMPT
from app.perception.applications import application_provider
from app.perception.windows import window_provider
from app.events.event_bus import event_bus
from app.events.types import SystemEvent, EventType

logger = logging.getLogger(__name__)


class VisionAnalyzer:
    """Analizador visual de pantalla con captura en RAM, guardián de privacidad y caché temporal."""

    def __init__(self, config: Optional[VisionConfig] = None):
        self.config = config or VisionConfig(
            enabled=False,
            mode=VisionMode.OFF,
            model="moondream",
            allow_screen_capture=False,
            cooldown_seconds=60
        )
        self.privacy_guard = VisionPrivacyGuard(self.config.sensitive_applications)
        self.provider = OllamaVisionProvider(model_name=self.config.model)

        self._cached_context: Optional[VisualContext] = None
        self._cached_hash: Optional[str] = None
        self._cache_time: float = 0.0
        self._last_analysis_time: float = 0.0

    def update_config(
        self,
        enabled: Optional[bool] = None,
        mode: Optional[VisionMode] = None,
        model: Optional[str] = None,
        allow_screen_capture: Optional[bool] = None,
        cooldown_seconds: Optional[int] = None,
        sensitive_applications: Optional[List[str]] = None
    ) -> VisionConfig:
        if enabled is not None:
            self.config.enabled = enabled
        if mode is not None:
            self.config.mode = mode
            self.config.enabled = (mode != VisionMode.OFF)
        if model is not None:
            self.config.model = model
            self.provider.model_name = model
        if allow_screen_capture is not None:
            self.config.allow_screen_capture = allow_screen_capture
        if cooldown_seconds is not None:
            self.config.cooldown_seconds = cooldown_seconds
        if sensitive_applications is not None:
            self.config.sensitive_applications = sensitive_applications
            self.privacy_guard.sensitive_apps = sensitive_applications

        logger.info(f"Configuración de visión actualizada: modo={self.config.mode.value}, modelo={self.config.model}, allow_capture={self.config.allow_screen_capture}")
        return self.config

    def get_status(self) -> VisionStatus:
        now = time.time()
        elapsed = now - self._last_analysis_time
        rem_cooldown = max(0.0, round(self.config.cooldown_seconds - elapsed, 1))

        last_str = None
        if self._last_analysis_time > 0:
            last_str = datetime.datetime.fromtimestamp(self._last_analysis_time, tz=datetime.timezone.utc).strftime("%H:%M:%S")

        has_valid_cache = bool(self._cached_context and (now - self._cache_time < 30.0))

        return VisionStatus(
            enabled=self.config.enabled and self.config.mode != VisionMode.OFF,
            mode=self.config.mode,
            model=self.config.model,
            allow_screen_capture=self.config.allow_screen_capture,
            sensitive_apps_count=len(self.config.sensitive_applications),
            has_cached_context=has_valid_cache,
            last_analysis_timestamp=last_str,
            cooldown_remaining_seconds=rem_cooldown,
            latest_context=self._cached_context
        )

    def capture_screen_in_ram(self) -> Tuple[Optional[bytes], Optional[str]]:
        """
        Captura la pantalla directamente en memoria RAM utilizando GDI de Windows.
        Redimensiona a un ancho máximo de 1280px para inferencia rápida en CPU.
        Retorna (jpeg_bytes, error_message).
        """
        try:
            user32 = ctypes.windll.user32
            gdi32 = ctypes.windll.gdi32

            width = user32.GetSystemMetrics(0)
            height = user32.GetSystemMetrics(1)
            if width <= 0 or height <= 0:
                return None, "Dimensiones de pantalla no válidas"

            hdesktop = user32.GetDesktopWindow()
            desktop_dc = user32.GetDC(hdesktop)
            img_dc = gdi32.CreateCompatibleDC(desktop_dc)
            mem_bitmap = gdi32.CreateCompatibleBitmap(desktop_dc, width, height)
            gdi32.SelectObject(img_dc, mem_bitmap)

            # BitBlt
            gdi32.BitBlt(img_dc, 0, 0, width, height, desktop_dc, 0, 0, 0x00CC0020)

            class BITMAPINFOHEADER(ctypes.Structure):
                _fields_ = [
                    ('biSize', wintypes.DWORD),
                    ('biWidth', wintypes.LONG),
                    ('biHeight', wintypes.LONG),
                    ('biPlanes', wintypes.WORD),
                    ('biBitCount', wintypes.WORD),
                    ('biCompression', wintypes.DWORD),
                    ('biSizeImage', wintypes.DWORD),
                    ('biXPelsPerMeter', wintypes.LONG),
                    ('biYPelsPerMeter', wintypes.LONG),
                    ('biClrUsed', wintypes.DWORD),
                    ('biClrImportant', wintypes.DWORD)
                ]

            bmi = BITMAPINFOHEADER()
            bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            bmi.biWidth = width
            bmi.biHeight = -height
            bmi.biPlanes = 1
            bmi.biBitCount = 32
            bmi.biCompression = 0

            buf_size = width * height * 4
            buf = ctypes.create_string_buffer(buf_size)
            lines = gdi32.GetDIBits(img_dc, mem_bitmap, 0, height, buf, ctypes.byref(bmi), 0)

            # Cleanup GDI handles inmediatamente
            gdi32.DeleteObject(mem_bitmap)
            gdi32.DeleteDC(img_dc)
            user32.ReleaseDC(hdesktop, desktop_dc)

            if lines <= 0:
                return None, "GetDIBits no pudo extraer píxeles de pantalla"

            img = Image.frombuffer('RGBA', (width, height), buf, 'raw', 'BGRA', 0, 1)
            img_rgb = img.convert('RGB')

            # Redimensionar para optimizar RAM e inferencia en CPU
            if img_rgb.width > self.config.resize_max_width:
                ratio = self.config.resize_max_width / float(img_rgb.width)
                new_h = int(img_rgb.height * ratio)
                img_rgb = img_rgb.resize((self.config.resize_max_width, new_h), Image.Resampling.BILINEAR)

            bio = io.BytesIO()
            img_rgb.save(bio, format='JPEG', quality=self.config.jpeg_quality)
            jpeg_bytes = bio.getvalue()

            return jpeg_bytes, None

        except Exception as e:
            logger.error(f"Error al capturar pantalla en RAM: {e}")
            return None, str(e)

    async def analyze_screen(
        self,
        prompt: Optional[str] = None,
        force: bool = False
    ) -> VisionAnalysisResponse:
        """
        Ejecuta el pipeline completo de análisis visual si está permitido por políticas de privacidad.
        """
        start_t = time.time()

        # 1. Comprobar si la visión está activa
        if self.config.mode == VisionMode.OFF or not self.config.enabled:
            return VisionAnalysisResponse(
                success=False,
                error="La visión de pantalla está desactivada en la configuración de Zelda.",
                blocked_reason="Vision mode is OFF"
            )

        # 2. Comprobar si se permite captura
        if not self.config.allow_screen_capture and not force:
            return VisionAnalysisResponse(
                success=False,
                error="La captura de pantalla no está autorizada en las políticas de privacidad.",
                blocked_reason="allow_screen_capture is False"
            )

        # 3. Guardián de Privacidad: Aplicaciones sensibles
        app_info = application_provider.get_active_application()
        win_info = window_provider.get_active_window()
        active_app = app_info.name if app_info else None
        win_title = win_info.title if win_info else None

        is_safe, reason = self.privacy_guard.is_safe_to_analyze(active_app, win_title)
        if not is_safe and not force:
            await event_bus.publish(SystemEvent(
                type=EventType.CUSTOM,
                metadata={"event_sub": "vision_blocked", "reason": reason},
                source="vision_privacy"
            ))
            return VisionAnalysisResponse(
                success=False,
                error=f"Análisis visual bloqueado por seguridad: {reason}",
                blocked_reason=reason
            )

        # 4. Captura en RAM
        jpeg_bytes, cap_err = self.capture_screen_in_ram()
        if not jpeg_bytes:
            return VisionAnalysisResponse(
                success=False,
                error=f"No se pudo capturar la pantalla: {cap_err}"
            )

        # 5. Comprobar Caché (TTL 30s si la imagen no cambió)
        img_hash = hashlib.md5(jpeg_bytes).hexdigest()
        now = time.time()
        if (
            not force and
            self._cached_context and
            self._cached_hash == img_hash and
            (now - self._cache_time < 30.0)
        ):
            logger.info("Reutilizando análisis visual reciente en caché.")
            return VisionAnalysisResponse(success=True, context=self._cached_context)

        # 6. Codificar a Base64 e invocar modelo multimodal
        import base64
        img_b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
        query_prompt = prompt or SCREEN_DESCRIPTION_PROMPT

        try:
            description = await self.provider.analyze_image(img_b64, query_prompt)

            elapsed_ms = round((time.time() - start_t) * 1000, 2)
            self._last_analysis_time = now

            # Extraer elementos visuales básicos
            elements = []
            if "código" in description.lower() or "editor" in description.lower() or "python" in description.lower():
                elements.append("editor de código")
            if "terminal" in description.lower() or "consola" in description.lower() or "powershell" in description.lower():
                elements.append("terminal")
            if "navegador" in description.lower() or "web" in description.lower() or "chrome" in description.lower():
                elements.append("navegador web")
            if "juego" in description.lower() or "game" in description.lower():
                elements.append("videojuego")

            ctx = VisualContext(
                application_observed=active_app,
                window_title_observed=win_title,
                screen_description=description,
                detected_elements=elements,
                confidence=0.88,
                analysis_latency_ms=elapsed_ms,
                source_model=self.config.model
            )

            self._cached_context = ctx
            self._cached_hash = img_hash
            self._cache_time = now

            # Publicar evento de visión completada
            await event_bus.publish(SystemEvent(
                type=EventType.CUSTOM,
                metadata={
                    "event_sub": "vision_analysis_completed",
                    "description": description[:80],
                    "application": active_app
                },
                source="vision_analyzer"
            ))

            return VisionAnalysisResponse(success=True, context=ctx)

        except Exception as e:
            logger.error(f"Fallo durante el análisis visual: {e}")
            return VisionAnalysisResponse(
                success=False,
                error=f"Error durante el análisis del modelo de visión: {e}"
            )


vision_analyzer = VisionAnalyzer()
