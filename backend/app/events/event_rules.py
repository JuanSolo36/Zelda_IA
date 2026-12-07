from typing import Dict
from app.events.types import EventType, EventRule


def get_default_event_rules() -> Dict[str, EventRule]:
    """Retorna las reglas predeterminadas y seguras para cada tipo de evento."""
    return {
        EventType.SESSION_STARTED.value: EventRule(
            event_type=EventType.SESSION_STARTED,
            enabled=True,
            priority=8,
            min_interval=600,       # Máximo una vez cada 10 minutos
            allow_speech=True,
            relevance_threshold=0.4
        ),
        EventType.USER_RETURNED.value: EventRule(
            event_type=EventType.USER_RETURNED,
            enabled=True,
            priority=7,
            min_interval=300,       # Máximo una vez cada 5 minutos
            allow_speech=True,
            relevance_threshold=0.5
        ),
        EventType.USER_INACTIVE.value: EventRule(
            event_type=EventType.USER_INACTIVE,
            enabled=True,
            priority=4,
            min_interval=400,
            allow_speech=False,     # Solo reacción visual en reposo/pensativa
            relevance_threshold=0.6
        ),
        EventType.SYSTEM_IDLE.value: EventRule(
            event_type=EventType.SYSTEM_IDLE,
            enabled=True,
            priority=3,
            min_interval=600,
            allow_speech=False,     # Solo animación/gesto
            relevance_threshold=0.7
        ),
        EventType.TIMER.value: EventRule(
            event_type=EventType.TIMER,
            enabled=True,
            priority=9,
            min_interval=60,
            allow_speech=True,
            relevance_threshold=0.3
        ),
        EventType.APPLICATION_STARTED.value: EventRule(
            event_type=EventType.APPLICATION_STARTED,
            enabled=False,          # Deshabilitado por defecto para evitar ruido
            priority=2,
            min_interval=600,
            allow_speech=False,
            relevance_threshold=0.8
        ),
    }
