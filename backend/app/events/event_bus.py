import asyncio
import logging
from typing import Dict, List, Callable, Awaitable, Union
from collections import deque
from app.events.types import SystemEvent, EventType

logger = logging.getLogger(__name__)

EventHandler = Callable[[SystemEvent], Awaitable[None]]


class EventBus:
    """Bus de eventos asíncrono desacoplado para publicar y suscribirse a eventos del sistema."""

    def __init__(self, max_history: int = 100):
        self._subscribers: Dict[str, List[EventHandler]] = {}
        self._history: deque = deque(maxlen=max_history)

    def subscribe(self, event_type: Union[EventType, str], handler: EventHandler):
        """Suscribe un handler a un tipo de evento o a '*' para todos los eventos."""
        key = event_type.value if isinstance(event_type, EventType) else str(event_type)
        if key not in self._subscribers:
            self._subscribers[key] = []
        self._subscribers[key].append(handler)
        logger.debug(f"Suscrito handler a evento '{key}'")

    def unsubscribe(self, event_type: Union[EventType, str], handler: EventHandler):
        key = event_type.value if isinstance(event_type, EventType) else str(event_type)
        if key in self._subscribers and handler in self._subscribers[key]:
            self._subscribers[key].remove(handler)

    async def publish(self, event: SystemEvent):
        """Publica un evento a todos los suscriptores correspondientes de forma no bloqueante."""
        self._history.append(event)
        key = event.type.value

        handlers = list(self._subscribers.get(key, [])) + list(self._subscribers.get("*", []))
        if not handlers:
            logger.debug(f"Evento '{key}' publicado pero no tiene suscriptores directos.")
            return

        logger.info(f"Publicando evento '{key}' a {len(handlers)} suscriptores.")
        tasks = []
        for h in handlers:
            try:
                tasks.append(asyncio.create_task(h(event)))
            except Exception as e:
                logger.error(f"Error al programar handler para evento '{key}': {e}")

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def get_history(self, limit: int = 50) -> List[SystemEvent]:
        """Retorna el historial reciente de eventos."""
        return list(self._history)[-limit:]


event_bus = EventBus()
