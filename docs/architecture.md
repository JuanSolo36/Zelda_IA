# Arquitectura del Sistema Zelda

## 1. Visión General

Zelda está diseñada bajo una arquitectura modular desacoplada basada en micro-módulos dentro de una estructura limpia y orientada a eventos.

```
┌────────────────────────────────────────────────────────┐
│                        FRONTEND                        │
│   React + TypeScript + Vite + Zustand + WebSockets    │
└───────────────▲────────────────────────▲───────────────┘
                │ HTTP REST              │ WebSocket Eventos
┌───────────────▼────────────────────────▼───────────────┐
│                    FASTAPI BACKEND                     │
│ ┌────────────────────────────────────────────────────┐ │
│ │                  API & ROUTERS                     │ │
│ │  /health  /chat  /personality  /memories  /ws      │ │
│ └───────────────────────┬────────────────────────────┘ │
│                         │                              │
│ ┌───────────────────────▼────────────────────────────┐ │
│ │                 BRAIN ORCHESTRATOR                 │ │
│ │  - Context Manager (Short-term context limit)      │ │
│ │  - LLM Provider Abstraction (Ollama / Local)       │ │
│ │  - Response Parser (Pydantic Structured JSON)      │ │
│ └───────┬───────────────┬──────────────┬─────────────┘ │
│         │               │              │               │
│ ┌───────▼──────┐ ┌──────▼──────┐ ┌─────▼───────┐       │
│ │ PERSONALITY  │ │  EMOTIONS   │ │   MEMORY    │       │
│ │ - Traits     │ │ - Engine    │ │ - Short-term│       │
│ │ - Evolution  │ │ - Reactions │ │ - Long-term │       │
│ │ - Manager    │ │ - State     │ │ - pgvector  │       │
│ └──────────────┘ └─────────────┘ └─────────────┘       │
│         │               │                              │
│ ┌───────▼──────┐ ┌──────▼──────┐                       │
│ │    VOICE     │ │   AVATAR    │                       │
│ │ - STT Whispr │ │ - Controller│                       │
│ │ - TTS Piper  │ │ - Expression│                       │
│ └──────────────┘ └─────────────┘                       │
└─────────────────────────┬──────────────────────────────┘
                          │
┌─────────────────────────▼──────────────────────────────┐
│                   POSTGRESQL + PGVECTOR                │
│    Users, Conversations, Memories, Personality, Logs   │
└────────────────────────────────────────────────────────┘
```

## 2. Componentes Clave

### 2.1 Backend (`backend/app`)
- **`core/`**: Configuración centralizada con Pydantic Settings, constantes y seguridad.
- **`database/`**: Conexión SQLAlchemy con soporte asíncrono y compatibilidad con pgvector.
- **`brain/`**: Orquestador principal que reúne personalidad, estado emocional, memoria contextual y llamada al LLM estructurado.
- **`personality/`**: Gestiona los 8 rasgos clave de personalidad (amabilidad, curiosidad, empatía, etc.) y su evolución lenta y auditable.
- **`emotions/`**: Motor dinámico de emociones en tiempo real (joy, sadness, surprise, curiosity, etc.) que impactan las respuestas y el avatar.
- **`memory/`**: Tres niveles de memoria (inmediata, episódica de largo plazo y búsqueda vectorial semántica).
- **`voice/`**: Módulos abstractos para STT (faster-whisper) y TTS (Kokoro/Piper).
- **`avatar/`**: Controlador independiente del avatar para manejar expresiones, habla, gestos y parpadeo.

### 2.2 Frontend (`frontend/src`)
- **`components/avatar/`**: Renderizador reactivo de expresiones y gestos (preparado para Live2D).
- **`components/chat/`**: Interfaz de mensajería con soporte de Push-To-Talk.
- **`components/personality/`**: Panel de sliders para ajustar la personalidad en tiempo real.
- **`stores/`**: Gestión de estado centralizado con Zustand (emociones, estado de conexión, mensajes, personalidad).
- **`services/`**: Cliente API Axios y conexión persistente WebSocket con reconexión automática.
