import logging
from typing import List, Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSocket"])


class WebSocketConnectionManager:
    """Gestor de conexiones activas WebSocket con capacidad de broadcast en tiempo real."""

    def __init__(self):
        self._active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self._active_connections.append(websocket)
        logger.info(f"Cliente WebSocket conectado (Total activos: {len(self._active_connections)})")

    def disconnect(self, websocket: WebSocket):
        if websocket in self._active_connections:
            self._active_connections.remove(websocket)
            logger.info(f"Cliente WebSocket desconectado (Total activos: {len(self._active_connections)})")

    async def broadcast(self, event_type: str, data: Dict[str, Any]):
        """Envía un mensaje a todos los clientes WebSocket conectados."""
        if not self._active_connections:
            return

        message = {
            "event": event_type,
            "data": data
        }

        dead_connections = []
        for connection in list(self._active_connections):
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.debug(f"Fallo al enviar mensaje a cliente WebSocket: {e}")
                dead_connections.append(connection)

        for dead in dead_connections:
            self.disconnect(dead)


ws_manager = WebSocketConnectionManager()


@router.websocket("/ws/zelda")
async def websocket_endpoint(websocket: WebSocket):
    """Punto de conexión WebSocket para eventos en tiempo real del Agente y del Sistema."""
    await ws_manager.connect(websocket)
    try:
        # Enviar mensaje de bienvenida
        await websocket.send_json({
            "event": "connected",
            "message": "Conectado al bus en tiempo real de Zelda",
            "version": "1.0.0"
        })

        while True:
            data = await websocket.receive_text()
            # Mantener conexión viva y responder a pings
            if data == "ping":
                await websocket.send_json({"event": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"Error en WebSocket: {e}")
        ws_manager.disconnect(websocket)
