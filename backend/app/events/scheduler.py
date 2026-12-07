import asyncio
import logging
from app.events.emotional_state import emotional_state_manager
from app.events.proactive_engine import proactive_engine

logger = logging.getLogger(__name__)


class BackgroundEventScheduler:
    """Planificador de tareas en segundo plano para decaimiento emocional y mantenimiento de eventos."""

    def __init__(self, interval_seconds: float = 30.0):
        self.interval = interval_seconds
        self._running = False
        self._task: asyncio.Task | None = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        logger.info(f"BackgroundEventScheduler iniciado (intervalo={self.interval}s)")

    async def _run_loop(self):
        while self._running:
            try:
                await asyncio.sleep(self.interval)
                if not self._running:
                    break

                # 1. Aplicar decaimiento emocional gradual
                if proactive_engine.settings.emotion_decay_enabled:
                    emotional_state_manager.apply_decay(self.interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error en bucle del BackgroundEventScheduler: {e}")

    def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        logger.info("BackgroundEventScheduler detenido.")


event_scheduler = BackgroundEventScheduler()
