import time
import asyncio
import datetime
import logging
from collections import deque
from typing import Optional, List, Dict, Any

from app.perception.types import (
    ComputerContext,
    PerceptionStatus,
    PerceptionLogEntry,
    ActiveApplicationInfo,
    ActiveWindowInfo,
    UserActivityState,
    PerceptionFact,
    FactType,
)
from app.perception.privacy import privacy_manager
from app.perception.applications import application_provider
from app.perception.windows import window_provider
from app.perception.activity import activity_provider
from app.perception.games import game_provider
from app.events.event_bus import event_bus
from app.events.types import SystemEvent, EventType

logger = logging.getLogger(__name__)


class PerceptionManager:
    """Coordinador central del subsistema de percepción local del computador con separación de Hechos e Inferencias."""

    def __init__(self, poll_interval: float = 2.5, idle_threshold: float = 300.0):
        self.poll_interval = poll_interval
        self.idle_threshold = idle_threshold
        self.enabled = True
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._session_start = time.time()

        self._current_context = ComputerContext()
        self._last_app: Optional[str] = None
        self._last_window_title: Optional[str] = None
        self._last_user_active: bool = True
        self._logs: deque = deque(maxlen=100)

    def start(self):
        """Inicia el ciclo de sondeo de percepción en segundo plano."""
        if self._running:
            return
        self._running = True
        self._session_start = time.time()
        self._task = asyncio.create_task(self._poll_loop())
        logger.info(f"PerceptionManager iniciado (intervalo={self.poll_interval}s, idle_threshold={self.idle_threshold}s)")

    def stop(self):
        """Detiene el ciclo de sondeo."""
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        logger.info("PerceptionManager detenido.")

    def get_context(self) -> ComputerContext:
        """Retorna una instantánea del contexto actual del computador."""
        session_duration = int(time.time() - self._session_start)
        self._current_context.session_duration_seconds = session_duration
        return self._current_context

    def get_status(self) -> PerceptionStatus:
        ctx = self.get_context()
        return PerceptionStatus(
            enabled=self.enabled,
            active_application=ctx.active_application,
            active_window_title=ctx.active_window_title,
            is_user_active=ctx.is_user_active,
            idle_seconds=ctx.user_idle_seconds,
            session_duration_seconds=ctx.session_duration_seconds,
            is_game_active=ctx.is_game_active,
            privacy=privacy_manager.settings
        )

    def get_logs(self, limit: int = 50) -> List[PerceptionLogEntry]:
        return list(self._logs)[-limit:]

    async def _poll_loop(self):
        while self._running:
            try:
                if self.enabled and not privacy_manager.settings.is_paused:
                    await self._inspect_system()
                await asyncio.sleep(self.poll_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error en bucle de PerceptionManager: {e}")
                await asyncio.sleep(self.poll_interval)

    async def _inspect_system(self):
        now_str = datetime.datetime.now().strftime("%H:%M:%S")

        # 1. Detectar aplicación activa
        app_info = application_provider.get_active_application()
        current_app = app_info.name if app_info else None
        current_proc = app_info.process_name if app_info else None

        # 2. Detectar ventana activa
        win_info = window_provider.get_active_window()
        current_title = win_info.title if win_info else None

        # 3. Detectar actividad/inactividad
        activity = activity_provider.get_user_activity(self.idle_threshold)

        # 4. Detectar si es un juego
        is_game, game_name = game_provider.check_game(current_proc, current_title)

        from app.perception.desktop_observer import DesktopObserver

        # 5. Construir lista de Hechos e Inferencias mediante DesktopObserver
        facts = DesktopObserver.observe(
            app_info=app_info,
            win_info=win_info,
            idle_seconds=activity.idle_seconds,
            is_game=is_game,
            game_name=game_name
        )

        # 6. Detectar cambio de aplicación
        if current_app and current_app != self._last_app:
            prev_app = self._last_app
            self._last_app = current_app

            self._record_log(now_str, "APPLICATION_STARTED", current_app, f"Proceso: {current_proc}")
            if prev_app:
                self._record_log(now_str, "ACTIVE_APPLICATION_CHANGED", current_app, f"{prev_app} -> {current_app}")

            event_bus.publish(SystemEvent(
                event_type=EventType.ACTIVE_APPLICATION_CHANGED,
                source="perception_manager",
                summary=f"Aplicación activa cambió a {current_app}",
                metadata={"previous_app": prev_app, "current_app": current_app, "process_name": current_proc}
            ))

        # 7. Detectar cambio de ventana activa
        if current_title and current_title != self._last_window_title:
            self._last_window_title = current_title
            self._record_log(now_str, "ACTIVE_WINDOW_CHANGED", current_app or "Desconocido", f"Título: {current_title}")

        # 8. Detectar cambio de estado de actividad del usuario
        if activity.is_active != self._last_user_active:
            self._last_user_active = activity.is_active
            event_type = EventType.USER_RESUMED_ACTIVITY if activity.is_active else EventType.USER_IDLE_DETECTED
            log_type = "USER_RESUMED_ACTIVITY" if activity.is_active else "USER_IDLE_DETECTED"
            details = "Usuario activo de nuevo" if activity.is_active else f"Inactividad detectada: {int(activity.idle_seconds)}s"

            self._record_log(now_str, log_type, current_app, details)
            event_bus.publish(SystemEvent(
                event_type=event_type,
                source="perception_manager",
                summary=details,
                metadata={"idle_seconds": activity.idle_seconds, "is_active": activity.is_active}
            ))

        # 9. Actualizar contexto persistente
        self._current_context = ComputerContext(
            active_application=current_app,
            active_process=current_proc,
            active_window_title=current_title,
            user_idle_seconds=round(activity.idle_seconds, 1),
            is_user_active=activity.is_active,
            session_duration_seconds=int(time.time() - self._session_start),
            is_game_active=is_game,
            game_name=game_name,
            facts=facts,
            timestamp=datetime.datetime.now(datetime.timezone.utc)
        )

    def _record_log(self, timestamp: str, event_type: str, target: Optional[str], details: Optional[str]):
        entry = PerceptionLogEntry(
            timestamp=timestamp,
            event_type=event_type,
            target=target,
            details=details
        )
        self._logs.append(entry)


perception_manager = PerceptionManager()
