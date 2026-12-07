# Especificación de la API de Zelda

## Endpoints REST

### 1. Sistema & Salud
- **`GET /health`**
  - **Descripción**: Verifica el estado del servicio backend, la versión y la conectividad a la base de datos PostgreSQL.
  - **Respuesta**:
    ```json
    {
      "status": "healthy",
      "version": "0.1.0",
      "environment": "development",
      "database": {
        "connected": true,
        "details": "PostgreSQL connected"
      },
      "timestamp": "2026-08-27T19:40:00Z"
    }
    ```

### 2. Chat (Fase 2+)
- **`POST /chat`**
  - Enviar mensaje de texto al orquestador.
  - Retorna respuesta estructurada con emoción, expresión y voz.

### 3. Personalidad (Fase 3+)
- **`GET /personality`**: Obtiene el perfil actual de personalidad.
- **`PUT /personality`**: Actualiza los rasgos de personalidad.

### 4. Memoria (Fase 5+)
- **`GET /memories`**: Lista recuerdos de largo plazo.
- **`POST /memories`**: Crea un recuerdo explícito.
- **`DELETE /memories/{id}`**: Elimina un recuerdo.

### 5. Voz (Fase 6+)
- **`POST /voice/transcribe`**: Envía archivo de audio para transcribir con faster-whisper.
- **`POST /voice/synthesize`**: Sintetiza texto a audio binario o streaming.

---

## WebSocket (`/ws/zelda`) (Fase 4+)

Protocolo bidireccional en tiempo real para eventos de chat, sincronización de emociones y estado de habla del avatar.
