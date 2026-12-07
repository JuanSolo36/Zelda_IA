# 🤖 ZELDA — Asistente Virtual con IA, Voz, Personalidad y Avatar

Zelda es una asistente virtual de escritorio de código abierto con inteligencia artificial, personalidad persistente, memoria episódica/semántica, voz y avatar VTuber reactivo.

---

## 🏗️ Arquitectura General

```
zelda/
├── backend/       # API FastAPI, Orquestador LLM, Memoria, Emociones, Voz, DB
├── frontend/      # UI React + Vite + TypeScript + Tailwind CSS (preparado para Tauri)
├── docs/          # Especificaciones de arquitectura, API y roadmap
└── docker-compose.yml # PostgreSQL + pgvector
```

---

## 🚀 Inicio Rápido (Fase 1)

### 1. Prerrequisitos
- Python 3.11+
- Node.js 18+ y npm
- Docker Desktop (opcional para PostgreSQL con pgvector)

### 2. Base de Datos (Docker)
```bash
# Iniciar contenedor de PostgreSQL con soporte pgvector
docker compose up -d
```

### 3. Backend (FastAPI)
```bash
cd backend
python -m venv venv
# En Windows PowerShell:
.\venv\Scripts\Activate.ps1
# O en CMD:
# .\venv\Scripts\activate.bat

pip install -r requirements.txt
cp .env.example .env

# Iniciar servidor de desarrollo
uvicorn app.main:app --reload --port 8000
```
- Swagger Docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

### 4. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
- Aplicación Web: [http://localhost:5173](http://localhost:5173)

---

## 🗺️ Roadmap de Desarrollo
- [x] **Fase 1**: Base del Proyecto, Estructura Modular, FastAPI, DB y UI inicial.
- [ ] **Fase 2**: Integración de Chat con Ollama y LLM Provider desacoplado.
- [ ] **Fase 3**: Sistema de Personalidad configurable y evolución gradual.
- [ ] **Fase 4**: Motor de Emociones y Eventos WebSocket en tiempo real.
- [ ] **Fase 5**: Memoria Corto/Largo Plazo y Vectorial con pgvector.
- [ ] **Fase 6**: Reconocimiento (faster-whisper) y Síntesis de Voz (Kokoro/Piper).
- [ ] **Fase 7**: Avatar interactivo (Live2D / 3D Canvas) y empaquetado Tauri.
